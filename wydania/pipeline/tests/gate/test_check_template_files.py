"""Kontrola „Pliki szablonu”: w PR liczą się uwagi szablonu wprowadzone przez PR."""

from __future__ import annotations

from .conftest import check_notes, check_result, git


def test_pull_request_is_not_blamed_for_base_template_gaps(
    create_repository, run_checks, monkeypatch
) -> None:
    repo = create_repository({"apps/README.md": "opis\n"})
    git(repo, "update-ref", "refs/remotes/origin/main", "main")
    (repo / "apps" / "a.txt").write_text("zmiana\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "zmiana")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    assert check_result(run_checks(repo, 2, event="push"), 2) == "red"
    report = run_checks(repo, 2, event="pr")
    assert check_result(report, 2) == "green", check_notes(report, 2)


def test_pull_request_introducing_gap_is_red(create_repository, run_checks, monkeypatch) -> None:
    repo = create_repository({"apps/README.md": "opis\n"})
    git(repo, "update-ref", "refs/remotes/origin/main", "main")
    (repo / "src").mkdir()
    (repo / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "katalog spoza układu")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    assert check_result(run_checks(repo, 2, event="pr"), 2) == "red"
