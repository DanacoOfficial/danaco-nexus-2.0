#!/usr/bin/env python3
"""Orkiestrator budowy Nexus 2.0.

Kod wykonuje całą mechanikę: gotowość zależności, drzewa robocze, bramkę, kolejkę scalania, stan,
postęp i pomiar tokenów. Agenci z puli sesji aplikacji (narzędzie Workflow, build/tools/agenci-sesji.js) pobierają
etapy z kolejki build/queue i piszą kod ze świeżym kontekstem; weryfikator dostaje tylko kryteria, diff i wynik bramki.
Stan żyje wyłącznie na dysku w build/, więc przerwany przebieg wznawia się od zapisanego miejsca.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

BUILD = Path("/danaco-projects/nexus-home/build")
HOME = Path("/danaco-projects/nexus-home")
DOCS = HOME / "documentation/nexus-docs"
TOOLS = BUILD / "tools"
STAN = BUILD / "state"
POSTEP = BUILD / "progress"
LOGI = BUILD / "logs"
DRZEWA = BUILD / "worktrees"
TMP = Path(os.environ.get("TMPDIR", "/danaco/cache/konta/admin/tmp"))
PLATFORMA = HOME / "platform/nexus-platform"
NARZEDZIE_BRAMKI = BUILD / "gate-tool"
VENV_BRAMKI = BUILD / "venvs/gate-tool"

ROWNOLEGLE = int(os.environ.get("NEXUS_BUILD_PARALLEL", "1000"))
LIMIT_TOKENOW_KROKU = int(os.environ.get("NEXUS_STEP_TOKENS", "5000000"))
MAX_ETAPOW = 12
MAX_CZESCI = 6
USUNIETE_Z_PLANU = {"platforma.W05": "runnery GitHuba", "platforma.E31": "runnery GitHuba"}
GIT_AUTOR = ["-c", "user.name=Danaco Admin", "-c", "user.email=dnaharnowicz@naharnowicz.com.pl"]
GIT_SIEC = ["-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential"]
STOPKA_PR = "\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)"

WSPOLNE = f"""Zasady (wiążące):
- Pracujesz wyłącznie w repozytoriach Nexusa 2.0. Repozytoria Nexusa 1.0 (danaco-nexus, danaco-nexus-witryna, nexus-one) i ich katalogi w /danaco/nexus tylko czytasz i kopiujesz z nich. Nexus One w 2.0 = nexus-browser.
- GitHub tylko jako zdalne repozytorium: bez .github/workflows i Actions. Nie tworzysz PR i nie scalasz — robi to orkiestrator.
- Układ i nazwy: architektura-nexus.md zał. A.13 (pliki ≤ 400 linii, funkcje ≤ 60 linii) i glossary-names.md w {DOCS}; czytasz tylko potrzebne fragmenty. Teksty dla ludzi po polsku.
- Ścieżki /danaco/nexus/… z dokumentacji tłumaczysz na /danaco-projects/nexus-home/…; sekrety w /etc/danaco/nexus-home/ (0600), nigdy w kodzie ani logach. Zasoby systemowe tylko nowe dla Nexusa 2.0, każdy wpisany do {BUILD}/logs/system-resources.md.
- Infrastruktura dostarczania (runnery, rejestr artefaktów, przedsionek, promocja) nie jest warunkiem: wdrożenie dopisujesz do {BUILD}/logs/deferred-delivery.md.
- Claude w produkcie Nexus 2.0 wyłącznie przez Claude Agent SDK z kluczem API (sekret usługi, limit wydatków, zużycie na użytkownika i aplikację).
- Teksty: kryterium „kompletne i poprawne językowo”, wpis w {BUILD}/logs/texts-for-approval.md. Decyzje podejmujesz sam i zapisujesz w {BUILD}/logs/decisions.md. Nie dodajesz procedur spoza karty kroku.
- Testy w trakcie pracy: `bramka --json | jq -c '{{kod, powody, bledy: [.jezyki[] | {{nieudane: .testy.nieudane, kroki: [.kroki[] | select(.ok | not) | {{nazwa, opis}}]}}]}}'` (tryb szybki, tylko zmiany); do rozmowy bierzesz wyłącznie to podsumowanie, nie pełny wynik. Pełną bramkę przed scaleniem uruchamia orkiestrator. Pliki czytasz fragmentami.
- Nie uruchamiasz bezpośrednio pytest, ruff, mypy, vitest ani tsc i nie wklejasz ich pełnego wyniku: testy, pokrycie, mutacje i wydmuszki sprawdza bramka; pełną bramkę po etapie uruchamia orkiestrator i przekazuje Ci tylko listę błędów.
- Commit: git -c user.name="Danaco Admin" -c user.email=dnaharnowicz@naharnowicz.com.pl commit, komunikat po polsku ze stopką "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>". Bez kopii zapasowych."""

blokada_zapisu = threading.Lock()
blokady_repo: dict[str, threading.Lock] = {}
wstrzymanie = threading.Event()


class LimitKonta(Exception):
    """Konto Claude osiągnęło limit; przebieg czeka na jego odnowienie."""


def teraz() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def log(tekst: str) -> None:
    with blokada_zapisu, open(LOGI / "orkiestrator.log", "a") as f:
        f.write(f"{teraz()} {tekst}\n")


def uruchom(polecenie: list[str], cwd: Path | None = None, env: dict | None = None, timeout: int = 7200) -> subprocess.CompletedProcess:
    return subprocess.run(polecenie, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, check=False)


def git(drzewo: Path, *argi: str, siec: bool = False) -> subprocess.CompletedProcess:
    return uruchom(["git", *GIT_AUTOR, *(GIT_SIEC if siec else []), "-C", str(drzewo), *argi])


# ---------- dane planu i stan ----------

def wczytaj_plan() -> dict:
    dane = json.loads((TOOLS / "args-orkiestracji-min.json").read_text())
    kroki = {}
    for k in dane["steps"]:
        kroki[k[0]] = {"id": k[0], "deps": list(k[1]), "repo": k[2], "base": k[3], "plan": k[4],
                       "blokada": k[5], "modul": k[6] if len(k) > 6 else None}
    wstrzymane = TOOLS / "wstrzymane.json"
    if wstrzymane.exists():
        for kid, powod in json.loads(wstrzymane.read_text()).items():
            if kid in kroki:
                kroki[kid]["blokada"] = powod
    naprawy = TOOLS / "naprawy.json"
    if naprawy.exists():
        for n in json.loads(naprawy.read_text()):
            kroki[n["id"]] = {"blokada": None, "plan": "", "modul": None, "priorytet": True, **n}
    dzieci: dict[str, set] = {}
    for k in kroki.values():
        for d in k["deps"]:
            dzieci.setdefault(d, set()).add(k["id"])

    def potomkowie(kid: str, widziane: set) -> set:
        for c in dzieci.get(kid, ()):
            if c not in widziane:
                widziane.add(c)
                potomkowie(c, widziane)
        return widziane

    # kolejność startu: naprawy, potem kroki, na które czeka najwięcej innych kroków
    waga = {kid: len(potomkowie(kid, set())) for kid in kroki}
    kroki = dict(sorted(kroki.items(), key=lambda x: (not x[1].get("priorytet"), -waga[x[0]])))
    return {"kroki": kroki, "notatki": dane.get("notes", {}), "poza": set(dane.get("outside", []))}


def stan(krok: str) -> dict:
    p = STAN / f"{krok}.json"
    return json.loads(p.read_text()) if p.exists() else {"krok": krok, "stan": "oczekuje"}


def zapisz_stan(krok: str, **pola) -> dict:
    with blokada_zapisu:
        d = stan(krok)
        d.update(pola)
        tmp = STAN / f".{krok}.json.tmp"
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
        tmp.replace(STAN / f"{krok}.json")
    return d


def utrwal_zaleznosci(krok: str, nowe: list[str]) -> None:
    """Zależności wykryte przez wykonawcę zostają na stałe w danych planu."""
    with blokada_zapisu:
        p = TOOLS / "args-orkiestracji-min.json"
        dane = json.loads(p.read_text())
        for k in dane["steps"]:
            if k[0] == krok:
                k[1] = sorted(set(k[1]) | set(nowe))
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(dane, ensure_ascii=False))
        tmp.replace(p)


def galaz(k: dict) -> str:
    return k.get("galaz") or f"krok/{k['id']}"


def karta(k: dict, notatki: dict) -> str:
    if k.get("karta"):
        return f"Repozytorium: {HOME / k['repo']}\n{k['karta']}"
    wiersz = ""
    plik = DOCS / k["plan"]
    for linia in plik.read_text().splitlines() if plik.exists() else []:
        if linia.startswith(f"| `{k['id']}` |"):
            wiersz = linia
            break
    modul = f"\nModuł nexus-ai: {k['modul']} (packages/{k['modul']}/, migrations/{k['modul']}/, tests/…/{k['modul']}/)." if k["modul"] else ""
    notatka = f"\nUstalenia dla kroku: {notatki[k['id']]}" if k["id"] in notatki else ""
    plik_notatki = BUILD / "notes" / f"{k['id']}.md"
    if plik_notatki.exists():
        notatka += "\n" + plik_notatki.read_text().strip()
    return f"Plik planu: {plik}\nWiersz kroku:\n{wiersz}{modul}{notatka}"


# ---------- agenci ----------

KOLEJKA = BUILD / "queue"
TRANSKRYPTY = Path.home() / ".claude/projects"
CZAS_ZADANIA_S = 3 * 3600


def zuzycie_agenta(zadanie: str, od: float) -> dict:
    """Tokeny agenta puli, który wykonał zadanie: z jego transkryptu (identyfikator zadania jest w treści)."""
    suma = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "tury": 0}
    for plik in TRANSKRYPTY.glob("*/*/subagents/workflows/*/agent-*.jsonl"):
        if plik.stat().st_mtime < od or zadanie not in plik.read_text(errors="replace"):
            continue
        widziane = set()
        for wiersz in plik.read_text(errors="replace").splitlines():
            try:
                w = json.loads(wiersz)
            except json.JSONDecodeError:
                continue
            m = w.get("message") or {}
            if w.get("type") != "assistant" or not m.get("usage") or m.get("id") in widziane:
                continue
            widziane.add(m.get("id"))
            suma["tury"] += 1
            for klucz in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
                suma[klucz] += m["usage"].get(klucz, 0) or 0
        break
    return suma


def koszt(krok: str, etap: str, rola: str, u: dict) -> int:
    wej, wyj = u.get("input_tokens", 0), u.get("output_tokens", 0)
    cz, cw = u.get("cache_read_input_tokens", 0), u.get("cache_creation_input_tokens", 0)
    razem = wej + wyj + cz + cw
    plik = LOGI / "koszty.md"
    with blokada_zapisu:
        if not plik.exists():
            plik.write_text("# Koszty budowy Nexus 2.0 (tokeny na etap)\n\n| Czas | Krok | Etap | Rola | Tury | Wejście | Wyjście | Cache odczyt | Cache zapis | Razem |\n|---|---|---|---|---|---|---|---|---|---|\n")
        with open(plik, "a") as f:
            f.write(f"| {teraz()} | {krok} | {etap} | {rola} | {u.get('tury', 0)} | {wej} | {wyj} | {cz} | {cw} | {razem} |\n")
    return razem


def agent(krok: str, etap: str, rola: str, prompt: str, cwd: Path) -> tuple[dict, int]:
    """Etap dla agenta z puli sesji (konto aplikacji): zadanie do kolejki, czekanie na wynik, pomiar tokenów."""
    zadanie = f"{krok}.{etap.replace(' ', '-')}.{int(time.time() * 1000)}"
    katalog = KOLEJKA / "zadania" / rola
    katalog.mkdir(parents=True, exist_ok=True)
    wynik_plik = KOLEJKA / "wyniki" / f"{zadanie}.json"
    od = time.time()
    tmp = katalog / f".{zadanie}.tmp"
    tmp.write_text(json.dumps({"id": zadanie, "krok": krok, "etap": etap, "rola": rola, "cwd": str(cwd),
                               "prompt": prompt + f"\n\n(Identyfikator zadania: {zadanie})"}, ensure_ascii=False))
    tmp.replace(katalog / f"{zadanie}.json")
    while not wynik_plik.exists():
        if time.time() - od > CZAS_ZADANIA_S:
            for p in (katalog / f"{zadanie}.json", KOLEJKA / "w_toku" / f"{zadanie}.json"):
                p.unlink(missing_ok=True)
            raise LimitKonta()
        time.sleep(10)
    tekst = json.loads(wynik_plik.read_text()).get("tekst", "")
    wynik_plik.unlink()
    tokeny = koszt(krok, etap, rola, zuzycie_agenta(zadanie, od))
    znalezione = re.findall(r"\{[^{}]*\"wynik\"[^{}]*\}", tekst)
    try:
        return (json.loads(znalezione[-1]) if znalezione else {"wynik": "brak", "zrobione": tekst[-600:]}), tokeny
    except json.JSONDecodeError:
        return {"wynik": "brak", "zrobione": tekst[-600:]}, tokeny


def diff_stat(drzewo: Path, base: str) -> str:
    return git(drzewo, "diff", "--stat", f"origin/{base}...HEAD").stdout[-3000:] or "(brak zmian)"


def prompt_wykonawcy(k: dict, notatki: dict, drzewo: Path, bledy: str) -> str:
    p = POSTEP / f"{k['id']}.md"
    postep = p.read_text()[-6000:] if p.exists() else "brak — to pierwszy etap kroku"
    naprawa = f"\nBłędy do naprawy w tym etapie (zamiast kolejnego etapu planu):\n{bledy}\n" if bledy else ""
    return f"""Pracujesz i raportujesz wyłącznie po polsku.
