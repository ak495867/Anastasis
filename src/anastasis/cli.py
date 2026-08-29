from __future__ import annotations

import argparse
import json
from datetime import timedelta
from pathlib import Path

from .environment import capture_environment
from .hashing import digest
from .models import Artifact, RecoveryCase, utc_now
from .recovery import ResurrectionWorkspace
from .reporting import write_reports
from .storage import ArtifactStore


def _demo_function_v1(payload):
    return {"value": payload.get("value", 0) * 2, "status": "ok"}


def _demo_function_v2(payload):
    return {"value": payload.get("value", 0) * 2, "status": "accepted", "version": 2}


def demo_main(args: argparse.Namespace) -> None:
    case = RecoveryCase("demo_case", "Resurrecting a Small Behavioral Difference")
    workspace = ResurrectionWorkspace(case)
    environment = capture_environment(("numpy", "pandas"))
    workspace.register_environment(environment)
    artifact_v1 = Artifact(
        "artifact_v1", "demo-parser", "fixture", digest("demo-parser-v1"), version="1.0"
    )
    artifact_v2 = Artifact(
        "artifact_v2", "demo-parser", "fixture", digest("demo-parser-v2"), version="2.0"
    )
    workspace.register_artifact(artifact_v1)
    workspace.register_artifact(artifact_v2)
    first = utc_now() - timedelta(days=2)
    second = utc_now()
    workspace.observe(
        artifact_v1.artifact_id,
        environment.environment_id,
        {"value": 7},
        _demo_function_v1,
        "observation_v1",
        first,
    )
    workspace.observe(
        artifact_v2.artifact_id,
        environment.environment_id,
        {"value": 7},
        _demo_function_v2,
        "observation_v2",
        second,
    )
    drift = workspace.compare("observation_v1", "observation_v2")
    workspace.add_hypothesis(
        "A version change altered the output contract while preserving the main numeric result."
    )
    workspace.add_action(
        "Preserve both behavior fingerprints before choosing a compatibility adapter."
    )
    paths = write_reports(workspace, args.output)
    print(
        json.dumps(
            {
                "output": {name: str(path) for name, path in paths.items()},
                "drift": drift.classifications,
                "relic": "The old behavior did not vanish; it moved into the evidence cabinet.",
            },
            indent=2,
        )
    )


def fingerprint_main(args: argparse.Namespace) -> None:
    payload = json.loads(Path(args.path).read_text(encoding="utf-8"))
    print(
        json.dumps(
            {
                "fingerprint": digest(payload),
                "relic": "A payload entered as data and left as a fossil.",
            },
            indent=2,
        )
    )


def environment_main(args: argparse.Namespace) -> None:
    manifest = capture_environment(args.packages.split(",") if args.packages else ())
    print(
        json.dumps(
            {
                "environment_id": manifest.environment_id,
                "python_version": manifest.python_version,
                "platform": manifest.platform,
                "packages": manifest.packages,
                "relic": manifest.metadata["relic"],
            },
            indent=2,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(prog="anastasis")
    subparsers = parser.add_subparsers(dest="command", required=True)
    demo = subparsers.add_parser("demo")
    demo.add_argument("--output", default="reports/demo")
    demo.set_defaults(handler=demo_main)
    fingerprint = subparsers.add_parser("fingerprint")
    fingerprint.add_argument("path")
    fingerprint.set_defaults(handler=fingerprint_main)
    environment = subparsers.add_parser("environment")
    environment.add_argument("--packages", default="")
    environment.set_defaults(handler=environment_main)
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
