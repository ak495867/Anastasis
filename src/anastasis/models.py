from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class Artifact:
    artifact_id: str
    name: str
    artifact_type: str
    content_hash: str
    path: str | None = None
    version: str | None = None
    source: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if (
            not self.artifact_id
            or not self.name
            or not self.artifact_type
            or not self.content_hash
        ):
            raise ValueError(
                "artifact_id, name, artifact_type, and content_hash are required"
            )


@dataclass(frozen=True)
class EnvironmentManifest:
    environment_id: str
    captured_at: datetime
    python_version: str
    platform: str
    packages: dict[str, str] = field(default_factory=dict)
    executables: dict[str, str] = field(default_factory=dict)
    environment_variables: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.environment_id or not self.python_version or not self.platform:
            raise ValueError(
                "environment_id, python_version, and platform are required"
            )
        if any(
            key.upper() in {"TOKEN", "PASSWORD", "SECRET", "KEY"}
            for key in self.environment_variables
        ):
            raise ValueError("environment_variables must not contain obvious secrets")


@dataclass(frozen=True)
class BehaviorObservation:
    observation_id: str
    artifact_id: str
    environment_id: str
    observed_at: datetime
    input_payload: Any
    output_payload: Any
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    duration_ms: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.observation_id or not self.artifact_id or not self.environment_id:
            raise ValueError(
                "observation_id, artifact_id, and environment_id are required"
            )
        if self.duration_ms < 0:
            raise ValueError("duration_ms must be nonnegative")


@dataclass(frozen=True)
class BehaviorFingerprint:
    fingerprint_id: str
    observation_id: str
    output_hash: str
    shape_signature: str
    normalized_output: Any
    error_signature: str | None = None
    metrics: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class DriftEvent:
    drift_id: str
    left_observation_id: str
    right_observation_id: str
    observed_at: datetime
    classifications: tuple[str, ...]
    similarity: float
    severity: str
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass
class RecoveryCase:
    case_id: str
    title: str
    created_at: datetime = field(default_factory=utc_now)
    artifact_ids: list[str] = field(default_factory=list)
    environment_ids: list[str] = field(default_factory=list)
    observation_ids: list[str] = field(default_factory=list)
    drift_ids: list[str] = field(default_factory=list)
    hypotheses: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def validate(self) -> None:
        if not self.case_id or not self.title:
            raise ValueError("case_id and title are required")

    def add_note(self, note: str) -> None:
        if note.strip():
            self.notes.append(note.strip())
