# Product and accessibility audit

Chromium covered Command Center, Process Intelligence, Transactions, Compliance & Risk, Workflow Automation, Knowledge Intelligence, AI Investigation, Agent Operations, Evaluation & LLMOps and Administration. Each view was captured in light and dark at 1440×1000, 834×1112 and 390×844. The raw capture set contains 60 screenshots and an axe result for every page/theme combination. The [Playwright audit](../frontend/tests/product-audit.spec.ts) records stable local filenames and application readiness before capture.

Reviewing the screenshots surfaced a multi-line mobile navigation header, uneven filter padding, chart nodes with identical visual weight, low-information run summaries and inconsistent content sizing. The revision uses a scrollable mobile navigation rail, compact aligned filters, data-weighted edges and nodes, keyboard-operable graph controls, exact item drilldown from the duration chart and measured evaluation summaries. Loading, empty and error states remain tied to live query state.

The standard browser suite also exercises real analytics, data filtering and keyboard dismissal of a transaction timeline, theme switching, role-specific approvals, the idempotent screening trigger and the authenticated workspace views. The independent native browser scenario runs against the local Compose proxy and shows real citation inspection, streaming and persisted workflow state.

Axe coverage measures automated checks on these captured scenarios. Additional manual assistive-technology testing and production-sized datasets remain separate acceptance work.
