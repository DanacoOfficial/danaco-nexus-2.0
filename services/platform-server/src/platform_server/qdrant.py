# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/qdrant.py
# Responsibility:   Implements qdrant.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `python -m server.qdrant`: klucze administratora, tokeny składników i kontrola Qdranta.

  key create INSTANCE                              klucz administratora instancji (`production`, `staging`)
  token issue ID [--environment E] [--collection N]  token JWT składnika w jego katalogu sekretów
  check [INSTANCE] [--port INSTANCE=PORT]          instancja odrzuca żądania bez klucza, token nie sięga obcych kolekcji

Klucze i tokeny nigdy nie trafiają na ekran ani do dziennika. Zapis wymaga roota (pliki 0600 roota).
Kody wyjścia: 0 — wykonano albo kontrola bez błędów, 1 — kontrola wykryła błędy, 2 — błąd użycia.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .qdrant_check import check
from .qdrant_tokens import INSTANCES, admin_key_path, create_admin_key, issue_token
from .registry import SRODOWISKA, wczytaj_rejestr
from .secrets_check import czy_zgodne
from .secrets_manifest import KORZEN_SRODOWISK
from .secrets_write import BladSekretu

LEVEL_LABELS = {"ok": "OK", "blad": "BŁĄD", "ostrzezenie": "OSTRZEŻENIE"}


def _key_create(args: argparse.Namespace) -> int:
    path = admin_key_path(args.root, args.instance)
    create_admin_key(path)
    print(f"ZAPISANO {path}")
    return 0


def _token_issue(args: argparse.Namespace) -> int:
    path, collections = issue_token(
        wczytaj_rejestr(),
        args.root,
        args.environment,
        args.component,
        args.collection,
        args.port,
        args.key_file,
    )
    print(f"ZAPISANO {path} ({len(collections)} kolekcji: {', '.join(collections)})")
    return 0


def _check(args: argparse.Namespace) -> int:
    results = check(
        wczytaj_rejestr(),
        args.root,
        [args.instance] if args.instance else None,
        dict(args.port),
    )
    for result in results:
        print(f"{LEVEL_LABELS[result.poziom]} {result.komunikat}")
    compliant = czy_zgodne(results)
    print("OK" if compliant else "NIEZGODNE")
    return 0 if compliant else 1


def _instance_port(text: str) -> tuple[str, int]:
    name, _, port = text.partition("=")
    if name not in INSTANCES or not port.isdigit():
        raise argparse.ArgumentTypeError("oczekiwano INSTANCE=PORT (production albo staging)")
    return name, int(port)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Qdrant: klucze, tokeny i kontrola.")
    parser.add_argument("--root", type=Path, default=KORZEN_SRODOWISK, help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)

    key = commands.add_parser("key").add_subparsers(dest="action", required=True)
    create = key.add_parser("create")
    create.add_argument("instance", choices=INSTANCES)
    create.set_defaults(handler=_key_create)

    token = commands.add_parser("token").add_subparsers(dest="action", required=True)
    issue = token.add_parser("issue")
    issue.add_argument("component", metavar="ID")
    issue.add_argument("--environment", choices=SRODOWISKA, default="produkcja")
    issue.add_argument("--collection", action="append", default=[], help="nazwa dopisana wprost")
    issue.add_argument("--port", type=int, help="port instancji, gdy inny niż domyślny")
    issue.add_argument("--key-file", type=Path, help="klucz administratora w innym miejscu")
    issue.set_defaults(handler=_token_issue)

    check_command = commands.add_parser("check")
    check_command.add_argument("instance", nargs="?", choices=INSTANCES)
    check_command.add_argument(
        "--port",
        action="append",
        default=[],
        type=_instance_port,
        metavar="INSTANCE=PORT",
        help="port instancji, gdy inny niż domyślny",
    )
    check_command.set_defaults(handler=_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return int(args.handler(args))
    except BladSekretu as error:
        print(f"BŁĄD {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
