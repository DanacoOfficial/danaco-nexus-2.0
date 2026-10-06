#!/usr/bin/env python3
"""Zabezpieczenie pracy w toku budowy Nexus 2.0 przed urwaniem sesji (limit konta).

Dla każdego drzewa roboczego w materialy/budowa/drzewa: niezapisane zmiany trafiają do commitu na gałęzi
kroku; gałąź repozytorium z GitHubem jest wypychana (kod/ elementów nie ma zdalnego), a brakujący plik
materialy/budowa/progress/<krok>.md powstaje ze stanu kroku i historii gałęzi. Na koniec zapisuje build/logs/orchestration-state.json.
"""

import datetime as dt
import json
import subprocess
from pathlib import Path

BUILD = Path("/danaco-projects/danaco-nexus-2.0/materialy/budowa")
DRZEWA = BUILD / "drzewa"
POSTEP = BUILD / "progress"
STAN = BUILD / "state"
MAKS_PLIK = 5 * 1024 * 1024
GIT = [
    "git",
    "-c",
    "user.name=Danaco Admin",
    "-c",
    "user.email=dnaharnowicz@naharnowicz.com.pl",
    "-c",
    "credential.helper=",
    "-c",
    "credential.helper=!gh auth git-credential",
]
DO_KONTYNUACJI = ("w_toku", "przerwany", "do_weryfikacji", "czeka")


def git(drzewo: Path, *argi: str) -> subprocess.CompletedProcess:
    return subprocess.run(  # noqa: S603 - polecenie git z argumentami skryptu
        [*GIT, "-C", str(drzewo), *argi], capture_output=True, text=True, timeout=600, check=False
    )


def teraz() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M UTC")


def stan_kroku(krok: str) -> dict:
    p = STAN / f"{krok}.json"
    return json.loads(p.read_text()) if p.exists() else {}


def zapisz_zmiany(drzewo: Path) -> str:
    zmiany = git(drzewo, "status", "--porcelain").stdout.splitlines()
    if not zmiany:
        return ""
    for wiersz in zmiany:
        sciezka = drzewo / wiersz[3:].split(" -> ")[-1]
        if wiersz.startswith("??") and sciezka.is_file() and sciezka.stat().st_size > MAKS_PLIK:
            continue
        git(drzewo, "add", "--", wiersz[3:].split(" -> ")[-1])
    if not git(drzewo, "diff", "--cached", "--quiet").returncode:
        return ""
    r = git(
        drzewo,
        "commit",
        "-q",
        "--no-verify",
        "-m",
        "Zapis zabezpieczający pracy w toku (automatyczny, przed możliwym urwaniem sesji)\n\n"
        "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>",
    )
    return "commit" if r.returncode == 0 else f"commit nieudany: {r.stderr.strip()[:120]}"


def ma_zdalne(drzewo: Path) -> bool:
    return bool(git(drzewo, "remote").stdout.strip())


def baza(drzewo: Path) -> str:
    return "origin/main" if ma_zdalne(drzewo) else "main"


def wypchnij(drzewo: Path, galaz: str) -> str:
    if not ma_zdalne(drzewo):
        return ""
    znana = git(drzewo, "rev-parse", "--verify", "-q", f"origin/{galaz}").returncode == 0
    if znana and not git(drzewo, "log", "--oneline", f"origin/{galaz}..HEAD").stdout.strip():
        return ""
    r = git(drzewo, "push", "-q", "origin", f"HEAD:{galaz}")
    return "push" if r.returncode == 0 else f"push nieudany: {r.stderr.strip()[:120]}"


def plik_postepu(krok: str, drzewo: Path, galaz: str) -> None:
    p = POSTEP / f"{krok}.md"
    if p.exists():
        return
    s = stan_kroku(krok)
    etapy = (
        "\n".join(f"- {e}" for e in s.get("etapy", []))
        or "- (plan etapów nie był zapisany w stanie kroku)"
    )
    commity = (
        git(drzewo, "log", "--oneline", f"{baza(drzewo)}..HEAD").stdout.strip()
        or "(brak commitów na gałęzi)"
    )
    pliki = (
        git(drzewo, "diff", "--stat", f"{baza(drzewo)}...HEAD").stdout.strip()[-2500:]
        or "(brak zmian)"
    )
    p.write_text(
        f"# Postęp kroku {krok}\n\nUtworzony automatycznie {teraz()} z gałęzi {galaz} i stanu kroku.\n\n"
        f"## Plan\n{etapy}\n\n## Zrobione (commity na gałęzi)\n{commity}\n\n## Zmienione pliki\n{pliki}\n\n"
        f"## Zostało\nEtapy z planu, których nie obejmują commity powyżej; kontynuacja od pierwszego niezrobionego.\n\n"
        f"## Ustalenia\n\n## Problemy\n"
    )


def main() -> int:
    POSTEP.mkdir(exist_ok=True)
    w_toku = {}
    for drzewo in sorted(p for p in DRZEWA.iterdir() if (p / ".git").exists()):
        galaz = git(drzewo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        if not galaz or galaz == "HEAD":
            continue
        krok = galaz.removeprefix("krok/") if galaz.startswith("krok/") else drzewo.name
        if ma_zdalne(drzewo):
            git(drzewo, "fetch", "-q", "origin")
        dzialania = [x for x in (zapisz_zmiany(drzewo), wypchnij(drzewo, galaz)) if x]
        plik_postepu(krok, drzewo, galaz)
        w_toku[drzewo.name] = {
            "krok": krok,
            "galaz": galaz,
            "drzewo": str(drzewo),
            "postep": str(POSTEP / f"{krok}.md"),
            "ostatni_commit": git(drzewo, "rev-parse", "--short", "HEAD").stdout.strip(),
            "zabezpieczenie": ", ".join(dzialania) or "bez zmian",
        }
    stany = [
        s
        for s in (json.loads(p.read_text()) for p in STAN.glob("*.json"))
        if not s["krok"].startswith("naprawa.")
    ]
    gotowe = sorted(s["krok"] for s in stany if s.get("stan") == "zakonczony")
    kontynuacja = sorted(s["krok"] for s in stany if s.get("stan") in DO_KONTYNUACJI)
    (BUILD / "logs" / "orchestration-state.json").write_text(
        json.dumps(
            {
                "czas": teraz(),
                "gotowe": len(gotowe),
                "razem": len(stany),
                "w_toku": w_toku,
                "do_kontynuacji": kontynuacja,
            },
            ensure_ascii=False,
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
