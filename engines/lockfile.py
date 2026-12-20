from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

ALLOWED_LICENSES = frozenset({
    "CC0-1.0",
    "CC-BY-4.0",
    "OGL-UK-3.0",
    "Open-Government-Licence-SG",
    "GODL-India",
})


@dataclass(frozen=True)
class SourceLockEntry:
    id: str
    path: str
    sha256: str
    license: str
    published_at: str
    vintage: str


@dataclass(frozen=True)
class LockVerificationResult:
    ok: bool
    errors: list[str]
    verified_entries: int


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_sources_lock(
    pack_dir: Path,
    as_of_date: str,
    allowed_licenses: frozenset[str] = ALLOWED_LICENSES,
) -> LockVerificationResult:
    lock_path = pack_dir / "sources.lock.json"
    if not lock_path.exists():
        return LockVerificationResult(False, [f"Missing sources.lock.json in {pack_dir}"], 0)

    payload = json.loads(lock_path.read_text(encoding="utf-8"))
    entries = [SourceLockEntry(**row) for row in payload.get("sources", [])]
    if not entries:
        return LockVerificationResult(False, [f"sources.lock.json in {pack_dir} is empty."], 0)

    errors: list[str] = []
    for entry in entries:
        artifact = (pack_dir / entry.path).resolve()
        if not artifact.exists():
            errors.append(f"Missing artifact for {entry.id}: {entry.path}")
            continue
        if entry.license not in allowed_licenses:
            errors.append(f"Disallowed license for {entry.id}: {entry.license}")
        if entry.published_at > as_of_date:
            errors.append(f"Source {entry.id} exceeds as_of_date {as_of_date}")
        actual = sha256_file(artifact)
        if actual.lower() != entry.sha256.lower():
            errors.append(f"SHA-256 mismatch for {entry.id}: expected {entry.sha256}, got {actual}")

    return LockVerificationResult(len(errors) == 0, errors, len(entries))
