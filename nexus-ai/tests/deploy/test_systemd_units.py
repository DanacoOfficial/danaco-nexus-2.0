# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import re
from pathlib import Path

import pytest

UNITS = sorted((Path(__file__).resolve().parents[2] / "deploy" / "systemd").glob("*.service"))
PORT_VARIABLE = re.compile(r"^Environment=(BUILDER_\w+_(?:HTTP|METRICS)_PORT)=(\d+)$", re.MULTILINE)


def test_six_units_for_two_environments() -> None:
    assert [unit.name for unit in UNITS] == [
        "danaco-nexus-2-builder-hosting-staging.service",
        "danaco-nexus-2-builder-hosting.service",
        "danaco-nexus-2-builder-staging.service",
        "danaco-nexus-2-builder-worker-staging.service",
        "danaco-nexus-2-builder-worker.service",
        "danaco-nexus-2-builder.service",
    ]


@pytest.mark.parametrize("unit", UNITS, ids=lambda unit: unit.name)
def test_unit_is_hardened_and_independent_of_old_paths(unit: Path) -> None:
    text = unit.read_text(encoding="utf-8")

    assert "RequiresMountsFor=/danaco-nexus/danaco-projects/danaco-nexus-2.0 /danaco-nexus/danaco-services" in text
    assert "OnFailure=danaco-powiadom@%n.service" in text
    assert "NoNewPrivileges=true" in text
    assert "CapabilityBoundingSet=\n" in text
    assert not re.search(r"(?<![\w-])/danaco/", text)
    assert "/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/" in text


def test_ports_are_unique_across_units() -> None:
    ports = [
        port
        for unit in UNITS
        for _, port in PORT_VARIABLE.findall(unit.read_text(encoding="utf-8"))
    ]

    assert len(ports) == len(set(ports)) == 10


@pytest.mark.parametrize("unit", UNITS, ids=lambda unit: unit.name)
def test_unit_ports_match_the_process_role(unit: Path) -> None:
    text = unit.read_text(encoding="utf-8")
    role = next((r for r in ("hosting", "worker") if f"-{r}" in unit.name), "api")
    variables = {name for name, _ in PORT_VARIABLE.findall(text)}

    expected = {f"BUILDER_{role.upper()}_METRICS_PORT"}
    if role != "worker":
        expected.add(f"BUILDER_{role.upper()}_HTTP_PORT")
    assert variables == expected
    assert f"venv/bin/nexus-builder-{role}\n" in text
