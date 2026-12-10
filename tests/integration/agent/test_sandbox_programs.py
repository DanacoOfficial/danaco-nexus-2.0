# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_sandbox_programs.py
# Responsibility:   Implements test_sandbox_programs.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Programy serwera w piaskownicy: zapis poza łańcuchem narzędzi, pamięć budów, SDK,
Chrome i Java."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import pytest
from nexus_agent.sandbox import (
    bwrap,
    bwrap_constants,
    bwrap_overlay,
    bwrap_runtime,
    sandbox_environment,
)

from support.sandbox import in_sandbox, required_sandbox, sandbox_mark  # noqa: F401

pytestmark = sandbox_mark


# Sekcja obejmuje zapis programów w piaskownicy (audyt zapisu programów).


def test_programs_environment_redirects_writes_outside_toolchain(
    tmp_path: Path, monkeypatch
) -> None:
    """Zmienne /etc/environment wskazujące katalogi do zapisu dostają katalog uruchomienia,
    zależności budów — pamięć konta; sekrety nie wchodzą wcale."""
    system = tmp_path / "environment"
    system.write_text(
        'PATH="/danaco-nexus/danaco-programs/bin:/usr/bin"\n'
        "CARGO_HOME=/danaco-nexus/danaco-programs/kod/rust/cargo\n"
        "PNPM_CONFIG_STORE_DIR=/danaco-nexus/danaco-programs/zasoby/pnpm/store\n"
        "GRADLE_USER_HOME=/danaco/cache/gradle\n"
        "GRADLE_RO_DEP_CACHE=/danaco/cache/gradle/caches\n"
        "JAVA_HOME=/danaco-nexus/danaco-programs/kod/java/jdk-21\n"
        "STRIPE_API_KEY=sk_live_nie\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(bwrap_constants, "SYSTEM_ENVIRONMENT", system)
    home, memory = tmp_path / "dom", tmp_path / "pamiec"

    variables = sandbox_environment.program_environment(home, memory=memory)
    assert variables["PATH"] == "/danaco-nexus/danaco-programs/bin:/usr/bin"
    assert variables["CARGO_HOME"] == str(home / ".cargo")
    assert variables["GRADLE_USER_HOME"] == str(memory / "gradle")
    assert variables["PNPM_CONFIG_STORE_DIR"] == str(memory / "pnpm" / "store")
    assert variables["npm_config_cache"] == str(memory / "npm")
    maven = f"-Dmaven.repo.local={memory / 'maven'} -Dmaven.repo.local.tail=/danaco/cache/maven"
    assert variables["MAVEN_OPTS"] == maven
    # Wspólne pamięci tylko do odczytu i położenia SDK zostają.
    assert variables["GRADLE_RO_DEP_CACHE"] == "/danaco/cache/gradle/caches"
    assert variables["JAVA_HOME"] == "/danaco-nexus/danaco-programs/kod/java/jdk-21"
    assert "STRIPE_API_KEY" not in variables
    # Bez pamięci konta (konto próbne) zależności zostają w katalogu uruchomienia.
    without_memory = sandbox_environment.program_environment(home)
    assert without_memory["GRADLE_USER_HOME"].startswith(f"{home}/")
    assert all(not value.startswith(str(memory)) for value in without_memory.values())


def test_build_memory_separate_per_account_and_cleared_after_limit(
    tmp_path: Path, monkeypatch
) -> None:
    one, second = (
        sandbox_environment.build_memory(tmp_path, account) for account in ("konto-a", "konto-b")
    )
    assert one != second and one.parent == second.parent
    assert (one.stat().st_mode & 0o777) == 0o700
    (one / "gradle").mkdir()
    (one / "gradle" / "duzy.bin").write_bytes(b"x" * 4096)
    (one / "dowiazanie").symlink_to("/usr/bin")  # Dowiązanie nie jest liczone ani śledzone.
    # W limicie albo przed upływem okna sprawdzania — pamięć zostaje.
    monkeypatch.setattr(bwrap_constants, "BUILD_MEMORY_LIMIT_B", 1024)
    assert (sandbox_environment.build_memory(tmp_path, "konto-a") / "gradle" / "duzy.bin").is_file()
    monkeypatch.setattr(bwrap_constants, "BUILD_MEMORY_CHECK_S", 0.0)
    after_limit = sandbox_environment.build_memory(tmp_path, "konto-a")
    assert after_limit == one and after_limit.is_dir() and not (after_limit / "gradle").exists()
    assert second.is_dir()
    assert Path("/usr/bin").is_dir()


def test_sdk_write_redirects_without_program_copy(tmp_path: Path) -> None:
    """Blokada Fluttera (podpięty pusty plik) i warstwy overlay nad wtyczką Gradle Fluttera
    i ``lighthouse/.tmp``: program dopisuje w swoim katalogu, zapis ląduje w katalogu zadania,
    źródła zostają tylko do odczytu, a program w łańcuchu się nie zmienia — bez kopii programu."""
    lock = bwrap_constants.SDK_WRITE[0][0]
    plugin = bwrap_constants.GRADLE_PLUGIN
    lighthouse = bwrap_constants.LIGHTHOUSE_TMP
    if not (lock.is_file() and plugin.is_dir() and lighthouse.is_dir()):
        pytest.skip("brak Fluttera i Lighthouse w łańcuchu narzędzi tej maszyny")
    directory = tmp_path / "zadanie"
    directory.mkdir()
    place = bwrap_overlay.sdk_write(Path(tempfile.mkdtemp(dir=tmp_path)))
    overlays = {m.target: m for m in place if isinstance(m, bwrap_overlay.Overlay)}
    files = [m for m in place if not isinstance(m, bwrap_overlay.Overlay)]
    assert [target for _, target in files] == [lock]
    assert set(overlays) == {plugin, lighthouse}
    # Nic nie jest kopiowane: blokada pusta, warstwy puste.
    assert files[0][0].stat().st_size == 0
    assert all(not any(n.upper.iterdir()) and not any(n.work.iterdir()) for n in overlays.values())
    przed = sorted(p.name for p in plugin.iterdir())
    before_lh = sorted(p.name for p in lighthouse.iterdir())
    args = bwrap.command(
        bwrap_runtime.find_bwrap(),
        [
            "/usr/bin/sh",
            "-c",
            (f"touch {lock} && echo BLOKADA; "
            f"mkdir -p {plugin}/build/proba {plugin}/.gradle && echo WTYCZKA; "
            f"test -f {plugin}/settings.gradle.kts && echo SKRYPTY; "
            f"touch {plugin}/settings.gradle.kts 2>/dev/null || echo ZRODLA_TYLKO_ODCZYT; "
            f"echo raport > {lighthouse}/raport.json && echo LIGHTHOUSE"),
        ],
        cwd=directory,
        write=(directory,),
        files=place,
    )
    assert "--overlay-src" in args
    result = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    expected = ["BLOKADA", "WTYCZKA", "SKRYPTY", "ZRODLA_TYLKO_ODCZYT", "LIGHTHOUSE"]
    assert result.stdout.split() == expected, result.stdout + result.stderr
    # Program w łańcuchu zostaje bez zmian, a zapis trafia do górnych warstw zadania.
    assert sorted(p.name for p in plugin.iterdir()) == przed
    assert sorted(p.name for p in lighthouse.iterdir()) == before_lh
    assert (overlays[plugin].upper / "build" / "proba").is_dir()
    assert (overlays[lighthouse].upper / "raport.json").read_text() == "raport\n"
    # Katalog roboczy overlay (jądro zakłada w nim ``work`` z prawami 000) też da się usunąć.
    task = next(iter(overlays.values())).upper.parent.parent
    bwrap_overlay.delete_tree(task)
    assert not task.exists()


def test_chrome_gpg_and_account_memory_in_sandbox(tmp_path: Path) -> None:
    """Chrome działa z nakładki (bez własnej piaskownicy), gpg-agent ma katalog gniazd,
    a pamięci kont serwera w /danaco/cache są puste."""
    home = tmp_path / "dom"
    variables = bwrap_overlay.chrome_overlay(home / ".bin")
    if not variables:
        pytest.skip("brak Chrome na tej maszynie")
    assert {variables[name] for name in bwrap_constants.CHROME_VARIABLES} == {
        str(home / ".bin" / "chrome")
    }
    script = (
        '"$CHROME_PATH" --headless=new --dump-dom "data:text/html,<p>strona-ok</p>" 2>/dev/null; '
        'test -d "/run/user/$(id -u)" && echo GNIAZDA; '
        f"echo KONTA; ls -A {bwrap_constants.ACCOUNT_MEMORY}"
    )
    args = bwrap.command(
        bwrap_runtime.find_bwrap(),
        ["/usr/bin/sh", "-c", script],
        cwd=tmp_path,
        write=(tmp_path,),
        read=(bwrap_constants.SERVER_MEMORY,),
        # TMPDIR wskazuje krótki /tmp sandboxa bwrap, tak jak w program_runner. Gniazda Chromium
        # mają limit 108 bajtów ścieżki, a TMPDIR procesu testów (katalog tymczasowy konta) jest
        # za długi, więc Chrome przerywa pracę sygnałem SIGABRT.
        process_environment=sandbox_environment.base_environment(
            {**variables, "HOME": str(home), "TMPDIR": "/tmp"}
        ),
    )
    result = subprocess.run(args, capture_output=True, text=True, timeout=120, check=False)
    assert "strona-ok" in result.stdout and "GNIAZDA" in result.stdout, (
        result.stdout + result.stderr
    )
    # Widać najwyżej drogę do katalogu zadania, gdy test biegnie w pamięci konta (TMPDIR serwera).
    route = (
        {tmp_path.resolve().relative_to(bwrap_constants.ACCOUNT_MEMORY).parts[0]}
        if tmp_path.resolve().is_relative_to(bwrap_constants.ACCOUNT_MEMORY)
        else set()
    )
    assert set(result.stdout.split("KONTA")[-1].split()) <= route, (
        "pamięci kont serwera mają być niewidoczne"
    )


def test_java_gets_network_relay(tmp_path: Path) -> None:
    """Java nie czyta ``HTTPS_PROXY``: Maven dostaje przekaźnik w ``MAVEN_OPTS`` (transport
    ``wagon``), Gradle — w ``gradle.properties``, zakładanym bez podążania za dowiązaniami."""
    from nexus_agent.sandbox import network_proxy

    join = network_proxy.Join()
    try:
        args = bwrap.command(
            bwrap_runtime.find_bwrap(),
            ["/usr/bin/true"],
            cwd=tmp_path,
            write=(tmp_path,),
            proxy=join,
            process_environment={"PATH": "/usr/bin", "MAVEN_OPTS": "-Dmaven.repo.local=/r"},
        )
    finally:
        join.close()
    maven = args[args.index("MAVEN_OPTS") + 1]
    assert maven.startswith("-Dmaven.repo.local=/r ") and "-Dhttps.proxyPort=3128" in maven
    assert "-Dmaven.resolver.transport=wagon" in maven

    gradle = tmp_path / "pamiec" / "gradle"
    sandbox_environment.gradle_settings(gradle)
    content = (gradle / "gradle.properties").read_text(encoding="utf-8")
    assert (
        "systemProp.https.proxyHost=127.0.0.1" in content
        and "systemProp.https.proxyPort=3128" in content
    )
    (gradle / "gradle.properties").write_text("org.gradle.jvmargs=-Xmx1g\n", encoding="utf-8")
    sandbox_environment.gradle_settings(gradle)  # Plik użytkownika zostaje.
    assert (gradle / "gradle.properties").read_text(
        encoding="utf-8"
    ) == "org.gradle.jvmargs=-Xmx1g\n"
    # Dowiązanie podłożone w miejscu katalogu (albo pliku) nie kieruje zapisu poza pamięć.
    target = tmp_path / "poza"
    target.mkdir()
    substituted = tmp_path / "inna" / "gradle"
    substituted.parent.mkdir()
    substituted.symlink_to(target)
    sandbox_environment.gradle_settings(substituted)
    assert not (target / "gradle.properties").exists()
    (gradle / "gradle.properties").unlink()
    (gradle / "gradle.properties").symlink_to(target / "plik")
    sandbox_environment.gradle_settings(gradle)
    assert not (target / "plik").exists()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
