# API and tool contracts

FastAPI serves OpenAPI at `/openapi.json` when running locally. Business routes use the `/api/v1` prefix. Mutating browser requests use the same Origin and Host. Sessions are conveyed with an expiring HTTP-only cookie. Protected responses require an authenticated active account.

| Surface | Contract |
|---|---|
| `/health`, `/readiness`, `/analytics`, `/cases` | Read startup state, deterministic aggregate statistics and filtered item traces. Access to BPI traces requires login. |
| `/session` | POST validates credentials, GET reads the current account, DELETE revokes the session. |
| `/documents`, `/documents/{id}/versions`, `/knowledge/search`, `/knowledge/citations/{citation}` | Index raw PDF or UTF-8 text, enumerate accessible versions, search lexical/semantic/hybrid, reopen a passage. Owner/admin control versions, with role sharing restricted to administrators. |
| `/investigations`, `/investigations/{id}`, `/investigations/{id}/events` | Queue an idempotent request, inspect authorized results, replay and stream persisted execution events. `Last-Event-ID` continues an event stream. |
| `/investigations/{id}/cancel`, `/investigations/{id}/retry` | Request cancellation or explicitly retry a failed/cancelled owned run. |
| `/workflows`, `/workflow-triggers/screening` | Create drafts from an item or deterministic screening findings. Creation can link authorized completed investigation evidence. |
| `/workflows/{id}/decisions`, `/workflows/{id}/history`, `/workflows/{id}/investigation` | Apply a revisioned, idempotent staff decision, read history, or reopen currently authorized linked evidence. |
| `/evaluations`, `/administration` | Read persisted evaluations or inspect admin-only accounts, dataset readiness and recent audit actions. |

The typed [tool registry](../backend/processiq/ai/tools.py) is independent of the public routes. It supports item search, an exact item timeline, deterministic KPI values, bottleneck/variant/rework diagnostics, screening findings, policy search and permission-checked citation lookup. Tool arguments are parsed by Pydantic and validated again at execution. Stage exposure is a prompt-size optimization; the registry and service authorization are the enforcement points.

Streaming records contain machine-readable events and IDs. Browser clients reconnect using the last persisted ID. Completion metadata identifies the native graph and token/latency measurements. Numerical output is read from a typed analytical result. Model-composed findings reference evidence identifiers and have no workflow authority.
