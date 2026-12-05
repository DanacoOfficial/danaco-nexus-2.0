# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/secrets_write.py
# Responsibility:   Implements secrets_write.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapis wartości sekretu: filtr znaków, katalog 0700 i plik 0600 zapisany atomowo."""

from __future__ import annotations

import os
import pwd
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

TRYB_PLIKU = 0o600
TRYB_KATALOGU = 0o700
ZNAKI_ZABRONIONE = '$`\\"'
ROZSZERZENIA_WIELOWIERSZOWE = (".pem", ".env", ".key")


class BladSekretu(ValueError):
    """Wartość, miejsce albo uprawnienia nie pozwalają zapisać albo sprawdzić sekretu."""

    exit_code = 2


class SecretValueError(BladSekretu):
    """Wartość niezgodna z filtrem znaków albo wzorcem manifestu składnika; nic nie zapisano."""

    exit_code = 4

def wielowierszowy(nazwa: str) -> bool:
    return nazwa.endswith(ROZSZERZENIA_WIELOWIERSZOWE)


def sprawdz_wartosc(nazwa: str, wartosc: str) -> str:
    """Wartość gotowa do zapisu; znaki `$`, `` ` ``, `\\` i `"` są odrzucane, bo powłoka i systemd
    rozwijają je w plikach środowiska."""
    if wielowierszowy(nazwa):
        tresc = wartosc.rstrip("\n") + "\n"
    else:
        tresc = wartosc.removesuffix("\n")
        if "\n" in tresc or "\r" in tresc:
            raise SecretValueError(f"{nazwa}: wartość musi mieć jeden wiersz")
    if not tresc.strip():
        raise SecretValueError(f"{nazwa}: wartość jest pusta")
    zabronione = sorted({znak for znak in tresc if znak in ZNAKI_ZABRONIONE})
    if zabronione:
        raise SecretValueError(f"{nazwa}: wartość zawiera zabronione znaki {' '.join(zabronione)}")
    if any(znak != "\n" and ord(znak) < 32 for znak in tresc):
        raise SecretValueError(f"{nazwa}: wartość zawiera znaki sterujące")
    if not wielowierszowy(nazwa) and any(znak.isspace() for znak in tresc):
        raise SecretValueError(f"{nazwa}: wartość zawiera spację")
    return tresc


@contextmanager
def umask_prywatna() -> Iterator[None]:
    poprzednia = os.umask(0o077)
    try:
        yield
    finally:
        os.umask(poprzednia)


def ustaw_wlasciciela(deskryptor: int, konto: str) -> None:
    """Zmienia właściciela otwartego pliku na konto i jego grupę główną; poza rootem tylko na siebie."""
    try:
        wpis = pwd.getpwnam(konto)
    except KeyError as blad:
        raise BladSekretu(f"konto {konto} nie istnieje") from blad
    if os.geteuid() != 0 and wpis.pw_uid != os.geteuid():
        raise BladSekretu(f"zmiana właściciela na {konto} wymaga uprawnień root")
    os.fchown(deskryptor, wpis.pw_uid, wpis.pw_gid)


def przygotuj_katalog(katalog: Path) -> None:
    """Zakłada `sekrety/` z prawami 0700; katalog środowiska musi już istnieć (tworzy go instalacja)."""
    if not katalog.parent.is_dir():
        raise BladSekretu(
            f"brak katalogu {katalog.parent}: najpierw zainstaluj środowisko składnika"
        )
    with umask_prywatna():
        katalog.mkdir(mode=TRYB_KATALOGU, exist_ok=True)
    os.chmod(katalog, TRYB_KATALOGU)


def zapisz_sekret(sciezka: Path, tresc: str, wlasciciel: str) -> None:
    """Zapis przez plik tymczasowy w tym samym katalogu: usługa nie przeczyta połowy pliku."""
    przygotuj_katalog(sciezka.parent)
    with umask_prywatna():
        deskryptor, tymczasowy = tempfile.mkstemp(dir=sciezka.parent, prefix=f".{sciezka.name}.")
    try:
        with os.fdopen(deskryptor, "w", encoding="utf-8", newline="") as plik:
            plik.write(tresc)
            plik.flush()
            os.fchmod(plik.fileno(), TRYB_PLIKU)
            ustaw_wlasciciela(plik.fileno(), wlasciciel)
            os.fsync(plik.fileno())
        os.replace(tymczasowy, sciezka)
    except BaseException:
        Path(tymczasowy).unlink(missing_ok=True)
        raise
    utrwal_katalog(sciezka.parent)


def utrwal_katalog(katalog: Path) -> None:
    deskryptor = os.open(katalog, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(deskryptor)
    finally:
        os.close(deskryptor)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
