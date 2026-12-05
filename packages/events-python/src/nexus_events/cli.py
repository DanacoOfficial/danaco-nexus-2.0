# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/cli.py
# Responsibility:   Implements cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `nexus-events`: `tail`, `pending`, `requeue`, `emit`, `acl`."""

import argparse
import asyncio
import json
import logging
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from valkey.exceptions import ValkeyError

from nexus_events import operator_commands as ops
from nexus_events.acl import render_acl_lines
from nexus_events.config import EventBusSettings, SettingsError
from nexus_events.connection import connect
from nexus_events.registry import EventRegistry, default_registry
from nexus_events.streams import stream_name

EXIT_OK, EXIT_ERROR = 0, 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nexus-events", description="Operator szyny zdarzeń Nexus"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    connection = argparse.ArgumentParser(add_help=False)
    connection.add_argument("--environment", help="produkcja, test albo przedsionek")
    connection.add_argument("--socket", help="gniazdo Valkey szyny")
    connection.add_argument("--user", help="użytkownik ACL")
    connection.add_argument("--password-file", help="plik z hasłem użytkownika (0600)")
    tail = sub.add_parser("tail", parents=[connection], help="ostatnie wpisy strumienia")
    tail.add_argument("stream", help="np. nexus:events:cloud (prefiks środowiska dodaje polecenie)")
    tail.add_argument("--count", type=int, default=20)
    tail.add_argument("--follow", action="store_true")
    pend = sub.add_parser("pending", parents=[connection], help="wpisy niepotwierdzone grupy")
    pend.add_argument("--group", required=True)
    pend.add_argument("--stream", help="jeden strumień zamiast wszystkich czytanych przez grupę")
    requeue = sub.add_parser(
        "requeue", parents=[connection], help="martwe wpisy z powrotem do strumienia"
    )
    requeue.add_argument("--group", required=True)
    requeue.add_argument("--id", help="jeden wpis strumienia martwych")
    emit = sub.add_parser(
        "emit", parents=[connection], help="wstrzyknięcie zdarzenia (poza produkcją)"
    )
    emit.add_argument("--file", required=True, help="plik JSON z kopertą")
    acl = sub.add_parser("acl", help="wiersze ACL składników z rejestru typów")
    acl.add_argument("--registry", help="plik registry.json (domyślnie rejestr z kontraktów)")
    acl.add_argument("--environment", required=True, help="produkcja, test albo przedsionek")
    return parser


def _settings(args: argparse.Namespace) -> EventBusSettings:
    try:
        base = EventBusSettings.from_environment()
    except SettingsError:
        base = None
    if args.password_file:
        password = Path(args.password_file).read_text(encoding="utf-8").strip()
    else:
        password = base.valkey_password if base else None
    environment = args.environment or (base.environment if base else None)
    socket_path = args.socket or (base.valkey_socket if base else None)
    if not environment or not socket_path:
        raise SettingsError(
            "podaj --environment i --socket albo zmienne DANACO_NEXUS_2_ENVIRONMENT i DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET"
        )
    return EventBusSettings(
        environment=environment,
        valkey_socket=socket_path,
        valkey_username=args.user or (base.valkey_username if base else None),
        valkey_password=password,
    )


def _print(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, default=str))


async def _run(args: argparse.Namespace) -> int:
    settings = _settings(args)
    valkey = connect(settings)
    try:
        return await _dispatch(args, settings, valkey)
    finally:
        await valkey.aclose()


async def _dispatch(args: argparse.Namespace, settings: EventBusSettings, valkey: Any) -> int:
    if args.command == "tail":
        stream = stream_name(settings.environment, args.stream.removeprefix("nexus:events:"))
        async for line in ops.tail(valkey, stream, args.count, args.follow):
            _print(line)
    elif args.command == "pending":
        registry = default_registry()
        owners = (
            (args.stream.removeprefix("nexus:events:"),)
            if args.stream
            else registry.streams_of_group(args.group)
        )
        for owner in owners:
            _print(await ops.pending(valkey, stream_name(settings.environment, owner), args.group))
    elif args.command == "requeue":
        _print({"requeued": await ops.requeue(valkey, settings, args.group, args.id)})
    else:
        _print(
            {"id": await ops.emit(valkey, settings, Path(args.file).read_text(encoding="utf-8"))}
        )
    return EXIT_OK


def _acl(args: argparse.Namespace) -> int:
    registry: EventRegistry = default_registry()
    if args.registry:
        registry = EventRegistry(json.loads(Path(args.registry).read_text(encoding="utf-8")))
    print("\n".join(render_acl_lines(registry, args.environment)))
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    args = _parser().parse_args(argv)
    try:
        if args.command == "acl":
            return _acl(args)
        return asyncio.run(_run(args))
    except (ops.OperatorError, SettingsError, ValueError, OSError, ValkeyError) as error:
        print(f"nexus-events: {error}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
