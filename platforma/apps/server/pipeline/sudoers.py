# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Plik `/etc/sudoers.d/danaco-nexus-pipeline`: konto potoku z czterema poleceniami roota."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from services.files import czytaj, zapisz_atomowo

from ..errors import BladInstalacji

PLIK_SUDOERS = "sudoers.d/danaco-nexus-pipeline"
KONTO_POTOKU = "danaco-nexus-pipeline"
POLECENIA = (
    "/usr/local/sbin/danaco-nexus-releases-seal",
    "/usr/local/sbin/danaco-nexus-releases-remove",
    "/usr/local/bin/nexus-platform services switch *",
    "/usr/local/bin/nexus-platform services migrate *",
)
POLECENIA_POTOKU = "POLECENIA_POTOKU"


def renderuj_sudoers() -> str:
    """Jedyne uprawnienia roota konta potoku; argumenty sprawdzają same polecenia."""
    wiersze = [
        "# Uprawnienia konta potoku Nexusa. Plik z apps/server/pipeline/sudoers.py (nie edytować ręcznie).",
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
        plik = Path(katalog) / "danaco-nexus-pipeline"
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
