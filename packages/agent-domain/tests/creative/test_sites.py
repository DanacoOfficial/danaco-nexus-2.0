# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/creative/test_sites.py
# Responsibility:   Implements test_sites.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Strony użytkownika: adresy i ścieżki, pliki szkicu, limity, wersje, publikacja i konta."""

from __future__ import annotations

import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

from nexus_agent.creative import site_rules
from nexus_agent.creative.site_checks import site_checks
from nexus_agent.creative.site_rules import (
    SiteError,
    check_address,
    check_file_path,
    check_path,
    site_owner,
)
from nexus_agent.creative.sites import SiteStore, site_store
from nexus_agent.db import ADMIN_OWNER


@pytest.mark.parametrize("address", ["-zly", "zly-", "Duże Litery!", "a" * 49, ""])
def test_check_address_rejects_bad_names(address: str) -> None:
    with pytest.raises(SiteError):
        check_address(address)


def test_check_address_and_paths_normalize() -> None:
    assert check_address("  Moja-Strona1 ") == "moja-strona1"
    assert check_path("./css//style.css") == "css/style.css"
    assert check_path("", allow_empty=True) == ""
    assert check_file_path("img/Logo.PNG") == "img/Logo.PNG"


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("/etc/passwd", "względne"),
        ("C:/plik.html", "względne"),
        ("a\\b.html", "względne"),
        ("../poza.html", "Nieprawidłowa"),
        (".ukryty/plik.html", "Nieprawidłowa"),
        ("/".join(["k"] * 9) + "/a.html", "zbyt głęboka"),
        ("", "Podaj ścieżkę"),
    ],
)
def test_check_path_rejects_unsafe_paths(path: str, message: str) -> None:
    with pytest.raises(SiteError, match=message):
        check_path(path)


def test_check_file_path_rejects_unknown_types() -> None:
    with pytest.raises(SiteError, match=r"\.php"):
        check_file_path("index.php")
    with pytest.raises(SiteError, match="brak rozszerzenia"):
        check_file_path("Makefile")


def test_site_owner_falls_back_to_installation_owner() -> None:
    owner = uuid.uuid4()
    assert site_owner({"owner_id": str(owner)}) == owner
    assert site_owner({"owner_id": None}) == ADMIN_OWNER


def test_create_write_read_list_and_delete_files(tmp_path: Path) -> None:
    owner = uuid.uuid4()
    store = SiteStore(tmp_path, owner=owner)
    meta = store.create("florist", "  Kwiaty <i> & Co ", "Opis")
    assert meta["owner_id"] == str(owner) and meta["title"] == "Kwiaty <i> & Co"
    assert "Kwiaty &lt;i&gt; &amp; Co" in store.read_text("florist", "index.html")
    with pytest.raises(SiteError, match="już istnieje"):
        store.create("florist", "x")

    assert store.write_text("florist", "css/style.css", "body{}") == {
        "path": "css/style.css",
        "size": 6,
    }
    store.write_bytes("florist", "img/logo.png", b"\x89PNG")
    paths = [item["path"] for item in store.list_files("florist")]
    assert paths == ["css/style.css", "img/logo.png", "index.html"]
    with pytest.raises(SiteError, match="tekstową"):
        store.write_text("florist", "img/logo.png", "tekst")
    with pytest.raises(SiteError, match="nie jest plikiem tekstowym"):
        store.read_text("florist", "img/logo.png")
    with pytest.raises(SiteError, match="nie istnieje"):
        store.read_text("florist", "brak.html")
    store.write_bytes("florist", "gallery.png/a.png", b"x")
    with pytest.raises(SiteError, match="katalogiem"):
        store.write_bytes("florist", "gallery.png", b"x")

    store.delete_file("florist", "css/style.css")
    assert not (tmp_path / "florist" / "css").exists()
    with pytest.raises(SiteError, match="nie istnieje"):
        store.delete_file("florist", "css/style.css")


def test_resolve_serves_index_and_blocks_escapes(tmp_path: Path) -> None:
    store = SiteStore(tmp_path)
    store.create("blog", "Blog")
    store.write_text("blog", "posts/index.html", "<p>wpis</p>")
    assert (
        store.resolve("blog", "", published=False)
        == (tmp_path / "blog" / "index.html").resolve()
    )
    assert (
        store.resolve("blog", "posts", published=False)
        == (tmp_path / "blog" / "posts" / "index.html").resolve()
    )
    assert store.resolve("blog", "../.meta/blog.json", published=False) is None
    assert store.resolve("blog", "brak.html", published=False) is None
    assert store.resolve("ZŁY ADRES", "", published=False) is None
    (tmp_path / "blog" / "script.php").write_text("<?php", encoding="utf-8")
    assert store.resolve("blog", "script.php", published=False) is None
    outside = tmp_path / "secret.html"
    outside.write_text("x", encoding="utf-8")
    (tmp_path / "blog" / "link.html").symlink_to(outside)
    assert store.resolve("blog", "link.html", published=False) is None
    with pytest.raises(SiteError, match="poza katalog"):
        store.write_text("blog", "link.html", "nadpisz")


def test_limits_on_size_and_file_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SiteStore(tmp_path, max_site_mb=1)
    store.create("maly", "Mały")
    with pytest.raises(SiteError, match="limit rozmiaru strony"):
        store.write_bytes("maly", "film.mp4", b"0" * (1024 * 1024))
    with pytest.raises(SiteError, match="2 MB"):
        store.write_text("maly", "duzy.txt", "x" * (2 * 1024 * 1024 + 1))
    monkeypatch.setattr("nexus_agent.creative.sites.MAX_FILE_BYTES", 10)
    with pytest.raises(SiteError, match="zbyt duży"):
        store.write_bytes("maly", "a.png", b"0" * 11)
    monkeypatch.setattr("nexus_agent.creative.sites.MAX_FILES", 1)
    with pytest.raises(SiteError, match="1 plików"):
        store.write_text("maly", "nowy.html", "x")
    store.write_text("maly", "index.html", "nowy")


