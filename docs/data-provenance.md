# Data provenance

## Synthetic fixture

`data/fixtures/procurement.xes` is created by `scripts/generate_fixture.py`. The cases, companies, activities and review scenarios are fictional. The policies in `corpus/` are fictional training documents. These materials supply the local AI and access-control evaluations.

## BPI Challenge 2019

Boudewijn van Dongen, *BPI Challenge 2019* (2019), 4TU.ResearchData, DOI 10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1. The version 1 record specifies CC BY 4.0. Attribute the dataset, link the license and identify the transformation if sharing derivatives. ProcessIQ samples full item traces by ascending SHA-256 rank of their case identifiers. [Dataset DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1) · [Version 1 metadata](https://api.figshare.com/v2/articles/12715853/versions/1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The earlier Figshare binary paths returned HTTP 504. On 2026-12-12, a 4TU file URL returned data but both bounded requests timed out. The original organizers' compressed download succeeded. Its decompressed bytes matched the version 1 record's 728,558,522 bytes and MD5 `4eb909242351193a61e1c15b9c3cc814`. [Conference download page](https://icpmconference.org/2019/icpm-2019/contests-challenges/bpi-challenge-2019/) · [4TU binary endpoint](https://data.4tu.nl/file/35ed7122-966a-484e-a0e1-749b64e3366d/864493d1-3a58-47f6-ad6f-27f95f995828)

| Content | SHA-256 |
|---|---|
| Conference gzip archive | `43edc7abe7b53c75f53f91b6720ba20878de8a3216b5202ae22a0442b92e9c9a` |
| Uncompressed repository-equivalent XES | `af63bc687fc4152f2123b05c3af7772b37ef3fce2d3f67f812666c9e356baae7` |

All three ingestion passes read 251,734 valid item traces and 1,595,923 events. The quality report flagged 5,019 traces with repeated identical event records and preserved those records. DuckDB confirmed that Parquet case IDs matched each manifest and that the samples were nested.

| Profile | Selected purchase-order items | Parquet events |
|---|---:|---:|
| Smoke | 100 | 574 |
| Development | 2,500 | 15,910 |
| Expanded | 25,000 | 157,075 |

The [executed profile report](experiments/bpi-profiles-2026-12-12.json) also records derived aggregate KPIs and Parquet digests. Raw data and case-level exports are kept under ignored `data/raw/` and `data/processed/`.

Pass the SHA-256 for the actual file on disk to `processiq.cli --expected-sha256`. For authenticated API use configure `PROCESSIQ_XES`, `PROCESSIQ_PROVENANCE=bpi2019`, `PROCESSIQ_XES_SHA256`, `PROCESSIQ_PROFILE` and `DATABASE_URL`. The current application reads one configured dataset at startup.
