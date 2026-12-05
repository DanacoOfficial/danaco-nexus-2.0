# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/tests/test_targets.py
# Responsibility:   Implements test_targets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy
import json

import pytest
from nexus_app_contract.schemas import contracts_dir
from nexus_app_contract.targets import RegistryError, build_targets, validate_targets

CONTRACTS = contracts_dir()
REGISTRY = json.loads((CONTRACTS.parent / "fixtures" / "app-registry" / "apps.json").read_text("utf-8"))
FREE_WITHOUT_AI = json.loads((CONTRACTS / "free-without-ai.json").read_text("utf-8"))
PREMIUM_IDS = [
    "agent",
    "ai",
    "memory",
    "workspace",
    "builder",
    "studio",
    "video",
    "audio",
    "agents",
]


def registry_with_paths():
    registry = copy.deepcopy(REGISTRY)
    for app in registry["apps"]:
        app["url"] = f"https://danaco-nexus.pl/{app['id']}/"
    return registry


def test_cele_to_dziewiec_uslug_premium_w_kolejnosci_rejestru():
    targets = build_targets(REGISTRY)
    assert [t["id"] for t in targets["targets"]] == PREMIUM_IDS
    assert validate_targets(targets) == []


def test_wariant_poddomen_daje_host_aplikacji_bez_sciezki_bazowej():
    targets = {t["id"]: t for t in build_targets(REGISTRY)["targets"]}
    assert targets["agent"] == {
        "id": "agent",
        "host": "agent.danaco-nexus.pl",
        "base_path": "",
        "api_prefix": "/api/agent/v1/",
    }


def test_wariant_sciezek_daje_wspolny_host_i_sciezke_bazowa():
    targets = {t["id"]: t for t in build_targets(registry_with_paths())["targets"]}
    assert targets["memory"]["host"] == "danaco-nexus.pl"
    assert targets["memory"]["base_path"] == "/memory"


def test_aplikacje_free_i_home_nie_sa_celami():
    ids = {t["id"] for t in build_targets(REGISTRY)["targets"]}
    assert ids.isdisjoint({"home", "mail", "one", "cloud", "photos", "search"})


def test_prefiksy_api_zgodne_z_lista_free_bez_ai():
    generated = {t["api_prefix"].rstrip("/") for t in build_targets(REGISTRY)["targets"]}
    listed = {p for p in FREE_WITHOUT_AI["layer3"]["path_prefixes"] if p != "/premium/"}
    assert generated == listed
    assert [t["id"] for t in build_targets(REGISTRY)["targets"]] == FREE_WITHOUT_AI["layer3"][
        "hosts"
    ]


def test_plik_wzorcowy_zgodny_z_generatorem():
    stored = json.loads((CONTRACTS.parent / "fixtures" / "extensions" / "premium-targets.json").read_text("utf-8"))
    assert stored == build_targets(REGISTRY)


def test_rejestr_bez_agenta_odrzucony():
    registry = copy.deepcopy(REGISTRY)
    registry["apps"] = [a for a in registry["apps"] if a["id"] != "agent"]
    with pytest.raises(RegistryError, match="agent"):
        build_targets(registry)


def test_rejestr_niezgodny_ze_schematem_odrzucony():
    registry = copy.deepcopy(REGISTRY)
    registry["apps"][0]["kind"] = "inny"
    with pytest.raises(RegistryError, match="niezgodny ze schematem"):
        build_targets(registry)


@pytest.mark.parametrize(
    "change",
    [
        {"actions_path": "/actions"},
        {"targets": []},
        {"schema_version": 2},
        {"unknown": 1},
    ],
)
def test_lista_celow_niezgodna_ze_schematem_odrzucona(change):
    assert validate_targets({**build_targets(REGISTRY), **change})

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