def test_versions_restore_and_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = SiteStore(tmp_path)
    store.create("company", "Firma")
    store.write_text("company", "index.html", "wersja 1")
    first = store.snapshot("company", "  pierwsza  ")
    assert (
        first["id"] == "v0001" and first["note"] == "pierwsza" and first["files"] == 1
    )
    store.write_text("company", "index.html", "wersja 2")
    store.restore("company", "v0001")
    assert store.read_text("company", "index.html") == "wersja 1"
    versions = store.meta("company")["versions"]
    assert [item["id"] for item in versions] == ["v0001", "v0002"]
    assert versions[1]["note"] == "Przed przywróceniem v0001"
    with pytest.raises(SiteError, match="Nie ma wersji"):
        store.restore("company", "v0099")
    store.update_meta("company", versions=[*versions, {"id": "v0050"}])
    with pytest.raises(SiteError, match="nie są dostępne"):
        store.restore("company", "v0050")

    monkeypatch.setattr("nexus_agent.creative.sites.MAX_VERSIONS", 2)
    store.update_meta("company", versions=versions)
    store.snapshot("company")
    assert [item["id"] for item in store.meta("company")["versions"]] == [
        "v0002",
        "v0003",
    ]
    assert not (tmp_path / ".wersje" / "company" / "v0001").exists()


def test_publish_unpublish_and_request(tmp_path: Path) -> None:
    store = SiteStore(tmp_path)
    store.create("shop", "Sklep")
    assert (
        store.request_publish("shop", " proszę ")["publish_request"]["note"] == "proszę"
    )
    meta = store.publish("shop")
    assert meta["published_version"] == "v0001" and meta["publish_request"] is None
    store.write_text("shop", "index.html", "nowa treść")
    store.publish("shop")
    assert (tmp_path / ".opublikowane" / "shop" / "index.html").read_text(
        encoding="utf-8"
    ) == "nowa treść"
    assert [item["path"] for item in store.list_files("shop", published=True)] == [
        "index.html"
    ]
    assert store.resolve("shop", "", published=True) is not None
    after = store.unpublish("shop")
    assert (
        after["published_at"] is None
        and not (tmp_path / ".opublikowane" / "shop").exists()
    )
    store.delete_file("shop", "index.html")
    with pytest.raises(SiteError, match="index.html"):
        store.publish("shop")


def test_accounts_do_not_see_each_others_sites(tmp_path: Path) -> None:
    anna = SiteStore(tmp_path, owner=uuid.uuid4())
    piotr = SiteStore(tmp_path, owner=uuid.uuid4())
    anna.create("anna", "Anna")
    piotr.create("piotr", "Piotr")
    (tmp_path / ".meta" / "broken.json").write_text("{", encoding="utf-8")
    assert [site["address"] for site in anna.list_sites()] == ["anna"]
    assert {site["address"] for site in SiteStore(tmp_path).list_sites()} == {
        "anna",
        "piotr",
    }
    with pytest.raises(SiteError, match="nie istnieje"):
        piotr.write_text("anna", "index.html", "przejęcie")
    with pytest.raises(SiteError, match="nie istnieje"):
        piotr.delete_site("anna")
    anna.delete_site("anna")
    assert not anna.exists("anna") and not (tmp_path / "anna").exists()
    with pytest.raises(SiteError, match="nie istnieje"):
        anna.meta("anna")


def test_site_store_uses_settings(tmp_path: Path) -> None:
    owner = uuid.uuid4()
    store = site_store(SimpleNamespace(sites_dir=tmp_path, site_max_mb=5), owner)
    assert (
        store.root == tmp_path
        and store.max_site_bytes == 5 * 1024 * 1024
        and store.owner == owner
    )
    assert (
        site_store(SimpleNamespace(sites_dir=tmp_path)).max_site_bytes
        == 200 * 1024 * 1024
    )


def test_atomic_write_removes_temporary_file_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failing(_source: str, _target: Path) -> None:
        raise OSError("dysk pełny")

    monkeypatch.setattr(site_rules.os, "replace", failing)
    with pytest.raises(OSError, match="dysk"):
        site_rules._write_atomic(tmp_path / "a" / "file.txt", b"dane")
    assert list((tmp_path / "a").iterdir()) == []


def test_site_checks_report_remote_assets_fonts_canonical_and_script_paths(
    tmp_path: Path,
) -> None:
    (tmp_path / "index.html").write_text(
        """<link rel="stylesheet" href="https://fonts.googleapis.com/css?family=Inter">
        <link rel="canonical" href="https://szablon.example/strona">
        <link rel="preconnect">
        <meta property="og:url" content="https://szablon.example/">
        <script src="https://cdn.jsdelivr.net/npm/lib.js"></script>
        <img src="/lokalny.png">""",
        encoding="utf-8",
    )
    (tmp_path / "app.js").write_text(
        "location.href = '/login'; fetch(\"/api/dane\")", encoding="utf-8"
    )
    notes = site_checks(tmp_path)
    assert len(notes) == 4
    assert "2 odwołań" in notes[0] and "cdn.jsdelivr.net (1)" in notes[0]
    assert "serwerów Google" in notes[1]
    assert "szablon.example (2)" in notes[2]
    assert "2 adresów" in notes[3]
    clean = tmp_path / "clean"
    clean.mkdir()
    (clean / "index.html").write_text("<p>Bez zasobów z sieci</p>", encoding="utf-8")
    assert site_checks(clean) == []


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
