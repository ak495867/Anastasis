# Anastasis: Machine State Resurrection Lab

Anastasis is a defensive software-archaeology laboratory for reconstructing historical machine behavior from partial artifacts, environment manifests, dependency metadata, logs, outputs, and repeated observations.

> The old behavior did not vanish; it moved into the evidence cabinet.

## The central question

When software disappears, changes version, loses its original environment, or produces a different result after a dependency update, how can we determine what it used to do and which parts of that behavior still matter?

Anastasis treats software behavior as an empirical object. A version number is evidence, not proof. A source archive is evidence, not execution permission. A passing test is evidence, not a complete behavioral contract.

## What the project does

| Capability | Description |
| --- | --- |
| Artifact identity | Record hashes, names, versions, paths, sources, and metadata |
| Environment capture | Record Python, platform, package, executable, and safe environment metadata |
| Behavior observation | Execute owned local callables against controlled inputs and capture outputs, errors, timing, and streams |
| Behavior fingerprints | Normalize outputs, record shapes, hashes, error signatures, and metrics |
| Drift analysis | Compare observations across artifacts and environments |
| Recovery workspace | Organize artifacts, environments, observations, drift events, hypotheses, and actions |
| Local persistence | Store evidence in SQLite without requiring a service |
| Reports | Generate Markdown and JSON recovery reports |
| Reproducibility | Use canonical serialization, deterministic hashes, explicit timestamps, and fixtures |

## The resurrection model

Anastasis separates five things that are often conflated:

```text
artifact
environment
input
observed behavior
interpretation
```

The same artifact may behave differently in different environments. The same environment may produce different behavior for different inputs. The same output may conceal a changed error contract, timing profile, ordering rule, precision rule, or dependency path.

A behavior observation includes:

```text
observation_id
artifact_id
environment_id
observed_at
input_payload
output_payload
stdout
stderr
exit_code
duration_ms
metadata
```

A behavior fingerprint adds normalized output, shape signature, output hash, error signature, and metrics. Drift analysis compares fingerprints and observation metadata instead of relying only on textual version differences.

## Installation

Use Python 3.10 or newer.

```text
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

## CLI

Run the deterministic resurrection demo:

```text
anastasis demo --output reports/demo
```

Fingerprint a local JSON payload:

```text
anastasis fingerprint payload.json
```

Capture a safe local environment manifest:

```text
anastasis environment --packages numpy,pandas
```

The demo creates two owned fixture artifacts, observes their behavior, compares the results, records a compatibility hypothesis, and writes `recovery.md` and `recovery.json`.

## Python example

```python
from anastasis import Artifact, RecoveryCase, ResurrectionWorkspace, capture_environment, digest, utc_now

case = RecoveryCase("case_001", "A parser with a changed output contract")
workspace = ResurrectionWorkspace(case)
environment = capture_environment()
artifact = Artifact("parser_v1", "parser", "fixture", digest("parser-v1"), version="1.0")
workspace.register_environment(environment)
workspace.register_artifact(artifact)
workspace.observe("parser_v1", environment.environment_id, {"value": 4}, lambda payload: {"value": payload["value"] * 2}, "observation_001", utc_now())
print(workspace.report_payload())
```

## Defensive boundaries

Anastasis is for owned, synthetic, or explicitly authorized software archaeology. It does not execute recovered binaries, bypass access controls, extract secrets, probe external systems, exploit vulnerabilities, or provide persistence or evasion mechanisms.

The safe research path is to capture artifacts, construct manifests, replay controlled inputs inside isolated environments, compare observed behavior, document uncertainty, and preserve recovery evidence.

## Repository structure

| Path | Purpose |
| --- | --- |
| `src/anastasis/models.py` | Artifact, environment, observation, drift, and recovery models |
| `src/anastasis/hashing.py` | Canonical serialization, hashes, normalization, and shape signatures |
| `src/anastasis/environment.py` | Safe environment capture |
| `src/anastasis/behavior.py` | Controlled observation, fingerprints, and drift comparison |
| `src/anastasis/storage.py` | SQLite persistence |
| `src/anastasis/recovery.py` | Resurrection workspace |
| `src/anastasis/reporting.py` | Markdown and JSON reports |
| `src/anastasis/cli.py` | Command-line workflows |
| `schemas/` | JSON Schema contracts |
| `tests/` | Deterministic behavior and safety tests |

## Rabbit-hole research directions

Anastasis can grow into a study of reproducibility half-life, dependency-induced semantic drift, undocumented numerical changes, environment archaeology, software supply-chain lineage, compatibility shims, model behavior preservation, and the difference between functional equivalence and historical equivalence.

The deepest question is:

> How much historical machine behavior can be reconstructed without the original machine, and how should uncertainty be represented when reconstruction is incomplete?

## Project relics

Anastasis does not use comment-based narration in executable files. Small relics appear near the concepts they belong to: environment capture, drift reports, CLI output, fixtures, and recovery notes. They are runtime evidence, not a centralized joke collection.

## License

MIT License under `ak495867`. See `LICENSE`.
