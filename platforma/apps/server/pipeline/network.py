# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Sieć runnerów: tabela nftables odrzucająca porty usług na pętli zwrotnej i jednostka ją ładująca."""

from __future__ import annotations

from pathlib import Path

from services.files import czytaj, zapisz_atomowo

PLIK_NFT = "nftables.d/danaco-nexus-runners.nft"
PLIK_JEDNOSTKI = "systemd/system/danaco-nexus-2-runners-nft.service"
TABELA = "danaco_nexus_runners"
# Bazy i Valkey (5433, 5434, 5436, 6335-6356), usługi (8000-8999, 9180, 9200-13999); rejestr pakietów
# 4873 i 4874 pozostaje otwarty, bo runner z niego instaluje zależności.
PORTY_ZABLOKOWANE = "5433, 5434, 5436, 6335-6356, 8000-8999, 9180, 9200-13999"


def renderuj_nft(runnery: tuple[str, ...]) -> str:
    """Tabela własna, wczytywana bez `flush ruleset`: reguły ufw i innych tabel zostają."""
    konta = ", ".join(f'"{nazwa}"' for nazwa in runnery)
    return f"""\
# Odcięcie runnerów od usług Nexusa. Plik z apps/server/pipeline/network.py (nie edytować ręcznie).
# Kolejne trzy wiersze tworzą i czyszczą wyłącznie tę tabelę, więc ponowne wczytanie jest bezpieczne.
table inet {TABELA}
delete table inet {TABELA}
table inet {TABELA} {{
    chain output {{
        type filter hook output priority filter; policy accept;
        meta skuid {{ {konta} }} ip daddr 127.0.0.0/8 tcp dport {{ {PORTY_ZABLOKOWANE} }} reject with tcp reset
        meta skuid {{ {konta} }} ip6 daddr ::1 tcp dport {{ {PORTY_ZABLOKOWANE} }} reject with tcp reset
    }}
}}
"""


def renderuj_jednostke(katalog_etc: Path) -> str:
    plik = katalog_etc / PLIK_NFT
    return f"""\
[Unit]
Description=Tabela nftables odcinająca runnery Nexusa od usług
After=network-pre.target
Before=network.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/sbin/nft --file {plik}
ExecStop=/usr/sbin/nft delete table inet {TABELA}

[Install]
WantedBy=multi-user.target
"""


def zainstaluj(runnery: tuple[str, ...], katalog_etc: Path) -> list[Path]:
    """Zapisuje tabelę i jednostkę (0644); zwraca zmienione pliki."""
    zmienione = []
    pliki = (
        (PLIK_NFT, renderuj_nft(runnery)),
        (PLIK_JEDNOSTKI, renderuj_jednostke(katalog_etc)),
    )
    for wzgledna, tresc in pliki:
        cel = katalog_etc / wzgledna
        if cel.exists() and czytaj(cel) == tresc:
            continue
        zapisz_atomowo(cel, tresc, 0o644)
        zmienione.append(cel)
    return zmienione
