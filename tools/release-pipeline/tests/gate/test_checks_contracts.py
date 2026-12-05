# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_checks_contracts.py
# Responsibility:   Implements test_checks_contracts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Schematy kontraktów”, „Schematy rejestru aplikacji i rozszerzeń” i „Wzór środowiska”: kontrakty, rejestr aplikacji i rozszerzeń, wzór środowiska."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from .conftest import check_notes, check_result


def openapi(
    version: str = "1.0.0", paths: tuple[str, ...] = ("/x",), oas_version: str = "3.1.0"
) -> str:
    operations = {
        path: {"get": {"operationId": f"op{number}", "responses": {"200": {"description": "ok"}}}}
        for number, path in enumerate(paths)
    }
    return json.dumps(
        {"openapi": oas_version, "info": {"title": "t", "version": version}, "paths": operations}
    )


EVENT_SCHEMA = json.dumps(
    {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "required": ["id"],
        "properties": {"id": {"type": "string"}},
    }
)


def releases_with_version(root: Path, base_openapi: str) -> Path:
    version = "20261001-100000-aaaaaaaa"
    component = root / "apps" / "sample"
    directory = component / "versions" / version / "files" / "openapi"
    directory.mkdir(parents=True)
    (directory / "openapi.json").write_text(base_openapi, encoding="utf-8")
    (component / "channels").mkdir()
    (component / "channels" / "internal").symlink_to(component / "versions" / version)
    return root


def test_openapi_valid(create_repository, run_checks) -> None:
    repo = create_repository({"openapi/openapi.json": openapi()})
    report = run_checks(repo, 19)
    assert check_result(report, 19) == "green", check_notes(report, 19)


def test_missing_openapi(create_repository, run_checks) -> None:
    report = run_checks(create_repository({"a": "x\n"}), 19)
    assert check_result(report, 19) == "red"
    assert "brak pliku" in check_notes(report, 19)


def test_openapi_30_rejected(create_repository, run_checks) -> None:
    repo = create_repository({"openapi/openapi.json": openapi(oas_version="3.0.3")})
    assert "wymagany OpenAPI 3.1" in check_notes(run_checks(repo, 19), 19)


def test_openapi_invalid(create_repository, run_checks) -> None:
    bad = json.dumps({"openapi": "3.1.0", "info": {"title": "t"}, "paths": {}})
    report = run_checks(create_repository({"openapi/openapi.json": bad}), 19)
    assert check_result(report, 19) == "red"
    assert "info-version-required" in check_notes(report, 19)


@pytest.mark.parametrize(("version", "expected"), [("1.1.0", "red"), ("2.0.0", "green")])
def test_breaking_change_requires_major_version_bump(
    create_repository, run_checks, tmp_path, version, expected
) -> None:
    releases_dir = releases_with_version(tmp_path / "releases_dir", openapi("1.0.0", ("/x", "/y")))
    repo = create_repository({"openapi/openapi.json": openapi(version, ("/x",))})
    report = run_checks(repo, 19, releases_dir=releases_dir)
    assert check_result(report, 19) == expected, check_notes(report, 19)


def test_non_breaking_change_passes(create_repository, run_checks, tmp_path) -> None:
    releases_dir = releases_with_version(tmp_path / "releases_dir", openapi("1.0.0", ("/x",)))
    repo = create_repository({"openapi/openapi.json": openapi("1.1.0", ("/x", "/y"))})
    assert check_result(run_checks(repo, 19, releases_dir=releases_dir), 19) == "green"


def test_event_schema(create_repository, run_checks) -> None:
    files = {
        "openapi/openapi.json": openapi(),
        "contracts/events/mail.message.received.v1.json": EVENT_SCHEMA,
    }
    assert check_result(run_checks(create_repository(files), 19), 19) == "green"


@pytest.mark.parametrize(
    ("name", "content", "fragment"),
    [
        ("bad-v1.json", EVENT_SCHEMA, "spoza wzorca"),
        ("a.b.v1.json", EVENT_SCHEMA.replace("2020-12", "07"), "`$schema`"),
        (
            "a.b.v1.json",
            json.dumps(
                {"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "obiekt"}
            ),
            "nieprawidłowy schemat",
        ),
    ],
)
def test_invalid_event_schemas(create_repository, run_checks, name, content, fragment) -> None:
    files = {"openapi/openapi.json": openapi(), f"contracts/events/{name}": content}
    report = run_checks(create_repository(files), 19)
    assert check_result(report, 19) == "red"
    assert fragment in check_notes(report, 19)


def test_contracts_only_for_services(create_repository, run_checks) -> None:
    repo = create_repository({"a": "x\n"})
    (repo / "nexus-release.toml").write_text(
        (repo / "nexus-release.toml").read_text().replace('["service"]', '["package"]'),
        encoding="utf-8",
    )
    assert check_result(run_checks(repo, 19, 30, 31, local=True), 19) == "skipped"


APP_SCHEMA = json.dumps(
    {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}}
)
REGISTRY_SCHEMA = json.dumps(
    {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://example.test/registry.schema.json",
        "type": "object",
        "required": ["schema_version", "apps"],
        "properties": {"apps": {"type": "array", "items": {"$ref": "#/$defs/manifest"}}},
        "$defs": {
            "manifest": {
                "type": "object",
                "required": ["id"],
                "additionalProperties": False,
                "properties": {"id": {"type": "string"}},
            }
        },
    }
)


