#!/usr/bin/env python3
"""Kolejka zadań agentów budowy Nexus 2.0 między orkiestratorem a pulą agentów sesji.

Orkiestrator (program) zapisuje zadanie etapu w build/queue/zadania/<rola>/<id>.json. Agent z puli
sesji pobiera jedno zadanie (`pobierz`), wykonuje je i oddaje końcową odpowiedź (`oddaj`), a
orkiestrator czyta wynik z build/queue/wyniki/<id>.json. Agenci pracują na koncie, na którym
zalogowana jest sesja aplikacji.
"""
import argparse
import json
import sys
import time
from pathlib import Path

KOLEJKA = Path("/danaco-projects/nexus-home/build/queue")


def katalogi(rola: str) -> tuple[Path, Path, Path]:
    zadania, w_toku, wyniki = KOLEJKA / "zadania" / rola, KOLEJKA / "w_toku", KOLEJKA / "wyniki"
    for k in (zadania, w_toku, wyniki):
        k.mkdir(parents=True, exist_ok=True)
    return zadania, w_toku, wyniki


def pobierz(rola: str, czekaj: int) -> int:
    zadania, w_toku, _ = katalogi(rola)
    koniec = time.time() + czekaj
    while True:
        for plik in sorted(zadania.glob("*.json"), key=lambda p: p.stat().st_mtime):
            cel = w_toku / plik.name
            try:
                plik.rename(cel)  # rename jest atomowy: zadanie dostaje jeden agent
            except FileNotFoundError:
                continue
            z = json.loads(cel.read_text())
            print(f"ZADANIE {z['id']}\nKATALOG {z['cwd']}\nKROK {z['krok']} ({z['etap']})\n---\n{z['prompt']}")
            return 0
        if (KOLEJKA / "KONIEC").exists():
            print("KONIEC")
            return 0
        if time.time() > koniec:
            print("PUSTO")
            return 0
        time.sleep(5)


def oddaj(zadanie: str) -> int:
    _, w_toku, wyniki = katalogi("wykonawca")
    tekst = sys.stdin.read()
    (wyniki / f"{zadanie}.json.tmp").write_text(json.dumps({"id": zadanie, "tekst": tekst}, ensure_ascii=False))
    (wyniki / f"{zadanie}.json.tmp").replace(wyniki / f"{zadanie}.json")
    (w_toku / f"{zadanie}.json").unlink(missing_ok=True)
    print("oddane")
    return 0


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__)
    s = a.add_subparsers(dest="polecenie", required=True)
    p = s.add_parser("pobierz")
    p.add_argument("--rola", required=True, choices=["wykonawca", "weryfikator"])
    p.add_argument("--czekaj", type=int, default=540)
    o = s.add_parser("oddaj")
    o.add_argument("zadanie")
    argi = a.parse_args()
    return pobierz(argi.rola, argi.czekaj) if argi.polecenie == "pobierz" else oddaj(argi.zadanie)


if __name__ == "__main__":
    raise SystemExit(main())
