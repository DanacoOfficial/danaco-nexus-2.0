"""Szkielet repozytorium: renderowanie szablonu dla wszystkich 25 repozytoriów."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from nexus_releases.errors import BladUzycia
from nexus_releases.gate.config import DEFAULT_TOOL_VERSIONS, load_release, load_tool_versions
from nexus_releases.repository.registry import load_registry
from nexus_releases.repository.template import (
    DEFAULT_TEMPLATE,
    MANAGED_FILES,
    SHA,
    normalize,
    render,
    variables,
)

SHA_A = "a" * 40
SHA_B = "b" * 40
LAYOUT = ("apps", "packages", "openapi", "contracts", "migrations", "extensions", "config")
LAYOUT += ("tests", "tools", "deploy", "docs")


def _render(identifier: str, sha: str = SHA_A) -> dict[str, str]:
    entry = load_registry()[identifier]
    values = variables(entry, load_tool_versions(DEFAULT_TOOL_VERSIONS), sha)
    return render(DEFAULT_TEMPLATE, values)


def test_every_repository_renders_without_leftover_placeholders() -> None:
    for identifier in load_registry():
        for name, text in _render(identifier).items():
            assert "{%" not in text, f"{identifier}/{name}"


def test_layout_directories_have_a_readme_with_standard_sections() -> None:
    files = _render("identity")
    for directory in LAYOUT:
        readme = files[f"{directory}/README.md"]
        for section in ("## Cel", "## Kto korzysta", "## Wykaz", "## Sprzątanie"):
            assert section in readme, f"{directory}: {section}"


def test_versions_come_from_tool_versions() -> None:
    files = _render("platform")
    versions = load_tool_versions(DEFAULT_TOOL_VERSIONS)
    assert files[".python-version"] == "3.12\n"
    assert files[".nvmrc"] == f"{versions['node']['version']}\n"
    assert json.loads(files["package.json"])["engines"]["node"] == versions["node"]["engines"]
    project = tomllib.loads(files["pyproject.toml"])["project"]
    assert project["requires-python"] == versions["python"]["requires_python"]


def test_release_declaration_loads_and_matches_registry(tmp_path: Path) -> None:
    (tmp_path / "nexus-release.toml").write_text(_render("mail")["nexus-release.toml"], "utf-8")
    release = load_release(tmp_path)
    entry = load_registry()["mail"]
    assert (release["id"], release["layer"]) == ("mail", "free")
    assert tuple(release["kinds"]) == entry.kinds
    assert tuple(release["profiles"]) == entry.profiles


def test_gate_workflow_pins_the_given_platform_commit() -> None:
    text = _render("chat", SHA_B)[".github/workflows/gate.yml"]
    assert f"nexus-platform/.github/workflows/gate.yml@{SHA_B}" in text
    assert normalize(text) == normalize(_render("chat", SHA_A)[".github/workflows/gate.yml"])


def test_managed_files_are_rendered() -> None:
    assert set(MANAGED_FILES) <= set(_render("home"))


@pytest.mark.parametrize("sha", ["", "abc", "g" * 40, "A" * 40, "a" * 41])
def test_invalid_platform_commit_is_rejected(sha: str) -> None:
    assert not SHA.match(sha)
    with pytest.raises(BladUzycia, match="40 znaków"):
        variables(load_registry()["home"], load_tool_versions(DEFAULT_TOOL_VERSIONS), sha)


def test_unknown_placeholder_and_missing_template_are_rejected(tmp_path: Path) -> None:
    (tmp_path / "a.tmpl").write_text("x {%unknown%}", "utf-8")
    with pytest.raises(BladUzycia, match="nieznana zmienna"):
        render(tmp_path, {})
    with pytest.raises(BladUzycia, match="Brak katalogu szablonu"):
        render(tmp_path / "brak", {})
