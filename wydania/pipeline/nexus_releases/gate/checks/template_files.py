"""Kontrola 2: pliki zarządzane szkieletem repozytorium, układ katalogów i deklaracja składnika."""

from __future__ import annotations

from ...repository.check import check_repository
from ...repository.registry import load_registry
from ...repository.template import DEFAULT_TEMPLATE, MANAGED_FILES
from ..context import Context
from ..registry import check
from ..result import Outcome


@check(2, "Pliki szablonu")
def template_files(context: Context) -> Outcome:
    notes = check_repository(
        context.directory, load_registry(with_trial=True), context.tool_versions, DEFAULT_TEMPLATE
    )
    return Outcome.from_notes(
        "nexus-releases repository check", notes, managed_files=len(MANAGED_FILES)
    )
