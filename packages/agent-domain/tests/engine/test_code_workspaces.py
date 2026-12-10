# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/engine/test_code_workspaces.py
# Responsibility:   Implements test_code_workspaces.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Projekty modułu Kod: nazwy, konta projektów, katalogi kont i ścieżki wewnątrz projektu."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest

from nexus_agent.config import Settings
from nexus_agent.db import ADMIN_OWNER
from nexus_agent.engine import code_workspaces as workspaces
from nexus_agent.engine.code_workspaces import UnreadableList, WorkspaceError

FIRST = uuid.uuid4()
SECOND = uuid.uuid4()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data")


@pytest.mark.parametrize(
    ("name", "valid"),
    [
        ("shop", True),
        ("a.b-c_1", True),
        (".hidden", False),
        ("a..b", False),
        ("", False),
        ("x" * 65, False),
        ("a/b", False),
    ],
)
def test_project_names(settings: Settings, name: str, valid: bool) -> None:
    assert workspaces.valid_project_name(name) is valid
    if not valid:
        with pytest.raises(WorkspaceError):
            workspaces.project_dir(settings, name)
        with pytest.raises(WorkspaceError):
            workspaces.reserve_project(settings, name, FIRST)
        assert workspaces.existing_project(settings, name) is None
        assert workspaces.account_project(settings, name, FIRST) is None


def test_same_name_in_two_accounts(settings: Settings) -> None:
    first = workspaces.reserve_project(settings, "shop", FIRST)
    second = workspaces.reserve_project(settings, "shop", SECOND)
    assert first == settings.code_dir / "shop"
    assert second == settings.code_dir / ".konta" / str(SECOND) / "shop"
    assert workspaces.project_owner(settings, "shop") == FIRST
    assert workspaces.project_dir(settings, "shop", SECOND) == second
    assert workspaces.existing_project(settings, "shop", FIRST) == first
    assert workspaces.account_project(settings, "shop", SECOND) == second
    assert workspaces.project_key(settings, first) == "shop"
    assert workspaces.project_key(settings, second) == f"{SECOND}@shop"
    assert workspaces.account_projects(settings, FIRST) == [first]
    assert workspaces.account_projects(settings, SECOND) == [second]
    with pytest.raises(WorkspaceError, match="zajęta"):
        workspaces.reserve_project(settings, "shop", SECOND)


def test_legacy_projects_belong_to_installation_owner(settings: Settings) -> None:
    assert workspaces.account_projects(settings, FIRST) == []
    legacy = settings.code_dir / "legacy"
    legacy.mkdir(parents=True)
    (settings.code_dir / ".hidden").mkdir()
    assert workspaces.project_owner(settings, "legacy") == ADMIN_OWNER
    assert workspaces.existing_project(settings, "legacy") == legacy
    assert workspaces.existing_project(settings, "legacy", FIRST) is None
    assert (
        workspaces.project_dir(settings, "legacy", FIRST)
        == settings.code_dir / ".konta" / str(FIRST) / "legacy"
    )
    assert (
        workspaces.project_dir(settings, "fresh", FIRST) == settings.code_dir / "fresh"
    )
    assert workspaces.account_projects(settings, ADMIN_OWNER) == [legacy]


def test_assign_and_forget_project(settings: Settings) -> None:
    (settings.code_dir / "shared").mkdir(parents=True)
    workspaces.assign_project(settings, "shared", FIRST)
    assert workspaces.project_owner(settings, "shared") == FIRST
    workspaces.forget_project(settings, "shared", SECOND)
    assert workspaces.project_owner(settings, "shared") == FIRST
    workspaces.forget_project(settings, "shared", FIRST)
    assert workspaces.project_owner(settings, "shared") == ADMIN_OWNER

    own = workspaces.reserve_project(settings, "shared", SECOND)
    workspaces.assign_project(settings, "shared", SECOND)
    assert (
        json.loads(
            (settings.code_dir / ".wlasciciele.json").read_text(encoding="utf-8")
        )
        == {}
    )
    own.rmdir()
    workspaces.forget_project(settings, "shared", SECOND)
    assert not (settings.code_dir / ".konta" / str(SECOND)).exists()
    workspaces.forget_project(settings, "brak")


def test_symlinked_directories_are_not_projects(
    settings: Settings, tmp_path: Path
) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    settings.code_dir.mkdir(parents=True)
    (settings.code_dir / "link").symlink_to(outside)
    assert workspaces.existing_project(settings, "link") is None
    assert workspaces.account_projects(settings, ADMIN_OWNER) == []


@pytest.mark.parametrize(
    ("content", "message"), [("{", "uszkodzony"), ("[]", "nieoczekiwaną")]
)
def test_broken_owner_list_is_refused(
    settings: Settings, content: str, message: str
) -> None:
    (settings.code_dir / "project").mkdir(parents=True)
    (settings.code_dir / ".wlasciciele.json").write_text(content, encoding="utf-8")
    with pytest.raises(UnreadableList, match=message):
        workspaces.project_owner(settings, "project")


def test_unreadable_owner_list(settings: Settings) -> None:
    (settings.code_dir / ".wlasciciele.json").mkdir(parents=True)
    with pytest.raises(UnreadableList, match="odczytać"):
        workspaces.project_owner(settings, "project")


def test_safe_path(tmp_path: Path) -> None:
    root = tmp_path / "project"
    (root / "src").mkdir(parents=True)
    (root / "out").symlink_to(tmp_path)
    assert (
        workspaces.safe_path(root, "src/main.py") == root.resolve() / "src" / "main.py"
    )
    assert workspaces.safe_path(root, "src\\") == root.resolve() / "src"
    assert workspaces.safe_path(root, "") == root.resolve()
    for bad in (
        "/etc/passwd",
        "C:/Windows",
        "../x",
        "src/../../x",
        "out/secret",
        "a\x00b",
    ):
        with pytest.raises(WorkspaceError):
            workspaces.safe_path(root, bad)


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
