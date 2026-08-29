from __future__ import annotations

import json
from pathlib import Path

from .recovery import ResurrectionWorkspace


def build_markdown_report(workspace: ResurrectionWorkspace) -> str:
    payload = workspace.report_payload()
    case = payload["case"]
    lines = [
        f"# Anastasis Recovery Case: {case['title']}",
        "",
        "> Anastasis reconstructs behavior; it does not pretend that a surviving binary remembers everything.",
        "",
        "## Case",
        "",
        f"- Case ID: `{case['case_id']}`",
        f"- Artifacts: `{len(payload['artifacts'])}`",
        f"- Environments: `{len(payload['environments'])}`",
        f"- Observations: `{len(payload['observations'])}`",
        f"- Drift events: `{len(payload['drifts'])}`",
        "",
        "## Artifacts",
        "",
    ]
    for artifact in payload["artifacts"]:
        lines.append(
            f"- `{artifact['artifact_id']}` — {artifact['name']} — `{artifact['artifact_type']}` — `{artifact['content_hash'][:16]}`"
        )
    lines.extend(["", "## Drift events", ""])
    if payload["drifts"]:
        for drift in payload["drifts"]:
            lines.append(
                f"- `{drift['drift_id']}` — severity `{drift['severity']}` — similarity `{drift['similarity']:.3f}` — `{', '.join(drift['classifications']) or 'none'}`"
            )
    else:
        lines.append("No drift events recorded.")
    lines.extend(["", "## Hypotheses", ""])
    lines.extend(f"- {hypothesis}" for hypothesis in case["hypotheses"])
    if not case["hypotheses"]:
        lines.append("No hypotheses recorded.")
    lines.extend(["", "## Actions", ""])
    lines.extend(f"- {action}" for action in case["actions"])
    if not case["actions"]:
        lines.append("No actions recorded.")
    lines.extend(
        [
            "",
            "## Relic",
            "",
            payload["relic"],
            "",
            "## Safety",
            "",
            "This report is for defensive, owned, or explicitly authorized software archaeology. It does not execute recovered artifacts, bypass controls, extract secrets, or target systems without authorization.",
            "",
        ]
    )
    return "\n".join(lines)


def write_reports(
    workspace: ResurrectionWorkspace, output_dir: str | Path
) -> dict[str, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    markdown_path = output / "recovery.md"
    json_path = output / "recovery.json"
    markdown_path.write_text(build_markdown_report(workspace), encoding="utf-8")
    json_path.write_text(
        json.dumps(workspace.report_payload(), indent=2, sort_keys=True, default=str)
        + "\n",
        encoding="utf-8",
    )
    return {"markdown": markdown_path, "json": json_path}
