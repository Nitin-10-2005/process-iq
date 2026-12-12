"""Versioned documents with pre-retrieval ACLs and exact semantic/FTS hybrid search."""
import hashlib
import io
import json
import uuid

from sqlalchemy import text

from processiq.ai.provider import OllamaProvider
from processiq.ai.retrieval import CHUNK_VERSION, chunk_text, reciprocal_rank_fusion
from processiq.database import engine, one, rows
from processiq.security import Principal, require_role

MAX_UPLOAD = 2 * 1024 * 1024


def parse_upload(filename, content: bytes):
    if not content or len(content) > MAX_UPLOAD:
        raise ValueError('Upload must be between one byte and 2 MiB')
    extension = filename.lower().rsplit('.', 1)[-1]
    if extension in {'md', 'txt'}:
        if b'\x00' in content:
            raise ValueError('Binary text is not accepted')
        parsed = content.decode('utf-8')
    elif extension == 'pdf':
        if not content.startswith(b'%PDF-'):
            raise ValueError('Invalid PDF signature')
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(content), strict=True)
        if reader.is_encrypted or len(reader.pages) > 80:
            raise ValueError('Encrypted or oversized PDF is not accepted')
        pieces = []
        total = 0
        for page in reader.pages:
            page_text = page.extract_text() or ''
            total += len(page_text)
            if total > 200000:
                raise ValueError('Extracted text exceeds limit')
            pieces.append(page_text)
        parsed = '\n\n'.join(pieces)
    else:
        raise ValueError('Only PDF, Markdown and UTF-8 text are accepted')
    if not parsed.strip() or len(parsed) > 200000:
        raise ValueError('Empty document or text limit exceeded')
    return parsed


def accessible(actor):
    return {'user': actor.user_id, 'role': actor.role}


ACL = "(d.owner_id=:user OR d.allowed_roles ? :role OR :role='admin') AND NOT d.deleted"


def ingest_document(actor: Principal, title: str, filename: str, content: bytes,
                    allowed_roles: list[str], document_id=None):
    require_role(actor, {'analyst', 'manager', 'admin'})
    if set(allowed_roles) - {'analyst', 'manager', 'admin'}:
        raise ValueError('Invalid document access roles')
    if allowed_roles and actor.role != 'admin':
        raise PermissionError('Only administrators can publish role-shared documents')
    normalized = parse_upload(filename, content)
    document_id = document_id or uuid.uuid4().hex
    provider = OllamaProvider()
    inventory = provider.inventory().get('models', [])
    model = next((m for m in inventory if m['name'] in {provider.embedding_model, provider.embedding_model + ':latest'}), None)
    if not model:
        raise ValueError('Configured embedding model is not installed')
    # Serialize per-document version changes for the duration of reindexing.
    with engine().begin() as connection:
        connection.execute(text('SELECT pg_advisory_xact_lock(hashtext(:id))'), {'id': document_id})
        existing = one(connection, 'SELECT * FROM documents WHERE id=:id FOR UPDATE', {'id': document_id})
        if existing and existing['owner_id'] != actor.user_id and actor.role != 'admin':
            raise PermissionError('Only the owner may update a document')
        if existing and existing['deleted']:
            raise ValueError('Deleted documents cannot be silently restored')
        version = (existing['current_version'] if existing else 0) + 1
        chunks = chunk_text(document_id, version, normalized)
        vectors = []
        for start in range(0, len(chunks), 16):
            vectors.extend(provider.embed([chunk.text for chunk in chunks[start:start + 16]]))
        if not existing:
            connection.execute(text('INSERT INTO documents(id,owner_id,title,allowed_roles) VALUES(:id,:owner,:title,CAST(:roles AS jsonb))'),
                               {'id': document_id, 'owner': actor.user_id, 'title': title, 'roles': json.dumps(allowed_roles)})
        connection.execute(text('INSERT INTO document_versions(document_id,version,checksum,filename,text_content,embedding_model,embedding_digest,chunk_config) VALUES(:id,:version,:checksum,:filename,:content,:model,:digest,CAST(:config AS jsonb))'),
                           {'id': document_id, 'version': version, 'checksum': hashlib.sha256(content).hexdigest(),
                            'filename': filename, 'content': normalized, 'model': provider.embedding_model,
                            'digest': model['digest'], 'config': json.dumps({'version': CHUNK_VERSION, 'size': 1400, 'overlap': 160})})
        for chunk, vector in zip(chunks, vectors, strict=True):
            connection.execute(text('INSERT INTO chunks(citation,document_id,version,ordinal,heading,content,embedding) VALUES(:citation,:id,:version,:ordinal,:heading,:content,CAST(:embedding AS vector))'),
                               {'citation': chunk.citation, 'id': document_id, 'version': version, 'ordinal': chunk.ordinal,
                                'heading': chunk.heading, 'content': chunk.text, 'embedding': json.dumps(vector)})
        connection.execute(text('UPDATE documents SET title=:title,allowed_roles=CAST(:roles AS jsonb),current_version=:version WHERE id=:id'),
                           {'title': title, 'roles': json.dumps(allowed_roles), 'version': version, 'id': document_id})
        audit(connection, actor, 'document.indexed', document_id, {'version': version, 'chunks': len(chunks)})
    return {'document_id': document_id, 'version': version, 'chunks': len(chunks)}


