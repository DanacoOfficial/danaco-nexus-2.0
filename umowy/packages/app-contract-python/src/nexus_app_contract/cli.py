"""Polecenie `nexus-contract`: validate-manifest, premium-targets i check-events."""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from nexus_app_contract import events_check
from nexus_app_contract.extensions import validate_declaration_file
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
