# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/http_transport.py
# Responsibility:   Implements http_transport.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Minimalny transport HTTP dla pobierania JWKS i tokenów usługi (bez zależności zewnętrznych)."""

import json
import urllib.parse
import urllib.request
from collections.abc import Mapping
from typing import Any

TIMEOUT_SECONDS = 5
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


class InsecureUrlError(ValueError):
    pass


def require_safe_url(url: str) -> None:
    """Dopuszcza wyłącznie `https` albo `http` na pętli zwrotnej."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme == "https" and parsed.hostname:
        return
    if parsed.scheme == "http" and parsed.hostname in LOOPBACK_HOSTS:
        return
    raise InsecureUrlError("adres musi używać https albo pętli zwrotnej")


def get_json(url: str) -> Mapping[str, Any]:
    require_safe_url(url)
    with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read())


def post_form(url: str, form: Mapping[str, str]) -> Mapping[str, Any]:
    require_safe_url(url)
    request = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(form).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
