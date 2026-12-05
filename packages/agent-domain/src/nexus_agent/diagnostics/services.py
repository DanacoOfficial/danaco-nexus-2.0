# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/diagnostics/services.py
# Responsibility:   Implements services.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Kontrole usług pomocniczych: baza, kolejka, Redis, Qdrant, Tika, transkrypcja."""

from __future__ import annotations

import tempfile
from datetime import timedelta
from pathlib import Path

import httpx
from sqlalchemy import func, select, text

from nexus_agent.config import Settings
from nexus_agent.db import Database, Run, utcnow
from nexus_agent.diagnostics.check import Check, run_program

#: Po tylu minutach w kolejce, przy wolnych miejscach, zadanie czeka już nie na miejsce, tylko na
#: proces roboczy, którego nie ma: podjęcie zadania trwa ułamek sekundy.
QUEUE_ALARM_MIN = 5


def check_data_dir(settings: Settings) -> Check:
    """Funkcja sprawdza katalog danych z prawem zapisu."""
    try:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=settings.data_dir):
            pass
        return Check("katalog danych", True, str(settings.data_dir))
    except OSError as error:
        return Check("katalog danych", False, f"{settings.data_dir}: {error}")


async def check_database(settings: Settings, connection_only: bool = False) -> Check:
    """Funkcja sprawdza połączenie z bazą i schemat.

    ``connection_only`` pyta bazę o ``SELECT 1``: uzgadnianie schematu to DDL pod blokadą doradczą,
    a nie coś, co ma się dziać co kilkanaście minut.
    """
    database = Database(settings.database_url)
    try:
        if connection_only:
            async with database.engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        else:
            await database.create_schema()
        return Check("baza danych", True, settings.database_url.split("@")[-1])
    except Exception as error:  # noqa: BLE001 - wynik diagnostyki
        return Check("baza danych", False, f"{error.__class__.__name__}: {error}"[:300])
    finally:
        await database.close()


async def check_queue(settings: Settings) -> Check:
    """Czy ktokolwiek odbiera zadania z kolejki.

    Instalacja bez procesu roboczego dla tej bazy przyjmuje zadania i nigdy ich nie wykonuje;
    widać to wyłącznie po zaległości w stanie ``queued``.
    """
    database = Database(settings.database_url)
    threshold = utcnow() - timedelta(minutes=QUEUE_ALARM_MIN)
    # Przebieg wznowiony po restarcie wraca do kolejki z chwilą powrotu w `heartbeat_at`.
    queued_since = func.coalesce(Run.heartbeat_at, Run.created_at)
    waiting = (Run.status == "queued", queued_since < threshold)
    try:
        async with database.session() as session:
            overdue = await session.scalar(select(func.count()).select_from(Run).where(*waiting))
            oldest = await session.scalar(select(func.min(queued_since)).where(*waiting))
            running = await session.scalar(
                select(func.count()).select_from(Run).where(Run.status == "running")
            )
    except Exception as error:  # noqa: BLE001 - wynik diagnostyki
        return Check("kolejka zadań", False, f"{error.__class__.__name__}: {error}"[:300])
    finally:
        await database.close()
    if not overdue:
        return Check("kolejka zadań", True, "brak zaległości")
    if (running or 0) >= settings.worker_concurrency:
        detail = (
            f"{overdue} zadań czeka na wolne miejsce (zajęte: "
            f"{running}/{settings.worker_concurrency})"
        )
        return Check("kolejka zadań", True, detail)
    minutes = int(((utcnow() - oldest) if oldest else timedelta()).total_seconds() // 60)
    detail = f"{overdue} zadań czeka ponad {QUEUE_ALARM_MIN} min (najstarsze: {minutes} min)"
    return Check("kolejka zadań", False, f"{detail} — sprawdź proces roboczy tej bazy")


def check_redis(settings: Settings) -> Check:
    """Funkcja sprawdza Redis (Valkey) — powiadomienia o zdarzeniach zadań."""
    if not settings.redis_url:
        return Check("redis", True, "wyłączony (strumienie odpytują bazę)")
    import redis

    try:
        client = redis.from_url(settings.redis_url, socket_timeout=5, socket_connect_timeout=2)
        info = client.info("server")
        client.close()
    except redis.RedisError as error:
        return Check("redis", False, f"{error.__class__.__name__}: {error}"[:300])
    name = "Valkey" if info.get("valkey_version") else "Redis"
    return Check("redis", True, f"{name} {info.get('valkey_version') or info.get('redis_version')}")


def check_http(name: str, url: str) -> Check:
    """Funkcja sprawdza dostępność usługi HTTP."""
    try:
        response = httpx.get(url, timeout=10)
        return Check(name, response.status_code < 500, f"{url} → HTTP {response.status_code}")
    except httpx.HTTPError as error:
        return Check(name, False, f"{url}: {error.__class__.__name__}")


def check_qdrant(settings: Settings) -> Check:
    """Czy agent ma dostęp do Qdranta; pyta o ``/collections``, bo ``/readyz`` działa bez klucza."""
    headers: dict[str, str] = {}
    if settings.qdrant_api_key_file is not None:
        key = settings.qdrant_api_key
        if not key:
            return Check(
                "qdrant", False, f"brak klucza API: plik {settings.qdrant_api_key_file} nieczytelny"
            )
        headers = {"api-key": key}
    url = f"{settings.qdrant_url}/collections"
    try:
        response = httpx.get(url, headers=headers, timeout=10)
    except httpx.HTTPError as error:
        return Check("qdrant", False, f"{url}: {error.__class__.__name__}")
    if response.status_code == 401 and not headers:
        return Check(
            "qdrant", False, f"{url} → HTTP 401: Qdrant wymaga klucza API, a plik klucza jest pusty"
        )
    mode = "z kluczem API" if headers else "bez klucza API"
    return Check(
        "qdrant", response.status_code == 200, f"{url} {mode} → HTTP {response.status_code}"
    )


def check_tika_app(settings: Settings) -> Check:
    """Funkcja sprawdza Apache Tika w trybie wsadowym (tika-app)."""
    if not settings.tika_app_jar.is_file():
        return Check("tika", False, f"brak {settings.tika_app_jar}")
    completed = run_program(
        [settings.java_bin, "-jar", str(settings.tika_app_jar), "--version"], timeout=120
    )
    version = completed.stdout.strip().splitlines()[-1] if completed.stdout.strip() else ""
    return Check("tika", completed.returncode == 0, version or completed.stderr.strip()[-300:])


def check_whisper(settings: Settings) -> Check:
    """Transkrypcja mowy: interpreter z faster-whisper i model."""
    if not Path(settings.whisper_python).is_file():
        return Check("transkrypcja", False, f"brak {settings.whisper_python}")
    if not (settings.whisper_model_dir / "model.bin").is_file():
        return Check("transkrypcja", False, f"brak modelu w {settings.whisper_model_dir}")
    completed = run_program(
        [settings.whisper_python, "-c", "import faster_whisper; print(faster_whisper.__version__)"]
    )
    version = completed.stdout.strip()
    detail = f"faster-whisper {version}" if version else completed.stderr[-300:]
    return Check("transkrypcja", bool(version), detail)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
