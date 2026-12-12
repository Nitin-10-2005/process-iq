# Process mining, retrieval and evaluation methodology

## Event logs

The unit of analysis is one purchase-order **item trace**. Ingestion parses XES into typed events, normalizes ordering and chooses the bottom K by a stable case hash. Smaller profiles are strict subsets when enough valid cases exist. Ties in event times preserve original event order. A directly-follows edge records a pair of adjacent activities; its count and gap statistics come from per-trace transitions. Variants are exact ordered activity sequences. The observed span is the elapsed time between the first and last recorded event of an item. A lengthy gap does not establish a cause, and a screening finding asks a human to review evidence.

[Data provenance](data-provenance.md) records the source, CC BY 4.0 attribution, SHA-256 verification and actual BPI counts. Fictional policy documents describe the demo only.

## Retrieval

Documents are parsed within byte/page/text limits. Heading-aware chunks carry stable versioned identifiers. During indexing native Ollama embeds chunks and stores the model digest. Query embeddings are compared only with chunks from the expected embedding digest. PostgreSQL lexical and vector candidates are filtered for active document version and ACL, then merged with reciprocal rank fusion. Opening a citation resolves its own version and rechecks current ACL. Current access also gates display of previously persisted results.

## Evaluation

[Curated benchmark cases](../evaluation/sprint-cases.tsv) specify mode, prompt and observable criteria. The [runner](../scripts/evaluate_sprint.py) records distinct paths for native Qwen graph calls, native embedding retrieval, deterministic regression and skipped cases. Every selected native graph run records the actual tool and model event sequence, input and output tokens, elapsed time and terminal error. The numerical checks compare deterministic tool values with the synthetic fixture references. Citation checks verify that findings link to a retrieval result whose visible top passages include the expected policy. These labels measure reference selection and evidence, with free-form factuality requiring human review.

A retrieval hit at three is measured over unique ranked document titles. Reciprocal rank is one divided by the first relevant document's position, with zero for a miss. The benchmark uses one hand-labeled relevant document per retrieval query. Reports retain the complete catalog, including cases omitted by the time and case limits. Aggregate rates must use the appropriate execution denominator and identify the subset.
