"""Persistent, row-locked, idempotent workflow transactions."""
import hashlib
import json
import uuid

from sqlalchemy import text

from processiq.database import engine, one, rows
from processiq.security import require_owner, require_role
from processiq.services.knowledge import audit
from processiq.services.workflow import TEMPLATES, transition


def create(actor, template, case_id, proposal, evidence, key):
    require_role(actor, {'analyst', 'manager', 'admin'})
    if template not in TEMPLATES:
        raise ValueError('Unknown template')
    # Freeze the request body so key reuse with different evidence is rejected.
    request = {'template': template, 'case': case_id, 'proposal': proposal,
               'citations': evidence.get('requested_citations', [])}
    if evidence.get('investigation'):
        request['investigation'] = evidence['investigation']['id']
    digest = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
    evidence = {**evidence, 'request_digest': digest, 'simulation_only': True}
    with engine().begin() as connection:
        connection.execute(text('SELECT pg_advisory_xact_lock(hashtext(:key))'), {'key': actor.user_id + key})
        existing = one(connection, 'SELECT * FROM workflows WHERE owner_id=:user AND idempotency_key=:key', {'user': actor.user_id, 'key': key})
        if existing:
            if existing['evidence'].get('request_digest') != digest:
                raise ValueError('Idempotency key belongs to a different request')
            return existing
        identifier = uuid.uuid4().hex
        connection.execute(text('INSERT INTO workflows(id,owner_id,template,case_id,proposal,evidence,idempotency_key) VALUES(:id,:owner,:template,:case,:proposal,CAST(:evidence AS jsonb),:key)'),
                           {'id': identifier, 'owner': actor.user_id, 'template': template, 'case': case_id,
                            'proposal': proposal, 'evidence': json.dumps(evidence), 'key': key})
        audit(connection, actor, 'workflow.created', identifier, {'simulation_only': True})
        return one(connection, 'SELECT * FROM workflows WHERE id=:id', {'id': identifier})


def act(actor, identifier, action, revision, key):
    with engine().begin() as connection:
        row = one(connection, 'SELECT * FROM workflows WHERE id=:id FOR UPDATE', {'id': identifier})
        if not row:
            raise LookupError('Workflow not found')
        if action in {'approve', 'reject', 'simulate'}:
            require_role(actor, {'manager', 'admin'})
            if row['status'] == 'draft':
                raise LookupError('Workflow not found')
            if action in {'approve', 'reject'} and actor.user_id == row['owner_id']:
                raise PermissionError('Independent reviewer required')
        else:
            require_owner(actor, row['owner_id'])
        previous = one(connection, 'SELECT * FROM workflow_actions WHERE workflow_id=:id AND idempotency_key=:key', {'id': identifier, 'key': key})
        if previous:
            if (previous['actor_id'] != actor.user_id or previous['action'] != action
                    or previous['result']['revision'] != revision + 1):
                raise ValueError('Idempotency request conflict')
            return previous['result']
        if revision != row['revision']:
            raise ValueError('Workflow changed; refresh before acting')
        status = transition(row['status'], action, actor, row['owner_id'])
        result = {'id': identifier, 'status': status, 'revision': revision + 1, 'simulation_only': True}
        connection.execute(text('UPDATE workflows SET status=:status,revision=revision+1 WHERE id=:id'), {'id': identifier, 'status': status})
        connection.execute(text('INSERT INTO workflow_actions(workflow_id,idempotency_key,actor_id,action,result) VALUES(:id,:key,:actor,:action,CAST(:result AS jsonb))'),
                           {'id': identifier, 'key': key, 'actor': actor.user_id, 'action': action, 'result': json.dumps(result)})
        audit(connection, actor, 'workflow.' + action, identifier, result)
        return result


def list_workflows(actor):
    require_role(actor, {'analyst', 'manager', 'admin'})
    with engine().connect() as connection:
        return rows(connection, "SELECT * FROM workflows WHERE owner_id=:user OR (:role IN ('manager','admin') AND status<>'draft') ORDER BY created_at DESC LIMIT 100", {'user': actor.user_id, 'role': actor.role})


def pending_approvals(actor):
    require_role(actor, {'analyst', 'manager', 'admin'})
    with engine().connect() as connection:
        return one(connection, """
            SELECT count(*) AS pending
            FROM workflows
            WHERE status='pending_approval' AND (owner_id=:user OR :role IN ('manager','admin'))
        """, {'user': actor.user_id, 'role': actor.role})


def history(actor, identifier):
    read(actor, identifier)
    with engine().connect() as connection:
        return rows(connection, 'SELECT actor_id,action,result,created_at FROM workflow_actions WHERE workflow_id=:id ORDER BY created_at,idempotency_key', {'id': identifier})


def read(actor, identifier):
    require_role(actor, {'analyst', 'manager', 'admin'})
    with engine().connect() as connection:
        row = one(connection, 'SELECT * FROM workflows WHERE id=:id', {'id': identifier})
        if not row:
            raise LookupError('Workflow not found')
        if not (actor.role in {'manager', 'admin'} and row['status'] != 'draft'):
            require_owner(actor, row['owner_id'])
        return row
