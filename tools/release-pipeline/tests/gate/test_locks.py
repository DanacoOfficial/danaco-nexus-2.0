# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_locks.py
# Responsibility:   Implements test_locks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odczyt plików blokad."""

from __future__ import annotations

import json
from pathlib import Path

from nexus_releases.gate.locks import (
    LockedPackage,
    normalize_python_name,
    read_lockfile,
    read_pnpm_lock,
    read_uv_lock,
)

UV_LOCK = """\
version = 1
requires-python = "==3.12.*"

[[package]]
name = "Nexus_Api.Contracts"
version = "1.2.0"
source = { registry = "http://python-index.example.test/simple/" }
sdist = { url = "http://python-index.example.test/simple/x.tar.gz", hash = "sha256:aaa" }
wheels = [
    { url = "http://python-index.example.test/simple/x.whl", hash = "sha256:bbb" },
]

[[package]]
name = "project"
version = "0.0.0"
source = { virtual = "." }

[[package]]
name = "wrapper"
version = "2.0"
source = { git = "https://example.org/w.git" }
"""

PNPM_LOCK = """\
lockfileVersion: '9.0'

importers:
  .:
    dependencies:
      is-number:
        specifier: 7.0.0
        version: 7.0.0

packages:

  '@nexus/design-tokens@1.2.0':
    resolution: {integrity: sha512-AAAA, tarball: https://registry.npmjs.org/@nexus/design-tokens/-/design-tokens-1.2.0.tgz}

  is-number@7.0.0:
    resolution: {integrity: sha512-BBBB}
    engines: {node: '>=0.12.0'}

  react-dom@18.2.0(react@18.2.0):
    resolution: {integrity: sha512-CCCC}

snapshots:

  is-number@7.0.0: {}

  'wpis-snapshotu@1.0.0':
    dependencies:
      x: 1
"""


def test_uv_lock(tmp_path: Path) -> None:
    file = tmp_path / "uv.lock"
    file.write_text(UV_LOCK, encoding="utf-8")
    packages = {package.name: package for package in read_uv_lock(file)}
    assert packages["nexus-api-contracts"] == LockedPackage(
        "python", "nexus-api-contracts", "1.2.0", "http://python-index.example.test/simple/", ("aaa", "bbb")
    )
    assert packages["project"].local
    assert packages["wrapper"].source == "https://example.org/w.git"
    assert not packages["wrapper"].local


def test_package_lock(tmp_path: Path) -> None:
    file = tmp_path / "package-lock.json"
    file.write_text(
        json.dumps(
            {
                "packages": {
                    "": {"name": "x"},
                    "node_modules/a/node_modules/@nexus/ui": {
                        "version": "1.0.0",
                        "resolved": "http://npm-registry.example.test/@nexus/ui/-/ui-1.0.0.tgz",
                        "integrity": "sha512-ZZZ",
                    },
                    "node_modules/without-checksum": {"version": "2.0.0"},
                }
            }
        ),
        encoding="utf-8",
    )
    packages = read_lockfile(file)
    assert [(p.name, p.version, p.checksums) for p in packages] == [
        ("@nexus/ui", "1.0.0", ("sha512-ZZZ",)),
        ("without-checksum", "2.0.0", ()),
    ]
    assert packages[0].source.startswith("http://npm-registry.example.test/")


def test_pnpm_lock(tmp_path: Path) -> None:
    file = tmp_path / "pnpm-lock.yaml"
    file.write_text(PNPM_LOCK, encoding="utf-8")
    packages = read_pnpm_lock(file)
    assert [(p.name, p.version) for p in packages] == [
        ("@nexus/design-tokens", "1.2.0"),
        ("is-number", "7.0.0"),
        ("react-dom", "18.2.0"),
    ]
    assert packages[0].source.startswith("https://registry.npmjs.org/@nexus/")
    assert packages[0].checksums == ("sha512-AAAA",)
    assert packages[1].source == ""
    assert packages[1].checksums == ("sha512-BBBB",)


def test_pnpm_lock_in_old_format(tmp_path: Path) -> None:
    file = tmp_path / "pnpm-lock.yaml"
    file.write_text(
        "lockfileVersion: '6.0'\n\npackages:\n\n  /@nexus/ui@1.0.0:\n"
        "    resolution: {integrity: sha512-X}\n\n  /left-pad@1.3.0:\n"
        "    resolution: {integrity: sha512-Y}\n",
        encoding="utf-8",
    )
    assert [(p.name, p.version) for p in read_pnpm_lock(file)] == [
        ("@nexus/ui", "1.0.0"),
        ("left-pad", "1.3.0"),
    ]


def test_other_lockfiles_have_no_list(tmp_path: Path) -> None:
    file = tmp_path / "go.sum"
    file.write_text("x v1 h1:a\n", encoding="utf-8")
    assert read_lockfile(file) == []


def test_name_normalization() -> None:
    assert normalize_python_name("Nexus_Api.Contracts") == "nexus-api-contracts"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
