# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Katalogi rejestru wydań, skrzynki przyjęć i blokad potoku z prawami z rozdziału „Potok i runnery: konta, jednostki, rejestr, klaster testowy” architektury platformy."""

from __future__ import annotations

import grp
import os
import pwd
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from services.files import czytaj, zapisz_atomowo

from ..errors import BladInstalacji

PROJECT_ROOT = Path("/danaco-nexus/danaco-projects/danaco-nexus-2.0")
DOCS_DIR = Path(__file__).resolve().parent / "registry-docs"
PIPELINE_ACCOUNT = "danaco-nexus-pipeline"
INTAKE_GROUP = "danaco-nexus-intake"
EVENTS_FILE = "environments/pipeline/wydania/log/events.jsonl"
DOCUMENTED_DIRS = ("incoming", "log", "keys")

Chown = Callable[[Path, int, int], None]


@dataclass(frozen=True)
class Directory:
    path: str
    owner: str
    group: str
    mode: int


DIRECTORIES = (
    Directory("environments/pipeline/wydania/incoming", "root", INTAKE_GROUP, 0o750),
    Directory("environments/pipeline/wydania/incoming/work", PIPELINE_ACCOUNT, INTAKE_GROUP, 0o2770),
    Directory("environments/pipeline/wydania/incoming/ready", PIPELINE_ACCOUNT, INTAKE_GROUP, 0o2770),
    Directory("environments/pipeline/wydania/apps", "root", "root", 0o755),
    Directory("environments/pipeline/wydania/ecosystem", "root", "root", 0o755),
    Directory(
        "environments/pipeline/wydania/ecosystem/channels", PIPELINE_ACCOUNT, PIPELINE_ACCOUNT, 0o755
    ),
    Directory("environments/pipeline/wydania/log", PIPELINE_ACCOUNT, PIPELINE_ACCOUNT, 0o750),
    Directory("environments/pipeline/wydania/keys", "root", "root", 0o755),
    Directory("environments/pipeline/rejestry/npm", "danaco-nexus-npm", "danaco-nexus-npm", 0o750),
    Directory("environments/pipeline/rejestry/python", PIPELINE_ACCOUNT, PIPELINE_ACCOUNT, 0o755),
    Directory("environments/pipeline/locks", PIPELINE_ACCOUNT, PIPELINE_ACCOUNT, 0o750),
)


def _owner_id(name: str) -> int:
    try:
        return pwd.getpwnam(name).pw_uid
    except KeyError as error:
        raise BladInstalacji(
            f"rejestr: brak konta {name}; najpierw `install potok --wykonaj`"
        ) from error


def _group_id(name: str) -> int:
    try:
        return grp.getgrnam(name).gr_gid
    except KeyError as error:
        raise BladInstalacji(
            f"rejestr: brak grupy {name}; najpierw `install potok --wykonaj`"
        ) from error


def _strip_acl(path: Path) -> bool:
    """Katalogi tej skrzynki dostają prawa wyłącznie z trybu: ACL katalogu nadrzędnego dopuszczałby obce konta."""
    listing = subprocess.run(  # noqa: S603
        ["/usr/bin/getfacl", "--omit-header", "--absolute-names", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    if not any(
        line.startswith(("user:", "group:", "default:")) and line.split(":")[1]
        for line in listing.splitlines()
    ):
        return False
    subprocess.run(["/usr/bin/setfacl", "-b", "-k", str(path)], check=True)  # noqa: S603
    return True


def _apply(path: Path, directory: Directory, chown: Chown) -> bool:
    """Doprowadza katalog do właściciela, trybu i braku ACL; True, gdy coś zmieniono."""
    uid, gid = _owner_id(directory.owner), _group_id(directory.group)
    changed = not path.is_dir()
    path.mkdir(exist_ok=True)
    state = path.stat()
    if (state.st_uid, state.st_gid) != (uid, gid):
        chown(path, uid, gid)
        changed = True
    changed = _strip_acl(path) or changed
    if path.stat().st_mode & 0o7777 != directory.mode:
        path.chmod(directory.mode)
        changed = True
    return changed


def apply_directories(
    root: Path = PROJECT_ROOT,
    chown: Chown = os.chown,
    directories: tuple[Directory, ...] = DIRECTORIES,
) -> list[str]:
    """Zakłada brakujące katalogi i poprawia prawa; zwraca ścieżki, które się zmieniły."""
    return [
        directory.path
        for directory in directories
        if _apply(root / directory.path, directory, chown)
    ]


def releasable_applications() -> tuple[str, ...]:
    """Aplikacje wydawane przez potok: wydawalne wpisy rejestru `repositories.toml` (rozstrzygnięcie „Wydanie całej aplikacji”)."""
    from nexus_releases.repository.registry import DEFAULT_REGISTRY, load_registry

    return tuple(sorted(e.id for e in load_registry(DEFAULT_REGISTRY).values() if e.releasable))


def link_versions(root: Path = PROJECT_ROOT) -> list[str]:
    """Magazyn wersji aplikacji w rejestrze wskazuje `releases/nexus-<aplikacja>`; zwraca nowe dowiązania.

    `wydania/apps/<aplikacja>/versions` → `releases/nexus-<aplikacja>` (dowiązanie względne): potok
    zapisuje wersje tam, gdzie przełącza je platforma.
    """
    created = []
    for application in releasable_applications():
        link = root / "environments" / "pipeline" / "wydania" / "apps" / application / "versions"
        target = root / "releases" / f"nexus-{application}"
        if link.is_symlink() and link.resolve() == target.resolve():
            continue
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(os.path.relpath(target, link.parent))
        created.append(str(link.relative_to(root)))
    return created


def write_docs(root: Path = PROJECT_ROOT) -> list[str]:
    """`README.md` katalogów `incoming`, `log` i `keys` (root, 0644); zwraca zapisane."""
    written = []
    for name in DOCUMENTED_DIRS:
        target = root / "environments" / "pipeline" / "wydania" / name / "README.md"
        content = czytaj(DOCS_DIR / f"{name}.md")
        if target.exists() and czytaj(target) == content:
            continue
        zapisz_atomowo(target, content, 0o644)
        written.append(f"environments/pipeline/wydania/{name}/README.md")
    return written


def _append_only(path: Path) -> bool:
    result = subprocess.run(  # noqa: S603
        ["/usr/bin/lsattr", "-d", str(path)], capture_output=True, text=True, check=True
    )
    return "a" in result.stdout.split()[0]


def create_events_log(root: Path = PROJECT_ROOT, chown: Chown = os.chown) -> bool:
    """Tworzy `releases/log/events.jsonl` (nexus-pipeline, 0640) i ustawia `chattr +a`.

    Plik z `+a` nie przyjmuje już zmiany właściciela ani trybu, więc prawa ustawia się tylko
    przy tworzeniu.
    """
    path = root / EVENTS_FILE
    changed = not path.exists()
    if changed:
        path.touch(mode=0o640)
        chown(path, _owner_id(PIPELINE_ACCOUNT), _group_id(PIPELINE_ACCOUNT))
        path.chmod(0o640)
    if not _append_only(path):
        subprocess.run(["/usr/bin/chattr", "+a", str(path)], check=True)  # noqa: S603
        changed = True
    return changed