Jesteś wykonawcą JEDNEGO etapu kroku {k['id']} budowy Nexus 2.0. Drzewo robocze: {drzewo} (gałąź {galaz(k)}, baza origin/{k['base']}).

{karta(k, notatki)}

Plik postępu {p}:
{postep}

Zmiany na gałęzi względem bazy:
{diff_stat(drzewo, k['base'])}
{naprawa}
Zadanie: jeśli plik postępu nie ma planu etapów, najpierw zapisz w nim plan (3–8 etapów, każdy na najwyżej ok. 30 tur). Potem wykonaj tylko jeden, pierwszy niezrobiony etap (albo naprawę błędów powyżej), sprawdź zmianę jednym wywołaniem bramki w trybie szybkim (podsumowanie jak w zasadach), zrób commit i zaktualizuj plik postępu (sekcje: Plan, Zrobione, Zostało, Ustalenia, Problemy). Nie zaczynaj kolejnego etapu.
Jeśli kroku nie da się wykonać, bo nie są gotowe inne kroki planu, nic nie zmieniaj i zwróć "czeka" z ich identyfikatorami.

{WSPOLNE}

Ostatni wiersz odpowiedzi to jeden obiekt JSON: {{"wynik": "etap" | "gotowe" | "czeka" | "zablokowany", "zrobione": "1 zdanie", "brakujace_kroki": [], "blokada": ""}}. "gotowe" tylko wtedy, gdy cały zakres kroku jest zrobiony; "zablokowany" tylko przy potrzebie decyzji właściciela (zmiana w Nexusie 1.0, pakiet systemowy, wydatek)."""


def prompt_weryfikatora(k: dict, notatki: dict, drzewo: Path, bramka: str) -> str:
    diff = git(drzewo, "diff", f"origin/{k['base']}...HEAD").stdout
    if len(diff) > 60000:
        diff = diff[:60000] + "\n[diff obcięty — resztę czytaj w drzewie roboczym fragmentami]"
    return f"""Pracujesz i raportujesz wyłącznie po polsku.
