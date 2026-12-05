# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/tests/test_events_check.py
# Responsibility:   Implements test_events_check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import shutil
from pathlib import Path

import pytest
from nexus_app_contract.cli import main
from nexus_app_contract.schemas import contracts_dir

VALID_DECLARATION = {
    "schema_version": 1,
    "component": "photos",
    "publishes": [{"type": "photos.photo.created", "source": "nexus-photos/worker"}],
    "consumes": [{"group": "photos.ingest", "types": ["cloud.file.created"]}],
}


@pytest.fixture
def repository(tmp_path: Path):
    """Funkcja tworzy repozytorium testowe składnika `photos`: deklarację i kod z jedną
    publikacją."""
    (tmp_path / "contracts").mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "publisher.py").write_text(
        "from nexus_events.envelope import build_event\n\n"
        "def publish(sub):\n"
        "    return build_event('photos.photo.created', source='nexus-photos/worker', subject=sub, data={})\n",
        encoding="utf-8",
    )

    def write(declaration: dict) -> Path:
        path = tmp_path / "contracts" / "events.json"
        path.write_text(json.dumps(declaration), encoding="utf-8")
        return path

    write(VALID_DECLARATION)
    return tmp_path, write


def run(repository_root: Path, capsys, *extra: str) -> tuple[int, str]:
    code = main(
        [
            "check-events",
            "--declaration",
            str(repository_root / "contracts" / "events.json"),
            "--source",
            str(repository_root),
            *extra,
        ]
    )
    return code, capsys.readouterr().err


def declaration_with(**changes) -> dict:
    return {**VALID_DECLARATION, **changes}


def test_zgodne_repozytorium_kod_0(repository, capsys):
    root, _ = repository
    code, err = run(root, capsys)
    assert (code, err) == (0, "")


def test_typ_spoza_rejestru_kod_1(repository, capsys):
    root, write = repository
    write(
        declaration_with(
            publishes=[{"type": "photos.photo.vanished", "source": "nexus-photos/worker"}]
        )
    )
    code, err = run(root, capsys, "--no-scan")
    assert code == 1
    assert "typ spoza rejestru: photos.photo.vanished" in err


def test_source_spoza_listy_kod_1(repository, capsys):
    root, write = repository
    write(
        declaration_with(
            publishes=[{"type": "photos.photo.created", "source": "nexus-photos/cron"}]
        )
    )
    code, err = run(root, capsys, "--no-scan")
    assert code == 1
    assert "source nexus-photos/cron spoza listy" in err


def test_grupa_bez_wpisu_konsumenta_kod_1(repository, capsys):
    root, write = repository
    write(declaration_with(consumes=[{"group": "photos.events", "types": ["cloud.file.created"]}]))
    code, err = run(root, capsys, "--no-scan")
    assert code == 1
    assert "grupa photos.events bez wpisu na liście konsumentów typu cloud.file.created" in err


def test_grupa_spoza_groups_kod_1(repository, capsys):
    root, write = repository
    write(declaration_with(consumes=[{"group": "photos.unknown", "types": ["cloud.file.created"]}]))
    code, err = run(root, capsys, "--no-scan")
    assert code == 1
    assert "grupa spoza rejestru (groups): photos.unknown" in err


def test_schemat_z_polem_zakazanym_kod_1(repository, tmp_path_factory, capsys):
    root, _ = repository
    events = tmp_path_factory.mktemp("events") / "events"
    shutil.copytree(contracts_dir() / "events", events)
    schema_path = events / "photos.photo.created.v1.json"
    schema = json.loads(schema_path.read_text("utf-8"))
    schema["properties"]["data"]["properties"]["filename"] = {"type": "string"}
    schema_path.write_text(json.dumps(schema), encoding="utf-8")
    code, err = run(root, capsys, "--contracts-dir", str(events))
    assert code == 1
    assert (
        "photos.photo.created: schemat photos.photo.created.v1.json zawiera pole zakazane: filename"
        in err
    )


def test_publikacja_w_kodzie_z_typem_spoza_rejestru_kod_1(repository, capsys):
    root, _ = repository
    (root / "src" / "publisher.py").write_text(
        "def publish(sub):\n    return build_event('photos.photo.vanished', source='nexus-photos/worker')\n",
        encoding="utf-8",
    )
    code, err = run(root, capsys)
    assert code == 1
    assert "src/publisher.py:2: typ spoza rejestru: photos.photo.vanished" in err


def test_publikacja_w_kodzie_ze_zlym_source_kod_1(repository, capsys):
    root, _ = repository
    (root / "src" / "publisher.py").write_text(
        "def publish(sub):\n    return build_event('photos.photo.created', source='nexus-cloud/api')\n",
        encoding="utf-8",
    )
    code, err = run(root, capsys)
    assert code == 1
    assert "source nexus-cloud/api spoza listy" in err


def test_grupa_konsumenta_w_kodzie_spoza_rejestru_kod_1(repository, capsys):
    root, _ = repository
    (root / "src" / "reader.py").write_text(
        "def start():\n    return Consumer('photos.ghosts', handler)\n", encoding="utf-8"
    )
    code, err = run(root, capsys)
    assert code == 1
    assert "src/reader.py:2: grupa spoza rejestru (groups): photos.ghosts" in err


def test_typ_cudzego_wlasciciela_kod_1(repository, capsys):
    root, write = repository
    write(declaration_with(publishes=[{"type": "cloud.file.created", "source": "nexus-cloud/api"}]))
    code, err = run(root, capsys, "--no-scan")
    assert code == 1
    assert "należy do cloud, a publikuje go photos" in err


def test_deklaracja_niezgodna_ze_schematem_kod_1(repository, capsys):
    root, write = repository
    write({**VALID_DECLARATION, "extra": True})
    code, err = run(root, capsys, "--no-scan")
    assert code == 1
    assert "deklaracja niezgodna ze schematem" in err


def test_brak_deklaracji_kod_1(tmp_path: Path, capsys):
    assert main(["check-events", "--declaration", str(tmp_path / "brak.json")]) == 1
    assert "brak.json" in capsys.readouterr().err


def test_rejestr_platformy_bez_pol_zakazanych_kod_0(capsys):
    assert main(["check-events", "--registry-only"]) == 0

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
