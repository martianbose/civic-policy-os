from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class JudgeMetadata:
    provider: str
    model_version: str
    spec_digest: str


def build_judge_metadata(provider: str, model_version: str, rubric: dict) -> JudgeMetadata:
    canonical = json.dumps(rubric, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    return JudgeMetadata(provider=provider, model_version=model_version, spec_digest=digest)


def verify_judge_metadata(meta: JudgeMetadata, expected_spec_digest: str, allow_unapproved_fallback: bool = False) -> bool:
    if meta.provider == "unapproved_fallback" and not allow_unapproved_fallback:
        return False
    return meta.spec_digest == expected_spec_digest
