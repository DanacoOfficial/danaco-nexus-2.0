# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/nexus_audio_api/doctor.py
# Responsibility:   Implements doctor.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Raport kontrolny silników mowy: modele obecne, wczytane i zajęta pamięć procesu."""

import os
from dataclasses import dataclass
from pathlib import Path

from .engines.voice_engine import VoiceEngine

PROC_STATM = Path("/proc/self/statm")
PAGE_SIZE_NAME = "SC_PAGE_SIZE"


def resident_memory_bytes() -> int:
    """Funkcja zwraca pamięć rezydentną procesu w bajtach: tę samą wielkość co
    `process_resident_memory_bytes`."""
    fields = PROC_STATM.read_text(encoding="ascii").split()
    return int(fields[1]) * os.sysconf(PAGE_SIZE_NAME)


@dataclass(frozen=True)
class DoctorReport:
    models: dict[str, bool]
    failures: dict[str, str]
    stt_available: bool
    tts_available: bool
    resident_memory_bytes: int

    @property
    def ok(self) -> bool:
        return (
            self.stt_available
            and self.tts_available
            and not self.failures
            and all(self.models.values())
        )

    def as_dict(self) -> dict[str, object]:
        return {
            "status": "ok" if self.ok else "error",
            "stt_available": self.stt_available,
            "tts_available": self.tts_available,
            "models": self.models,
            "failures": self.failures,
            "resident_memory_bytes": self.resident_memory_bytes,
        }


def build_report(engine: VoiceEngine, failures: dict[str, str] | None = None) -> DoctorReport:
    return DoctorReport(
        models=engine.loaded_models(),
        failures=failures or {},
        stt_available=engine.stt_available(),
        tts_available=engine.tts_available(),
        resident_memory_bytes=resident_memory_bytes(),
    )


def run_doctor(engine: VoiceEngine, warm_up: bool = True) -> DoctorReport:
    """Rozgrzewa modele (gdy `warm_up`) i zwraca raport o wczytanych modelach."""
    failures = engine.warm_up() if warm_up else {}
    return build_report(engine, failures)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
