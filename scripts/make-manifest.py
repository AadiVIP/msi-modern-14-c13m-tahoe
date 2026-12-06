#!/usr/bin/env python3
"""Regenerate logs/efi-manifest.csv and SHA256SUMS.txt for the EFI tree.

Cross-platform, Python 3.8+, no third-party modules.

    python3 scripts/make-manifest.py
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EFI = ROOT / "EFI"
LOGS = ROOT / "logs"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if not EFI.is_dir():
        print(f"ERROR: EFI directory not found: {EFI}")
        return 1

    LOGS.mkdir(parents=True, exist_ok=True)
    files = sorted(path for path in EFI.rglob("*") if path.is_file())
    if not files:
        print("ERROR: EFI tree has no files")
        return 1

    rows = []
    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        rows.append((relative, path.stat().st_size, sha256(path)))

    manifest = LOGS / "efi-manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["path", "size", "sha256"])
        writer.writerows(rows)

    sums = ROOT / "SHA256SUMS.txt"
    with sums.open("w", encoding="utf-8", newline="\n") as handle:
        for relative, _size, digest in rows:
            handle.write(f"{digest}  {relative}\n")

    total = sum(size for _path, size, _digest in rows)
    print(f"Wrote {manifest.relative_to(ROOT).as_posix()} ({len(rows)} files)")
    print(f"Wrote {sums.name} ({len(rows)} files)")
    print(f"Total EFI size: {total:,} bytes ({total / 1024 / 1024:.1f} MiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
