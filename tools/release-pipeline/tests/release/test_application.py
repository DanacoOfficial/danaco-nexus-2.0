# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_application.py
# Responsibility:   Implements test_application.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Aplikacja jako jednostka wydania: deklaracja z częściami i raport kontroli jakości aplikacji."""

from __future__ import annotations

from pathlib import Path

import pytest

from nexus_releases.application import combine_reports, load_application
from nexus_releases.errors import ReleaseError

ROOT = 'id = "home"\nlayer = "foundation"\nkinds = []\nprofiles = []\n'


def _part(directory: Path, name: str, extra: str = "") -> None:
    (directory / name).mkdir(parents=True)
    (directory / name / "nexus-release.toml").write_text(
        f'id = "{name}"\nlayer = "foundation"\nkinds = ["service"]\nprofiles = ["python"]\n'
        + extra,
        encoding="utf-8",
    )


def test_application_without_parts_is_one_part(tmp_path: Path) -> None:
    (tmp_path / "nexus-release.toml").write_text(ROOT, encoding="utf-8")
    application = load_application(tmp_path)
    assert [(p.name, p.directory) for p in application.parts] == [("", tmp_path.resolve())]


def test_parts_are_merged_into_one_release(tmp_path: Path) -> None:
    (tmp_path / "nexus-release.toml").write_text(
        ROOT + 'parts = ["konta", "strona"]\n', encoding="utf-8"
    )
    _part(
        tmp_path,
        "konta",
        '[[migrations]]\nid = "0001"\nfile = "migrations/0001.sql"\n'
        'database = "a"\nphase = "expand"\n',
    )
    _part(tmp_path, "strona", '[contracts.provides]\n"strona.api" = "1.0.0"\n')
    application = load_application(tmp_path)
    assert [p.name for p in application.parts] == ["konta", "strona"]
    assert application.release["kinds"] == ["service"]
    assert application.release["profiles"] == ["python"]
    assert application.release["migrations"][0]["file"] == "konta/migrations/0001.sql"
    assert application.release["contracts"]["provides"] == {"strona.api": "1.0.0"}


def test_missing_part_declaration_is_an_error(tmp_path: Path) -> None:
    (tmp_path / "nexus-release.toml").write_text(ROOT + 'parts = ["konta"]\n', encoding="utf-8")
    with pytest.raises(ReleaseError, match="część konta"):
        load_application(tmp_path)


def _report(result: str, commit: str = "abc", **checks: str) -> dict:
    return {
        "result": result,
        "event": "push",
        "preview": False,
        "commit": commit,
        "checks": [
            {"number": int(n.removeprefix("k")), "result": r, "counts": {"locks": 1}, "notes": []}
            for n, r in checks.items()
        ],
    }


def test_application_report_is_green_only_when_all_parts_are_green() -> None:
    combined = combine_reports([_report("green", k5="green"), _report("green", k5="green")])
    assert combined["result"] == "green"
    assert combined["checks"][0]["counts"] == {"locks": 2}
    red = combine_reports([_report("green", k5="green"), _report("red", k5="red")])
    assert red["result"] == "red"
    assert red["checks"][0]["result"] == "red"


def test_parts_from_different_commits_have_no_common_commit() -> None:
    combined = combine_reports(
        [_report("green", "a", k5="green"), _report("green", "b", k5="green")]
    )
    assert combined["commit"] is None


def test_check_skipped_in_one_part_stays_green() -> None:
    combined = combine_reports([_report("green", k7="green"), _report("green", k7="skipped")])
    assert combined["checks"][0]["result"] == "green"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
