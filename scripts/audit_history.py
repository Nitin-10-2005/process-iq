"""Inventory every reachable commit tree before scanning their archives for secrets."""

import subprocess
from collections import Counter
from pathlib import PurePosixPath

RESTRICTED_PARTS = {".venv", ".tools", ".uv-cache", ".npm-cache", "node_modules", "dist",
                    "test-results", "__pycache__", "playwright-report"}
RESTRICTED_SUFFIXES = {".gguf", ".safetensors", ".pt", ".pth", ".onnx", ".parquet", ".dump",
                       ".pem", ".key", ".zip", ".tar", ".png", ".whl", ".tsbuildinfo", ".log"}


def git(*arguments):
    return subprocess.check_output(["git", *arguments])


def main():
    commits = git("rev-list", "--all").decode().splitlines()
    tracked = Counter()
    restricted = []
    for commit in commits:
        for entry in git("ls-tree", "-rz", "-l", commit).decode().split("\0"):
            if not entry:
                continue
            metadata, path = entry.split("\t", 1)
            _, kind, _, size = metadata.split()
            candidate = PurePosixPath(path)
            suffix = candidate.suffix.casefold()
            tracked[path] += 1
            if (kind != "blob" or size == "-" or int(size) > 5 * 1024**2
                    or RESTRICTED_PARTS.intersection(candidate.parts)
                    or candidate.parts[:2] in {("data", "raw"), ("data", "processed")}
                    or candidate.name == ".env"
                    or candidate.name.startswith(".env.")
                    or suffix in RESTRICTED_SUFFIXES
                    or candidate.name.casefold().endswith((".xes", ".xes.gz"))
                    and path != "data/fixtures/procurement.xes"):
                restricted.append((commit[:12], path, size))
    print(f"Audited {len(commits)} reachable commits and {len(tracked)} distinct paths.")
    if restricted:
        for item in restricted:
            print(*item)
        raise SystemExit("Review restricted or oversized artifacts before transfer.")


if __name__ == "__main__":
    main()
