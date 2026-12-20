from __future__ import annotations

import argparse
import json
from pathlib import Path

from engines.lockfile import ALLOWED_LICENSES, sha256_file

DEFAULT_ARTIFACTS = ("manifest.json", "tax_schema.json", "transfers.json", "ledger.json")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack-dir", type=Path, required=True)
    parser.add_argument("--license", dest="license_id", required=True)
    parser.add_argument("--vintage", required=True)
    parser.add_argument("--published-at", required=True)
    args = parser.parse_args()

    if args.license_id not in ALLOWED_LICENSES:
        raise ValueError(f"Disallowed license: {args.license_id}")

    manifest = json.loads((args.pack_dir / "manifest.json").read_text(encoding="utf-8"))
    if args.published_at > manifest["as_of_date"]:
        raise ValueError("published_at exceeds manifest as_of_date.")

    sources = []
    for rel in DEFAULT_ARTIFACTS:
        artifact = args.pack_dir / rel
        if artifact.exists():
            sources.append({
                "id": f"{manifest['iso3']}_{artifact.stem}",
                "path": rel,
                "sha256": sha256_file(artifact),
                "license": args.license_id,
                "published_at": args.published_at,
                "vintage": args.vintage,
            })

    out = args.pack_dir / "sources.lock.json"
    out.write_text(
        json.dumps({"schema_version": "sources.lock.v1", "iso3": manifest["iso3"], "sources": sources}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {out} ({len(sources)} artifacts).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
