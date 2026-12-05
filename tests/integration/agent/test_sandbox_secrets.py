# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_sandbox_secrets.py
# Responsibility:   Implements test_sandbox_secrets.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Zasłanianie sekretów łańcucha narzędzi w piaskownicy: lista, odświeżanie i
działanie programów."""

from __future__ import annotations

from pathlib import Path

import pytest
from nexus_agent.sandbox import (
    bwrap_constants,
    bwrap_secrets,
)

from support.sandbox import in_sandbox, required_sandbox, sandbox_mark  # noqa: F401

pytestmark = sandbox_mark


# --- sekrety łańcucha narzędzi (Z24) ------------------------------------------------------


def _chain_with_secrets(directory: Path) -> dict[str, str]:
    """Atrapa łańcucha narzędzi: pliki z sekretami i pliki potrzebne programom (ścieżka → treść)."""
    files = {
        "web/sklep/program/.env": "APP_SECRET=tajne\n",
        "web/sklep/program/.env.example": "APP_SECRET=\n",
        "web/sklep/program/config/credentials.yml": "klucz: tajne\n",
        "web/calcom/program/gh.env": "GH_TOKEN=tajne\n",
        "web/prywatny/.npmrc": "//registry.npmjs.org/:_authToken=tajne\n",
        "web/plane/program/.npmrc": "node-linker=hoisted\n",
        "kod/go/go/go.env": "GOTOOLCHAIN=local\n",
        "obraz/model/tokenizer.json": '{"model": "bpe"}\n',
        "bezpieczenstwo/semgrep/reguly/secrets/detected-generic-secret.yaml": "rules: []\n",
        "zasoby/szablon/zrodlo/.env": "NEXT_PUBLIC_ADRES=http://localhost\n",
        "bin/slowa-kluczowe": "#!/bin/sh\necho frazy\n",
    }
    for path, content in files.items():
        file = directory / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")
    (directory / "bin" / "slowa-kluczowe").chmod(0o755)
    # Dowiązanie do sekretu: zasłania się sam plik, a dowiązanie nie psuje startu piaskownicy.
    (directory / "web" / "sklep" / "program" / "link.env").symlink_to(".env")
    return files


def test_sandbox_masks_program_secrets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Pliki z sekretami łańcucha narzędzi są w piaskownicy puste; pliki potrzebne programom — nie.

    ``.env`` wydań wzorcowych, ``gh.env``, dane logowania do rejestru i plik ``credentials.yml``
    znikają z zasięgu agenta. Zostają: ``go.env``, ``tokenizer.json``, ustawienia pnpm w ``.npmrc``,
    reguły semgrep z „secret” w nazwie, program z „klucz” w nazwie, wzór ``.env.example``
    i publiczne szablony z ``zasoby``.
    """
    chain, project = tmp_path / "programy", tmp_path / "projekt"
    project.mkdir()
    files = _chain_with_secrets(chain)
    monkeypatch.setattr(bwrap_constants, "TOOLCHAIN", chain)
    bwrap_secrets.forget_secrets()
    try:
        script = "; ".join(f"printf '%s %s\\n' {path} $(wc -c < {chain / path})" for path in files)
        sizes = dict(line.split() for line in in_sandbox(script, project).splitlines())
        covered = {path for path, size in sizes.items() if size == "0"}
        assert covered == {
            "web/sklep/program/.env",
            "web/sklep/program/config/credentials.yml",
            "web/calcom/program/gh.env",
            "web/prywatny/.npmrc",
        }, sizes
        assert set(sizes) == set(files)
        # Przez dowiązanie też widać pusty plik — i dowiązanie nie przerywa startu piaskownicy.
        assert in_sandbox(f"wc -c < {chain}/web/sklep/program/link.env", project).strip() == "0"

        # Przełącznik wyłącza maskowanie (wyjście awaryjne, gdy wzorzec zabrał plik programowi).
        monkeypatch.setattr(bwrap_secrets, "enabled_masking", lambda: False)
        assert (
            in_sandbox(f"cat {chain}/web/sklep/program/.env", project).strip() == "APP_SECRET=tajne"
        )
    finally:
        bwrap_secrets.forget_secrets()


