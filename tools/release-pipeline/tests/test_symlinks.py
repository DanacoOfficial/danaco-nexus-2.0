# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_symlinks.py
# Responsibility:   Implements test_symlinks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Atomowość przestawienia dowiązań i lista poprzednich wersji."""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

from nexus_releases.symlinks import (
    previous,
    repoint,
    save_previous,
    version_name,
    without_duplicates,
)

#: Funkcja zwraca wersje w kolejności budowy.
WERSJE = [f"2026010{numer}-120000-abc{numer:04d}" for numer in range(1, 9)]


def test_repoint_creates_and_changes_link(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    link = tmp_path / "channel"
    repoint(link, tmp_path / "a")
    assert link.resolve() == (tmp_path / "a").resolve()
    repoint(link, tmp_path / "b")
    assert link.resolve() == (tmp_path / "b").resolve()
    assert not (tmp_path / ".channel.new").exists()


def test_interruption_between_symlink_and_replace_leaves_link(
    tmp_path: Path,
) -> None:
    old, new = tmp_path / "stary", tmp_path / "nowy"
    old.mkdir()
    new.mkdir()
    link = tmp_path / "channel"
    repoint(link, old)
    program = textwrap.dedent(
        """
        import os, sys
        from pathlib import Path
        sys.path.insert(0, sys.argv[1])
        from nexus_releases import symlinks
        # Proces ginie po utworzeniu dowiązania tymczasowego, przed rename(2).
        symlinks.os.replace = lambda *_: os._exit(9)
        symlinks.repoint(Path(sys.argv[2]), Path(sys.argv[3]))
        """
    )
    package_root = str(Path(__file__).resolve().parents[1] / "src")
    result = subprocess.run(
        [sys.executable, "-c", program, package_root, str(link), str(new)], check=False
    )
    assert result.returncode == 9
    assert (tmp_path / ".channel.new").is_symlink()
    assert link.resolve() == old.resolve()
    # Następny przebieg sprząta pozostałość i kończy przestawienie.
    repoint(link, new)
    assert link.resolve() == new.resolve()
    assert not (tmp_path / ".channel.new").exists()


def test_failed_repoint_removes_temporary_link(tmp_path: Path) -> None:
    (tmp_path / "target").mkdir()
    (tmp_path / "busy").mkdir()
    (tmp_path / "busy" / "file").write_text("x")
    try:
        repoint(tmp_path / "busy", tmp_path / "target")
    except OSError:
        pass
    else:
        raise AssertionError("podmiana niepustego katalogu powinna się nie udać")
    assert not (tmp_path / ".busy.new").exists()


def test_version_name_for_channel_and_environment_link(tmp_path: Path) -> None:
    version = tmp_path / "versions" / WERSJE[0]
    (version / "files").mkdir(parents=True)
    channel = tmp_path / "channel"
    environment = tmp_path / "app"
    repoint(channel, version)
    repoint(environment, version / "files")
    assert version_name(channel) == WERSJE[0]
    assert version_name(environment) == WERSJE[0]
    assert version_name(tmp_path / "brak") is None
    (tmp_path / "zwykly").mkdir()
    assert version_name(tmp_path / "zwykly") is None


def test_without_duplicates_keeps_order_and_skips_empty() -> None:
    assert without_duplicates(["b", None, "a", "b", "", "c", "a"]) == ["b", "a", "c"]


def test_save_previous_limits_to_five_and_removes_excess(tmp_path: Path) -> None:
    wersje = tmp_path / "versions"
    for version in WERSJE:
        (wersje / version).mkdir(parents=True)
    directory = tmp_path / "previous"
    save_previous(directory, wersje, WERSJE[:7])
    assert previous(directory) == WERSJE[:5]
    save_previous(directory, wersje, [WERSJE[7], WERSJE[6]])
    assert previous(directory) == [WERSJE[7], WERSJE[6]]
    assert sorted(entry.name for entry in directory.iterdir()) == ["1", "2"]
    assert previous(directory, od=2) == [WERSJE[6]]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
