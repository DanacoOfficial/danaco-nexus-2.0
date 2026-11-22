# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Restart składnika po zmianie sekretu i sprawdzenie gotowości (`GET /health/ready`)."""

from __future__ import annotations

import shutil
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from services.environments import environment, target_name
from services.release_check import Runner, run_command

from .secrets_manifest import KATALOG_SRODOWISKA
from .secrets_write import BladSekretu, RestartPermissionError

SYSTEMCTL_FALLBACK = "/usr/bin/systemctl"
READY_ATTEMPTS = 30
READY_INTERVAL_S = 1.0
READY_REQUEST_TIMEOUT_S = 3.0
PERMISSION_MARKERS = (
    "access denied",
    "permission denied",
    "interactive authentication required",
    "not permitted",
)

ReadyCheck = Callable[[str], bool]


class RestartFailedError(BladSekretu):
    """Sekret zapisano, ale składnik nie wstał po restarcie."""

    exit_code = 5


def http_ready(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=READY_REQUEST_TIMEOUT_S) as response:  # noqa: S310
            return bool(response.status == 200)
    except (urllib.error.URLError, OSError):
        return False


def restart_component(
    component: dict[str, Any],
    registry_environment: str,
    run: Runner = run_command,
    ready: ReadyCheck = http_ready,
    sleep: Callable[[float], None] = time.sleep,
) -> str:
    """Restartuje `target` składnika bez `sudo` i czeka na gotowość; zwraca nazwę targetu."""
    target = target_name(
        environment(KATALOG_SRODOWISKA[registry_environment]), component["id_kodu"]
    )
    result = run([shutil.which("systemctl") or SYSTEMCTL_FALLBACK, "restart", target])
    if result.returncode != 0:
        message = (result.stderr or "").lower()
        if any(marker in message for marker in PERMISSION_MARKERS):
            raise RestartPermissionError(
                f"brak uprawnień do restartu {target}: sekret zapisano, zrestartuj składnik "
                "kontem z takim prawem"
            )
        raise RestartFailedError(f"restart {target} nie powiódł się (kod {result.returncode})")
    port = component["porty"][registry_environment]["http"]
    url = f"http://127.0.0.1:{port}/health/ready"
    for attempt in range(READY_ATTEMPTS):
        if ready(url):
            return target
        if attempt + 1 < READY_ATTEMPTS:
            sleep(READY_INTERVAL_S)
    raise RestartFailedError(f"{target}: /health/ready nie odpowiada po restarcie")
