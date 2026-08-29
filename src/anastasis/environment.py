from __future__ import annotations

import importlib.metadata
import os
import platform
import sys
from datetime import datetime
from typing import Iterable

from .hashing import digest
from .models import EnvironmentManifest

_SECRET_MARKERS = ("TOKEN", "PASSWORD", "SECRET", "PRIVATE", "CREDENTIAL", "API_KEY")


def _safe_environment(names: Iterable[str] | None = None) -> dict[str, str]:
    selected = names or ("LANG", "LC_ALL", "TZ", "PYTHONHASHSEED")
    return {
        name: os.environ[name]
        for name in selected
        if name in os.environ
        and not any(marker in name.upper() for marker in _SECRET_MARKERS)
    }


def capture_environment(
    package_names: Iterable[str] = (), environment_names: Iterable[str] = ()
) -> EnvironmentManifest:
    packages = {}
    for name in package_names:
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = "missing"
    captured_at = datetime.now().astimezone()
    base = {
        "python_version": sys.version,
        "platform": platform.platform(),
        "packages": packages,
    }
    environment_id = "env_" + digest(base)[:20]
    manifest = EnvironmentManifest(
        environment_id=environment_id,
        captured_at=captured_at,
        python_version=sys.version,
        platform=platform.platform(),
        packages=packages,
        executables={"python": sys.executable},
        environment_variables=_safe_environment(environment_names),
        metadata={"relic": "The environment left a fingerprint and forgot its name."},
    )
    manifest.validate()
    return manifest
