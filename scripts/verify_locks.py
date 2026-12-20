from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from engines.lockfile import verify_sources_lock


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--packs-dir", type=Path, default=Path("packs"))
    args = parser.parse_args()

    if not args.packs_dir.exists():
        print(f"Missing packs dir: {args.packs_dir}", file=sys.stderr)
        return 1

    failures: list[str] = []
    checked = 0
    for pack_dir in sorted(args.packs_dir.iterdir()):
        lock_path = pack_dir / "sources.lock.json"
        if not pack_dir.is_dir() or not lock_path.exists():
            continue
        checked += 1
        manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
        res = verify_sources_lock(pack_dir, as_of_date=manifest["as_of_date"])
        if not res.ok:
            failures.extend(f"[{pack_dir.name}] {e}" for e in res.errors)
        else:
            print(f"[OK] {pack_dir.name}: {res.verified_entries} source(s) verified.")

    if checked == 0 or failures:
        for item in failures:
            print(f"  - {item}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
