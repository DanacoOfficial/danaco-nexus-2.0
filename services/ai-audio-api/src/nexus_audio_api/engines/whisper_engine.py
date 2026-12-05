# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/nexus_audio_api/engines/whisper_engine.py
# Responsibility:   Implements whisper_engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Model faster-whisper wczytany do pamięci procesu; dostęp szeregowany blokadą."""

import logging
import threading
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Protocol, TypedDict, Unpack

from .voice_engine import Transcript, VoiceUnavailable

logger = logging.getLogger(__name__)

MIN_SILENCE_MS = 400


class _Segment(Protocol):
    @property
    def text(self) -> str: ...


class _Info(Protocol):
    @property
    def language(self) -> str: ...

    @property
    def duration(self) -> float: ...


class DecodingOptions(TypedDict):
    """Klasa przechowuje ustawienia dekodowania przekazywane do `WhisperModel.transcribe`."""

    beam_size: int
    vad_filter: bool
    vad_parameters: dict[str, int]
    condition_on_previous_text: bool
    without_timestamps: bool


class SpeechRecognizer(Protocol):
    def transcribe(
        self, audio: str, *, language: str | None, **options: Unpack[DecodingOptions]
    ) -> tuple[Iterable[_Segment], _Info]: ...


RecognizerLoader = Callable[[Path, int], SpeechRecognizer]


def load_whisper_model(model_dir: Path, threads: int) -> SpeechRecognizer:
    from faster_whisper import WhisperModel

    model: SpeechRecognizer = WhisperModel(
        str(model_dir), device="cpu", compute_type="int8", cpu_threads=threads
    )
    return model


class WhisperEngine:
    """Klasa rozpoznaje krótkie wypowiedzi modelem faster-whisper (CPU, int8)."""

    def __init__(
        self, model_dir: Path, threads: int, loader: RecognizerLoader = load_whisper_model
    ) -> None:
        self._model_dir = model_dir
        self._threads = threads
        self._loader = loader
        self._model: SpeechRecognizer | None = None
        self._lock = threading.Lock()

    @property
    def model_name(self) -> str:
        return self._model_dir.name

    def available(self) -> bool:
        return (self._model_dir / "model.bin").is_file()

    def loaded(self) -> bool:
        return self._model is not None

    def _load(self) -> SpeechRecognizer:
        if self._model is None:
            if not self.available():
                raise VoiceUnavailable(f"Brak modelu rozpoznawania mowy w {self._model_dir}.")
            logger.info("Ładowanie modelu rozpoznawania mowy %s", self._model_dir)
            self._model = self._loader(self._model_dir, self._threads)
        return self._model

    def warm_up(self) -> None:
        with self._lock:
            self._load()

    def transcribe(self, audio: Path, language: str = "pl") -> Transcript:
        """Rozpoznaje wypowiedź z pliku audio (webm/opus, mp4/aac, wav…)."""
        with self._lock:
            model = self._load()
            options: DecodingOptions = {
                "beam_size": 1,
                "vad_filter": True,
                "vad_parameters": {"min_silence_duration_ms": MIN_SILENCE_MS},
                "condition_on_previous_text": False,
                "without_timestamps": True,
            }
            segments, info = model.transcribe(
                str(audio), language=None if language == "auto" else language, **options
            )
            text = " ".join(segment.text.strip() for segment in segments).strip()
        return Transcript(text=text, language=info.language, duration=round(info.duration, 2))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
