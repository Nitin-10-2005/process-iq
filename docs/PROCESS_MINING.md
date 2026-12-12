# Process mining

The unit of analysis is a purchase-order **item trace**. [Ingestion](../backend/processiq/ingestion.py) reads XES incrementally, validates timestamps and selects complete cases by ascending SHA-256 case rank for profiled inputs. Source position breaks timestamp ties. The input digest ties derived outputs to the original bytes.

```mermaid
flowchart LR
  X["XES or gzip XES"] --> V["Bounded streaming parse and validation"]
  V --> S["Whole-item sampling and stable event order"]
  S --> A["Python analytics"]
  S --> Q["DuckDB event export"]
  Q --> P["Optional Parquet snapshot"]
  A --> A1["Directly-follows edges and time gaps"]
  A --> A2["Variants, observed spans and screening findings"]
  A1 --> U["API, process graph and read-only agent tools"]
  A2 --> U
```

[Calculation code](../backend/processiq/analytics.py) pairs adjacent events within each case. It aggregates transition counts and elapsed times per activity pair. A variant is an exact activity sequence. Observed span is the gap between the first and last recorded event. Ordered intervals, variant counts and screening findings can be inspected through the transaction evidence.

The main HTTP analytics path uses the same Python functions as the tools. [DuckDB storage](../backend/processiq/storage.py) supports offline event exports and Parquet search. Transition time can contain waiting, processing or unrecorded activity. An exception flags an item for review, and a long gap alone cannot establish a cause.

See [data provenance](data-provenance.md) for the recorded BPI profile sizes, sampling method and license.
