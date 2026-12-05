# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/migrations.py
# Responsibility:   Implements migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Migracje wstecznie zgodne”: migracje fazy `expand` są wyłącznie addące (wsteczna
zgodność schematu)."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from ...repository.size import merge_base
from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command
from .code_size import _base

DIRECTORY = "migrations"
PHASES = ("expand", "contract", "data")
PHASE_HEADER = re.compile(r"^\s*(?:--|#)\s*phase:\s*(\w+)\s*$", re.IGNORECASE | re.MULTILINE)
HEADER_LINES = 15
BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
LINE_COMMENT = re.compile(r"--[^\n]*")
LITERAL = re.compile(r"'(?:[^']|'')*'")
ALLOWED_STARTS = re.compile(
    r"^(CREATE (UNIQUE )?INDEX CONCURRENTLY|CREATE TABLE|CREATE (OR REPLACE )?VIEW|CREATE TYPE|"
    r"CREATE SEQUENCE|CREATE SCHEMA|CREATE EXTENSION|COMMENT ON|GRANT)\b"
)
TABLE_CHANGE = re.compile(r"^ALTER TABLE\b")
NON_ADDITIVE_TABLE_CHANGE = re.compile(
    r"\b(DROP|RENAME|ALTER COLUMN|SET NOT NULL|SET DATA TYPE|ADD CONSTRAINT)\b"
)
NOT_NULL = re.compile(r"\bNOT\s+NULL\b")
DEFAULT = re.compile(r"\bDEFAULT\s+(?!NULL\b)\S")


def statements(content: str) -> list[str]:
    """Funkcja zwraca instrukcje SQL bez komentarzy i literałów, wielkimi literami, z jedną
    spacją."""
    clean = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", content))
    clean = LITERAL.sub("''", clean)
    return [" ".join(entry.split()).upper() for entry in clean.split(";") if entry.strip()]


def _statement_note(statement: str) -> str | None:
    if ALLOWED_STARTS.match(statement):
        return None
    if statement.startswith(("CREATE INDEX", "CREATE UNIQUE INDEX")):
        return f"indeks bez CONCURRENTLY: {statement[:80]}"
    if TABLE_CHANGE.match(statement):
        if NON_ADDITIVE_TABLE_CHANGE.search(statement) or "ADD COLUMN" not in statement:
            return f"zmiana tabeli inna niż dodanie kolumny: {statement[:80]}"
        for column in statement.split("ADD COLUMN")[1:]:
            if NOT_NULL.search(column) and not DEFAULT.search(column):
                return f"kolumna NOT NULL bez DEFAULT: {statement[:80]}"
        return None
    return f"instrukcja niedodająca: {statement[:80]}"


def _sql_notes(content: str) -> list[str]:
    return [note for entry in statements(content) if (note := _statement_note(entry))]


def _keyword(call: ast.Call, name: str) -> ast.expr | None:
    return next((item.value for item in call.keywords if item.arg == name), None)


