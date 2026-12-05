# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/sample_repository.py
# Responsibility:   Implements sample_repository.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wspólne elementy repozytorium próbnego kontroli jakości: pliki czystego repozytorium i celowe
błędy."""

from __future__ import annotations

import hashlib
import itertools
import json
import secrets
import socket
import string
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from nexus_releases.gate.config import DEFAULT_TOOL_VERSIONS, load_tool_versions
from nexus_releases.repository.registry import TRIAL
from nexus_releases.repository.template import DEFAULT_TEMPLATE, render, variables

ROOT = Path(__file__).resolve().parents[2]
INDEX = "http://python-index.example.test/simple/"
PROFILES = ["python", "node", "shell", "free"]
PYPROJECT_TEMPLATE = """\
[project]
name = "sample"
version = "0.1.0"
requires-python = "{requires}"
dependencies = [{dependencies}]

[[tool.uv.index]]
name = "nexus"
url = "{url}"
explicit = true

[tool.uv.sources]
nexus-api-contracts = {{ index = "nexus" }}
"""
SEMGREP_RULE = (
    "rules:\n  - id: forbidden-eval\n    languages: [python]\n    severity: ERROR\n"
    "    message: eval jest zakazane\n    pattern: eval(...)\n"
)
OPENAPI = json.dumps(
    {
        "openapi": "3.1.0",
        "info": {"title": "sample", "version": "1.0.0"},
        "paths": {"/x": {"get": {"operationId": "x", "responses": {"200": {"description": "ok"}}}}},
    }
)
TESTS = (
    "from app.core import add\n\n\ndef test_a() -> None:\n    assert add(1, 2) == 3\n\n\n"
    "def test_b() -> None:\n    assert add(2, 2) == 4\n"
)
NUMBERS_TEST = (
    'import test from "node:test";\nimport assert from "node:assert";\n'
    'import { add } from "./numbers.mjs";\ntest("add", () => assert.equal(add(1, 2), 3));\n'
)
LODASH = json.dumps(
    {
        "name": "second",
        "lockfileVersion": 3,
        "packages": {
            "": {"name": "second", "dependencies": {"lodash": "4.17.15"}},
            "node_modules/lodash": {
                "version": "4.17.15",
                "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.15.tgz",
                "integrity": "sha512-8xOcRHvCjnocdS5cpwXQXVzmmh5e5+saE2QGoeQmbKmRS6J3VQppPOIt0MnmE+4xlZoumy0GPG0D0MVIQbNA1A==",
            },
        },
    }
)
PNPM_FROM_PUBLIC = (
    "lockfileVersion: '9.0'\n\npackages:\n\n  '@nexus/design-tokens@2.0.0':\n"
    "    resolution: {integrity: sha512-AAAA, tarball: "
    "https://registry.npmjs.org/@nexus/design-tokens/-/design-tokens-2.0.0.tgz}\n"
)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def pyproject(requires: str, dependencies: tuple[str, ...], url: str = INDEX) -> str:
    entries = ", ".join(f'"{name}"' for name in dependencies)
    return PYPROJECT_TEMPLATE.format(requires=requires, dependencies=entries, url=url)


@dataclass
class SampleBase:
    """Klasa przechowuje zbudowane raz elementy repozytorium próbnego: koło z lokalnego indeksu i
    blokady z narzędzi."""

    server: Path
    wheel_checksum: str
    pnpm_lock: str
    directory: Path
    counter: itertools.count = field(default_factory=itertools.count)

    def uv_lock(
        self, requires: str = "==3.12.*", dependencies: tuple[str, ...] = ("nexus-api-contracts",)
    ) -> str:
        """Funkcja zwraca `uv.lock` wygenerowany przez `uv`; adres lokalnego indeksu zamienia na
        docelowy."""
        port = free_port()
        server = subprocess.Popen(
            [
                "python3",
                "-m",
                "http.server",
                str(port),
                "--bind",
                "127.0.0.1",
                "--directory",
                str(self.server),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(1)
        try:
            directory = self.directory / f"lock{next(self.counter)}"
            directory.mkdir()
            url = f"http://127.0.0.1:{port}/simple/"
            (directory / "pyproject.toml").write_text(
                pyproject(requires, dependencies, url), encoding="utf-8"
            )
            (directory / ".python-version").write_text("3.12\n", encoding="utf-8")
            subprocess.run(["uv", "lock"], cwd=directory, check=True, capture_output=True)
        finally:
            server.kill()
            server.wait()
        content = (directory / "uv.lock").read_text(encoding="utf-8")
        return content.replace(f"127.0.0.1:{port}/simple/", "python-index.example.test/simple/")


def build_sample_base(directory: Path) -> SampleBase:
    """Fixture buduje raz na moduł testów koło `nexus-api-contracts` w lokalnym indeksie i blokadę
    `pnpm`."""
    source = directory / "source"
    (source / "nexus_api_contracts").mkdir(parents=True)
    (source / "nexus_api_contracts" / "__init__.py").write_text("x = 1\n", encoding="utf-8")
    (source / "pyproject.toml").write_text(
        '[project]\nname = "nexus-api-contracts"\nversion = "1.2.0"\nrequires-python = ">=3.12"\n'
        '[build-system]\nrequires = ["hatchling"]\nbuild-backend = "hatchling.build"\n'
        '[tool.hatch.build.targets.wheel]\npackages = ["nexus_api_contracts"]\n',
        encoding="utf-8",
    )
    package_dir = directory / "server" / "simple" / "nexus-api-contracts"
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(package_dir)],
        cwd=source,
        check=True,
        capture_output=True,
    )
    wheel = next(package_dir.glob("*.whl"))
    checksum = hashlib.sha256(wheel.read_bytes()).hexdigest()
    (package_dir / "index.html").write_text(
        f'<html><a href="{wheel.name}#sha256={checksum}">{wheel.name}</a></html>', encoding="utf-8"
    )
    (package_dir.parent / "index.html").write_text(
        '<html><a href="nexus-api-contracts/">nexus-api-contracts</a></html>', encoding="utf-8"
    )
    project = directory / "pnpm"
    project.mkdir()
    (project / "package.json").write_text(package_json(), encoding="utf-8")
    subprocess.run(
        ["pnpm", "install", "--lockfile-only"], cwd=project, check=True, capture_output=True
    )
    pnpm_lock = (project / "pnpm-lock.yaml").read_text(encoding="utf-8")
    return SampleBase(directory / "server", checksum, pnpm_lock, directory)


def skeleton_files() -> dict[str, str]:
    """Pliki szkieletu repozytorium próbnego `trial` (to samo, co `repository create trial`)."""
    values = variables(TRIAL, load_tool_versions(DEFAULT_TOOL_VERSIONS))
    return render(DEFAULT_TEMPLATE, values)


def package_json() -> str:
    """Funkcja zwraca `package.json` szkieletu z polami próbki i zainstalowanym `pnpm` (jak
    `server_tool_versions`)."""
    skeleton = json.loads(skeleton_files()["package.json"])
    installed = subprocess.run(
        ["pnpm", "--version"], check=True, capture_output=True, text=True
    ).stdout.strip()
    sample = {"name": "sample", "version": "1.0.0", "type": "module"}
    return json.dumps(skeleton | sample | {"packageManager": f"pnpm@{installed}"})


def clean_files(sample_base: SampleBase) -> dict[str, str]:
    """Szkielet repozytorium z kodem i blokadami pierwszego PR; kod leży w układzie z załącznika
    „Układ repozytorium i struktura kodu (model Vercel / Turborepo)”."""
    return skeleton_files() | {
        ".env.example": "DANACO_NEXUS_2_URL=http://127.0.0.1:9201\n",
        "pyproject.toml": pyproject("==3.12.*", ("nexus-api-contracts",)),
        "uv.lock": sample_base.uv_lock(),
        "package.json": package_json(),
        "pnpm-lock.yaml": sample_base.pnpm_lock,
        "pytest.ini": "[pytest]\npythonpath = packages\n",
        "packages/app/__init__.py": "",
        "packages/app/core.py": "def add(a: int, b: int) -> int:\n    return a + b\n",
        "tests/test_rdzen.py": TESTS,
        "packages/numbers/numbers.mjs": "export const add = (a, b) => a + b;\n",
        "packages/numbers/numbers.test.mjs": NUMBERS_TEST,
        "tools/bin/tool": '#!/bin/bash\necho "$1"\n',
        "tools/run.sh": '#!/bin/bash\nset -eu\necho "start"\n',
        "openapi/openapi.json": OPENAPI,
    }


@dataclass
class Environment:
    """Pole zawiera dodatki zmieniające przebieg poza plikami repozytorium."""

    variables: dict[str, str] = field(default_factory=dict)
    checksum_in_register: str = ""


def write_published_register(file: Path, checksum: str) -> Path:
    line = {
        "ecosystem": "python",
        "name": "nexus-api-contracts",
        "version": "1.2.0",
        "sha256": checksum,
        "layer": "foundation",
        "withdrawn": False,
    }
    file.write_text(json.dumps(line) + "\n", encoding="utf-8")
    return file


def _token() -> str:
    alphabet = string.ascii_letters + string.digits
    return "ghp_" + "".join(secrets.choice(alphabet) for _ in range(36))


def secret_leak(files: dict[str, str], _sample_base: SampleBase, _environment: Environment) -> None:
    files["config.env"] = f"GITHUB_TOKEN={_token()}\n"


def vulnerable_dependency_in_second_lockfile(
    files: dict[str, str], _sample_base: SampleBase, _environment: Environment
) -> None:
    files["tools/second/package.json"] = json.dumps(
        {
            "name": "second",
            "version": "1.0.0",
            "private": True,
            "dependencies": {"lodash": "4.17.15"},
        }
    )
    files["tools/second/package-lock.json"] = LODASH


def extensionless_script_with_error(
    files: dict[str, str], _sample_base: SampleBase, _environment: Environment
) -> None:
    files["tools/bin/bad"] = "#!/bin/bash\necho $1\n"


def deselected_test(
    _files: dict[str, str], _sample_base: SampleBase, environment: Environment
) -> None:
    environment.variables["PYTEST_ADDOPTS"] = "--deselect tests/test_rdzen.py::test_b"


def requires_python_range(
    files: dict[str, str], sample_base: SampleBase, _environment: Environment
) -> None:
    range = ">=3.12,<3.13"
    files["pyproject.toml"] = pyproject(range, ("nexus-api-contracts",))
    files["uv.lock"] = sample_base.uv_lock(range)


def python_version_313(
    files: dict[str, str], _sample_base: SampleBase, _environment: Environment
) -> None:
    files[".python-version"] = "3.13\n"


def nvmrc_24(files: dict[str, str], _sample_base: SampleBase, _environment: Environment) -> None:
    files[".nvmrc"] = "24\n"


def fastembed_transitive(
    files: dict[str, str], sample_base: SampleBase, _environment: Environment
) -> None:
    dependencies = ("nexus-api-contracts", "fastembed")
    files["pyproject.toml"] = pyproject("==3.12.*", dependencies)
    files["uv.lock"] = sample_base.uv_lock(dependencies=dependencies)


def layer3_url_in_template(
    files: dict[str, str], _sample_base: SampleBase, _environment: Environment
) -> None:
    files[".env.example"] += "AGENT_URL=https://agent.danaco-nexus.pl\n"


def nexus_package_from_public_registry(
    files: dict[str, str], _sample_base: SampleBase, _environment: Environment
) -> None:
    files["pnpm-lock.yaml"] = PNPM_FROM_PUBLIC


def checksum_differs_from_register(
    _files: dict[str, str], _sample_base: SampleBase, environment: Environment
) -> None:
    environment.checksum_in_register = "0" * 64

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
