from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    )


def digest(value: Any, algorithm: str = "sha256") -> str:
    try:
        hasher = hashlib.new(algorithm)
    except ValueError as exc:
        raise ValueError(f"unsupported hash algorithm: {algorithm}") from exc
    data = value if isinstance(value, bytes) else canonical_json(value).encode("utf-8")
    hasher.update(data)
    return hasher.hexdigest()


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).lower()


def normalize_payload(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): normalize_payload(value[key])
            for key in sorted(value, key=lambda item: str(item))
        }
    if isinstance(value, (list, tuple)):
        return [normalize_payload(item) for item in value]
    if isinstance(value, float) and math.isnan(value):
        return "NaN"
    if isinstance(value, float) and math.isinf(value):
        return "Infinity" if value > 0 else "-Infinity"
    if isinstance(value, str):
        return normalize_text(value)
    return value


def shape_signature(value: Any) -> str:
    if isinstance(value, dict):
        return (
            "{"
            + ",".join(f"{key}:{shape_signature(value[key])}" for key in sorted(value))
            + "}"
        )
    if isinstance(value, list):
        return (
            "["
            + ",".join(shape_signature(item) for item in value[:20])
            + (",..." if len(value) > 20 else "")
            + "]"
        )
    if value is None:
        return "null"
    return type(value).__name__
