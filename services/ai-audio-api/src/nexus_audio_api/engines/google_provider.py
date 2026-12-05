# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/nexus_audio_api/engines/google_provider.py
# Responsibility:   Implements google_provider.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Mowa przez Google Cloud (Text-to-Speech i Speech-to-Text); domyślnie wyłączona.

Dostawca przekazuje głos użytkownika poza serwer, dlatego działa tylko po jawnym
włączeniu (`DANACO_NEXUS_2_AUDIO_GOOGLE_ENABLED`) i wskazaniu pliku z kluczem API
(`DANACO_NEXUS_2_AUDIO_GOOGLE_KEY_FILE`). Nagrania są przed wysłaniem zamieniane przez FFmpeg
na 16 kHz mono PCM.
"""

import base64
import logging
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import httpx

from .voice_engine import Voice

logger = logging.getLogger(__name__)

ENGINE_NAME = "google"
VOICE_PREFIX = "google:"
TTS_URL = "https://texttospeech.googleapis.com/v1"
STT_URL = "https://speech.googleapis.com/v1/speech:recognize"
LANGUAGE = "pl-PL"
# Najbardziej naturalne głosy najpierw; starsze rodziny tylko, gdy Chirp 3 HD jest niedostępny.
VOICE_FAMILIES = ("Chirp3-HD", "Chirp-HD", "Neural2", "Wavenet")
VOICES_TTL_SECONDS = 6 * 3600
TIMEOUT = httpx.Timeout(20.0, connect=5.0)
GENDERS = {"FEMALE": "kobieta", "MALE": "mężczyzna"}
PCM_BYTES_PER_SECOND = 32000
MIN_RECOGNIZABLE_SECONDS = 0.2
CONVERSION_TIMEOUT_SECONDS = 60
MIN_SPEED = 0.5
MAX_SPEED = 2.0


class GoogleSpeechError(RuntimeError):
    """Wyjątek oznacza błąd usługi mowy Google (klucz, uprawnienia, limit, sieć)."""


def read_key(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _voice_label(voice: dict[str, Any]) -> str:
    gender = GENDERS.get(voice.get("ssmlGender", ""), "głos")
    return f"{voice['name'].rsplit('-', 1)[-1]} ({gender})"


class GoogleSpeech:
    """Klasa jest klientem REST usług mowy Google Cloud."""

    def __init__(
        self, key_file: Path, ffmpeg: str = "ffmpeg", http: httpx.Client | None = None
    ) -> None:
        self._key_file = key_file
        self._ffmpeg = ffmpeg
        self._http = http or httpx.Client(timeout=TIMEOUT)
        self._voices: list[Voice] = []
        self._voices_at = 0.0
        self._lock = threading.Lock()

    def available(self) -> bool:
        return bool(read_key(self._key_file))

    def _key(self) -> str:
        key = read_key(self._key_file)
        if not key:
            raise GoogleSpeechError(f"Brak klucza Google Cloud ({self._key_file}).")
        return key

    def _post(self, url: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = self._http.post(url, json=payload, headers={"x-goog-api-key": self._key()})
        except httpx.HTTPError as error:
            raise GoogleSpeechError(
                f"Brak połączenia z Google Cloud: {error.__class__.__name__}"
            ) from error
        if response.status_code != 200:
            try:
                message = response.json().get("error", {}).get("message", "")
            except ValueError:
                message = response.text[:200]
            raise GoogleSpeechError(f"Google Cloud HTTP {response.status_code}: {message[:300]}")
        result: dict[str, Any] = response.json()
        return result

    def voices(self) -> list[Voice]:
        """Metoda zwraca polskie głosy (najlepsza dostępna rodzina), z pamięcią podręczną."""
        with self._lock:
            if self._voices and time.monotonic() - self._voices_at < VOICES_TTL_SECONDS:
                return self._voices
            try:
                response = self._http.get(
                    f"{TTS_URL}/voices",
                    params={"languageCode": LANGUAGE},
                    headers={"x-goog-api-key": self._key()},
                )
                response.raise_for_status()
                listed = response.json().get("voices", [])
            except (httpx.HTTPError, GoogleSpeechError) as error:
                logger.warning("Nie udało się pobrać listy głosów Google: %s", error)
                return self._voices
            chosen: list[dict[str, Any]] = []
            for family in VOICE_FAMILIES:
                chosen = [voice for voice in listed if f"-{family}-" in voice.get("name", "")]
                if chosen:
                    break
            ordered = sorted(chosen, key=lambda v: (v.get("ssmlGender") != "FEMALE", v["name"]))
            self._voices = [
                Voice(
                    id=f"{VOICE_PREFIX}{voice['name']}",
                    name=_voice_label(voice),
                    engine=ENGINE_NAME,
                )
                for voice in ordered
            ]
            self._voices_at = time.monotonic()
            return self._voices

    def speak(self, text: str, voice_id: str, speed: float = 1.0) -> bytes:
        """Synteza do MP3."""
        payload = {
            "input": {"text": text},
            "voice": {"languageCode": LANGUAGE, "name": voice_id.removeprefix(VOICE_PREFIX)},
            "audioConfig": {
                "audioEncoding": "MP3",
                "speakingRate": max(MIN_SPEED, min(speed, MAX_SPEED)),
            },
        }
        data = self._post(f"{TTS_URL}/text:synthesize", payload)
        return base64.b64decode(data["audioContent"])

    def _pcm16k(self, audio: Path) -> bytes:
        command = [self._ffmpeg, "-loglevel", "error", "-i", str(audio)]
        command += ["-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
        completed = subprocess.run(
            command, capture_output=True, timeout=CONVERSION_TIMEOUT_SECONDS, check=False
        )
        if completed.returncode != 0:
            raise ValueError("Nie udało się odczytać nagrania.")
        return completed.stdout

    def transcribe(self, audio: Path, language: str = "pl") -> tuple[str, float]:
        """Rozpoznanie krótkiej wypowiedzi (do ok. minuty); zwraca tekst i czas trwania."""
        pcm = self._pcm16k(audio)
        duration = len(pcm) / PCM_BYTES_PER_SECOND
        if duration < MIN_RECOGNIZABLE_SECONDS:
            return "", duration
        payload = {
            "config": {
                "encoding": "LINEAR16",
                "sampleRateHertz": 16000,
                "languageCode": LANGUAGE if language in ("pl", "auto") else language,
                "model": "default",
                "enableAutomaticPunctuation": True,
            },
            "audio": {"content": base64.b64encode(pcm).decode("ascii")},
        }
        data = self._post(STT_URL, payload)
        text = " ".join(
            result["alternatives"][0].get("transcript", "").strip()
            for result in data.get("results", [])
            if result.get("alternatives")
        ).strip()
        return text, duration

    def close(self) -> None:
        self._http.close()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
