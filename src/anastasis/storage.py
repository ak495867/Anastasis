from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from pathlib import Path

from .models import (
    Artifact,
    BehaviorFingerprint,
    BehaviorObservation,
    DriftEvent,
    EnvironmentManifest,
)


class ArtifactStore:
    def __init__(self, path: str | Path = "anastasis.db") -> None:
        self.path = str(path)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self) -> None:
        self.connection.executescript("""
            create table if not exists artifacts (
                artifact_id text primary key,
                name text not null,
                artifact_type text not null,
                content_hash text not null,
                path text,
                version text,
                source text,
                metadata_json text not null
            );
            create table if not exists environments (
                environment_id text primary key,
                captured_at text not null,
                python_version text not null,
                platform text not null,
                packages_json text not null,
                executables_json text not null,
                environment_variables_json text not null,
                metadata_json text not null
            );
            create table if not exists observations (
                observation_id text primary key,
                artifact_id text not null,
                environment_id text not null,
                observed_at text not null,
                input_json text not null,
                output_json text not null,
                stdout text not null,
                stderr text not null,
                exit_code integer not null,
                duration_ms real not null,
                metadata_json text not null
            );
            create index if not exists idx_observations_artifact on observations(artifact_id, observed_at);
            create table if not exists fingerprints (
                fingerprint_id text primary key,
                observation_id text not null,
                output_hash text not null,
                shape_signature text not null,
                normalized_output_json text not null,
                error_signature text,
                metrics_json text not null
            );
            create table if not exists drifts (
                drift_id text primary key,
                left_observation_id text not null,
                right_observation_id text not null,
                observed_at text not null,
                classifications_json text not null,
                similarity real not null,
                severity text not null,
                evidence_json text not null
            );
            """)
        self.connection.commit()

    def save_artifact(self, artifact: Artifact) -> None:
        artifact.validate()
        self.connection.execute(
            "insert or replace into artifacts values (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                artifact.artifact_id,
                artifact.name,
                artifact.artifact_type,
                artifact.content_hash,
                artifact.path,
                artifact.version,
                artifact.source,
                json.dumps(artifact.metadata, sort_keys=True, default=str),
            ),
        )
        self.connection.commit()

    def save_environment(self, environment: EnvironmentManifest) -> None:
        environment.validate()
        self.connection.execute(
            "insert or replace into environments values (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                environment.environment_id,
                environment.captured_at.isoformat(),
                environment.python_version,
                environment.platform,
                json.dumps(environment.packages, sort_keys=True),
                json.dumps(environment.executables, sort_keys=True),
                json.dumps(environment.environment_variables, sort_keys=True),
                json.dumps(environment.metadata, sort_keys=True, default=str),
            ),
        )
        self.connection.commit()

    def save_observation(self, observation: BehaviorObservation) -> None:
        observation.validate()
        self.connection.execute(
            "insert or replace into observations values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                observation.observation_id,
                observation.artifact_id,
                observation.environment_id,
                observation.observed_at.isoformat(),
                json.dumps(observation.input_payload, sort_keys=True, default=str),
                json.dumps(observation.output_payload, sort_keys=True, default=str),
                observation.stdout,
                observation.stderr,
                observation.exit_code,
                observation.duration_ms,
                json.dumps(observation.metadata, sort_keys=True, default=str),
            ),
        )
        self.connection.commit()

    def save_fingerprint(self, fingerprint: BehaviorFingerprint) -> None:
        self.connection.execute(
            "insert or replace into fingerprints values (?, ?, ?, ?, ?, ?, ?)",
            (
                fingerprint.fingerprint_id,
                fingerprint.observation_id,
                fingerprint.output_hash,
                fingerprint.shape_signature,
                json.dumps(fingerprint.normalized_output, sort_keys=True, default=str),
                fingerprint.error_signature,
                json.dumps(fingerprint.metrics, sort_keys=True, default=str),
            ),
        )
        self.connection.commit()

    def save_drift(self, drift: DriftEvent) -> None:
        self.connection.execute(
            "insert or replace into drifts values (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                drift.drift_id,
                drift.left_observation_id,
                drift.right_observation_id,
                drift.observed_at.isoformat(),
                json.dumps(drift.classifications),
                drift.similarity,
                drift.severity,
                json.dumps(drift.evidence, sort_keys=True, default=str),
            ),
        )
        self.connection.commit()

    def observations_for_artifact(self, artifact_id: str) -> list[sqlite3.Row]:
        return list(
            self.connection.execute(
                "select * from observations where artifact_id = ? order by observed_at",
                (artifact_id,),
            ).fetchall()
        )

    def all_drifts(self) -> list[sqlite3.Row]:
        return list(
            self.connection.execute(
                "select * from drifts order by observed_at"
            ).fetchall()
        )

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> ArtifactStore:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
