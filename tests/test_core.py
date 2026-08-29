from datetime import timedelta
from pathlib import Path

import pytest

from anastasis import (
    Artifact,
    ArtifactStore,
    RecoveryCase,
    ResurrectionWorkspace,
    capture_environment,
    compare_observations,
    digest,
    fingerprint_observation,
    observe_callable,
    utc_now,
)


def test_digest_is_deterministic():
    assert digest({"b": 2, "a": 1}) == digest({"a": 1, "b": 2})


def test_environment_capture_excludes_secret_like_names():
    manifest = capture_environment(("numpy",), ("PATH", "OPENAI_API_KEY"))
    assert manifest.environment_id.startswith("env_")
    assert "OPENAI_API_KEY" not in manifest.environment_variables


def test_behavior_observation_and_fingerprint():
    now = utc_now()
    observation = observe_callable(
        "artifact",
        "environment",
        {"x": 3},
        lambda payload: {"value": payload["x"] * 2},
        "observation",
        now,
    )
    fingerprint = fingerprint_observation(observation)
    assert observation.exit_code == 0
    assert fingerprint.normalized_output == {"value": 6}
    assert fingerprint.shape_signature == "{value:int}"


def test_drift_classifies_output_and_shape_change():
    now = utc_now()
    left = observe_callable(
        "a", "env", {"x": 1}, lambda payload: {"value": payload["x"]}, "left", now
    )
    right = observe_callable(
        "b",
        "env",
        {"x": 1},
        lambda payload: {"value": payload["x"], "status": "ok"},
        "right",
        now + timedelta(seconds=1),
    )
    drift = compare_observations(left, right)
    assert "output_change" in drift.classifications
    assert "shape_change" in drift.classifications
    assert drift.severity in {"low", "medium", "high"}


def test_workspace_persists_and_reports(tmp_path: Path):
    store_path = tmp_path / "anastasis.db"
    case = RecoveryCase("case", "Test resurrection")
    with ArtifactStore(store_path) as store:
        workspace = ResurrectionWorkspace(case, store)
        environment = capture_environment()
        artifact = Artifact(
            "artifact", "parser", "fixture", digest("parser"), version="1"
        )
        workspace.register_environment(environment)
        workspace.register_artifact(artifact)
        workspace.observe(
            "artifact",
            environment.environment_id,
            {"x": 2},
            lambda payload: payload["x"] + 1,
            "observation",
            utc_now(),
        )
        assert len(store.observations_for_artifact("artifact")) == 1
        assert "relic" in workspace.report_payload()


def test_artifact_validation_rejects_empty_identity():
    with pytest.raises(ValueError):
        Artifact("", "parser", "fixture", "hash").validate()
