"""Kontrola 20: migracje fazy `expand` są wyłącznie addące (wsteczna zgodność schematu)."""

from __future__ import annotations

import re
from pathlib import Path

from ..context import Context
from ..registry import check
from ..result import Outcome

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
FORBIDDEN_ALEMBIC_OPERATIONS = ("op.drop_", "op.alter_column", "op.rename_table", "op.execute(")


def statements(content: str) -> list[str]:
    """Instrukcje SQL bez komentarzy i literałów, wielkimi literami, z jedną spacją."""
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


def _alembic_notes(content: str) -> list[str]:
    notes = [
        f"operacja niedodająca: {marker}"
        for marker in FORBIDDEN_ALEMBIC_OPERATIONS
        if marker in content
    ]
    for call in re.findall(r"op\.add_column\((.*?)\)\s*$", content, re.DOTALL | re.MULTILINE):
        if "nullable=False" in call and "server_default" not in call:
            notes.append("op.add_column z nullable=False bez server_default")
    for call in re.findall(r"op\.create_index\((.*?)\)\s*$", content, re.DOTALL | re.MULTILINE):
        if "postgresql_concurrently=True" not in call:
            notes.append("op.create_index bez postgresql_concurrently=True")
    return notes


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


@check(20, "Migracje wstecznie zgodne", kinds={"service"})
def migrations(context: Context) -> Outcome:
    files = [p for p in context.tracked(f"{DIRECTORY}/*") if p.suffix in (".sql", ".py")]
    files = [p for p in files if p.name != "__init__.py"]
    if not files:
        return Outcome.skipped("brak migracji")
    notes = [note for file in files for note in _file_notes(context, file)]
    return Outcome.from_notes("analiza migracji", notes, "", migrations=len(files))
