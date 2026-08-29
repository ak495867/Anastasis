from datetime import timedelta

from anastasis import (
    Artifact,
    RecoveryCase,
    ResurrectionWorkspace,
    capture_environment,
    digest,
    utc_now,
)


def parser_v1(payload):
    return {"value": payload["value"] * 2, "status": "ok"}


def parser_v2(payload):
    return {"value": payload["value"] * 2, "status": "accepted", "version": 2}


case = RecoveryCase("example_case", "Recovering a changed parser contract")
workspace = ResurrectionWorkspace(case)
environment = capture_environment()
workspace.register_environment(environment)
workspace.register_artifact(
    Artifact("parser_v1", "parser", "fixture", digest("parser-v1"), version="1.0")
)
workspace.register_artifact(
    Artifact("parser_v2", "parser", "fixture", digest("parser-v2"), version="2.0")
)
now = utc_now()
workspace.observe(
    "parser_v1",
    environment.environment_id,
    {"value": 5},
    parser_v1,
    "obs_v1",
    now - timedelta(days=1),
)
workspace.observe(
    "parser_v2", environment.environment_id, {"value": 5}, parser_v2, "obs_v2", now
)
print(workspace.compare("obs_v1", "obs_v2"))
print("The old behavior left a forwarding address in the evidence cabinet.")
