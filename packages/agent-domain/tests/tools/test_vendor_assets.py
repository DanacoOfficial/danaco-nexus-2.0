# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/tools/test_vendor_assets.py
# Responsibility:   Implements test_vendor_assets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Narzędzie ``site_vendor_assets``: zasoby z cudzych serwerów ściągane do szkicu strony."""

from __future__ import annotations

import threading
import uuid
from pathlib import Path

import httpx
import pytest

from nexus_agent.config import Settings
from nexus_agent.creative.sites import site_store
from nexus_agent.research.web_safety import BlockedAddressError
from nexus_agent.tools import vendor_assets as vendor
from nexus_agent.tools.base import ToolContext, ToolError
from nexus_agent.tools.vendor_assets import ResourcesInput, site_vendor_assets

OWNER = uuid.uuid4()
PAGE = """<html><head>
<link rel="stylesheet" href="https://cdn.example.com/lib@1/style.css">
<link href="https://fonts.googleapis.com/css2?family=Inter" rel="stylesheet">
<script src="https://cdn.example.com/lib@1/app.js"></script>
<script src="https://cdn.example.com/lib@2/app.js"></script>
<script src="https://cdn.example.com/x.js?v=2"></script>
<script src="https://cdn.example.com/x.js"></script>
</head><body>
<a href="https://example.org/about">O nas</a>
<img src="https://images.example.net/photo.jpg">
<script src="https://cdn.example.com/missing.js"></script>
<script src="https://cdn.example.com/tool.exe"></script>
</body></html>"""
CSS = "body { background: url('https://images.example.net/bg.png'); }"


@pytest.fixture
def ctx(tmp_path: Path) -> ToolContext:
    return ToolContext(
        Settings(data_dir=tmp_path / "data"),
        uuid.uuid4(),
        resolve_file=lambda _id: None,  # type: ignore[arg-type,return-value]
        cancel=threading.Event(),
        progress=lambda _text: None,
        owner_id=OWNER,
    )


