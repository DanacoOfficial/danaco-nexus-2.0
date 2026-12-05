# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/event_bus_acl.py
# Responsibility:   Implements event_bus_acl.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `python -m server.event_bus_acl`: użytkownicy ACL instancji szyny zdarzeń Valkey.

  passwords INSTANCE [--execute]           brakujące hasła (bez `--execute` tylko plan)
  render    INSTANCE [-o FILE] [--check] [--group GROUP]   `users.acl` ze skrótów haseł
  check     INSTANCE [--file FILE] [--socket SOCKET]       kontrola szyny zdarzeń
  load      INSTANCE [--socket SOCKET]                     `ACL LOAD` jako administrator instancji

INSTANCE to `production` albo `staging` (instancja `staging` obsługuje środowiska `test`
i `przedsionek`). Hasła składników to te same pliki `valkey-haslo` co w Valkey ekosystemu;
administrator szyny ma własny plik `valkey-events-admin`. Hasła nie trafiają na ekran, do dziennika
ani do argumentów procesu. Kody wyjścia: 0 — wykonano albo kontrola bez problemów, 1 — kontrola
wykryła problem albo plik różni się od renderu, 2 — błąd użycia.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from . import valkey_acl
from .errors import BladSzablonu
from .event_bus_check import check_event_bus
from .event_bus_paths import acl_path, admin_password_path, socket_path
from .event_bus_rules import (
    INSTANCES,
    load_event_registry,
    render_event_bus_acl,
)
from .files import czytaj, roznica
from .registry import wczytaj_rejestr
from .secrets_manifest import KORZEN_SRODOWISK, znajdz
from .secrets_write import BladSekretu
from .valkey_users import UzytkownikValkey, uzytkownicy


def _component_password_path(
    components: list[dict[str, Any]], root: Path, user: UzytkownikValkey
) -> Path:
    secret = znajdz(components, user.srodowisko, user.skladnik, valkey_acl.NAZWA_HASLA)
    if secret is None:
        raise BladSekretu(f"{user.skladnik}: rejestr bez sekretu {valkey_acl.NAZWA_HASLA}")
    return secret.sciezka(root)


def render(components: list[dict[str, Any]], root: Path, instance: str) -> str:
    """Treść `users.acl`; brak któregokolwiek pliku z hasłem kończy się błędem z listą braków."""
    paths = {
        u.nazwa: _component_password_path(components, root, u)
        for u in uzytkownicy(components, INSTANCES[instance])
    }
    admin = admin_password_path(root, instance)
    missing = [str(p) for p in (*paths.values(), admin) if not p.is_file()]
    if missing:
        raise BladSekretu("brak plików z hasłami: " + ", ".join(missing))
    return render_event_bus_acl(
        components,
        load_event_registry(),
        instance,
        lambda user: paths[user.nazwa].read_text(encoding="utf-8").strip(),
        admin.read_text(encoding="utf-8").strip(),
    )


def _passwords(args: argparse.Namespace) -> int:
    created = valkey_acl.zaloz_hasla(
        wczytaj_rejestr(),
        args.root,
        INSTANCES[args.instance],
        args.execute,
        admin_password_path(args.root, args.instance),
    )
    for path in created:
        print(f"{'ZAŁOŻONO' if args.execute else 'BRAK'} {path}")
    return 0


def _render(args: argparse.Namespace) -> int:
    text = render(wczytaj_rejestr(), args.root, args.instance)
    target = args.output or acl_path(args.root, args.instance)
    if args.check:
        current = czytaj(target) if target.exists() else ""
        sys.stdout.writelines(roznica(current, text, str(target), "render"))
        return 0 if current == text else 1
    valkey_acl.zapisz_acl(target, text, args.group)
    print(f"ZAPISANO {target}")
    return 0


def _check(args: argparse.Namespace) -> int:
    problems = check_event_bus(args.root, args.instance, args.file, args.socket)
    for problem in problems:
        print(f"BŁĄD {problem}")
    print("NIEZGODNE" if problems else "OK")
    return 1 if problems else 0


def _load(args: argparse.Namespace) -> int:
    valkey_acl.zaladuj(
        args.root,
        INSTANCES[args.instance],
        args.socket or socket_path(args.instance),
        admin_password_path(args.root, args.instance),
    )
    print("ACL LOAD wykonano")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Użytkownicy ACL instancji szyny zdarzeń.")
    parser.add_argument("--root", type=Path, default=KORZEN_SRODOWISK, help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, function in (
        ("passwords", _passwords),
        ("render", _render),
        ("check", _check),
        ("load", _load),
    ):
        sub = commands.add_parser(name)
        sub.add_argument("instance", choices=sorted(INSTANCES))
        sub.set_defaults(function=function)
        if name == "passwords":
            sub.add_argument("--execute", action="store_true", help="bez tego tylko plan")
        if name == "render":
            sub.add_argument("-o", "--output", type=Path)
            sub.add_argument("--check", action="store_true")
            sub.add_argument("--group")
        if name == "check":
            sub.add_argument("--file", type=Path)
        if name in ("check", "load"):
            sub.add_argument("--socket")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return int(args.function(args))
    except (BladSekretu, BladSzablonu, OSError, ConnectionError) as error:
        print(f"BŁĄD {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