Jesteś weryfikatorem kroku {k['id']} budowy Nexus 2.0. Bramka na serwerze jest zielona. Nie zmieniasz kodu i nie commitujesz.

{karta(k, notatki)}

Wynik bramki (podsumowanie):
{bramka}

Diff gałęzi względem origin/{k['base']} (drzewo {drzewo}):
{diff}

Sprawdź: czy zakres z wiersza kroku jest zrobiony w całości, czy kryteria ukończenia są spełnione (te, które wymagają uruchomienia, uruchom), czy zmiany przestrzegają zasad (granica Nexusa 1.0, brak .github/workflows, układ A.13, sekrety poza kodem).

Ostatni wiersz odpowiedzi to jeden obiekt JSON: {{"wynik": "ok" | "bledy", "bledy": ["konkretny błąd 1", "..."]}}."""


# ---------- bramka ----------

def odswiez_narzedzie_bramki() -> None:
    """Narzędzie bramki z aktualnego main nexus-platform, we własnym środowisku."""
    git(PLATFORMA, "fetch", "-q", "origin", "main", siec=True)
    if not NARZEDZIE_BRAMKI.exists():
        git(PLATFORMA, "worktree", "add", "--detach", str(NARZEDZIE_BRAMKI), "origin/main")
    git(NARZEDZIE_BRAMKI, "checkout", "-q", "--detach", "origin/main")
    if not (VENV_BRAMKI / "bin/python").exists():
        uruchom(["uv", "venv", "-q", "--python", "3.12", str(VENV_BRAMKI)])
    uruchom(["uv", "pip", "install", "-q", "--python", str(VENV_BRAMKI / "bin/python"), "-e", str(NARZEDZIE_BRAMKI / "apps/pipeline")])


WYMAGA_WERYFIKATORA = re.compile(r"ekran|interfejs|widok|zrzut|Playwright|wygląd|formularz|\bUI\b|zgodn\w* z wymaganiami", re.IGNORECASE)


def wymaga_weryfikatora(k: dict, notatki: dict) -> bool:
    """Weryfikator-agent tylko dla kroków, których program nie sprawdzi (interfejs, wymagania produktu)."""
    return k["plan"].endswith(("witryna.md", "design.md")) or bool(WYMAGA_WERYFIKATORA.search(karta(k, notatki)))


def bledy_z_json(j: dict) -> str:
    """Z wyniku `bramka --json` tylko to, co trzeba naprawić."""
    out = []
    for jz in j.get("jezyki", []):
        out += [f"nieudany test: {x}" for x in (jz.get("testy") or {}).get("nieudane", [])]
        for kr in jz.get("kroki", []):
            if not kr.get("ok"):
                out.append(f"{jz.get('jezyk')} {kr.get('nazwa')}: {kr.get('opis', '')}\n{(kr.get('log') or '')[-1500:]}")
        pok = jz.get("pokrycie") or {}
        if pok and not pok.get("ok"):
            out.append(f"pokrycie zmian {pok.get('procent')}% < {pok.get('prog')}%, niepokryte: {', '.join(pok.get('niepokryte', [])[:40])}")
        mut = jz.get("mutacje") or {}
        if mut and not mut.get("ok"):
            out.append(f"mutacje {mut.get('wynik')}% < {mut.get('prog')}%:")
            out += [f"  przeżył {x['plik']}:{x['linia']} {x['zmiana']} | {x.get('kod', '')}"
                    for x in mut.get("lista", []) if x.get("status") in ("przezyl", "niepokryty")][:40]
        out += [f"wydmuszka {w['plik']}:{w['linia']} {w.get('test', '')}: {w.get('powod', '')}"
                for w in jz.get("wydmuszki", []) if w.get("waga") == "blad"]
    if not out and not j.get("ok"):
        out.append("powody: " + ", ".join(j.get("powody", [])))
    return "\n".join(out)[:8000]


def testy_spoza_bramki(drzewo: Path, env: dict, wynik: dict) -> str:
    """Testy JS spoza vitest (np. node --test): bramka ich nie widzi, więc uruchamia je skrypt `test` repozytorium."""
    pakiet = drzewo / "package.json"
    if not pakiet.exists() or "test" not in json.loads(pakiet.read_text()).get("scripts", {}):
        return ""
    js = [jz for jz in wynik.get("jezyki", []) if jz.get("jezyk") == "js"]
    if js and (js[0].get("testy") or {}).get("wszystkie"):
        return ""
    t = uruchom(["pnpm", "run", "-s", "test"], cwd=drzewo, env=env)
    if t.returncode == 0:
        return ""
    bledy = [l for l in (t.stdout + t.stderr).splitlines() if re.search(r"✖|not ok|FAIL|Error|error", l)]
    return "\ntesty repozytorium (pnpm test) nieudane:\n" + "\n".join(bledy[:60])


def bramka(k: dict, drzewo: Path) -> tuple[bool, str]:
    """Bramka na serwerze: `bramka --przed-scaleniem --json`, w nexus-platform jego bramka `nexus-releases gate`."""
    env = dict(os.environ)
    venv = TMP / f"venv-{k['id']}"
    env["UV_PROJECT_ENVIRONMENT"] = str(venv)
    przygotowanie = []
    if (drzewo / "pyproject.toml").exists():
        przygotowanie.append(uruchom(["uv", "sync", "-q", "--all-groups"], cwd=drzewo, env=env))
        env["BRAMKA_PYTHON"] = str(venv / "bin/python")
    if (drzewo / "pnpm-lock.yaml").exists():
        przygotowanie.append(uruchom(["pnpm", "install", "--frozen-lockfile", "--silent"], cwd=drzewo, env=env))
    env["PATH"] = f"{venv}/bin:{drzewo}/node_modules/.bin:{VENV_BRAMKI}/bin:{env['PATH']}"
    katalog = LOGI / k["id"]
    katalog.mkdir(parents=True, exist_ok=True)
    bledy_przyg = "\n".join(f"przygotowanie środowiska: {(p.stdout + p.stderr)[-1500:]}" for p in przygotowanie if p.returncode)
    if k["repo"] == "platform/nexus-platform":
        polecenie = ["nexus-releases", "gate", "--event", "pr", "--report", str(katalog / "gate.json")]
        r = uruchom(polecenie, cwd=drzewo, env=env)
        wyjscie = r.stdout + r.stderr
        bledy = "\n".join(l for l in wyjscie.splitlines() if re.search(r"CZERWONA|FAILED|ERROR|error:", l))[:8000]
    else:
        polecenie = ["bramka", "--przed-scaleniem", "--json"]
        r = uruchom(polecenie, cwd=drzewo, env=env)
        (katalog / "gate.json").write_text(r.stdout)
        try:
            wynik = json.loads(r.stdout)
            bledy = bledy_z_json(wynik)
        except json.JSONDecodeError:
            wynik, bledy = {}, r.stderr[-3000:]
        bledy += testy_spoza_bramki(drzewo, env, wynik)
    ok = r.returncode == 0 and not bledy_przyg and "testy repozytorium" not in bledy
    bledy = "\n".join(x for x in (bledy_przyg, bledy) if x)
    commit = git(drzewo, "rev-parse", "--short", "HEAD").stdout.strip()
    (katalog / "gate.txt").write_text(
        f"Polecenie: {' '.join(polecenie)}\nData: {teraz()}\nCommit: {commit}\n"
        f"Wynik: {'ZIELONA' if ok else 'CZERWONA'} (kod {r.returncode})\nPełny wynik: {katalog / 'gate.json'}\n\n{bledy}\n")
    return ok, bledy


# ---------- gałąź, scalanie ----------

def drzewo_kroku(k: dict) -> Path:
    repo = HOME / k["repo"]
    drzewo = DRZEWA / (k.get("drzewo") or k["id"])
    git(repo, "fetch", "-q", "origin", siec=True)
    if drzewo.exists():
        return drzewo
    zdalna = git(repo, "rev-parse", "--verify", "-q", f"origin/{galaz(k)}").returncode == 0
    if zdalna:
        git(repo, "worktree", "add", "-B", galaz(k), str(drzewo), f"origin/{galaz(k)}")
    else:
        git(repo, "worktree", "add", "-B", galaz(k), str(drzewo), f"origin/{k['base']}")
    return drzewo


def scal(k: dict, drzewo: Path, czesc: bool) -> tuple[bool, str]:
    """Kolejka scalania: jedno scalanie naraz w repozytorium, bramka po zmianie bazy."""
    blokada = blokady_repo.setdefault(k["repo"], threading.Lock())
    with blokada:
        git(drzewo, "fetch", "-q", "origin", siec=True)
        przed = git(drzewo, "rev-parse", "HEAD").stdout.strip()
        m = git(drzewo, "merge", "--no-edit", f"origin/{k['base']}")
        if m.returncode != 0:
            git(drzewo, "merge", "--abort")
            return False, f"Konflikt przy scaleniu origin/{k['base']}:\n{(m.stdout + m.stderr)[-3000:]}\nRozwiąż konflikt: scal origin/{k['base']} do gałęzi z zachowaniem zmian obu stron i zrób commit."
        if git(drzewo, "rev-parse", "HEAD").stdout.strip() != przed:
            ok, bledy = bramka(k, drzewo)
            if not ok:
                return False, f"Bramka czerwona po scaleniu aktualnego main — błędy do naprawy:\n{bledy}"
        p = git(drzewo, "push", "-q", "origin", "HEAD:" + galaz(k), siec=True)
        if p.returncode != 0:
            return False, f"Push nieudany: {p.stderr[-1000:]}"
        repo_gh = git(drzewo, "remote", "get-url", "origin").stdout.strip().removesuffix(".git").split("github.com/")[-1]
        pr = uruchom(["gh", "pr", "list", "-R", repo_gh, "--head", galaz(k), "--json", "number", "--jq", ".[0].number"]).stdout.strip()
        if not pr:
            opis = (POSTEP / f"{k['id']}.md").read_text()[-5000:] if (POSTEP / f"{k['id']}.md").exists() else ""
            c = uruchom(["gh", "pr", "create", "-R", repo_gh, "--base", k["base"], "--head", galaz(k),
                         "--title", f"{k['id']}{' (część)' if czesc else ''}", "--body", f"Krok {k['id']} budowy Nexus 2.0. Bramka na serwerze zielona.\n\n{opis}{STOPKA_PR}"])
            pr = c.stdout.strip().rsplit("/", 1)[-1]
        s = uruchom(["gh", "pr", "merge", pr, "-R", repo_gh, "--squash", "--delete-branch"])
        if s.returncode != 0:
            return False, f"Scalenie PR nieudane: {s.stderr[-1000:]}"
        git(HOME / k["repo"], "worktree", "remove", "--force", str(drzewo))
        git(HOME / k["repo"], "branch", "-D", galaz(k))
        return True, f"scalony PR {repo_gh}#{pr}"


# ---------- przebieg kroku ----------

def dopisz_postep(krok: str, tekst: str) -> None:
    p = POSTEP / f"{krok}.md"
    with blokada_zapisu:
        if not p.exists():
            p.write_text(f"# Postęp kroku {krok}\n\n## Dziennik orkiestratora\n")
        with open(p, "a") as f:
            f.write(f"- {teraz()}: {tekst}\n")


def wykonaj_krok(k: dict, notatki: dict) -> str:
    kid = k["id"]
    d = zapisz_stan(kid, stan="w_toku", galaz=galaz(k), orkiestrator="python")
    tokeny = 0
    czesc = d.get("czesc", 0)
    drzewo = drzewo_kroku(k)
    bledy = ""
    for nr in range(1, MAX_ETAPOW + 1):
        wynik, t = agent(kid, f"wykonanie {nr}", "wykonawca", prompt_wykonawcy(k, notatki, drzewo, bledy), drzewo)
        tokeny += t
        dopisz_postep(kid, f"etap {nr} ({wynik.get('wynik')}): {wynik.get('zrobione', '')} [{t} tokenów]")
        zapisz_stan(kid, tokeny=d.get("tokeny", 0) + tokeny, ostatni_commit=git(drzewo, "rev-parse", "--short", "HEAD").stdout.strip())
        if wynik.get("wynik") == "czeka":
            brak = [x for x in wynik.get("brakujace_kroki", []) if x != kid]
            utrwal_zaleznosci(kid, brak)
            zapisz_stan(kid, stan="oczekuje", brakujace_kroki=brak)
            return f"czeka na {', '.join(brak)}"
        if wynik.get("wynik") == "zablokowany":
            zapisz_stan(kid, stan="zablokowany", blokada=wynik.get("blokada", ""))
            return f"zablokowany: {wynik.get('blokada', '')}"
        przekroczony = tokeny > LIMIT_TOKENOW_KROKU
        ok, bledy_bramki = bramka(k, drzewo)
        dopisz_postep(kid, f"bramka po etapie {nr}: {'zielona' if ok else 'czerwona'}")
        if not ok:
            bledy = f"Bramka na serwerze czerwona — błędy do naprawy:\n{bledy_bramki}"
            if przekroczony:
                break
            continue
        bledy = ""
        if wynik.get("wynik") != "gotowe" and not przekroczony:
            continue
        if not przekroczony and wymaga_weryfikatora(k, notatki):
            w, t = agent(kid, f"weryfikacja {nr}", "weryfikator", prompt_weryfikatora(k, notatki, drzewo, "zielona"), drzewo)
            tokeny += t
            if w.get("wynik") != "ok":
                bledy = "Błędy zgłoszone przez weryfikatora:\n" + ("\n".join(f"- {b}" for b in w.get("bledy", [])) or str(w))
                dopisz_postep(kid, f"weryfikacja: błędy ({len(w.get('bledy', []))})")
                continue
        scalony, info = scal(k, drzewo, czesc=przekroczony)
        if not scalony:
            bledy = info
            continue
        if przekroczony and czesc + 1 < MAX_CZESCI:
            zapisz_stan(kid, stan="oczekuje", czesc=czesc + 1)
            dopisz_postep(kid, f"część {czesc + 1} scalona ({info}); limit tokenów kroku, reszta jako kolejna część")
            return f"część {czesc + 1} scalona"
        zapisz_stan(kid, stan="zakonczony", pr=info)
        dopisz_postep(kid, f"krok zakończony: {info}")
        return f"zakończony ({info}, {tokeny} tokenów)"
    zapisz_stan(kid, stan="oczekuje", czesc=czesc + 1)
    dopisz_postep(kid, f"przerwane po {MAX_ETAPOW} etapach lub limicie tokenów; kontynuacja w kolejnym przebiegu: {bledy[:300]}")
    return "do kontynuacji"


# ---------- pętla główna ----------

def gotowe(plan: dict) -> set[str]:
    return {k for k in plan["kroki"] if stan(k)["stan"] == "zakonczony"}


CISZA_INNEGO_PRZEBIEGU_S = 1800


def prowadzi_inny_przebieg(kid: str) -> bool:
    """Krok w toku w innym przebiegu (Workflow): stan w toku bez znacznika tego orkiestratora, zmieniony niedawno, albo na liście pomin.json."""
    pomin = TOOLS / "pomin.json"
    if pomin.exists() and kid in json.loads(pomin.read_text()):
        return True
    p = STAN / f"{kid}.json"
    if not p.exists():
        return False
    s = json.loads(p.read_text())
    return (s.get("stan") in ("w_toku", "do_weryfikacji") and s.get("orkiestrator") != "python"
            and time.time() - p.stat().st_mtime < CISZA_INNEGO_PRZEBIEGU_S)


def gotowy_do_startu(k: dict, zrobione: set[str], plan: dict) -> bool:
    if k["blokada"] or k["id"] in zrobione or prowadzi_inny_przebieg(k["id"]):
        return False
    if stan(k["id"])["stan"] in ("zablokowany",):
        return False
    return all(d in zrobione or d not in plan["kroki"] or d in plan["poza"] for d in k["deps"])


def zapisz_stan_orkiestracji(biegnace: dict, plan: dict) -> None:
    zrobione = gotowe(plan)
    (LOGI / "orchestration-state.json").write_text(json.dumps({
        "czas": teraz(), "gotowe": len(zrobione), "razem": len(plan["kroki"]),
        "w_toku": {kid: {"galaz": stan(kid).get("galaz", f"krok/{kid}"), "postep": (POSTEP / f"{kid}.md").exists()} for kid in biegnace.values()},
        "wstrzymane_limitem": wstrzymanie.is_set()}, ensure_ascii=False, indent=1))


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--kroki", help="tylko wskazane kroki (lista po przecinku), np. do próby")
    a.add_argument("--rownolegle", type=int, default=ROWNOLEGLE)
    argi = a.parse_args()
    for katalog in (POSTEP, LOGI, DRZEWA):
        katalog.mkdir(parents=True, exist_ok=True)
    plan = wczytaj_plan()
    for kid, powod in USUNIETE_Z_PLANU.items():
        if kid in plan["kroki"] and stan(kid)["stan"] != "zakonczony":
            zapisz_stan(kid, stan="zakonczony", uwagi_admina=f"usunięty z planu ({powod})")
    tylko = set(argi.kroki.split(",")) if argi.kroki else None
    for kid in plan["kroki"]:
        if (tylko is None or kid in tylko) and not prowadzi_inny_przebieg(kid) and stan(kid)["stan"] in ("w_toku", "przerwany", "do_weryfikacji", "czeka"):
            zapisz_stan(kid, stan="oczekuje")
    (KOLEJKA / "KONIEC").unlink(missing_ok=True)
    for p in (KOLEJKA / "w_toku").glob("*.json") if (KOLEJKA / "w_toku").exists() else []:
        z = json.loads(p.read_text())
        p.replace(KOLEJKA / "zadania" / z["rola"] / p.name)  # zadania przerwane z poprzedniej sesji wracają do kolejki
    odswiez_narzedzie_bramki()
    log(f"start: gotowe {len(gotowe(plan))}/{len(plan['kroki'])}, równolegle {argi.rownolegle}{', tylko ' + argi.kroki if tylko else ''}")
    biegnace: dict = {}
    pominiete: set[str] = set()
    with ThreadPoolExecutor(max_workers=argi.rownolegle) as pula:
        while True:
            plan = wczytaj_plan()
            zrobione = gotowe(plan)
            if not wstrzymanie.is_set():
                for k in plan["kroki"].values():
                    if len(biegnace) >= argi.rownolegle:
                        break
                    if (tylko is None or k["id"] in tylko) and k["id"] not in biegnace.values() and k["id"] not in pominiete and gotowy_do_startu(k, zrobione, plan):
                        biegnace[pula.submit(wykonaj_krok, k, plan["notatki"])] = k["id"]
            zapisz_stan_orkiestracji(biegnace, plan)
            if not biegnace:
                if tylko is None:
                    (KOLEJKA / "KONIEC").touch()
                log(f"koniec: brak kroków gotowych do startu; gotowe {len(zrobione)}/{len(plan['kroki'])}")
                return 0
            skonczone, _ = wait(list(biegnace), return_when=FIRST_COMPLETED)
            for f in skonczone:
                kid = biegnace.pop(f)
                try:
                    wynik = f.result()
                    log(f"{kid}: {wynik}")
                    if not wynik.startswith(("zakończony", "część")):
                        pominiete.add(kid)  # w tym przebiegu bez ponownego startu; zależności i postęp zostają na dysku
                except LimitKonta:
                    zapisz_stan(kid, stan="oczekuje")
                    log(f"{kid}: przerwany limitem konta, wznowi się od pliku postępu")
                except (OSError, subprocess.SubprocessError, ValueError, KeyError, StopIteration, RuntimeError) as e:  # błąd jednego kroku nie zatrzymuje budowy
                    zapisz_stan(kid, stan="oczekuje")
                    pominiete.add(kid)
                    log(f"{kid}: błąd orkiestratora {type(e).__name__}: {e}")


if __name__ == "__main__":
    sys.exit(main())
