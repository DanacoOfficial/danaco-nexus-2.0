# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/test_spoken_text.py
# Responsibility:   Implements test_spoken_text.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from nexus_audio_api.engines.spoken_text import spoken_text


@pytest.mark.parametrize(
    "markdown, expected",
    [
        ("**Ważne** zmiany", "Ważne zmiany"),
        ("__podkreślone__ słowo", "podkreślone słowo"),
        ("To jest `kod` w zdaniu", "To jest kod w zdaniu"),
        ("## Nagłówek\nTreść", "Nagłówek Treść"),
        ("[Nexus](https://danaco-nexus.pl/start) działa", "Nexus działa"),
        ("Wejdź na https://danaco-nexus.pl/cennik teraz", "Wejdź na link teraz"),
        ("Tabela | kolumna | wartość", "Tabela kolumna wartość"),
        ("Termin – jutro — rano", "Termin , jutro , rano"),
        ("  wiele \n\n  spacji\t tutaj  ", "wiele spacji tutaj"),
    ],
)
def test_removes_markers_and_addresses(markdown: str, expected: str) -> None:
    assert spoken_text(markdown) == expected


def test_lists_are_read_without_bullets() -> None:
    text = "Lista zakupów:\n- chleb\n* masło\n+ ser\n1. pierwszy\n2. drugi"
    assert spoken_text(text) == "Lista zakupów: chleb masło ser pierwszy drugi"


def test_fenced_code_marker_removed() -> None:
    assert spoken_text("```python\nprint(1)\n```") == "python print(1)"


def test_empty_and_blank_text() -> None:
    assert spoken_text("") == ""
    assert spoken_text(" \n\t ") == ""

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
