# ProcessIQ release audit

The release candidate is scoped to a local synthetic demonstration. Image, source and dependency checks use the same strict thresholds in local and hosted CI. Broader deployment and model reliability are tracked separately.

| Requirement | Verification evidence | Status |
|---|---|---|
| Source provenance and licensing | Checksummed BPI 2019 archive, CC BY 4.0 attribution, three nested real profiles and authenticated smoke API. [Provenance](docs/data-provenance.md) | Verified for the local dataset. Raw BPI files remain outside Git. |
| Deterministic process intelligence | Fixture regressions, complete-case XES sampling, KPI math, actual chart and graph source data, and tracked offset/date/category filters. [Methodology](docs/methodology.md) | Verified for exercised fixture and real profiles. |
| Retrieval and knowledge | Native embeddings, PostgreSQL lexical and vector retrieval, versioned Markdown/text/PDF, citation inspection and access denial. | Verified on the documented corpus and held-out retrieval queries. |
| Native investigation and workflow | Native model-selected item and policy tools, checkpointed LangGraph state, event streaming, reopened citations, independent approval and persistent simulation. The revised v5 graph passed the actual desktop Chromium test through the Compose proxy in 57.6 seconds. | Verified for the primary path. |
| Reliability benchmark | [53 curated cases](evaluation/sprint-cases.tsv), including deterministic fixture and retrieval tracks with explicit native-resource limits. | Final numeric results and skipped cases are tracked in the sprint report. |
| Ten views and accessibility | 60 Chromium screenshots across three viewport sizes and both themes, zero reported axe violations in that audit, manual screenshot inspection, keyboard timeline and weighted graph controls. [Product audit](docs/product-audit.md) | Verified for tested Chromium scenarios; broader assistive technology coverage remains open. |
| Local deployment | Fresh pinned Compose runtime, migration revision 0003, restricted role with no audit update privilege, proxy readiness, Prometheus target and Grafana dashboard. | Local stack verified. External deployment remains outside release evidence. |
| Backup and recovery | Previous full custom-format dump and restore preserved source, investigations, checkpoints, events, workflow and audit counts. | Local recovery verified; newest candidate restore tracked in the sprint report. |
| Security gates | Upgraded Nginx and replaced Debian API runtime with pinned Ubuntu; local high/critical image scans clear. [Remediation](docs/container-security.md) | Hosted source, test, web and API jobs passed on `e09d482`. |
| Private GitHub and history | All reachable original commits scanned, no restricted files in object-path audit, benchmark artifacts contain synthetic data only. [Private repository](https://github.com/Nitin-10-2005/processiq) | Repeat audit on final release commit and await hosted verification. |
| Learning handoff | [Architecture](docs/architecture.md), [API and tools](docs/api.md), [methodology](docs/methodology.md), [threat model](docs/threat-model.md), [runbook](docs/deployment.md) and [learning guide](LEARNING_GUIDE.md). | Ready for source review. |
