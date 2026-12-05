# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/nexus_audio_api/engines/piper_engine.py
# Responsibility:   Implements piper_engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Głosy Piper wczytane do pamięci procesu; dostęp do modeli szeregowany blokadą."""

import io
import logging
import threading
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Protocol, cast

from .voice_engine import Voice, VoiceUnavailable

logger = logging.getLogger(__name__)

ENGINE_NAME = "piper"
VOICE_LABELS = {
    "pl_PL-gosia-medium": "Gosia",
    "pl_PL-mc_speech-medium": "Magda",
    "pl_PL-darkman-medium": "Marek",
}
MIN_SPEED = 0.5
MAX_SPEED = 2.0
# Stała ustawia głośność poniżej pełnej skali, żeby nie przesterować głośników telefonów.
VOLUME = 0.8
VoiceLoader = Callable[[Path], object]


def load_piper_voice(model: Path) -> object:
    from piper import PiperVoice

    return PiperVoice.load(str(model))


class _CurrentPiperVoice(Protocol):
    def synthesize_wav(
        self, text: str, wav_file: wave.Wave_write, *, syn_config: object
    ) -> object: ...


class _LegacyPiperVoice(Protocol):
    def synthesize(
        self, text: str, wav_file: wave.Wave_write, *, length_scale: float
    ) -> object: ...


def synthesize(voice: object, text: str, wav: wave.Wave_write, speed: float) -> None:
    """Metoda wykonuje syntezę zgodną z API piper-tts 1.3+ (`synthesize_wav`) i starszym
    (`synthesize`)."""
    length_scale = 1.0 / max(MIN_SPEED, min(speed, MAX_SPEED))
    if hasattr(voice, "synthesize_wav"):
        from piper import SynthesisConfig

        config = SynthesisConfig(length_scale=length_scale, volume=VOLUME)
        cast(_CurrentPiperVoice, voice).synthesize_wav(text, wav, syn_config=config)
    else:
        cast(_LegacyPiperVoice, voice).synthesize(text, wav, length_scale=length_scale)


class PiperEngine:
    """Klasa syntetyzuje krótkie wypowiedzi głosami Piper z katalogu modeli."""

    def __init__(self, directory: Path, loader: VoiceLoader = load_piper_voice) -> None:
        self._directory = directory
        self._loader = loader
        self._voices: dict[str, object] = {}
        self._lock = threading.Lock()

    def voices(self) -> list[Voice]:
        if not self._directory.is_dir():
            return []
        return [
            Voice(
                id=model.stem,
                name=f"{VOICE_LABELS.get(model.stem, model.stem)} (lokalny)",
                engine=ENGINE_NAME,
            )
            for model in sorted(self._directory.glob("*.onnx"))
            if model.with_suffix(".onnx.json").is_file()
        ]

    def loaded_voices(self) -> set[str]:
        return set(self._voices)

    def _load(self, voice_id: str) -> object:
        if voice_id not in self._voices:
            model = self._directory / f"{voice_id}.onnx"
            if not model.is_file():
                raise VoiceUnavailable(f"Brak głosu {voice_id}.")
            logger.info("Ładowanie głosu %s", voice_id)
            self._voices[voice_id] = self._loader(model)
        return self._voices[voice_id]

    def warm_up(self) -> dict[str, str]:
        """Wczytuje wszystkie głosy; zwraca błędy wczytania według identyfikatora głosu."""
        failures: dict[str, str] = {}
        for voice in self.voices():
            try:
                with self._lock:
                    self._load(voice.id)
            except (OSError, RuntimeError, ValueError) as error:
                logger.exception("Nie udało się wczytać głosu %s", voice.id)
                failures[voice.id] = str(error)
        return failures

    def speak(self, text: str, voice_id: str, speed: float = 1.0) -> bytes:
        with self._lock:
            voice = self._load(voice_id)
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wav:
                synthesize(voice, text, wav, speed)
        return buffer.getvalue()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