def test_secrets_list_cached_and_refreshed_in_background(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Start piaskownicy nie czeka na przeszukiwanie łańcucha: lista żyje kilka minut, potem
    odświeża się w tle, a do tego czasu obowiązuje poprzednia."""
    import time

    chain = tmp_path / "programy"
    _chain_with_secrets(chain)
    bwrap_secrets.forget_secrets()
    try:
        first = bwrap_secrets.secret_files(chain)
        assert chain / "web" / "calcom" / "program" / "gh.env" in first
        new = chain / "web" / "nowy" / ".env"
        new.parent.mkdir(parents=True)
        new.write_text("HASLO=x\n", encoding="utf-8")
        assert bwrap_secrets.secret_files(chain) == first, "świeża lista z pamięci"
        monkeypatch.setattr(bwrap_constants, "SECRETS_VALIDITY_S", 0.0)
        assert bwrap_secrets.secret_files(chain) == first, "przeterminowana — odświeżenie w tle"
        for _ in range(100):
            if new in bwrap_secrets.secret_files(chain):
                break
            time.sleep(0.05)
        assert new in bwrap_secrets.secret_files(chain)
    finally:
        bwrap_secrets.forget_secrets()


def test_first_secrets_scan_runs_once_for_parallel_calls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Po starcie workera wiele zadań naraz pyta o listę sekretów: łańcuch przeszukuje się raz,
    a pozostałe wywołania czekają na ten wynik (przegląd P1 — skan idzie w wątku, nie w pętli)."""
    import threading
    import time

    chain = tmp_path / "programy"
    searches: list[Path] = []

    def free_search(root: Path) -> tuple[Path, ...]:
        searches.append(root)
        time.sleep(0.2)
        return (root / "gh.env",)

    monkeypatch.setattr(bwrap_secrets, "_search_secret", free_search)
    # Świeży stan modułu na czas testu (monkeypatch przywraca poprzedni): przy zakleszczeniu
    # sprzątanie
    # nie czeka na blokadę, którą trzyma zawieszony wątek.
    monkeypatch.setattr(bwrap_secrets, "_secrets", {})
    monkeypatch.setattr(bwrap_secrets, "_refreshed_secrets", set())
    monkeypatch.setattr(bwrap_secrets, "_secret_lock", threading.Lock())
    monkeypatch.setattr(bwrap_secrets, "_first_search", threading.Lock())
    results: list[tuple[Path, ...]] = []
    errors: list[BaseException] = []

    def call() -> None:
        try:
            results.append(bwrap_secrets.secret_files(chain))
        except BaseException as error:  # noqa: BLE001 - błąd z wątku ma wyjść w teście, nie zginąć
            errors.append(error)

    # Wątki demoniczne: zakleszczenie oblewa test, zamiast zawiesić pytest (bramkę wydań).
    threads = [threading.Thread(target=call, daemon=True) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert not any(thread.is_alive() for thread in threads), (
        "zakleszczenie przy pierwszym przeszukaniu"
    )
    assert errors == []
    assert searches == [chain]
    assert results == [(chain / "gh.env",)] * 6


def test_search_error_does_not_leave_empty_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nieudane przeszukanie zapisywało pustą listę na 10 minut — piaskownica bez żadnej zasłony.
    Teraz błąd wychodzi do wywołującego (polecenie piaskownicy nie powstaje), a lista nie jest \
    zapisana."""
    chain = tmp_path / "programy"
    attempts: list[int] = []

    def search(root: Path) -> tuple[Path, ...]:
        attempts.append(1)
        if len(attempts) == 1:
            raise PermissionError("katalog bez prawa odczytu")
        return (root / "a.env",)

    monkeypatch.setattr(bwrap_secrets, "_search_secret", search)
    bwrap_secrets.forget_secrets()
    try:
        with pytest.raises(PermissionError):
            bwrap_secrets.secret_files(chain)
        assert bwrap_secrets.secret_files(chain) == (chain / "a.env",)
    finally:
        bwrap_secrets.forget_secrets()


def test_file_without_check_permission_does_not_break_scan(tmp_path: Path) -> None:
    """Katalog z prawem odczytu, ale bez prawa przejścia: ``stat`` jego plików zgłasza EACCES.
    Taki plik
    jest pomijany (konto usługi i tak go nie przeczyta), a reszta łańcucha zostaje przeszukana."""
    import os

    chain = tmp_path / "programy"
    _chain_with_secrets(chain)
    closed = chain / "web" / "zamkniety"
    closed.mkdir()
    (closed / ".env").write_text("HASLO=x\n", encoding="utf-8")
    closed.chmod(0o444)
    try:
        if os.geteuid() == 0:
            pytest.skip("root przechodzi przez każdy katalog")
        list_ = bwrap_secrets._search_secret(chain)
        assert chain / "web" / "calcom" / "program" / "gh.env" in list_
    finally:
        closed.chmod(0o755)


def test_secrets_preparation_does_not_block_event_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pierwsze przeszukanie w kodzie asynchronicznym (terminal modułu Kod, przebieg CLI) idzie
    w wątku: w tym czasie pętla zdarzeń obsługuje inne zadania (przegląd P1, V3)."""
    import asyncio
    import time

    chain = tmp_path / "programy"
    chain.mkdir()
    monkeypatch.setattr(bwrap_constants, "TOOLCHAIN", chain)
    monkeypatch.setattr(bwrap_secrets, "enabled_masking", lambda: True)

    def free(_root: Path) -> tuple[Path, ...]:
        time.sleep(0.5)
        return ()

    monkeypatch.setattr(bwrap_secrets, "_search_secret", free)
    bwrap_secrets.forget_secrets()

    async def run() -> int:
        bars = 0

        async def heart() -> None:
            nonlocal bars
            while True:
                await asyncio.sleep(0.05)
                bars += 1

        task = asyncio.create_task(heart())
        await bwrap_secrets.prepare_secrets()
        task.cancel()
        return bars

    try:
        assert asyncio.run(run()) >= 5, "pętla zdarzeń stała w czasie przeszukania"
    finally:
        bwrap_secrets.forget_secrets()


@pytest.mark.skipif(
    not Path("/danaco-nexus/danaco-programs/kod/go/go/bin/go").is_file(), reason="brak łańcucha narzędzi serwera"
)
def test_toolchain_programs_work_with_masking(tmp_path: Path) -> None:
    """Go, Node i Python z łańcucha serwera ruszają w piaskownicy z zasłoniętymi sekretami,
    a plik ``tokenizer.json`` modelu i ``go.env`` zostają czytelne."""
    bwrap_secrets.forget_secrets()
    tokenizer = next(Path("/danaco-nexus/danaco-programs/modele").glob("*/tokenizer.json"), None)
    commands = [
        "/danaco-nexus/danaco-programs/kod/go/go/bin/go version",
        "/danaco-nexus/danaco-programs/kod/node/bin/node --version",
        "/danaco-nexus/danaco-programs/kod/python/srodowiska/narzedzia/bin/python3 --version",
        "test -s /danaco-nexus/danaco-programs/kod/go/go/go.env && echo GO-ENV",
    ]
    if tokenizer is not None:
        commands.append(f"test -s {tokenizer} && echo TOKENIZER")
    output = in_sandbox(" && ".join(commands), tmp_path)
    assert "go version go" in output and "GO-ENV" in output, output
    assert "Python 3" in output and "\nv" in f"\n{output}", output
    if tokenizer is not None:
        assert "TOKENIZER" in output

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
