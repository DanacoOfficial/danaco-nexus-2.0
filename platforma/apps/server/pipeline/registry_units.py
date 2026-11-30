# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostki systemd skrzynki przyjęć rejestru: ścieżka, usługa przyjęcia, timer zapasowy, sprzątanie."""

from __future__ import annotations

from pathlib import Path

from services.files import czytaj, zapisz_atomowo

from .registry_layout import PIPELINE_ACCOUNT, PROJECT_ROOT

UNITS_DIR = "systemd/system"
INTAKE_SERVICE = "danaco-nexus-2-releases-intake.service"
CLEANUP_SERVICE = "danaco-nexus-2-releases-intake-cleanup.service"
ENABLED_UNITS = (
    "danaco-nexus-2-releases-intake.path",
    "danaco-nexus-2-releases-intake.timer",
    "danaco-nexus-2-releases-intake-cleanup.timer",
)
RELEASES_DIR = PROJECT_ROOT / "environments" / "pipeline" / "wydania"
INBOX = RELEASES_DIR / "incoming"
INTAKE_COMMAND = "/usr/local/bin/nexus-releases"
WORK_MAX_AGE_MIN = 360
# Znak `$` w poleceniach jednostki zapisuje się jako `$$`, bo systemd rozwija zmienne sam.
INBOX_NOT_EMPTY_CONDITION = (
    'n=0; for p in "$$1"/*; do [ -d "$$p" ] || continue; '
    'echo "przyjęcie do przetworzenia: $${p##*/}"; n=1; done; [ $$n -eq 1 ]'
)
PAUSE_AFTER_FAILURE = '[ "$$SERVICE_RESULT" = success ] || sleep 5'


def render_path() -> str:
    return f"""\
[Unit]
Description=Nowe przyjęcie w skrzynce rejestru wydań Nexusa
RequiresMountsFor={RELEASES_DIR}

[Path]
DirectoryNotEmpty={INBOX / "ready"}
Unit={INTAKE_SERVICE}

[Install]
WantedBy=multi-user.target
"""


def render_intake_service() -> str:
    """Pusta skrzynka pomija uruchomienie; pauza po błędzie chroni ścieżkę przed limitem uruchomień."""
    return f"""\
[Unit]
Description=Przyjęcie artefaktów ze skrzynki rejestru wydań Nexusa
Documentation=file://{RELEASES_DIR}/incoming/README.md
RequiresMountsFor={RELEASES_DIR}
OnFailure=danaco-nexus-2-powiadom@%n.service

[Service]
Type=oneshot
User={PIPELINE_ACCOUNT}
Group={PIPELINE_ACCOUNT}
ExecCondition=/bin/sh -c '{INBOX_NOT_EMPTY_CONDITION}' sh {INBOX / "ready"}
ExecStart={INTAKE_COMMAND} accept --all
ExecStopPost=/bin/sh -c '{PAUSE_AFTER_FAILURE}'
TimeoutStartSec=30min
MemoryHigh=2G
MemoryMax=4G
TasksMax=512
PrivateTmp=yes
ProtectHome=yes
"""


def render_intake_timer() -> str:
    return f"""\
[Unit]
Description=Zapasowe przyjęcie artefaktów ze skrzynki rejestru wydań Nexusa

[Timer]
OnCalendar=*:0/15
Unit={INTAKE_SERVICE}

[Install]
WantedBy=timers.target
"""


def render_cleanup_service() -> str:
    """Konto root, bo kosz serwera jest zapisywalny tylko dla grupy admin."""
    work = INBOX / "work"
    return f"""\
[Unit]
Description=Sprzątanie przesyłek porzuconych w katalogu work skrzynki rejestru wydań Nexusa
RequiresMountsFor={RELEASES_DIR} /danaco-nexus
OnFailure=danaco-nexus-2-powiadom@%n.service

[Service]
Type=oneshot
ExecStart=/usr/bin/find {work} -mindepth 1 -maxdepth 1 -mmin +{WORK_MAX_AGE_MIN} -exec /danaco-nexus/danaco-programs/bin/rm -rf -- {{}} +
ProtectSystem=strict
ReadWritePaths={work} /danaco-nexus/danaco-trash
ProtectHome=yes
PrivateTmp=yes
NoNewPrivileges=yes
"""


def render_cleanup_timer() -> str:
    return f"""\
[Unit]
Description=Co godzinę sprzątanie katalogu work skrzynki rejestru wydań Nexusa

[Timer]
OnCalendar=hourly
Persistent=true
Unit={CLEANUP_SERVICE}

[Install]
WantedBy=timers.target
"""


def units() -> dict[str, str]:
    return {
        "danaco-nexus-2-releases-intake.path": render_path(),
        INTAKE_SERVICE: render_intake_service(),
        "danaco-nexus-2-releases-intake.timer": render_intake_timer(),
        CLEANUP_SERVICE: render_cleanup_service(),
        "danaco-nexus-2-releases-intake-cleanup.timer": render_cleanup_timer(),
    }


def install(etc_dir: Path) -> list[Path]:
    """Zapisuje jednostki (0644); zwraca zmienione pliki."""
    changed = []
    for name, content in units().items():
        target = etc_dir / UNITS_DIR / name
        if target.exists() and czytaj(target) == content:
            continue
        zapisz_atomowo(target, content, 0o644)
        changed.append(target)
    return changed
