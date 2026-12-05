# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/nexus_audio_api/engines/in_process_engine.py
# Responsibility:   Implements in_process_engine.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Silnik mowy w procesie: Piper i faster-whisper z opcjonalnym dostawcą Google."""

import logging
from pathlib import Path

from ..settings import Settings
from .google_provider import VOICE_PREFIX, GoogleSpeech, GoogleSpeechError
from .piper_engine import PiperEngine
from .spoken_text import spoken_text
from .voice_engine import SpeechAudio, Transcript, Voice, VoiceUnavailable
from .whisper_engine import WhisperEngine

logger = logging.getLogger(__name__)

# Krótsze nagranie bez wyniku od Google nie jest powtarzane modelem lokalnym.
GOOGLE_EMPTY_RETRY_SECONDS = 1.0
WAV = "audio/wav"
MP3 = "audio/mpeg"


class InProcessVoiceEngine:
    """Klasa przechowuje modele mowy współdzielone przez żądania API; Google działa tylko po jawnym
    włączeniu."""

    def __init__(
        self,
        settings: Settings,
        piper: PiperEngine | None = None,
        whisper: WhisperEngine | None = None,
        google: GoogleSpeech | None = None,
    ) -> None:
        self._settings = settings
        self._piper = piper or PiperEngine(settings.tts_dir)
        self._whisper = whisper or WhisperEngine(settings.stt_model_dir, settings.threads)
        if google is None and settings.google_enabled and settings.google_key_file:
            google = GoogleSpeech(settings.google_key_file)
        self._google = google

    def stt_available(self) -> bool:
        return self._whisper.available() or bool(self._google and self._google.available())

    def tts_available(self) -> bool:
        return bool(self.voices())

    def transcribe(self, audio: Path, language: str = "pl") -> Transcript:
        if self._google and self._google.available():
            try:
                text, duration = self._google.transcribe(audio, language)
                if text or duration < GOOGLE_EMPTY_RETRY_SECONDS or not self._whisper.available():
                    return Transcript(text=text, language=language, duration=round(duration, 2))
                logger.info("Google nie rozpoznał mowy (%.1f s), próba modelem lokalnym", duration)
            except GoogleSpeechError as error:
                logger.warning(
                    "Rozpoznawanie Google niedostępne, używam modelu lokalnego: %s", error
                )
        if not self._whisper.available():
            raise VoiceUnavailable("Brak modelu rozpoznawania mowy.")
        return self._whisper.transcribe(audio, language)

    def voices(self) -> list[Voice]:
        cloud = self._google.voices() if self._google and self._google.available() else []
        return cloud + self._piper.voices()

    def default_voice(self) -> str:
        available = [voice.id for voice in self.voices()]
        preferred = self._settings.default_voice
        return preferred if preferred in available else (available[0] if available else "")

    def speak(self, text: str, voice_id: str = "", speed: float = 1.0) -> SpeechAudio:
        text = spoken_text(text)
        if not text:
            raise ValueError("Brak tekstu do przeczytania.")
        voice_id = voice_id or self.default_voice()
        if voice_id.startswith(VOICE_PREFIX):
            if self._google is None:
                raise VoiceUnavailable("Dostawca Google jest wyłączony.")
            try:
                return SpeechAudio(self._google.speak(text, voice_id, speed), MP3)
            except GoogleSpeechError as error:
                logger.warning("Synteza Google niedostępna, używam głosu lokalnego: %s", error)
                local = self._piper.voices()
                if not local:
                    raise VoiceUnavailable(str(error)) from error
                voice_id = local[0].id
        if not voice_id:
            raise VoiceUnavailable("Brak dostępnych głosów.")
        return SpeechAudio(self._piper.speak(text, voice_id, speed), WAV)

    def warm_up(self) -> dict[str, str]:
        failures = self._piper.warm_up()
        if self._whisper.available():
            try:
                self._whisper.warm_up()
            except (OSError, RuntimeError, ValueError) as error:
                logger.exception("Nie udało się wczytać modelu rozpoznawania mowy")
                failures[self._whisper.model_name] = str(error)
        return failures

    def loaded_models(self) -> dict[str, bool]:
        loaded_voices = self._piper.loaded_voices()
        models = {voice.id: voice.id in loaded_voices for voice in self._piper.voices()}
        if self._whisper.available():
            models[self._whisper.model_name] = self._whisper.loaded()
        return models

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
