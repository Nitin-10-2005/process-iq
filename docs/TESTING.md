# Testing and reproducibility

| Layer | Command or entry point | Requirements |
|---|---|---|
| Python and domain regressions | `.venv/bin/python -m pytest` | Python 3.12 and the dev lock. Set `PROCESSIQ_TEST_DATABASE_URL` to a migrated disposable PostgreSQL database to include database integration tests. |
| Browser regression | `npm run test:e2e -- --workers=1` from `frontend/` | Chromium, a local API and test users for authenticated cases. |
| Native browser integration | `npm run test:e2e -- --project=desktop native-investigation.spec.ts` | Native Qwen3 and embeddings, migrated PostgreSQL and the separate actor fixtures in [Deployment](DEPLOYMENT.md). |
| Native and retrieval benchmark | [Evaluation runner](../scripts/evaluate_sprint.py) | Disposable migrated database, native models and bounded case and time settings. |
| Security | [Verification workflow](../.github/workflows/verify.yml) | Dependency audits, history inventory, secret scanning and strict Trivy image gates. |

The release's hosted workflow recorded 31 backend and 28 standard Chromium passes. The local native browser test is opt-in and completed separately. [Tagged CI](https://github.com/Nitin-10-2005/processiq/actions/runs/48935526671) · [Native results](AI_EVALUATION.md) · [Visual audit](product-audit.md)

Keep a clean role boundary when rehearsing approvals. Use a separate manager session, reload after simulation and confirm that audit transitions remain visible. Use a separate disposable database for restores.
