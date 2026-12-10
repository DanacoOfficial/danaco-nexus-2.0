# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/config.py
# Responsibility:   Implements config.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Konfiguracja modułu agent odczytywana ze zmiennych środowiskowych ``DANACO_NEXUS_2_*``."""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from nexus_agent.programs.paths import program_path

logger = logging.getLogger(__name__)

_EMPTY_IS_NONE_FIELDS = (
    "users_dir",
    "work_root",
    "cache_root",
    "qdrant_api_key_file",
    "model_gateway_key_file",
)


class Settings(BaseSettings):
    """Klasa przechowuje ustawienia wspólne dla API, procesu roboczego i serwera narzędzi."""

    model_config = SettingsConfigDict(env_prefix="DANACO_NEXUS_2_", extra="ignore")

    database_url: str = "postgresql+asyncpg://nexus@127.0.0.1:5433/nexus"
    data_dir: Path = Path("data/agent")
    log_dir: Path | None = None
    redis_url: str = ""
    public_url: str = ""

    # Katalogi danych poza data_dir; puste oznaczają podkatalogi data_dir.
    users_dir: Path | None = None
    work_root: Path | None = None
    cache_root: Path | None = None

    # Claude Code CLI.
    claude_bin: str = "claude"
    claude_profile_dir: Path = Path("data/claude-profile")
    claude_model: str = "claude-opus-5-5"
    claude_fallback_model: str = "claude-sonnet-5"
    claude_effort: str = ""
    claude_voice_effort: str = "low"
    claude_effort_by_mode: str = "chat=high,research=xhigh,code=xhigh,site=high"
    claude_max_turns: int = 1000
    claude_config_dir: Path | None = None
    claude_server_rules: Path = Path("/etc/danaco/zasady/nexus.md")
    claude_subagents: bool = True
    claude_web_tools: bool = True
    claude_subagent_model: str = ""
    max_subagents: int = 15
    max_output_tokens: int = 0
    max_tool_output_tokens: int = 60000

    # Brama modeli Danaco (D2): adres i plik klucza ustawia konfiguracja instalacji. Pusty adres
    # oznacza dotychczasową drogę przez konta Claude (``nexus.agent.konta``).
    model_gateway_url: str = ""
    model_gateway_key_file: Path | None = None

    # Poniższe pola dotyczą przebiegów i procesu roboczego.
    run_timeout_minutes: int = 24 * 60
    run_timeout_research_minutes: int = 360
    guest_run_timeout_minutes: int = 0
    guest_run_timeout_research_minutes: int = 0
    run_idle_s: int = 6 * 3600
    run_check_s: float = 30.0
    run_resume_max: int = 10
    session_after_credits_h: int = 24
    incognito_idle_min: int = 120
    tool_timeout_minutes: int = 90
    mcp_startup_timeout_s: int = 60
    worker_concurrency: int = 24
    worker_stop_grace_s: int = 90
    #: Pole wskazuje port metryk Prometheus procesu roboczego na 127.0.0.1; 0 wyłącza nasłuch.
    worker_metrics_port: int = 9373
    #: Pola podają środowisko i rewizję, które trafiają do ``nexus_agent_build_info``.
    environment: str = ""
    agent_commit: str = ""
    tool_threads: int = 8
    mcp_log_days: int = 30

    # Limity planu, gdy nie ma dostawcy planów (``ConfiguredPlanPolicy``).
    plan_name: str = "Agent"
    parallel_runs_per_account: int = 4

    # Poniższe pola dotyczą wiedzy i dokumentów.
    qdrant_url: str = "http://127.0.0.1:6335"
    qdrant_collection: str = "nexus_documents"
    qdrant_api_key_file: Path | None = None
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    tika_url: str = ""
    tika_app_jar: Path = program_path("tika", "tika-app-4.0.0.jar")
    java_bin: str = str(program_path("java", "bin", "java"))
    languagetool_url: str = "http://127.0.0.1:8010"
    realesrgan_dir: Path = program_path("realesrgan")
    whisper_python: str = str(program_path("mowa", "bin", "python"))
    whisper_model_dir: Path = Path("/danaco-nexus/danaco-programs/models/mowa")

    # Poniższe pola dotyczą researchu: pobierania stron i wyszukiwania.
    research_page_max_mb: int = 8
    research_page_max_chars: int = 200_000
    research_fetch_timeout_s: int = 30
    research_contact_email: str = ""
    research_searxng_url: str = ""
    research_semantic_scholar_key_file: Path = Path("data/semantic-scholar-key")

    # Poniższe pola dotyczą przekaźnika komputera użytkownika (narzędzia pc_*).
    desktop_timeout_s: int = 90
    desktop_confirm_timeout_s: int = 300

    # Piaskownica: ``proxy`` oznacza internet wyłącznie przez pośrednika, ``host`` sieć hosta.
    sandbox_enabled: bool = True
    sandbox_mask_secrets: bool = True
    sandbox_network: str = "proxy"
    proxy_ports: str = "80,443"
    proxy_own_addresses: str = ""
    environments_socket: str = "/run/danaco-srodowiska/api.sock"

    # Poniższe pola dotyczą modułu Kod i stron.
    code_git_name: str = "Nexus Agent"
    code_git_email: str = "agent@nexus.invalid"
    clone_timeout_s: int = 600
    site_max_mb: int = 200
    rembg_bin: str = "/danaco-nexus/danaco-programs/bin/rembg"
    rembg_model: str = ""
    rembg_fast_model: str = "isnet-general-use"
    translate_model: str = "claude-sonnet-5"
    translate_timeout_s: int = 300
    translate_batch_chars: int = 6000

    @field_validator(*_EMPTY_IS_NONE_FIELDS, mode="before")
    @classmethod
    def _empty_path_is_none(cls, value: object) -> object:
        """Pusta zmienna znaczy „domyślnie”, a nie ``Path("")``, czyli katalog bieżący."""
        return None if value in ("", None) else value

    @property
    def logs_dir(self) -> Path:
        return self.log_dir or self.data_dir / "logs"

    @property
    def files_dir(self) -> Path:
        return (self.users_dir or self.data_dir) / "files"

    @property
    def sites_dir(self) -> Path:
        return (self.users_dir or self.data_dir) / "sites"

    @property
    def code_dir(self) -> Path:
        return (self.users_dir or self.data_dir) / "code"

    @property
    def cache_dir(self) -> Path:
        return self.cache_root or self.data_dir / "cache"

    @property
    def work_dir(self) -> Path:
        return (self.work_root or self.data_dir) / "work"

    @property
    def agent_dir(self) -> Path:
        return (self.work_root or self.data_dir) / "agent"

    @property
    def qdrant_api_key(self) -> str:
        """Klucz API Qdranta z pliku; pusty oznacza połączenie bez klucza."""
        if self.qdrant_api_key_file is None:
            return ""
        try:
            return self.qdrant_api_key_file.read_text(encoding="utf-8").strip()
        except OSError as error:
            logger.warning(
                "Nie można odczytać klucza API Qdranta z %s: %s", self.qdrant_api_key_file, error
            )
            return ""


@lru_cache
def get_settings() -> Settings:
    """Zwraca konfigurację odczytaną jednokrotnie."""
    return Settings()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
