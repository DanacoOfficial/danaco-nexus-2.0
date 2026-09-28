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
ADRES_SERWERA = "5.39.69.152"
H = {"X-Nexus-Request": "1"}
#: Usługi serwera na pętli zwrotnej: API Nexusa, Qdrant, serwer chmury.
USLUGI_SERWERA = (8930, 6335, 8940)
PROJEKT_KOD = "dym-izolacji-siec"
#: Wyjście gita, gdy połączenie w ogóle nie powstało (pusta przestrzeń sieciowa piaskownicy).
BRAK_POLACZENIA = ("Failed to connect", "Could not connect", "Couldn't connect")


async def konto(nazwa: str) -> tuple[httpx.AsyncClient, httpx.AsyncClient, str, str]:
    email = f"dym-{nazwa}-{secrets.token_hex(3)}@example.com"
    haslo = "Dym-Izolacji-" + secrets.token_hex(6)
    portal = httpx.AsyncClient(base_url=API, timeout=120)
    r = await portal.post(
        "/api/portal/konto/rejestracja", json={"email": email, "password": haslo, "name": nazwa}, headers=H
    )
    assert r.status_code == 201, r.text
    okno = httpx.AsyncClient(base_url=API, timeout=120)
    r = await okno.post("/api/auth/login", json={"username": email, "password": haslo}, headers=H)
    assert r.status_code == 200, r.text
    return portal, okno, email, haslo


async def piaskownica_kod(klient: httpx.AsyncClient, adres_serwera: str) -> list[tuple[str, bool]]:
    """Terminal modułu Kod konta A: sieć piaskownicy tylko przez pośrednika, bez usług serwera."""
    wyniki: list[tuple[str, bool]] = []
    r = await klient.post("/api/kod/projekty", json={"name": PROJEKT_KOD}, headers=H)
    if r.status_code != 201:
        return [(f"terminal Kod: projekt nie powstał ({r.status_code}: {r.text[:200]})", False)]
    sciezka = f"/api/kod/projekty/{PROJEKT_KOD}/polecenie"

    async def polecenie(tresc: str) -> httpx.Response:
        return await klient.post(sciezka, json={"polecenie": tresc}, headers=H)

    try:
        r = await polecenie("bash -c 'exec 3<>/dev/tcp/127.0.0.1/6335'")
        opis = f"terminal Kod: bash -c /dev/tcp/127.0.0.1/6335 odrzucone ({r.status_code})"
        wyniki.append((opis, r.status_code != 200))
        # git ls-remote to droga do sieci bez znaków powłoki: na sieci hosta dostałby odpowiedź
        # HTTP usługi, w piaskownicy bez sieci hosta nie nawiązuje połączenia.
        for port in USLUGI_SERWERA:
            r = await polecenie(f"git ls-remote http://127.0.0.1:{port}/")
            if r.status_code == 503:
                wyniki.append((f"terminal Kod niedostępny (503, brak piaskownicy): {r.text[:200]}", False))
                break
            wyjscie = r.json().get("wyjscie", "") if r.status_code == 200 else r.text
            ok = r.status_code == 200 and any(znak in wyjscie for znak in BRAK_POLACZENIA)
            wyniki.append((f"terminal Kod nie łączy się z 127.0.0.1:{port}", ok))
        # Przez pośrednika (HTTPS_PROXY w piaskownicy): adres serwera i porty spoza listy → 403.
        for cel in (f"https://{adres_serwera}/", f"https://{adres_serwera}:993/", "https://example.com:25/"):
            r = await polecenie(f"git ls-remote {cel}")
            wyjscie = r.json().get("wyjscie", "") if r.status_code == 200 else r.text
            ok = r.status_code == 200 and "403" in wyjscie
            wyniki.append((f"terminal Kod: pośrednik odmawia {cel}", ok))
    finally:
        r = await klient.delete(f"/api/kod/projekty/{PROJEKT_KOD}", headers=H)
        wyniki.append((f"usunięcie projektu Kod ({r.status_code})", r.status_code == 200))
    return wyniki


async def main() -> int:
    wyniki: list[tuple[str, bool]] = []
    pa, a, _, haslo_a = await konto("a")
    pb, b, _, haslo_b = await konto("b")
    try:
        rozmowa = (await a.post("/api/conversations", json={"title": "Poufne A"}, headers=H)).json()["id"]
        plik = (
            await a.post(
                "/api/files", files={"file": ("tajne.txt", io.BytesIO(b"tajne A"), "text/plain")}, headers=H
            )
        ).json()["id"]
        wyniki.append(("B nie widzi rozmów A", (await b.get("/api/conversations")).json() == []))
        wyniki.append(
            ("B nie otworzy rozmowy A", (await b.get(f"/api/conversations/{rozmowa}")).status_code == 404)
        )
        wyniki.append(
            ("B nie pobierze pliku A", (await b.get(f"/api/files/{plik}/download")).status_code == 404)
        )
        szkice = await b.get("/api/poczta/oczekujace")
        wyniki.append(("lista szkiców poczty B pusta", szkice.status_code == 200 and szkice.json() == []))
        wyniki.append(
            ("B nie dostaje loginu chmury", "admin" not in (await b.get("/api/cloud/synchronizacja")).text)
        )
        wyniki.append(
            ("B nie dostaje CalDAV", (await b.get("/api/kalendarz/synchronizacja")).status_code == 403)
        )
        kosz = await b.get("/api/cloud/kosz")
        wyniki.append(("kosz B pusty albo niedostępny", kosz.status_code != 200 or kosz.json() == []))
        wyniki.append(
            ("A widzi swoją rozmowę", (await a.get(f"/api/conversations/{rozmowa}")).status_code == 200)
        )
        wyniki += await piaskownica_kod(a, ADRES_SERWERA)
    finally:
        for portal, okno, haslo in ((pa, a, haslo_a), (pb, b, haslo_b)):
            r = await portal.post(
                "/api/portal/konto/usuniecie", json={"password": haslo, "confirmation": "USUWAM"}, headers=H
            )
            wyniki.append((f"usunięcie konta ({r.status_code})", r.status_code == 200))
            wyniki.append(("sesja okna wygasła", (await okno.get("/api/conversations")).status_code == 401))
            await portal.aclose()
            await okno.aclose()
    for opis, ok in wyniki:
        print(("OK   " if ok else "BŁĄD ") + opis)
    return 0 if all(ok for _, ok in wyniki) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--api", default=API, help=f"adres instalacji (domyślnie {API})")
    parser.add_argument(
        "--adres-serwera", default=ADRES_SERWERA, help=f"publiczny adres serwera (domyślnie {ADRES_SERWERA})"
    )
    argumenty = parser.parse_args()
    API = argumenty.api.rstrip("/")
    ADRES_SERWERA = argumenty.adres_serwera
    sys.exit(asyncio.run(main()))
