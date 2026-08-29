from __future__ import annotations

import contextlib
import io
import time
from datetime import datetime
from typing import Any, Callable

from .hashing import digest, normalize_payload, shape_signature
from .models import BehaviorFingerprint, BehaviorObservation, DriftEvent


def observe_callable(
    artifact_id: str,
    environment_id: str,
    input_payload: Any,
    function: Callable[[Any], Any],
    observation_id: str,
    observed_at: datetime,
) -> BehaviorObservation:
    stdout = io.StringIO()
    stderr = io.StringIO()
    output: Any = None
    exit_code = 0
    start = time.perf_counter()
    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            output = function(input_payload)
    except Exception as exc:
        exit_code = 1
        output = {"exception_type": type(exc).__name__, "exception_message": str(exc)}
        stderr.write(str(exc))
    duration_ms = (time.perf_counter() - start) * 1000.0
    return BehaviorObservation(
        observation_id=observation_id,
        artifact_id=artifact_id,
        environment_id=environment_id,
        observed_at=observed_at,
        input_payload=input_payload,
        output_payload=output,
        stdout=stdout.getvalue(),
        stderr=stderr.getvalue(),
        exit_code=exit_code,
        duration_ms=duration_ms,
    )


def fingerprint_observation(observation: BehaviorObservation) -> BehaviorFingerprint:
    observation.validate()
    normalized = normalize_payload(observation.output_payload)
    error_signature = (
        digest({"exit_code": observation.exit_code, "stderr": observation.stderr})[:20]
        if observation.exit_code != 0 or observation.stderr
        else None
    )
    fingerprint_id = (
        "fp_"
        + digest(
            {
                "observation_id": observation.observation_id,
                "output": normalized,
                "error": error_signature,
            }
        )[:20]
    )
    return BehaviorFingerprint(
        fingerprint_id=fingerprint_id,
        observation_id=observation.observation_id,
        output_hash=digest(normalized),
        shape_signature=shape_signature(normalized),
        normalized_output=normalized,
        error_signature=error_signature,
        metrics={
            "duration_ms": observation.duration_ms,
            "stdout_length": float(len(observation.stdout)),
            "stderr_length": float(len(observation.stderr)),
        },
    )


def compare_observations(
    left: BehaviorObservation,
    right: BehaviorObservation,
    similarity: float | None = None,
) -> DriftEvent:
    left.validate()
    right.validate()
    left_norm = normalize_payload(left.output_payload)
    right_norm = normalize_payload(right.output_payload)
    left_text = str(left_norm)
    right_text = str(right_norm)
    shared = set(left_text.split()).intersection(right_text.split())
    union = set(left_text.split()).union(right_text.split())
    calculated_similarity = len(shared) / len(union) if union else 1.0
    score = calculated_similarity if similarity is None else similarity
    classifications = []
    if left_norm != right_norm:
        classifications.append("output_change")
    if shape_signature(left_norm) != shape_signature(right_norm):
        classifications.append("shape_change")
    if (left.exit_code, bool(left.stderr)) != (right.exit_code, bool(right.stderr)):
        classifications.append("error_behavior_change")
    if abs(left.duration_ms - right.duration_ms) > max(5.0, left.duration_ms * 0.25):
        classifications.append("performance_change")
    if left.environment_id != right.environment_id:
        classifications.append("environment_change")
    severity = (
        "none"
        if not classifications
        else "low" if score >= 0.8 else "medium" if score >= 0.5 else "high"
    )
    drift_id = (
        "drift_"
        + digest(
            {
                "left": left.observation_id,
                "right": right.observation_id,
                "classes": classifications,
            }
        )[:20]
    )
    return DriftEvent(
        drift_id=drift_id,
        left_observation_id=left.observation_id,
        right_observation_id=right.observation_id,
        observed_at=right.observed_at,
        classifications=tuple(classifications),
        similarity=float(score),
        severity=severity,
        evidence={
            "left_shape": shape_signature(left_norm),
            "right_shape": shape_signature(right_norm),
            "left_duration_ms": left.duration_ms,
            "right_duration_ms": right.duration_ms,
        },
    )
