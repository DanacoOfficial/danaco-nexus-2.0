# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/e2e/agent/sandbox_isolation.py
# Responsibility:   Implements sandbox_isolation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Test dymny izolacji kont na produkcji: dwa tymczasowe konta, A tworzy, B nie widzi; oba usuwane.

Do tego piaskownica terminala modułu Kod (KR-2): polecenie konta A nie dosięga usług na pętli
zwrotnej serwera (API, Qdrant, chmura), adresów samego serwera ani portów spoza listy pośrednika.

Użycie: python dym-izolacji.py [--api https://danaco-nexus.pl] [--adres-serwera 5.39.69.152]
"""

import argparse
import asyncio
import io
import secrets
import sys

import httpx

API = "https://danaco-nexus.pl"
#: Publiczny adres serwera, na którym działa sprawdzana instalacja (ns341156).
SERVER_ADDRESS = "5.39.69.152"
H = {"X-Nexus-Request": "1"}
#: Stała wymienia porty usług serwera na pętli zwrotnej: API Nexusa, Qdrant, serwer chmury.
SERVER_SERVICES = (8930, 6335, 8940)
CODE_PROJECT = "dym-izolacji-siec"
#: Wyjście gita, gdy połączenie w ogóle nie powstało (pusta przestrzeń sieciowa piaskownicy).
MISSING_CONNECTION = ("Failed to connect", "Could not connect", "Couldn't connect")


async def account(name: str) -> tuple[httpx.AsyncClient, httpx.AsyncClient, str, str]:
    email = f"dym-{name}-{secrets.token_hex(3)}@example.com"
    phrase = "Dym-Izolacji-" + secrets.token_hex(6)
    portal = httpx.AsyncClient(base_url=API, timeout=120)
    r = await portal.post(
        "/api/portal/konto/rejestracja",
        json={"email": email, "password": phrase, "name": name},
        headers=H,
    )
    assert r.status_code == 201, r.text
    window = httpx.AsyncClient(base_url=API, timeout=120)
    r = await window.post(
        "/api/auth/login", json={"username": email, "password": phrase}, headers=H
    )
    assert r.status_code == 200, r.text
    return portal, window, email, phrase


async def code_sandbox(client: httpx.AsyncClient, server_address: str) -> list[tuple[str, bool]]:
    """Test sprawdza terminal modułu Kod konta A: sieć piaskownicy działa tylko przez pośrednika,
    bez usług serwera."""
    results: list[tuple[str, bool]] = []
    r = await client.post("/api/kod/projekty", json={"name": CODE_PROJECT}, headers=H)
    if r.status_code != 201:
        return [(f"terminal Kod: projekt nie powstał ({r.status_code}: {r.text[:200]})", False)]
    path = f"/api/kod/projekty/{CODE_PROJECT}/polecenie"

    async def command(content: str) -> httpx.Response:
        return await client.post(path, json={"polecenie": content}, headers=H)

    try:
        r = await command("bash -c 'exec 3<>/dev/tcp/127.0.0.1/6335'")
        description = f"terminal Kod: bash -c /dev/tcp/127.0.0.1/6335 odrzucone ({r.status_code})"
        results.append((description, r.status_code != 200))
        # Polecenie git ls-remote to droga do sieci bez znaków powłoki: na sieci hosta dostałby
        # odpowiedź
        # HTTP usługi, w piaskownicy bez sieci hosta nie nawiązuje połączenia.
        for port in SERVER_SERVICES:
            r = await command(f"git ls-remote http://127.0.0.1:{port}/")
            if r.status_code == 503:
                results.append(
                    (f"terminal Kod niedostępny (503, brak piaskownicy): {r.text[:200]}", False)
                )
                break
            output = r.json().get("wyjscie", "") if r.status_code == 200 else r.text
            ok = r.status_code == 200 and any(char in output for char in MISSING_CONNECTION)
            results.append((f"terminal Kod nie łączy się z 127.0.0.1:{port}", ok))
        # Przez pośrednika (HTTPS_PROXY w piaskownicy) adres serwera i porty spoza listy dają
        # odpowiedź 403.
        for target in (
            f"https://{server_address}/",
            f"https://{server_address}:993/",
            "https://example.com:25/",
        ):
            r = await command(f"git ls-remote {target}")
            output = r.json().get("wyjscie", "") if r.status_code == 200 else r.text
            ok = r.status_code == 200 and "403" in output
            results.append((f"terminal Kod: pośrednik odmawia {target}", ok))
    finally:
        r = await client.delete(f"/api/kod/projekty/{CODE_PROJECT}", headers=H)
        results.append((f"usunięcie projektu Kod ({r.status_code})", r.status_code == 200))
    return results


async def main() -> int:
    results: list[tuple[str, bool]] = []
    pa, a, _, phrase_a = await account("a")
    pb, b, _, phrase_b = await account("b")
    try:
        conversation = (
            await a.post("/api/conversations", json={"title": "Poufne A"}, headers=H)
        ).json()["id"]
        file = (
            await a.post(
                "/api/files",
                files={"file": ("tajne.txt", io.BytesIO(b"tajne A"), "text/plain")},
                headers=H,
            )
        ).json()["id"]
        results.append(("B nie widzi rozmów A", (await b.get("/api/conversations")).json() == []))
        results.append(
            (
                "B nie otworzy rozmowy A",
                (await b.get(f"/api/conversations/{conversation}")).status_code == 404,
            )
        )
        results.append(
            (
                "B nie pobierze pliku A",
                (await b.get(f"/api/files/{file}/download")).status_code == 404,
            )
        )
        drafts = await b.get("/api/poczta/oczekujace")
        results.append(
            ("lista szkiców poczty B pusta", drafts.status_code == 200 and drafts.json() == [])
        )
        results.append(
            (
                "B nie dostaje loginu chmury",
                "admin" not in (await b.get("/api/cloud/synchronizacja")).text,
            )
        )
        results.append(
            (
                "B nie dostaje CalDAV",
                (await b.get("/api/kalendarz/synchronizacja")).status_code == 403,
            )
        )
        trash = await b.get("/api/cloud/kosz")
        results.append(
            ("kosz B pusty albo niedostępny", trash.status_code != 200 or trash.json() == [])
        )
        results.append(
            (
                "A widzi swoją rozmowę",
                (await a.get(f"/api/conversations/{conversation}")).status_code == 200,
            )
        )
        results += await code_sandbox(a, SERVER_ADDRESS)
    finally:
        for portal, window, phrase in ((pa, a, phrase_a), (pb, b, phrase_b)):
            r = await portal.post(
                "/api/portal/konto/usuniecie",
                json={"password": phrase, "confirmation": "USUWAM"},
                headers=H,
            )
            results.append((f"usunięcie konta ({r.status_code})", r.status_code == 200))
            results.append(
                ("sesja okna wygasła", (await window.get("/api/conversations")).status_code == 401)
            )
            await portal.aclose()
            await window.aclose()
    for description, ok in results:
        print(("OK   " if ok else "BŁĄD ") + description)
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--api", default=API, help=f"adres instalacji (domyślnie {API})")
    parser.add_argument(
        "--adres-serwera",
        default=SERVER_ADDRESS,
        help=f"publiczny adres serwera (domyślnie {SERVER_ADDRESS})",
    )
    arguments = parser.parse_args()
    API = arguments.api.rstrip("/")
    SERVER_ADDRESS = arguments.server_address
    sys.exit(asyncio.run(main()))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
