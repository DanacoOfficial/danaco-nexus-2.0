# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/nexus_audio_api/engines/voice_engine.py
# Responsibility:   Implements voice_engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Port silnika mowy w procesie oraz typy wspólne dla silników."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class VoiceUnavailable(RuntimeError):
    """Wyjątek oznacza brak modelu rozpoznawania lub syntezy mowy."""


@dataclass(frozen=True, slots=True)
class Transcript:
    text: str
    language: str
    duration: float


@dataclass(frozen=True, slots=True)
class Voice:
    id: str
    name: str
    engine: str


@dataclass(frozen=True, slots=True)
class SpeechAudio:
    data: bytes
    content_type: str


class VoiceEngine(Protocol):
    """Krótkie wypowiedzi trybu głosowego i dyktowania: modele pozostają w pamięci procesu."""

    def stt_available(self) -> bool: ...

    def tts_available(self) -> bool: ...

    def transcribe(self, audio: Path, language: str = "pl") -> Transcript: ...

    def speak(self, text: str, voice_id: str = "", speed: float = 1.0) -> SpeechAudio: ...

    def voices(self) -> list[Voice]: ...

    def default_voice(self) -> str: ...

    def warm_up(self) -> dict[str, str]:
        """Wczytuje modele z góry; zwraca błędy wczytania według nazwy modelu."""
        ...

    def loaded_models(self) -> dict[str, bool]: ...

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
