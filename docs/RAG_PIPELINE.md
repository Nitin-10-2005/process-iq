# Hybrid retrieval and citations

The [knowledge service](../backend/processiq/services/knowledge.py) owns upload limits, version publication, ACL filtering and citation resolution. [Chunking and rank fusion](../backend/processiq/ai/retrieval.py) are separate, testable functions.

```mermaid
flowchart LR
  F["PDF, text or Markdown"] --> B["Bounded parsing"]
  B --> K["Heading-aware chunks and stable citation IDs"]
  K --> O["Native Ollama embeddings"]
  K --> T["Lexical index"]
  O --> V["pgvector embeddings for exact search"]
  T --> P[("PostgreSQL document versions")]
  V --> P
  Q["Query and authenticated actor"] --> A["ACL-filtered active versions"]
  P --> A
  A --> L["PostgreSQL lexical rank"]
  A --> C["Vector distance with matching model digest"]
  L --> R["Reciprocal rank fusion"]
  C --> R
  R --> E["Versioned passage references"]
  E --> Z["Reopen exact passage and recheck current ACL"]
```

Indexing saves the embedding model digest alongside the document version. PostgreSQL ranks authorized candidates from the current version and applies embedding model compatibility for vector search. Reciprocal rank fusion adds contributions from ranked lists. It combines rank positions across retrieval methods with different score scales.

Citation IDs refer to exact passages and versions. Reopening a citation and displaying saved result evidence both check current access. Policy prose remains untrusted input. See [evaluation](AI_EVALUATION.md) for document-level Recall@3 and MRR, and [the threat model](SECURITY.md) for authorization and injection boundaries.
