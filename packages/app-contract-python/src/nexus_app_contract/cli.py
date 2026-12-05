# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/cli.py
# Responsibility:   Implements cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `nexus-contract`: validate-manifest, build-registry, premium-targets i check-events."""

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from nexus_app_contract import events_check
from nexus_app_contract.catalog import CatalogError, check_catalog, load_catalog
from nexus_app_contract.extensions import (
    read_json_document,
    validate_declaration,
    validate_declaration_file,
    validate_registration,
)
from nexus_app_contract.registry import build_registry, load_event_types
from nexus_app_contract.schemas import load_schema
from nexus_app_contract.targets import RegistryError, build_targets


def _validate_manifest(args: argparse.Namespace) -> int:
    failed = False
    for path in args.paths:
        errors = validate_declaration_file(path)
        for error in errors:
            print(f"{path}: {error}", file=sys.stderr)
        failed = failed or bool(errors)
        if not errors:
            print(f"{path}: zgodny z zał. A.8")
    return 1 if failed else 0


def _read_documents(paths: list[Path], validate: Callable[[Any], list[str]]) -> tuple[list, bool]:
    documents, failed = [], False
    for path in paths:
        document, errors = read_json_document(path)
        errors = errors or validate(document)
        for error in errors:
            print(f"{path}: {error}", file=sys.stderr)
        failed = failed or bool(errors)
        if not errors:
            documents.append(document)
    return documents, failed


def _registry_schema_errors(registry: dict[str, Any]) -> list[str]:
    schema = load_schema("extensions/extensions-registry.schema.json")
    return [error.message for error in Draft202012Validator(schema).iter_errors(registry)]


def _build_registry(args: argparse.Namespace) -> int:
    declarations, failed_declarations = _read_documents(args.declarations, validate_declaration)
    registrations, failed_registrations = _read_documents(args.registrations, validate_registration)
    if failed_declarations or failed_registrations:
        return 1
    try:
        event_types = load_event_types(args.events)
        catalog_errors = []
        if args.catalog is not None:
            catalog_errors = check_catalog(declarations, load_catalog(args.catalog))
    except (OSError, CatalogError) as exc:
        print(exc, file=sys.stderr)
        return 1
    registry, errors = build_registry(declarations, registrations, event_types)
    errors = errors + catalog_errors + _registry_schema_errors(registry)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    text = json.dumps(registry, indent=1, ensure_ascii=False) + "\n"
    if args.output is None:
        sys.stdout.write(text)
    else:
        args.output.write_text(text, encoding="utf-8")
    return 0


def _premium_targets(args: argparse.Namespace) -> int:
    try:
        registry = json.loads(args.registry.read_text(encoding="utf-8"))
        targets = build_targets(registry)
    except (OSError, json.JSONDecodeError, RegistryError) as exc:
        print(f"{args.registry}: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(targets, indent=1, ensure_ascii=False) + "\n"
    if args.output is None:
        sys.stdout.write(text)
    else:
        args.output.write_text(text, encoding="utf-8")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nexus-contract")
    commands = parser.add_subparsers(dest="command", required=True)
    manifest = commands.add_parser(
        "validate-manifest", help="sprawdź deklarację extensions/premium.json"
    )
    manifest.add_argument("paths", nargs="+", type=Path)
    manifest.set_defaults(handler=_validate_manifest)
    build = commands.add_parser(
        "build-registry", help="złóż registry/extensions.json z deklaracji i rejestracji"
    )
    build.add_argument("--declarations", nargs="+", type=Path, required=True)
    build.add_argument("--registrations", nargs="*", type=Path, default=[])
    build.add_argument(
        "--events", type=Path, help="katalog rejestru zdarzeń (domyślnie contracts/events)"
    )
    build.add_argument("--catalog", type=Path, help="katalog punktów styku lejka (cennik i lejek)")
    build.add_argument("--output", type=Path)
    build.set_defaults(handler=_build_registry)
    targets = commands.add_parser(
        "premium-targets", help="wygeneruj premium-targets.json z rejestru aplikacji"
    )
    targets.add_argument("--registry", type=Path, required=True)
    targets.add_argument("--output", type=Path)
    targets.set_defaults(handler=_premium_targets)
    events_check.add_parser(commands)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
