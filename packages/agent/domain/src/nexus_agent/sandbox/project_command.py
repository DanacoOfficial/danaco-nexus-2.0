"""Polecenie w piaskownicy dla katalogu projektu: klon repozytorium, terminal, polecenia budowy."""

from __future__ import annotations

from pathlib import Path

from nexus_agent.config import Settings
from nexus_agent.engine.code_workspaces import klucz_projektu
from nexus_agent.sandbox import bwrap
from nexus_agent.sandbox.network_proxy import Lacze
from nexus_agent.sandbox.policy import host_network_enabled


def project_sandbox_command(
    settings: Settings, directory: Path, parts: list[str], extra_env: dict[str, str] | None = None
) -> tuple[list[str], dict[str, str], Lacze | None]:
    """Polecenie, środowisko procesu i łącze sieci: ta sama piaskownica, w której pracuje agent.

    Widać projekt, łańcuch narzędzi i katalog domowy zadania, nie widać kodu serwera ani cudzych
    projektów. Sieci hosta nie ma: ``npm install`` czy ``git clone`` idą przez pośrednika. Łącze
    (``None`` przy sieci hosta) otwiera i zamyka wywołujący. Środowisko budowane jest od zera —
    adres bazy i ścieżki sekretów procesu API nie trafiają do polecenia.
    """
    home = settings.work_dir / f"project-{klucz_projektu(settings, directory)}"
    home.mkdir(parents=True, exist_ok=True)
    env = {
        **bwrap.srodowisko_programow(home),
        **bwrap.srodowisko(dom=str(home)),
        **(extra_env or {}),
    }
    link = None if host_network_enabled(settings) else Lacze()
    try:
        command = bwrap.polecenie(
            bwrap.znajdz_bwrap(),
            parts,
            cwd=directory,
            zapis=(directory, home),
            odczyt=(bwrap.PAMIEC_SERWERA,),
            srodowisko_procesu=env,
            siec=link is None,
            posrednik=link,
        )
    except BaseException:
        if link is not None:
            link.zamknij()
        raise
    return command, env, link
