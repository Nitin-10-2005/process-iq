# Delivery and operations

```mermaid
flowchart LR
  C["Private GitHub branch or tag"] --> J["Pinned GitHub Actions jobs"]
  J --> T["Backend, PostgreSQL, synthetic demo and Chromium"]
  J --> S["Dependency, source and history checks"]
  J --> I["Strict backend and web image scans"]
  L["Operator with native Ollama and a disposable database"] --> N["Separate native browser and evaluation runs"]
  R["Local Compose"] --> D["Prometheus and Grafana"]
```

The [Dockerfile](../Dockerfile) builds separate API and reverse-proxy images. [Compose](../compose.yaml) starts the database and migration job before the API, binds the browser proxy to loopback and reaches native Ollama on the host. An optional monitoring profile supplies the provisioned dashboard.

[GitHub Actions](../.github/workflows/verify.yml) validates locks, runs test and synthetic profiles, scans source and Git history for secrets or restricted artifacts, and checks both runtime images at strict high and critical thresholds. Hosted CI uses deterministic fixtures. Native inference is verified separately on the local host. [Frozen release checks](https://github.com/Nitin-10-2005/processiq/actions/runs/48935526671)

Use [Deployment](DEPLOYMENT.md) for prerequisites, normal shutdown and the backup rehearsal. External production delivery and native-load validation remain open.