def audit(connection, actor, action, target, details):
    connection.execute(text('INSERT INTO audit_events(actor_id,action,target_id,details) VALUES(:actor,:action,:target,CAST(:details AS jsonb))'),
                       {'actor': actor.user_id, 'action': action, 'target': target, 'details': json.dumps(details)})


def search(actor: Principal, query: str, limit=6, mode='hybrid'):
    require_role(actor, {'analyst', 'manager', 'admin'})
    if not query.strip() or len(query) > 1000 or not 1 <= limit <= 12 or mode not in {'hybrid', 'lexical', 'semantic'}:
        raise ValueError('Invalid retrieval request')
    parameters = {**accessible(actor), 'query': query, 'limit': limit * 3}
    base = f'FROM chunks c JOIN documents d ON d.id=c.document_id WHERE {ACL} AND c.version=d.current_version'
    with engine().connect() as connection:
        lexical = rows(connection, f"SELECT c.citation,c.content,c.heading,c.document_id,c.version,d.title {base} AND c.lexemes @@ plainto_tsquery('english',:query) ORDER BY ts_rank_cd(c.lexemes,plainto_tsquery('english',:query)) DESC,c.citation LIMIT :limit", parameters) if mode != 'semantic' else []
        semantic = []
        if mode != 'lexical':
            provider = OllamaProvider()
            vector = provider.embed([query], query=True)[0]
            # Prevent mixing incompatible embedding model versions in a search.
            inventory = provider.inventory().get('models', [])
            model = next((m for m in inventory if m['name'] in {provider.embedding_model, provider.embedding_model + ':latest'}), None)
            if not model:
                raise ValueError('Embedding model not available')
            parameters.update({'vector': json.dumps(vector), 'digest': model['digest']})
            semantic = rows(connection, f'SELECT c.citation,c.content,c.heading,c.document_id,c.version,d.title {base} AND EXISTS(SELECT 1 FROM document_versions v WHERE v.document_id=c.document_id AND v.version=c.version AND v.embedding_digest=:digest) ORDER BY c.embedding <=> CAST(:vector AS vector),c.citation LIMIT :limit', parameters)
    merged = {row['citation']: row for row in lexical + semantic}
    selected = reciprocal_rank_fusion([[row['citation'] for row in lexical], [row['citation'] for row in semantic]], limit)
    return [merged[citation] for citation in selected]


def inspect_citation(actor: Principal, citation: str):
    with engine().connect() as connection:
        result = one(connection, f'SELECT c.citation,c.content,c.heading,c.document_id,c.version,d.title FROM chunks c JOIN documents d ON d.id=c.document_id WHERE {ACL} AND c.citation=:citation', {**accessible(actor), 'citation': citation})
    if not result:
        raise PermissionError('Evidence unavailable or access denied')
    return result


def documents(actor):
    require_role(actor, {'analyst', 'manager', 'admin'})
    with engine().connect() as connection:
        return rows(connection, f"""
            SELECT d.id,d.title,d.owner_id,d.allowed_roles,d.current_version,d.created_at
            FROM documents d WHERE {ACL} ORDER BY d.created_at DESC,d.id LIMIT 100
        """, accessible(actor))


def versions(actor, identifier):
    require_role(actor, {'analyst', 'manager', 'admin'})
    with engine().connect() as connection:
        return rows(connection, f"""
            SELECT v.version,v.filename,v.checksum,v.embedding_model,v.embedding_digest,v.chunk_config,v.created_at
            FROM document_versions v JOIN documents d ON d.id=v.document_id
            WHERE {ACL} AND d.id=:id ORDER BY v.version DESC LIMIT 100
        """, {**accessible(actor), 'id': identifier})


def inspect_many(actor, citations):
    require_role(actor, {'analyst', 'manager', 'admin'})
    if not citations:
        return {}
    with engine().connect() as connection:
        matched = rows(connection, f"""
            SELECT c.citation,c.content,c.heading,c.document_id,c.version,d.title
            FROM chunks c JOIN documents d ON d.id=c.document_id
            WHERE {ACL} AND c.citation=ANY(:citations)
        """, {**accessible(actor), 'citations': sorted(set(citations))})
    return {row['citation']: row for row in matched}
