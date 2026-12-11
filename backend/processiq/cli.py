import argparse
import json
from pathlib import Path

from .analytics import calculate
from .ingestion import checksum, ingest_xes
from .storage import export_parquet


def main():
    parser = argparse.ArgumentParser(description="Ingest a local trusted-provenance XES file")
    parser.add_argument("source", type=Path)
    parser.add_argument("--profile", choices=["smoke", "development", "expanded"], default="smoke")
    parser.add_argument("--output", type=Path, default=Path("data/processed"))
    parser.add_argument("--provenance", choices=["synthetic", "bpi2019"], required=True)
    parser.add_argument("--expected-sha256")
    parser.add_argument("--json-only", action="store_true", help="Core validation without DuckDB installed")
    args = parser.parse_args()
    if args.provenance == "bpi2019" and not args.expected_sha256:
        parser.error("BPI provenance requires a verified --expected-sha256")
    digest = checksum(args.source)
    if args.expected_sha256 and digest != args.expected_sha256:
        parser.error("Source checksum mismatch")
    cases, quality = ingest_xes(args.source, args.profile)
    if not cases:
        parser.error("No valid cases; no output written")
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = {"source": args.source.name, "sha256": digest, "profile": args.profile,
                "provenance": args.provenance, "quality": quality.to_dict(),
                "parquet_written": not args.json_only, "analytics": calculate(cases)}
    if not args.json_only:
        export_parquet(cases, args.output / "events.parquet")
    temporary = args.output / "manifest.json.tmp"
    temporary.write_text(json.dumps(manifest, indent=2) + "\n")
    temporary.replace(args.output / "manifest.json")
    print(json.dumps({key: value for key, value in manifest.items() if key != "analytics"}, indent=2))


if __name__ == "__main__":
    main()
