# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/nexus_audio_api/settings.py
# Responsibility:   Implements settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia procesu API czytane ze zmiennych środowiska."""

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_HTTP_PORT = 9440
HTTP_PORT_VARIABLE = "DANACO_NEXUS_2_AUDIO_HTTP_PORT"
HOST = "127.0.0.1"

# Ścieżki względne wobec katalogu roboczego procesu; wdrożenie wskazuje modele zmiennymi
# DANACO_NEXUS_2_AUDIO_STT_MODEL_DIR i DANACO_NEXUS_2_AUDIO_TTS_DIR.
DEFAULT_STT_MODEL_DIR = Path("models/whisper-large-v3-turbo")
DEFAULT_TTS_DIR = Path("models/piper")
DEFAULT_THREADS = 16
TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
FALSE_VALUES = frozenset({"0", "false", "no", "off"})


@dataclass(frozen=True)
class Settings:
    """Klasa przechowuje port HTTP i konfigurację silników mowy w procesie.

    Trasy wewnętrzne i metryki działają na porcie o jeden wyższym. Dostawca Google
    przekazuje głos poza serwer, więc jest wyłączony, dopóki nie włączy go właściciel.
    """

    http_port: int = DEFAULT_HTTP_PORT
    stt_model_dir: Path = DEFAULT_STT_MODEL_DIR
    tts_dir: Path = DEFAULT_TTS_DIR
    default_voice: str = ""
    threads: int = DEFAULT_THREADS
    warm_up: bool = True
    google_enabled: bool = False
    google_key_file: Path | None = None

    @property
    def internal_port(self) -> int:
        return self.http_port + 1

    @classmethod
    def from_environment(cls) -> "Settings":
        env = os.environ
        defaults = cls()
        google_key = env.get("DANACO_NEXUS_2_AUDIO_GOOGLE_KEY_FILE")
        return cls(
            http_port=_integer(HTTP_PORT_VARIABLE, defaults.http_port, 1, 65534),
            stt_model_dir=Path(env.get("DANACO_NEXUS_2_AUDIO_STT_MODEL_DIR", defaults.stt_model_dir)),
            tts_dir=Path(env.get("DANACO_NEXUS_2_AUDIO_TTS_DIR", defaults.tts_dir)),
            default_voice=env.get("DANACO_NEXUS_2_AUDIO_DEFAULT_VOICE", defaults.default_voice),
            threads=_integer("DANACO_NEXUS_2_AUDIO_THREADS", defaults.threads, 1, 256),
            warm_up=_boolean("DANACO_NEXUS_2_AUDIO_WARM_UP", defaults.warm_up),
            google_enabled=_boolean("DANACO_NEXUS_2_AUDIO_GOOGLE_ENABLED", defaults.google_enabled),
            google_key_file=Path(google_key) if google_key else None,
        )


def _integer(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} musi być liczbą całkowitą, jest: {raw!r}") from None
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} poza zakresem {minimum}-{maximum}: {value}")
    return value


def _boolean(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    raise ValueError(f"{name} musi mieć wartość 1/0, true/false, yes/no albo on/off, jest: {raw!r}")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
