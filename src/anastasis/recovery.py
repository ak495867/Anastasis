from __future__ import annotations

from dataclasses import asdict
from typing import Any, Callable

from .behavior import compare_observations, fingerprint_observation, observe_callable
from .models import (
    Artifact,
    BehaviorObservation,
    DriftEvent,
    EnvironmentManifest,
    RecoveryCase,
)
from .storage import ArtifactStore


class ResurrectionWorkspace:
    def __init__(self, case: RecoveryCase, store: ArtifactStore | None = None) -> None:
        case.validate()
        self.case = case
        self.store = store or ArtifactStore(":memory:")
        self.artifacts: dict[str, Artifact] = {}
        self.environments: dict[str, EnvironmentManifest] = {}
        self.observations: dict[str, BehaviorObservation] = {}
        self.drifts: dict[str, DriftEvent] = {}

    def register_artifact(self, artifact: Artifact) -> None:
        artifact.validate()
        self.artifacts[artifact.artifact_id] = artifact
        self.case.artifact_ids.append(artifact.artifact_id)
        self.store.save_artifact(artifact)

    def register_environment(self, environment: EnvironmentManifest) -> None:
        environment.validate()
        self.environments[environment.environment_id] = environment
        self.case.environment_ids.append(environment.environment_id)
        self.store.save_environment(environment)

    def observe(
        self,
        artifact_id: str,
        environment_id: str,
        input_payload: Any,
        function: Callable[[Any], Any],
        observation_id: str,
        observed_at,
    ) -> BehaviorObservation:
        if artifact_id not in self.artifacts or environment_id not in self.environments:
            raise KeyError(
                "artifact and environment must be registered before observation"
            )
        observation = observe_callable(
            artifact_id,
            environment_id,
            input_payload,
            function,
            observation_id,
            observed_at,
        )
        observation.validate()
        fingerprint = fingerprint_observation(observation)
        self.observations[observation.observation_id] = observation
        self.case.observation_ids.append(observation.observation_id)
        self.store.save_observation(observation)
        self.store.save_fingerprint(fingerprint)
        return observation

    def compare(
        self, left_observation_id: str, right_observation_id: str
    ) -> DriftEvent:
        left = self.observations[left_observation_id]
        right = self.observations[right_observation_id]
        drift = compare_observations(left, right)
        self.drifts[drift.drift_id] = drift
        self.case.drift_ids.append(drift.drift_id)
        self.store.save_drift(drift)
        return drift

    def add_hypothesis(self, hypothesis: str) -> None:
        if hypothesis.strip():
            self.case.hypotheses.append(hypothesis.strip())

    def add_action(self, action: str) -> None:
        if action.strip():
            self.case.actions.append(action.strip())

    def report_payload(self) -> dict[str, object]:
        return {
            "case": asdict(self.case),
            "artifacts": [asdict(item) for item in self.artifacts.values()],
            "environments": [asdict(item) for item in self.environments.values()],
            "observations": [asdict(item) for item in self.observations.values()],
            "drifts": [asdict(item) for item in self.drifts.values()],
            "relic": "The machine was not haunted; its dependency graph was.",
        }
