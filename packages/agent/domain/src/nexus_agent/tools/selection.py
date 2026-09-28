"""Prośba do człowieka o zaznaczenie obiektu na zdjęciu albo filmie (``ask_user_selection``).

To nie gotowiec: narzędzie niczego nie wycina. Pokazuje w oknie rozmowy obraz albo pierwszą
klatkę filmu, czeka, aż człowiek kliknie obiekt (i obszary do pominięcia) albo narysuje
ramkę, i oddaje agentowi współrzędne w pikselach oryginału. Maskę liczy potem sam agent
programem ``sam3`` przez ``run_program`` (decyzja właściciela z 28 września 2026).
"""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess

from PIL import Image
from pydantic import Field

from nexus import zaznaczenia
from nexus.sciezki_programow import sciezka_programu
from nexus.tools.base import ToolContext, ToolError, ToolInput, ToolResult, registry
from nexus.tools.common import file_kind
from nexus.tools.programy import _nazwa_wejscia

#: Formaty, które pokaże przeglądarka i które przyjmuje sam3.
OBRAZY = {".jpg", ".jpeg", ".png"}
FILMY = {".mp4", ".webm", ".mov", ".m4v"}
MODEL_SAM3 = "/danaco/programy/modele/wideo/sam3/edgetam_f16.ggml"
WATKI_SAM3 = 8


class ZaznaczenieInput(ToolInput):
    file_id: str = Field(description="Zdjęcie (JPG, PNG) albo film (MP4, WEBM, MOV) z rozmowy.")
    pytanie: str = Field(
        "Kliknij, co wyciąć. Prawy przycisk albo „Pomiń” oznacza obszar do pominięcia; możesz też "
        "narysować ramkę.",
        max_length=300,
        description="Krótka prośba widoczna nad obrazem, np. „Kliknij osobę, którą zostawiamy”.",
    )
    limit_s: int = Field(
        zaznaczenia.DOMYSLNY_CZAS_S, ge=30, le=1800, description="Jak długo czekać na kliknięcia."
    )


def _wymiary_filmu(sciezka: str) -> tuple[int, int]:
    program = shutil.which("ffprobe") or str(sciezka_programu("ffmpeg", "ffprobe"))
    wynik = subprocess.run(
        [
            program,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "json",
            sciezka,
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    try:
        strumien = json.loads(wynik.stdout)["streams"][0]
        return int(strumien["width"]), int(strumien["height"])
    except (ValueError, KeyError, IndexError) as blad:
        raise ToolError("Nie udało się odczytać wymiarów filmu.") from blad


def _polecenie_sam3(nazwa: str, film: bool, dane: dict) -> str:
    # Ta sama nazwa, pod którą run_program kładzie plik w katalogu roboczym.
    wejscie = shlex.quote(_nazwa_wejscia(nazwa))
    czesci = ["sam3", "--model", MODEL_SAM3, "--video" if film else "--image", wejscie]
    czesci += [f"--point {x},{y}" for x, y in dane.get("punkty") or []]
    czesci += [f"--neg {x},{y}" for x, y in dane.get("pominiete") or []]
    if dane.get("ramka"):
        czesci.append("--box " + ",".join(str(v) for v in dane["ramka"]))
    czesci += [
        "--out",
        "maska",
        "--overlay",
        "podglad.mp4" if film else "podglad.png",
        "--threads",
        str(WATKI_SAM3),
    ]
    if film:
        czesci += ["--frames", "12"]
    return " ".join(czesci)


@registry.register(
    "ask_user_selection",
    """Prosi użytkownika, żeby sam zaznaczył obiekt myszką na zdjęciu albo pierwszej klatce filmu:
kliknięcia w obiekt, obszary do pominięcia i ramka. Czeka na odpowiedź i oddaje współrzędne
w pikselach oryginału oraz gotowe polecenie sam3 do run_program. Używaj zawsze, gdy trzeba
wskazać, co wyciąć, rozmyć, przebarwić albo zostawić — nie zgaduj obiektu sam. Po masce
pokaż podgląd i zapytaj, czy pasuje; poprawki to kolejne wywołanie na podglądzie.""",
    ZaznaczenieInput,
)
def ask_user_selection(ctx: ToolContext, args: ZaznaczenieInput) -> ToolResult:
    plik = ctx.file(args.file_id)
    rozszerzenie = plik.path.suffix.lower()
    film = rozszerzenie in FILMY or file_kind(plik) == "video"
    if film and rozszerzenie not in FILMY:
        raise ToolError("Ten film trzeba najpierw zapisać jako MP4 (ffmpeg przez run_program).")
    if not film and rozszerzenie not in OBRAZY:
        raise ToolError(
            "Zaznaczać da się na JPG i PNG — zamień zdjęcie na PNG (magick przez run_program) "
            "i podaj file_id wyniku."
        )
    if film:
        szerokosc, wysokosc = _wymiary_filmu(str(plik.path))
    else:
        with Image.open(plik.path) as obraz:
            szerokosc, wysokosc = obraz.size
    prosba = zaznaczenia.utworz(
        ctx.settings.data_dir,
        wlasciciel=str(ctx.owner_id),
        run_id=str(ctx.run_id),
        file_id=str(plik.id),
        szerokosc=szerokosc,
        wysokosc=wysokosc,
        rodzaj="film" if film else "zdjecie",
    )
    pokazane = ctx.zglos(
        "zaznaczenie",
        {
            "id": prosba["id"],
            "plik": {"id": str(plik.id), "name": plik.name, "mime": plik.mime, "size": plik.size},
            "szerokosc": szerokosc,
            "wysokosc": wysokosc,
            "rodzaj": prosba["rodzaj"],
            "pytanie": args.pytanie,
        },
    )
    if not pokazane:
        raise ToolError("Zaznaczanie myszką działa tylko w oknie rozmowy.")
    ctx.progress("Czekam, aż zaznaczysz obiekt…")
    dane = zaznaczenia.czekaj(ctx.settings.data_dir, prosba["id"], ctx.cancel.is_set, args.limit_s)
    ctx.check_cancelled()
    if dane is None:
        raise ToolError(
            f"Użytkownik nie zaznaczył obiektu w ciągu {args.limit_s} s. "
            "Zapytaj, czy chce wrócić do zaznaczania."
        )
    if dane.get("anulowano"):
        return ToolResult({"anulowano": True}, "Użytkownik zrezygnował z zaznaczania.")
    wynik = {
        "plik": plik.name,
        "szerokosc": szerokosc,
        "wysokosc": wysokosc,
        "punkty": dane.get("punkty") or [],
        "pominiete": dane.get("pominiete") or [],
        "ramka": dane.get("ramka"),
        "sam3": _polecenie_sam3(plik.name, film, dane),
        "dalej": "Uruchom sam3 przez run_program (zwroc: podgląd i maska), pokaż użytkownikowi "
        "nakładkę i zakończ odpowiedź pytaniem, czy maska pasuje. Obrazu nie zmieniaj przed "
        "potwierdzeniem.",
    }
    opis = f"Zaznaczenie: punkty {len(wynik['punkty'])}, pominięte {len(wynik['pominiete'])}" + (
        ", ramka" if wynik["ramka"] else ""
    )
    return ToolResult(wynik, opis)


__all__ = ["ask_user_selection"]