@pytest.fixture
def contracts(tmp_path: Path) -> Path:
    directory = tmp_path / "contracts"
    directory.mkdir()
    for name in (
        "app-registry.schema.json",
        "extensions/premium-extensions.schema.json",
        "extensions/extensions.schema.json",
    ):
        (directory / name).parent.mkdir(parents=True, exist_ok=True)
        schema = REGISTRY_SCHEMA if name == "app-registry.schema.json" else APP_SCHEMA
        (directory / name).write_text(schema, encoding="utf-8")
    (directory / "free-without-ai.json").write_text(
        (Path(__file__).parents[4] / "contracts" / "schemas" / "free-without-ai.json").read_text(
            encoding="utf-8"
        ),
        encoding="utf-8",
    )
    return directory


def test_app_manifest_consistent(create_repository, run_checks, contracts) -> None:
    repo = create_repository({"app.manifest.json": '{"id": "sample"}'})
    report = run_checks(repo, 30, free_list=contracts / "free-without-ai.json")
    assert check_result(report, 30) == "green", check_notes(report, 30)


def test_app_manifest_is_validated_by_manifest_definition_not_registry(
    create_repository, run_checks, contracts
) -> None:
    repo = create_repository({"app.manifest.json": '{"id": "sample"}'})
    report = run_checks(repo, 30, free_list=contracts / "free-without-ai.json")
    assert "schema_version" not in check_notes(report, 30)
    assert check_result(report, 30) == "green"


def test_app_manifest_with_extra_field_is_red(create_repository, run_checks, contracts) -> None:
    repo = create_repository({"app.manifest.json": '{"id": "sample", "x": 1}'})
    report = run_checks(repo, 30, free_list=contracts / "free-without-ai.json")
    assert check_result(report, 30) == "red"
    assert "x" in check_notes(report, 30)


def test_app_manifest_mismatched(create_repository, run_checks, contracts) -> None:
    repo = create_repository({"app.manifest.json": "{}"})
    report = run_checks(repo, 30, free_list=contracts / "free-without-ai.json")
    assert check_result(report, 30) == "red"
    assert "required" in check_notes(report, 30)


def test_missing_schema_is_warning(create_repository, run_checks, tmp_path: Path) -> None:
    directory = tmp_path / "bare-contracts"
    directory.mkdir()
    free_list = directory / "free-without-ai.json"
    free_list.write_bytes(
        (Path(__file__).parents[4] / "contracts" / "schemas" / "free-without-ai.json").read_bytes()
    )
    report = run_checks(create_repository({"app.manifest.json": "{}"}), 30, free_list=free_list)
    assert check_result(report, 30) == "green"
    assert "ostrzeżenie" in check_notes(report, 30)


@pytest.mark.parametrize(
    ("layer", "file", "expected"),
    [
        ("free", "extensions.json", "red"),
        ("free", "extensions/premium.json", "green"),
        ("premium", "extensions.json", "green"),
        ("premium", "extensions/premium.json", "red"),
    ],
)
def test_extension_files_depend_on_layer(
    create_repository, run_checks, contracts, layer, file, expected
) -> None:
    repo = create_repository({file: '{"id": "x"}'})
    release = repo / "nexus-release.toml"
    release.write_text(release.read_text().replace('"free"\nkinds', f'"{layer}"\nkinds'))
    report = run_checks(repo, 30, free_list=contracts / "free-without-ai.json", local=True)
    assert check_result(report, 30) == expected, check_notes(report, 30)


def test_variable_without_entry_in_template(create_repository, run_checks) -> None:
    files = {
        "app/a.py": 'import os\nX = os.environ["DANACO_NEXUS_2_URL"]\nY = os.getenv("DANACO_NEXUS_2_PORT")\n',
        ".env.example": "DANACO_NEXUS_2_URL=http://127.0.0.1\n",
    }
    report = run_checks(create_repository(files), 31)
    assert check_result(report, 31) == "red"
    assert "DANACO_NEXUS_2_PORT" in check_notes(report, 31)
    assert "DANACO_NEXUS_2_URL" not in check_notes(report, 31)


def test_variables_node_tests_and_system(create_repository, run_checks) -> None:
    files = {
        "src/a.ts": "const a = process.env.DANACO_NEXUS_2_A;\nconst h = process.env.HOME;\n",
        "tests/test_a.py": 'import os\nos.environ["TYLKO_W_TESTACH"]\n',
        "api.example.env.example": "# DANACO_NEXUS_2_A=1\n",
        ".env.example": "DANACO_NEXUS_2_A=\n",
    }
    report = run_checks(create_repository(files), 31)
    assert check_result(report, 31) == "green", check_notes(report, 31)


def test_variables_from_environment_manifest(create_repository, run_checks) -> None:
    files = {"environment.json": '{"variables": ["DANACO_NEXUS_2_X"]}', ".env.example": "A=1\n"}
    assert "DANACO_NEXUS_2_X" in check_notes(run_checks(create_repository(files), 31), 31)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
