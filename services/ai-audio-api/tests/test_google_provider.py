# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/tests/test_google_provider.py
# Responsibility:   Implements test_google_provider.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import base64
import json
from pathlib import Path

import httpx
import pytest
from nexus_audio_api.engines.google_provider import GoogleSpeech, GoogleSpeechError


def _speech(
    tmp_path: Path, handler: httpx.MockTransport, key: str = "klucz", ffmpeg: str = "ffmpeg"
) -> GoogleSpeech:
    key_file = tmp_path / "klucz"
    if key:
        key_file.write_text(key + "\n", encoding="utf-8")
    return GoogleSpeech(key_file, ffmpeg=ffmpeg, http=httpx.Client(transport=handler))


def test_unavailable_without_key(tmp_path: Path) -> None:
    speech = _speech(tmp_path, httpx.MockTransport(lambda request: httpx.Response(500)), key="")
    assert not speech.available()
    with pytest.raises(GoogleSpeechError, match="Brak klucza"):
        speech.speak("tekst", "google:pl-PL-Chirp3-HD-Aoede")


def test_speak_sends_key_and_decodes_audio(tmp_path: Path) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"audioContent": base64.b64encode(b"MP3").decode()})

    speech = _speech(tmp_path, httpx.MockTransport(handler))
    assert speech.speak("Dzień dobry", "google:pl-PL-Chirp3-HD-Aoede", 9.0) == b"MP3"
    payload = json.loads(seen[0].content)
    assert seen[0].headers["x-goog-api-key"] == "klucz"
    assert payload["voice"]["name"] == "pl-PL-Chirp3-HD-Aoede"
    assert payload["audioConfig"]["speakingRate"] == 2.0


def test_error_response_is_reported(tmp_path: Path) -> None:
    body = {"error": {"message": "limit"}}
    speech = _speech(tmp_path, httpx.MockTransport(lambda r: httpx.Response(429, json=body)))
    with pytest.raises(GoogleSpeechError, match="429: limit"):
        speech.speak("x", "google:v")


def test_network_error_is_reported(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("brak sieci")

    speech = _speech(tmp_path, httpx.MockTransport(handler))
    with pytest.raises(GoogleSpeechError, match="ConnectError"):
        speech.speak("x", "google:v")


def test_voices_prefer_best_family_and_are_cached(tmp_path: Path) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        voices = [
            {"name": "pl-PL-Wavenet-A", "ssmlGender": "FEMALE"},
            {"name": "pl-PL-Chirp3-HD-Charon", "ssmlGender": "MALE"},
            {"name": "pl-PL-Chirp3-HD-Aoede", "ssmlGender": "FEMALE"},
        ]
        return httpx.Response(200, json={"voices": voices})

    speech = _speech(tmp_path, httpx.MockTransport(handler))
    listed = [(voice.id, voice.name) for voice in speech.voices()]
    assert listed == [
        ("google:pl-PL-Chirp3-HD-Aoede", "Aoede (kobieta)"),
        ("google:pl-PL-Chirp3-HD-Charon", "Charon (mężczyzna)"),
    ]
    speech.voices()
    assert calls == 1


def test_voices_failure_returns_cached_list(tmp_path: Path) -> None:
    speech = _speech(tmp_path, httpx.MockTransport(lambda r: httpx.Response(500)))
    assert speech.voices() == []


def _fake_ffmpeg(tmp_path: Path, script_body: str) -> str:
    script = tmp_path / "ffmpeg"
    script.write_text(f"#!/bin/sh\n{script_body}\n", encoding="utf-8")
    script.chmod(0o700)
    return str(script)


def test_transcribe_joins_results(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        results = [
            {"alternatives": [{"transcript": " Dzień dobry "}]},
            {"alternatives": []},
            {"alternatives": [{"transcript": "wszystkim"}]},
        ]
        return httpx.Response(200, json={"results": results})

    ffmpeg = _fake_ffmpeg(tmp_path, "head -c 64000 /dev/zero")
    speech = _speech(tmp_path, httpx.MockTransport(handler), ffmpeg=ffmpeg)
    assert speech.transcribe(tmp_path / "a.webm", "pl") == ("Dzień dobry wszystkim", 2.0)


def test_too_short_recording_is_not_sent(tmp_path: Path) -> None:
    ffmpeg = _fake_ffmpeg(tmp_path, "head -c 100 /dev/zero")
    speech = _speech(tmp_path, httpx.MockTransport(lambda r: httpx.Response(500)), ffmpeg=ffmpeg)
    assert speech.transcribe(tmp_path / "a.webm") == ("", 100 / 32000)


def test_unreadable_recording_is_rejected(tmp_path: Path) -> None:
    ffmpeg = _fake_ffmpeg(tmp_path, "exit 1")
    speech = _speech(tmp_path, httpx.MockTransport(lambda r: httpx.Response(500)), ffmpeg=ffmpeg)
    with pytest.raises(ValueError, match="odczytać nagrania"):
        speech.transcribe(tmp_path / "a.webm")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