def _text(node: ast.expr | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _is_true(node: ast.expr | None) -> bool:
    return isinstance(node, ast.Constant) and node.value is True


def _operation(node: ast.AST) -> tuple[ast.Call, str] | None:
    """Funkcja zwraca wywołanie `op.<nazwa>(...)` z modułu Alembica."""
    if not isinstance(node, ast.Call):
        return None
    target = node.func
    if (
        isinstance(target, ast.Attribute)
        and isinstance(target.value, ast.Name)
        and target.value.id == "op"
    ):
        return node, target.attr
    return None


def _table_reference(call: ast.Call, keyword: str, position: int) -> tuple[str | None, str | None]:
    """Nazwa tabeli (z argumentu pozycyjnego albo nazwanego) i schemat; None, gdy nie jest
    literałem."""
    value = call.args[position] if len(call.args) > position else _keyword(call, keyword)
    return _text(value), _text(_keyword(call, "schema"))


def _required_without_default(call: ast.Call) -> bool:
    keywords = {
        item.arg: item.value
        for node in ast.walk(call)
        if isinstance(node, ast.Call)
        for item in node.keywords
    }
    nullable = keywords.get("nullable")
    required = isinstance(nullable, ast.Constant) and nullable.value is False
    return required and "server_default" not in keywords


def _index_is_safe(call: ast.Call, created: set[tuple[str | None, str | None]]) -> bool:
    if _is_true(_keyword(call, "postgresql_concurrently")):
        return True
    table = _table_reference(call, "table_name", 1)
    return table[0] is not None and table in created


def _upgrade_notes(upgrade: ast.FunctionDef) -> list[str]:
    notes: list[str] = []
    created: set[tuple[str | None, str | None]] = set()
    calls = sorted(
        (found for node in ast.walk(upgrade) if (found := _operation(node))),
        key=lambda found: (found[0].lineno, found[0].col_offset),
    )
    for call, name in calls:
        if name.startswith("drop_"):
            notes.append("operacja niedodająca: op.drop_")
        elif name in ("alter_column", "rename_table"):
            notes.append(f"operacja niedodająca: op.{name}")
        elif name == "execute":
            notes.append("operacja niedodająca: op.execute(")
        elif name == "create_table":
            created.add(_table_reference(call, "table_name", 0))
        elif name == "add_column" and _required_without_default(call):
            notes.append("op.add_column z nullable=False bez server_default")
        elif name == "create_index" and not _index_is_safe(call, created):
            notes.append("op.create_index bez postgresql_concurrently=True")
    return notes


def _alembic_notes(content: str) -> list[str]:
    try:
        tree = ast.parse(content)
    except SyntaxError as error:
        return [f"migracja nie jest poprawnym kodem Pythona: {error.msg} (wiersz {error.lineno})"]
    upgrade = next(
        (
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "upgrade"
        ),
        None,
    )
    if upgrade is None:
        return ["brak funkcji upgrade()"]
    return _upgrade_notes(upgrade)


def phase(content: str) -> str | None:
    start = "\n".join(content.splitlines()[:HEADER_LINES])
    hit = PHASE_HEADER.search(start)
    return hit.group(1).lower() if hit else None


def _file_notes(context: Context, file: Path) -> list[str]:
    path = context.relative(file)
    content = file.read_text(encoding="utf-8")
    detected = phase(content)
    if detected not in PHASES:
        return [f"{path}: brak nagłówka `-- phase: expand|contract|data` (w .py `# phase: …`)"]
    if detected != "expand":
        return []
    notes = _sql_notes(content) if file.suffix == ".sql" else _alembic_notes(content)
    return [f"{path}: {note}" for note in notes]


def _changed_in_pull_request(context: Context) -> set[str] | None:
    """Ścieżki migracji dodanych lub zmienionych w PR; `None`, gdy bazy nie ma w klonie."""
    base_commit = merge_base(context.directory, _base())
    if base_commit is None:
        return None
    result = run_command(
        [
            "git",
            "diff",
            "--relative",
            "--name-only",
            "--diff-filter=AMR",
            base_commit,
            "HEAD",
            "--",
            DIRECTORY,
        ],
        context.directory,
        limit_s=60,
    )
    return set(result.output.split()) if result.ok else None


@check(20, "Migracje wstecznie zgodne", kinds={"service"})
def migrations(context: Context) -> Outcome:
    files = [p for p in context.tracked(f"{DIRECTORY}/*") if p.suffix in (".sql", ".py")]
    # Plik env.py to konfiguracja Alembica, nie migracja.
    files = [p for p in files if p.name not in ("__init__.py", "env.py")]
    # W PR sprawdzane są migracje tego PR; migracje już na main zostały sprawdzone przy ich
    # scaleniu.
    changed = _changed_in_pull_request(context) if context.event == "pr" else None
    if changed is not None:
        files = [p for p in files if context.relative(p) in changed]
    if not files:
        return Outcome.skipped("brak migracji")
    notes = [note for file in files for note in _file_notes(context, file)]
    return Outcome.from_notes("analiza migracji", notes, "", migrations=len(files))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