@pytest.fixture
def network(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        if request.url.path.endswith("missing.js"):
            return httpx.Response(404)
        if request.url.host == "huge.example.com":
            return httpx.Response(200, content=b"x" * (vendor.MAX_BYTES + 1))
        if request.url.host == "broken.example.com":
            raise httpx.ConnectError("refused")
        return httpx.Response(200, content=f"/* {request.url} */".encode())

    def check(address: str) -> str:
        if "10.0.0.1" in address:
            raise BlockedAddressError("Adres w sieci prywatnej.")
        return address

    monkeypatch.setattr(vendor, "check_url", check)
    monkeypatch.setattr(
        vendor,
        "safe_client",
        lambda timeout: httpx.Client(transport=httpx.MockTransport(handler)),
    )
    return requested


def test_addresses_and_local_names() -> None:
    found = vendor._addresses(PAGE + CSS)
    assert "https://example.org/about" not in found
    assert not any("fonts.googleapis.com" in address for address in found)
    assert (
        found[0] == "https://cdn.example.com/lib@1/style.css"
        and found[-1] == "https://images.example.net/bg.png"
    )
    assert (
        vendor._local_name("https://CDN.example.com/a/b/jquery.min.js?v=3")
        == "zewnetrzne/cdn.example.com/jquery.min.js"
    )
    assert (
        vendor._local_name("https://cdn.example.com/")
        == "zewnetrzne/cdn.example.com/plik.txt"
    )
    assert (
        vendor._local_name("https://cdn.example.com/za%C5%BC%C3%B3%C5%82%C4%87")
        == "zewnetrzne/cdn.example.com/za.txt"
    )
    unique = vendor._unique_name("https://cdn.example.com/lib@2/app.js")
    assert unique.startswith("zewnetrzne/cdn.example.com/app-") and unique.endswith(
        ".js"
    )
    assert unique != vendor._unique_name("https://cdn.example.com/lib@1/app.js")


def test_vendor_assets_downloads_and_rewrites(
    ctx: ToolContext, network: list[str]
) -> None:
    store = site_store(ctx.settings, OWNER)
    store.create("shop", "Sklep")
    store.write_text("shop", "index.html", PAGE)
    store.write_text("shop", "css/main.css", CSS)

    result = site_vendor_assets(ctx, ResourcesInput(site="shop"))

    assert result.data["pobranych"] == 7 and result.data["plikow_podmienionych"] == 2
    assert [item["adres"] for item in result.data["pominiete"]] == [
        "https://cdn.example.com/missing.js",
        "https://cdn.example.com/tool.exe",
    ]
    page = store.read_text("shop", "index.html")
    assert "https://cdn.example.com" not in page.replace(
        "https://cdn.example.com/missing.js", ""
    ).replace("https://cdn.example.com/tool.exe", "")
    assert "https://example.org/about" in page and "fonts.googleapis.com" in page
    first, second = (
        line.split('src="')[1].split('"')[0]
        for line in page.splitlines()
        if "app" in line and "<script" in line
    )
    assert first == "zewnetrzne/cdn.example.com/app.js" and second != first
    assert (
        store.read_text("shop", second) == "/* https://cdn.example.com/lib@2/app.js */"
    )
    versioned, plain = (
        line.split('src="')[1].split('"')[0]
        for line in page.splitlines()
        if "/x" in line and "<script" in line
    )
    assert versioned != plain and "?" not in versioned
    assert (
        store.read_text("shop", versioned) == "/* https://cdn.example.com/x.js?v=2 */"
    )
    assert "url('../zewnetrzne/images.example.net/bg.png')" in store.read_text(
        "shop", "css/main.css"
    )
    assert "fonts.googleapis.com" not in " ".join(network)


def test_second_call_keeps_earlier_files(ctx: ToolContext, network: list[str]) -> None:
    store = site_store(ctx.settings, OWNER)
    store.create("blog", "Blog")
    store.write_text(
        "blog", "a.html", '<script src="https://one.example.com/v1/app.js"></script>'
    )
    site_vendor_assets(ctx, ResourcesInput(site="blog"))
    store.write_text(
        "blog", "b.html", '<script src="https://one.example.com/v2/app.js"></script>'
    )
    site_vendor_assets(ctx, ResourcesInput(site="blog"))
    assert (
        store.read_text("blog", "zewnetrzne/one.example.com/app.js")
        == "/* https://one.example.com/v1/app.js */"
    )
    assert "zewnetrzne/one.example.com/app-" in store.read_text("blog", "b.html")


def test_limit_and_errors(ctx: ToolContext, network: list[str]) -> None:
    store = site_store(ctx.settings, OWNER)
    with pytest.raises(ToolError, match="Nie ma strony"):
        site_vendor_assets(ctx, ResourcesInput(site="none"))
    store.create("plain", "Plain")
    store.write_text("plain", "index.html", "<p>Bez zasobów</p>")
    with pytest.raises(ToolError, match="nie wczytuje niczego"):
        site_vendor_assets(ctx, ResourcesInput(site="plain"))
    store.write_text(
        "plain",
        "index.html",
        '<img src="https://huge.example.com/a.png"><img src="http://10.0.0.1/b.png">'
        '<img src="https://broken.example.com/c.png">',
    )
    with pytest.raises(ToolError, match="Nie udało się pobrać żadnego") as error:
        site_vendor_assets(ctx, ResourcesInput(site="plain"))
    assert "limit" in str(error.value) and "prywatnej" in str(error.value)

    store.write_text(
        "plain",
        "index.html",
        '<img src="https://a.example.com/1.png"><img src="https://a.example.com/2.png">',
    )
    result = site_vendor_assets(ctx, ResourcesInput(site="plain", limit=1))
    assert (
        result.data["zostalo_w_sieci"] == 1 and "wywołaj jeszcze raz" in result.summary
    )


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
