import json
from functools import cache
from pathlib import Path

from referencing import Registry, Resource

KORZEN = Path(__file__).resolve().parents[2]
KONTRAKTY = KORZEN / "contracts"
ZDARZENIA = KONTRAKTY / "zdarzenia"


def wczytaj(sciezka: Path):
    return json.loads(sciezka.read_text(encoding="utf-8"))


@cache
def schematy_zdarzen() -> dict[str, dict]:
    return {
        plik.name.removesuffix(".v1.json"): wczytaj(plik)
        for plik in sorted(ZDARZENIA.glob("*.v1.json"))
    }


@cache
def rejestr_schematow() -> Registry:
    rejestr = Registry()
    for plik in ZDARZENIA.glob("*.json"):
        schemat = wczytaj(plik)
        if "$id" in schemat:
            rejestr = rejestr.with_resource(schemat["$id"], Resource.from_contents(schemat))
    return rejestr
