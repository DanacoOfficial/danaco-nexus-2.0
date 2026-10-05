"""Klucz prywatny klienta usługi ES256 (`private_key_jwt`): generowanie bez wypisywania wartości."""

from __future__ import annotations

import shutil
import subprocess

from .secrets_write import BladSekretu

_PARAMETRY_KLUCZA = ("-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256")


def _openssl() -> str:
    sciezka = shutil.which("openssl")
    if sciezka is None:
        raise BladSekretu("brak programu openssl")
    return sciezka


def _uruchom(argumenty: list[str], wejscie: str | None = None) -> str:
    wynik = subprocess.run(  # noqa: S603 - program i argumenty są stałe, wejście idzie przez stdin
        [_openssl(), *argumenty], input=wejscie, capture_output=True, text=True, check=False
    )
    if wynik.returncode != 0:
        raise BladSekretu("openssl nie wygenerował klucza")
    return wynik.stdout


def generuj_klucz_es256() -> tuple[str, str]:
    """Para (klucz prywatny PEM, klucz publiczny PEM); prywatny trafia tylko do pliku sekretu."""
    prywatny = _uruchom(["genpkey", *_PARAMETRY_KLUCZA])
    publiczny = _uruchom(["pkey", "-pubout"], prywatny)
    return prywatny, publiczny
