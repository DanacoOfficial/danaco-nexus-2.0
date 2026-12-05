# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/tests/test_premium_matcher.py
# Responsibility:   Implements test_premium_matcher.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json

import pytest
from nexus_app_contract.premium import GuardMode, mode_from_environment
from nexus_app_contract.premium.matcher import EgressTargets
from nexus_app_contract.schemas import contracts_dir

DOCUMENT = json.loads((contracts_dir().parent / "fixtures" / "extensions" / "premium-targets.json").read_text("utf-8"))


def targets_with_base_path():
    document = json.loads(json.dumps(DOCUMENT))
    for target in document["targets"]:
        target["host"] = "danaco-nexus.pl"
        target["base_path"] = f"/{target['id']}"
    return EgressTargets(document)


@pytest.mark.parametrize(
    "url",
    [
        "https://agent.danaco-nexus.pl/api/agent/v1/actions",
        "https://AGENT.danaco-nexus.pl:8443/anything",
        "https://agent.danaco-nexus.pl/",
        "https://proxy.example.net/api/agent/v1/actions?x=1",
        "https://mail.danaco-nexus.pl/api/agent/./v1/actions",
        "https://mail.danaco-nexus.pl/api/mail/../agent/v1/actions",
        "https://mail.danaco-nexus.pl/api/%61gent/v1/actions",
        "https://memory.danaco-nexus.pl/api/memory/v1/",
    ],
)
def test_finds_premium_requests(url):
    assert EgressTargets(DOCUMENT).find(url) is not None


@pytest.mark.parametrize(
    "url",
    [
        "https://mail.danaco-nexus.pl/api/mail/v1/messages",
        "https://danaco-nexus.pl/premium?from=mail.thread.summarize",
        "https://mail.danaco-nexus.pl/api/agentx/v1/actions",
        "https://agent.danaco-nexus.pl.example.net/health",
        "https://mail.danaco-nexus.pl/api/agent/v2/actions",
    ],
)
def test_ignores_other_requests(url):
    assert EgressTargets(DOCUMENT).find(url) is None


def test_base_path_limits_host_rule():
    targets = targets_with_base_path()
    assert targets.find("https://danaco-nexus.pl/agent/panel").id == "agent"
    assert targets.find("https://danaco-nexus.pl/agent").id == "agent"
    assert targets.find("https://danaco-nexus.pl/agentx") is None
    assert targets.find("https://danaco-nexus.pl/mail") is None


def test_rejects_document_outside_schema():
    with pytest.raises(ValueError, match="niezgodny ze schematem"):
        EgressTargets({"schema_version": 1, "targets": []})


def test_mode_defaults_to_off():
    assert mode_from_environment({}) is GuardMode.OFF


@pytest.mark.parametrize("value", ["off", "warn", "fail", " FAIL "])
def test_mode_reads_variable(value):
    assert mode_from_environment({"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": value}) is GuardMode(
        value.strip().lower()
    )


def test_mode_rejects_unknown_value():
    with pytest.raises(ValueError, match="DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD"):
        mode_from_environment({"DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD": "block"})

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
