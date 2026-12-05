# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/timeline/validation.py
# Responsibility:   Implements validation.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Walidacja dokumentu osi czasu: schemat, wersja schematu i spójność elementów."""

from collections import defaultdict
from collections.abc import Collection, Iterable
from dataclasses import dataclass

from pydantic import ValidationError

from .model import (
    SCHEMA_VERSION,
    AudioSettings,
    CameraMove,
    Item,
    Timeline,
    TrackKind,
)

SOURCES_BY_TRACK_KIND: dict[TrackKind, frozenset[str]] = {
    TrackKind.VIDEO: frozenset({"clip", "template"}),
    TrackKind.OVERLAY: frozenset({"clip", "template"}),
    TrackKind.TEXT: frozenset({"text"}),
    TrackKind.AUDIO: frozenset({"clip", "voice_line", "library_item"}),
}
CAMERA_TRACK_KINDS = frozenset({TrackKind.VIDEO, TrackKind.OVERLAY})
DEFAULT_AUDIO_SETTINGS = AudioSettings()


@dataclass(frozen=True)
class Issue:
    """Klasa opisuje pojedyncze naruszenie: ścieżkę w dokumencie, kod maszynowy i opis dla
    człowieka."""

    path: str
    code: str
    message: str


class TimelineInvalid(ValueError):
    def __init__(self, issues: list[Issue]) -> None:
        super().__init__("; ".join(f"{issue.path}: {issue.message}" for issue in issues))
        self.issues = issues


def _format_path(parts: Iterable[str | int]) -> str:
    return "$" + "".join(f"[{part}]" if isinstance(part, int) else f".{part}" for part in parts)


def _schema_issues(error: ValidationError) -> list[Issue]:
    return [
        Issue(_format_path(entry["loc"]), f"schema.{entry['type']}", entry["msg"])
        for entry in error.errors()
    ]


def _version_issues(data: object) -> list[Issue]:
    if not isinstance(data, dict):
        return [Issue("$", "schema.type", "Dokument osi czasu musi być obiektem JSON.")]
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        return [
            Issue(
                "$.schema_version",
                "unsupported_schema_version",
                f"Obsługiwana wersja schematu to {SCHEMA_VERSION}, otrzymano {version!r}.",
            )
        ]
    return []


def _identity_issues(timeline: Timeline) -> list[Issue]:
    issues: list[Issue] = []
    for label, ids in (
        ("tracks", [track.id for track in timeline.tracks]),
        ("items", [item.id for item in timeline.items]),
    ):
        seen: set[str] = set()
        for index, identifier in enumerate(ids):
            if identifier in seen:
                issues.append(
                    Issue(
                        f"$.{label}[{index}].id",
                        f"duplicate_{label[:-1]}_id",
                        f"Identyfikator „{identifier}” występuje więcej niż raz.",
                    )
                )
            seen.add(identifier)
    return issues


def _item_issues(index: int, item: Item, kind: TrackKind) -> list[Issue]:
    base = f"$.items[{index}]"
    issues: list[Issue] = []
    if item.source.kind not in SOURCES_BY_TRACK_KIND[kind]:
        issues.append(
            Issue(
                f"{base}.source.kind",
                "source_not_allowed_on_track",
                f"Źródło „{item.source.kind}” nie może leżeć na ścieżce typu „{kind}”.",
            )
        )
    if item.effects.camera != CameraMove.NONE and kind not in CAMERA_TRACK_KINDS:
        issues.append(
            Issue(
                f"{base}.effects.camera",
                "camera_not_allowed",
                "Ruch kamery jest możliwy tylko na ścieżkach video i overlay.",
            )
        )
    if item.effects.transition_in is not None and kind != TrackKind.VIDEO:
        issues.append(
            Issue(
                f"{base}.effects.transition_in",
                "transition_not_allowed",
                "Przejście jest możliwe tylko na ścieżce video.",
            )
        )
    if item.audio != DEFAULT_AUDIO_SETTINGS and kind != TrackKind.AUDIO:
        issues.append(
            Issue(
                f"{base}.audio",
                "audio_settings_not_allowed",
                "Ustawienia dźwięku są możliwe tylko na ścieżce audio.",
            )
        )
    if item.audio.fade_in_ms + item.audio.fade_out_ms > item.duration_ms:
        issues.append(
            Issue(
                f"{base}.audio",
                "fade_exceeds_duration",
                "Narastanie i wyciszanie razem są dłuższe niż element.",
            )
        )
    return issues


