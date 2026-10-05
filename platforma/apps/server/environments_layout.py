"""Katalogi środowisk `environments/{production,test,staging}`: właściciel root, bez zapisu dla potoku."""

from __future__ import annotations

import os
from pathlib import Path

from services.files import czytaj, zapisz_atomowo

from .pipeline.registry_layout import PROJECT_ROOT, Chown, Directory, apply_directories

ENVIRONMENTS = ("production", "test", "staging")
DOCS_DIR = Path(__file__).resolve().parent / "environments-docs"
DIRECTORIES = tuple(
    Directory(f"environments/{name}", "root", "root", 0o755) for name in ENVIRONMENTS
)


def apply_layout(root: Path = PROJECT_ROOT, chown: Chown = os.chown) -> list[str]:
    """Doprowadza katalogi środowisk do roota 0755 bez ACL; zwraca zmienione ścieżki."""
    return apply_directories(root, chown, DIRECTORIES)


def write_docs(root: Path = PROJECT_ROOT) -> list[str]:
    """`README.md` każdego środowiska (root, 0644); zwraca zapisane ścieżki."""
    written = []
    for name in ENVIRONMENTS:
        target = root / "environments" / name / "README.md"
        content = czytaj(DOCS_DIR / f"{name}.md")
        if target.exists() and czytaj(target) == content:
            continue
        zapisz_atomowo(target, content, 0o644)
        written.append(f"environments/{name}/README.md")
    return written
