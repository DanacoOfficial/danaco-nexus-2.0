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
