# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/tools/test_icons.py
# Responsibility:   Implements test_icons.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Narzędzie ``icon_find``: wyszukiwanie w indeksie Iconify, aliasy, SVG, zapis do strony i podgląd."""

from __future__ import annotations

import json
import threading
import uuid
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from nexus_agent.config import Settings
from nexus_agent.creative.sites import site_store
from nexus_agent.tools import icons
from nexus_agent.tools.base import ToolContext, ToolError
from nexus_agent.tools.icons import IconInput, icon_find

OWNER = uuid.uuid4()
BODY = '<path d="M0 0h24v24H0z"/>'


@pytest.fixture
def catalog(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    sets = tmp_path / "json"
    sets.mkdir()
    (sets / "lucide.json").write_text(
        json.dumps(
            {
                "icons": {
                    "mail": {"body": BODY},
                    "mail-open": {"body": BODY, "width": 32},
                },
                "aliases": {
                    "envelope": {"parent": "mail"},
                    "loop": {"parent": "loop"},
                    "lost": {"parent": "none"},
                },
            }
        ),
        encoding="utf-8",
    )
    (sets / "random.json").write_text(
        json.dumps({"icons": {"mail": {"body": BODY}}, "height": 16}), encoding="utf-8"
    )
    index = tmp_path / "index.tsv"
    index.write_text(
        "random:mail\temail letter\nlucide:mail-open\temail letter open\nlucide:mail\temail letter\nlucide:envelope\temail\nlucide:loop\temail\nlucide:lost\temail\n\nBad:Name\temail\nmissing:phone\tphone",
        encoding="utf-8",
    )
    monkeypatch.setattr(icons, "ICONS_INDEX", index)
    monkeypatch.setattr(icons, "ICONS_JSON", sets)
    monkeypatch.setattr(icons.shutil, "which", lambda _name: None)
    return sets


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


def test_search_prefers_exact_name_and_first_choice_sets(
    catalog: Path, ctx: ToolContext
) -> None:
    assert icons._icon_matched("mail", "", 5) == [
        "lucide:mail",
        "random:mail",
        "lucide:mail-open",
        "lucide:loop",
        "lucide:lost",
        "lucide:envelope",
        "Bad:Name",
    ]
    assert icons._icon_matched("mail", "", 1) == [
        "lucide:mail",
        "random:mail",
        "lucide:mail-open",
        "lucide:loop",
    ]
    assert icons._icon_matched("Mail open", "LUCIDE", 5) == ["lucide:mail-open"]
    result = icon_find(
        ctx, IconInput(query="mail", limit=2, color="#ff0000", size_px=24)
    )
    assert [icon["nazwa"] for icon in result.data["ikony"]] == [
        "lucide:mail",
        "random:mail",
    ]
    assert result.data["ikony"][0]["svg"] == (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" '
        f'style="color:#ff0000">{BODY}</svg>'
    )
    assert 'viewBox="0 0 24 16"' in result.data["ikony"][1]["svg"]
    assert result.images == [] and result.data["zapisane_pliki"] == []


def test_aliases_resolve_and_broken_ones_are_skipped(
    catalog: Path, ctx: ToolContext
) -> None:
    data = json.loads((catalog / "lucide.json").read_text(encoding="utf-8"))
    assert icons._icon_drawing(data, "envelope") == (BODY, 24, 24)
    assert icons._icon_drawing(data, "loop") is None
    assert icons._icon_drawing(data, "lost") is None
    result = icon_find(ctx, IconInput(query="email", icon_set="lucide", limit=10))
    assert [icon["nazwa"] for icon in result.data["ikony"]] == [
        "lucide:mail",
        "lucide:envelope",
        "lucide:mail-open",
    ]
    assert (
        "style=" not in result.data["ikony"][0]["svg"]
        and "width=" not in result.data["ikony"][0]["svg"]
    )


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"query": "mail", "color": "red;x"}, "barwa"),
        ({"query": "--"}, "Podaj"),
        ({"query": "zebra"}, "Nie znalazłem"),
        ({"query": "phone"}, "nie jest dostępny"),
    ],
)
def test_errors(
    catalog: Path, ctx: ToolContext, arguments: dict[str, Any], message: str
) -> None:
    with pytest.raises(ToolError, match=message):
        icon_find(ctx, IconInput(**arguments))


def test_missing_catalog_and_bad_set_names(
    catalog: Path, ctx: ToolContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ToolError, match="Niepoprawna nazwa"):
        icons._icons_set("../etc")
    monkeypatch.setattr(icons, "ICONS_INDEX", catalog / "none.tsv")
    with pytest.raises(ToolError, match="nie jest dostępny"):
        icon_find(ctx, IconInput(query="mail"))


def test_icons_saved_to_site(catalog: Path, ctx: ToolContext) -> None:
    store = site_store(ctx.settings, OWNER)
    store.create("shop", "Sklep")
    result = icon_find(ctx, IconInput(query="mail", limit=1, to_site="shop"))
    assert result.data["zapisane_pliki"] == ["img/ikony/lucide-mail.svg"]
    assert "zapisane w stronie shop" in result.summary
    with pytest.raises(ToolError):
        icon_find(
            ctx, IconInput(query="mail", limit=1, to_site="shop", directory="../x")
        )
    with pytest.raises(ToolError):
        icon_find(ctx, IconInput(query="mail", limit=1, to_site="none"))


def test_preview_sheet(
    catalog: Path, ctx: ToolContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(icons.shutil, "which", lambda _name: "/usr/bin/inkscape")
    commands: list[list[str]] = []

    def render(_self: ToolContext, command: list[str], **_options: Any) -> None:
        commands.append(command)
        target = Path(command[-1].split("=", 1)[1])
        Image.new("RGB", (192, 96), "white").save(target)

    monkeypatch.setattr(ToolContext, "run_command", render)
    result = icon_find(ctx, IconInput(query="mail", limit=2))
    assert len(result.images) == 1 and commands[0][0] == "inkscape"
    sheet = Path(commands[0][1]).read_text(encoding="utf-8")
    assert 'width="192"' in sheet and sheet.count("scale(") == 2

    def failing(_self: ToolContext, command: list[str], **_options: Any) -> None:
        raise ToolError("inkscape")

    monkeypatch.setattr(ToolContext, "run_command", failing)
    assert icon_find(ctx, IconInput(query="mail", limit=1)).images == []
    monkeypatch.setattr(ToolContext, "run_command", lambda *_args, **_kw: None)
    Path(commands[0][-1].split("=", 1)[1]).unlink()
    assert icon_find(ctx, IconInput(query="mail", limit=1)).images == []


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
