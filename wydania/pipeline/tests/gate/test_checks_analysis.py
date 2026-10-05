"""Kontrole 7 i 15: semgrep oraz actionlint i zizmor."""

from __future__ import annotations

from pathlib import Path

import pytest

from .conftest import check_notes, check_result

RULE = """\
rules:
  - id: forbidden-eval
    languages: [python]
    severity: ERROR
    message: eval jest zakazane
    pattern: eval(...)
"""
WORKFLOW_VALID = """\
name: bramka
on: [pull_request]
permissions: {}
concurrency:
  group: bramka-${{ github.ref }}
  cancel-in-progress: true
jobs:
  bramka:
    name: bramka
    runs-on: [self-hosted, linux, x64, nexus-ci]
    permissions:
      contents: read
    steps:
      - name: kontrola
        run: echo ok
"""
CONFIG_ACTIONLINT = "self-hosted-runner:\n  labels: [nexus-ci]\n"


@pytest.fixture
def rules(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = tmp_path / "rules.yaml"
    file.write_text(RULE, encoding="utf-8")
    monkeypatch.setenv("NEXUS_SEMGREP_CONFIGS", str(file))


def test_semgrep_clean_code(create_repository, run_checks, rules) -> None:
    report = run_checks(create_repository({"a.py": "print(1)\n"}, ["python"]), 7)
    assert check_result(report, 7) == "green", check_notes(report, 7)


def test_semgrep_result_error(create_repository, run_checks, rules) -> None:
    report = run_checks(create_repository({"a.py": "eval('1')\n"}, ["python"]), 7)
    assert check_result(report, 7) == "red"
    assert "forbidden-eval" in check_notes(report, 7)


def test_semgrep_missing_config_is_red(
    create_repository, run_checks, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NEXUS_SEMGREP_CONFIGS", "/nie/ma/takiego/pliku.yaml")
    report = run_checks(create_repository({"a.py": "print(1)\n"}, ["python"]), 7)
    assert check_result(report, 7) == "red"


def test_workflows_valid(create_repository, run_checks) -> None:
    files = {
        ".github/workflows/gate.yml": WORKFLOW_VALID,
        ".github/actionlint.yaml": CONFIG_ACTIONLINT,
    }
    report = run_checks(create_repository(files, ["shell"]), 15)
    assert check_result(report, 15) == "green", check_notes(report, 15)
    assert report.checks[0].counts["workflows"] == 1


def test_actionlint_typo_label(create_repository, run_checks) -> None:
    bad = WORKFLOW_VALID.replace("[self-hosted, linux, x64, nexus-ci]", "ubuntu-latst")
    report = run_checks(create_repository({".github/workflows/gate.yml": bad}, ["shell"]), 15)
    assert check_result(report, 15) == "red"
    assert "actionlint" in check_notes(report, 15)


def test_zizmor_injection(create_repository, run_checks) -> None:
    bad = WORKFLOW_VALID.replace("echo ok", "echo ${{ github.event.pull_request.title }}")
    files = {
        ".github/workflows/gate.yml": bad,
        ".github/actionlint.yaml": CONFIG_ACTIONLINT,
    }
    report = run_checks(create_repository(files, ["shell"]), 15)
    assert check_result(report, 15) == "red"
    assert "zizmor" in check_notes(report, 15)


def test_missing_workflows_is_green(create_repository, run_checks) -> None:
    report = run_checks(create_repository({"a.txt": "x\n"}, ["shell"]), 15)
    assert check_result(report, 15) == "green"
