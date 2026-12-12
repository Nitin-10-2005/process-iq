# Threat model and release gates

## Assets and boundaries

Business records include event traces, private policy versions, source passage text, investigation questions/results, approval evidence and audit history. Credentials include browser sessions, account hashes and database role credentials. Model output, tool-returned document text, uploaded bytes and browser-supplied authorization identifiers are untrusted.

| Threat | Controls | Residual verification |
|---|---|---|
| Instructions hidden in a document | Separate evidence from instructions in prompts, narrow read-only tools, schema validation and server-side authorization | Benchmark retrieval, model compliance, restricted source access and refusal separately |
| Unauthorized approval or workflow replay | Same-origin mutations, session lookup, role and independent reviewer checks, row locks, revision checks and idempotency receipts | Continue testing concurrent actions and role changes |
| Cross-account disclosure | Owner-only runs and event streams, per-document ACL before search and reopening, active user checks, separate DB runtime privileges | Review operator account lifecycle and private backup access |
| Untrusted file or XML resource exhaustion | Uploaded bytes and parsed output bounded, encrypted/oversized PDF denied, XES stream limits and whole-case validation | Load tests and broader parser adversarial corpus remain useful |
| Unavailable or misleading model | Finite generation limits, explicit failure/retry, validated citations, exact business values from tools and evidence-gated abstention | Native selection and prose factuality are measured separately |
| Dependency or image vulnerability | Lockfile audits, Trivy source and image gates with high/critical failures, least-privilege runtime, loopback proxy | Keep unavailable upstream fixes visible in the release audit |

Compose is for local use. The proxy binds loopback and does not enable HTTP/2, HTTP/3, TLS termination or mail proxy in the supplied configuration. These exposure characteristics help assess advisory applicability; image findings continue to fail the scanner gate. Use separate migration and runtime credentials. Treat database backups like the live data and restore them only into authorized databases.