def _placement_issues(timeline: Timeline, allowed: Collection[TrackKind] | None) -> list[Issue]:
    kinds: dict[str, TrackKind] = {}
    for track in timeline.tracks:
        kinds.setdefault(track.id, track.kind)
    issues: list[Issue] = []
    for track in timeline.tracks:
        if allowed is not None and track.kind not in allowed:
            issues.append(
                Issue(
                    "$.tracks",
                    "track_kind_not_allowed",
                    f"Ścieżka „{track.id}” typu „{track.kind}” nie jest dozwolona w tym projekcie.",
                )
            )
    for index, item in enumerate(timeline.items):
        kind = kinds.get(item.track)
        if kind is None:
            issues.append(
                Issue(
                    f"$.items[{index}].track",
                    "unknown_track",
                    f"Ścieżka „{item.track}” nie istnieje.",
                )
            )
            continue
        issues.extend(_item_issues(index, item, kind))
    return issues


def _transition_issues(index: int, item: Item, previous: Item | None) -> list[Issue]:
    transition = item.effects.transition_in
    base = f"$.items[{index}]"
    if previous is None:
        return (
            [
                Issue(
                    f"{base}.effects.transition_in",
                    "transition_without_previous",
                    "Przejście wymaga poprzedniego elementu na tej samej ścieżce.",
                )
            ]
            if transition
            else []
        )
    overlap = max(0, previous.end_ms - item.start_ms)
    expected = transition.duration_ms if transition else 0
    if overlap != expected:
        return [
            Issue(
                f"{base}.start_ms",
                "overlap",
                f"Nakładanie na poprzedni element to {overlap} ms, a przejście: {expected} ms.",
            )
        ]
    if transition and transition.duration_ms * 2 > min(item.duration_ms, previous.duration_ms):
        return [
            Issue(
                f"{base}.effects.transition_in",
                "transition_too_long",
                "Przejście może trwać najwyżej połowę krótszego z sąsiednich elementów.",
            )
        ]
    return []


def _video_track_issues(timeline: Timeline) -> list[Issue]:
    video_ids = {track.id for track in timeline.tracks if track.kind == TrackKind.VIDEO}
    grouped: dict[str, list[tuple[int, Item]]] = defaultdict(list)
    for index, item in enumerate(timeline.items):
        if item.track in video_ids:
            grouped[item.track].append((index, item))
    issues: list[Issue] = []
    for entries in grouped.values():
        entries.sort(key=lambda entry: (entry[1].start_ms, entry[0]))
        earlier_end = 0
        for position, (index, item) in enumerate(entries):
            previous = entries[position - 1][1] if position else None
            issues.extend(_transition_issues(index, item, previous))
            if earlier_end > item.start_ms:
                issues.append(
                    Issue(
                        f"$.items[{index}].start_ms",
                        "overlap",
                        "Element nakłada się na wcześniejszy element tej ścieżki.",
                    )
                )
            if previous is not None:
                earlier_end = max(earlier_end, previous.end_ms)
    return issues


def validate_timeline(
    data: object, *, allowed_track_kinds: Collection[TrackKind] | None = None
) -> list[Issue]:
    """Zwraca wszystkie naruszenia dokumentu; pusta lista oznacza dokument poprawny.

    `allowed_track_kinds` zawęża typy ścieżek do tych, które dopuszcza rodzaj projektu
    (projekt audio ma wyłącznie ścieżki audio).
    """
    issues = _version_issues(data)
    if issues:
        return issues
    try:
        timeline = Timeline.model_validate(data)
    except ValidationError as error:
        return _schema_issues(error)
    return [
        *_identity_issues(timeline),
        *_placement_issues(timeline, allowed_track_kinds),
        *_video_track_issues(timeline),
    ]


def parse_timeline(
    data: object, *, allowed_track_kinds: Collection[TrackKind] | None = None
) -> Timeline:
    """Wczytuje dokument albo zgłasza `TimelineInvalid` z pełną listą naruszeń."""
    issues = validate_timeline(data, allowed_track_kinds=allowed_track_kinds)
    if issues:
        raise TimelineInvalid(issues)
    return Timeline.model_validate(data)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
