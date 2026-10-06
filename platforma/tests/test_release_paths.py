"""Domyślne ścieżki potoku wydań zgodne z manifestem sekretów i układem rejestru serwera."""

from __future__ import annotations

from nexus_releases import github, release_cli

from server import secrets_manifest
from server.pipeline import registry_layout, registry_units, seal, sudoers


def test_secret_paths_come_from_the_secrets_manifest() -> None:
    root = secrets_manifest.KORZEN_SEKRETOW
    place = secrets_manifest.MIEJSCA_POTOKU["pipeline"]
    assert release_cli.SIGNING_KEY == root / place.katalog / "release-signing.key"
    assert release_cli.SIGNING_PASSWORD == root / place.katalog / "release-signing.password"
    assert github.DEFAULT_TOKEN_FILE == root / place.katalog / "github-read.token"
    assert release_cli.PUBLIC_KEY.relative_to(registry_layout.PROJECT_ROOT) == (
        registry_layout.PROJECT_ROOT
        / "materialy"
        / "potok"
        / "wydania"
        / "keys"
        / secrets_manifest.KLUCZ_PUBLICZNY_PODPISU.split("/")[1]
    ).relative_to(registry_layout.PROJECT_ROOT)


def test_directories_match_the_registry_layout() -> None:
    assert release_cli.DEFAULT_RELEASES == registry_units.RELEASES_DIR
    assert (
        release_cli.DEFAULT_LOCKS == registry_layout.PROJECT_ROOT / "materialy" / "potok" / "locks"
    )
    assert seal.RELEASES == registry_units.RELEASES_DIR
    assert seal.PIPELINE_ACCOUNT == registry_layout.PIPELINE_ACCOUNT == sudoers.KONTO_POTOKU


def test_seal_command_is_allowed_by_sudoers() -> None:
    from nexus_releases.sealing import SEAL_COMMAND

    assert SEAL_COMMAND in sudoers.POLECENIA
    assert registry_units.INTAKE_COMMAND == "/usr/local/bin/nexus-releases"
