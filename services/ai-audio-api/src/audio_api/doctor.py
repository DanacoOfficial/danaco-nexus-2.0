# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-audio-api/src/audio_api/doctor.py
# Responsibility:   Implements doctor.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `audio-doctor`: wczytuje modele mowy i wypisuje raport JSON."""

import argparse
import json
import sys
from collections.abc import Sequence

from nexus_audio_api.doctor import run_doctor
from nexus_audio_api.engines.in_process_engine import InProcessVoiceEngine
from nexus_audio_api.settings import Settings


def run(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="audio-doctor", description=__doc__)
    parser.add_argument(
        "--no-warm-up",
        action="store_true",
        help="nie wczytuje modeli, tylko raportuje stan procesu",
    )
    arguments = parser.parse_args(argv)
    engine = InProcessVoiceEngine(Settings.from_environment())
    report = run_doctor(engine, warm_up=not arguments.no_warm_up)
    json.dump(report.as_dict(), sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if report.ok else 1


def main() -> None:
    raise SystemExit(run())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
