# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/turns.py
# Responsibility:   Implements turns.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Składanie historii rozmowy w tury do wyświetlenia w czacie."""

from __future__ import annotations

import uuid
from typing import Any

from nexus_agent.db import (
    Message,
    Run,
    ToolCall,
)
from nexus_agent.engine import follow_ups
from nexus_agent.engine.stream_parser import denial_data


def _denials(messages: list[Message]) -> dict[str, dict[str, str]]:
    """Odmowy dla konta próbnego (``browser_*``): po odświeżeniu czatu krok znów dostaje „Zobacz
    plany”."""
    denial: dict[str, dict[str, str]] = {}
    for message in messages:
        if message.kind != "tool_results":
            continue
        for block in message.content:
            data = None if block.get("is_error") else denial_data(block)
            if data:
                denial[str(block.get("tool_use_id", ""))] = data
    return denial


class _TurnBuilder:
    """Składa tury kolejnych wiadomości; ostatnia tura agenta rośnie, dopóki trwa ten
    sam przebieg."""

    def __init__(
        self,
        files: dict[str, dict[str, Any]],
        calls: dict[str, ToolCall],
        runs: dict[uuid.UUID, Run],
        denial: dict[str, dict[str, str]],
    ) -> None:
        self.turns: list[dict[str, Any]] = []
        self._files = files
        self._calls = calls
        self._runs = runs
        self._denial = denial

    def _files_of(self, ids: list[str]) -> list[dict[str, Any]]:
        return [self._files[file_id] for file_id in ids if file_id in self._files]

    def agent_turn(self, message: Message) -> dict[str, Any]:
        """Tura agenta dla przebiegu wiadomości: ostatnia, jeśli to ten sam przebieg,
        inaczej nowa."""
        previous = self.turns[-1] if self.turns else None
        if (
            previous is None
            or previous["type"] != "assistant"
            or previous["run_id"] != str(message.run_id)
        ):
            run = self._runs.get(message.run_id) if message.run_id else None
            previous = {
                "type": "assistant",
                "run_id": str(message.run_id) if message.run_id else None,
                "items": [],
                "status": run.status if run else "done",
                "error": run.error if run else "",
                "created_at": message.created_at.isoformat(),
            }
            self.turns.append(previous)
        return previous

    def add_follow_up(self, message: Message) -> None:
        """Dopisek z czasu pracy należy do tury agenta, w którą wpadł — jako osobna tura użytkownika
        rozciąłby ją na dwie z tym samym przebiegiem."""
        meta = message.meta or {}
        self.agent_turn(message)["items"].append(
            {
                "kind": "dopisek",
                "id": message.id,
                "text": meta.get("text", ""),
                "files": self._files_of(meta.get("file_ids", [])),
                "stan": follow_ups.state(message),
            }
        )

    def add_user(self, message: Message) -> None:
        meta = message.meta or {}
        self.turns.append(
            {
                "type": "user",
                "id": message.id,
                "text": meta.get("text", ""),
                "voice": bool(meta.get("voice")),
                "run_id": str(message.run_id) if message.run_id else None,
                "files": self._files_of(meta.get("file_ids", [])),
                "created_at": message.created_at.isoformat(),
            }
        )

    def add_tool_step(self, turn: dict[str, Any], block: dict[str, Any]) -> None:
        call = self._calls.get(block.get("id", ""))
        step: dict[str, Any] = {
            "kind": "tool",
            "tool_use_id": block.get("id"),
            "name": block.get("name"),
            "status": call.status if call else "done",
            "summary": call.summary if call else "",
            "duration_ms": call.duration_ms if call else 0,
            "files": self._files_of(call.output_file_ids if call else []),
        }
        if data := self._denial.get(str(block.get("id", ""))):
            step["data"] = data
        turn["items"].append(step)

    def add_assistant(self, message: Message) -> None:
        turn = self.agent_turn(message)
        for block in message.content:
            kind = block.get("type")
            if kind == "text" and block.get("text"):
                turn["items"].append({"kind": "text", "text": block["text"]})
            elif kind == "thinking" and block.get("thinking"):
                turn["items"].append({"kind": "thinking", "text": block["thinking"]})
            elif kind == "tool_use":
                self.add_tool_step(turn, block)

    def add_waiting_runs(self) -> None:
        """Przebiegi bez żadnej wiadomości agenta (w kolejce, w toku) dostają pustą turę."""
        present = {turn["run_id"] for turn in self.turns if turn["type"] == "assistant"}
        for run_id, run in self._runs.items():
            if str(run_id) in present or run.status == "done":
                continue
            # Za ostatnią wiadomością zadania: zadanie w kolejce może mieć ich kilka (dopisane,
            # zanim ruszyło, albo przeniesione z poprzedniego zadania).
            position = next(
                (
                    index + 1
                    for index in range(len(self.turns) - 1, -1, -1)
                    if self.turns[index]["type"] == "user"
                    and self.turns[index].get("run_id") == str(run_id)
                ),
                len(self.turns),
            )
            self.turns.insert(
                position,
                {
                    "type": "assistant",
                    "run_id": str(run_id),
                    "items": [],
                    "status": run.status,
                    "error": run.error,
                    "created_at": run.created_at.isoformat(),
                },
            )


def build_turns(
    messages: list[Message],
    files: dict[str, dict[str, Any]],
    calls: dict[str, ToolCall],
    runs: dict[uuid.UUID, Run],
) -> list[dict[str, Any]]:
    """Składa historię Messages API w tury do wyświetlenia w czacie."""
    builder = _TurnBuilder(files, calls, runs, _denials(messages))
    for message in messages:
        if message.kind == "tool_results":
            continue
        if message.kind == "user" and follow_ups.state(message):
            builder.add_follow_up(message)
        elif message.kind == "user":
            builder.add_user(message)
        else:
            builder.add_assistant(message)
    builder.add_waiting_runs()
    return builder.turns

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
