# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/platform-check-retired-names/tests/test_retired_names.py
# Responsibility:   Implements test_retired_names.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("check_retired_names", ROOT / "check_retired_names.py")
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)


PATTERNS_MISSING = not check.PATTERNS_FILE.is_file()


@pytest.mark.skipif(PATTERNS_MISSING, reason="brak pliku wzorców (DANACO_NEXUS_2_RETIRED_NAMES_FILE)")
def test_patterns_file_has_six_expressions():
    assert len(check.load_patterns(check.PATTERNS_FILE)) == 6


@pytest.mark.skipif(PATTERNS_MISSING, reason="brak pliku wzorców (DANACO_NEXUS_2_RETIRED_NAMES_FILE)")
def test_repository_has_no_retired_names():
    assert check.main([]) == 0


def test_detects_retired_names(tmp_path, capsys):
    (tmp_path / "a.md").write_text("trasa /api" + "/v1/home\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("kod premium" + "-wymagane\n", encoding="utf-8")
    (tmp_path / "c.md").write_text("identity.account.purged jest dozwolone\n", encoding="utf-8")
    assert check.main([str(tmp_path)]) == 1
    output = capsys.readouterr().out
    assert "a.md:1" in output and "b.md:1" in output and "c.md" not in output


def test_clean_directory(tmp_path):
    (tmp_path / "a.md").write_text("/api/home/v1/notifications\n", encoding="utf-8")
    assert check.main([str(tmp_path)]) == 0


def test_exceptions_skip_file_and_line(tmp_path, monkeypatch):
    monkeypatch.setattr(check, "ROOT", tmp_path)
    (tmp_path / "a.md").write_text("occurred" + "_at\n", encoding="utf-8")
    exceptions = [("a.md", None)]
    patterns = check.load_patterns(check.PATTERNS_FILE)
    assert not list(check.find_matches([tmp_path], patterns, set(), exceptions))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
