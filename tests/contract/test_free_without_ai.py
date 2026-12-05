# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_free_without_ai.py
# Responsibility:   Implements test_free_without_ai.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from contracts_helpers import KONTRAKTY, wczytaj

LISTA = wczytaj(KONTRAKTY / "free-without-ai.json")
TRASY = wczytaj(KONTRAKTY / "routes.json")


def test_lista_zawiera_klientow_modeli_z_rozdzialu_4():
    wymagane_python = {
        "anthropic",
        "openai",
        "mistralai",
        "cohere",
        "ollama",
        "litellm",
        "langchain-*",
        "llama-index-*",
        "fastembed",
        "qdrant-client",
    }
    wymagane_npm = {
        "@anthropic-ai/*",
        "openai",
        "@google/genai",
        "@langchain/*",
        "@nexus/agent-*",
        "@nexus/sse-client",
    }
    assert wymagane_python <= set(LISTA["packages"]["python"])
    assert wymagane_npm <= set(LISTA["packages"]["npm"])


def test_warstwa_3_zgodna_z_rejestrem_tras():
    premium = {s["id"] for s in TRASY["components"] if s["layer"] == "premium"}
    assert set(LISTA["layer3"]["hosts"]) == premium
    assert set(LISTA["layer3"]["ports"]["components"]) == premium
    prefiksy = {f"/api/{i}/v1" for i in premium}
    assert prefiksy <= set(LISTA["layer3"]["path_prefixes"])


def test_zakres_dotyczy_repozytoriow_innych_niz_premium_i_bez_wyjatkow():
    assert LISTA["applies_to"] == {"layer_not": "premium"}
    assert LISTA["exceptions"] == []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
