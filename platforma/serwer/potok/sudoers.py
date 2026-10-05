"""Plik `/etc/sudoers.d/danaco-nexus-potok`: konto potoku z czterema poleceniami roota."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from uslugi.pliki import czytaj, zapisz_atomowo

from ..bledy import BladInstalacji

PLIK_SUDOERS = "sudoers.d/danaco-nexus-potok"
KONTO_POTOKU = "nexus-potok"
POLECENIA = (
    "/usr/local/sbin/danaco-nexus-rejestr-utrwal",
    "/usr/local/sbin/danaco-nexus-rejestr-usun",
    "/usr/local/bin/nexus-platform uslugi przelacz *",
    "/usr/local/bin/nexus-platform uslugi migruj *",
)
POLECENIA_POTOKU = "POLECENIA_POTOKU"


def renderuj_sudoers() -> str:
    """Jedyne uprawnienia roota konta potoku; argumenty sprawdzają same polecenia."""
    wiersze = [
        "# Uprawnienia konta potoku Nexusa. Plik z serwer/potok/sudoers.py (nie edytować ręcznie).",
        "# Argumenty każdego polecenia waliduje samo polecenie przed działaniem.",
        f"Cmnd_Alias {POLECENIA_POTOKU} = \\",
        ",\\\n".join(f"    {polecenie}" for polecenie in POLECENIA),
        f"Defaults!{POLECENIA_POTOKU} env_reset, !setenv",
        f"{KONTO_POTOKU} ALL=(root) NOPASSWD: {POLECENIA_POTOKU}",
    ]
    return "\n".join(wiersze) + "\n"


def sprawdz_skladnie(tresc: str) -> None:
    """`visudo -cf` na kopii roboczej; błąd składni przerywa przed zapisem do /etc."""
    with tempfile.TemporaryDirectory() as katalog:
        plik = Path(katalog) / "danaco-nexus-potok"
        plik.write_text(tresc, encoding="utf-8")
        wynik = subprocess.run(  # noqa: S603
            ["/usr/sbin/visudo", "-cf", str(plik)], capture_output=True, text=True, check=False
        )
    if wynik.returncode != 0:
        raise BladInstalacji(
            f"sudoers: składnia odrzucona przez visudo: {wynik.stdout}{wynik.stderr}"
        )


def zainstaluj(katalog_etc: Path) -> bool:
    """Zapisuje plik 0440 po sprawdzeniu składni; False, gdy treść już stoi."""
    tresc = renderuj_sudoers()
    cel = katalog_etc / PLIK_SUDOERS
    if cel.exists() and czytaj(cel) == tresc:
        return False
    sprawdz_skladnie(tresc)
    zapisz_atomowo(cel, tresc, 0o440)
    return True
