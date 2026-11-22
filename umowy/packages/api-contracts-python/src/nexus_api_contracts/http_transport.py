# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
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
    with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310 - adres sprawdzony
        return json.loads(response.read())


def post_form(url: str, form: Mapping[str, str]) -> Mapping[str, Any]:
    require_safe_url(url)
    request = urllib.request.Request(  # noqa: S310 - adres sprawdzony
        url,
        data=urllib.parse.urlencode(form).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
        return json.loads(response.read())
