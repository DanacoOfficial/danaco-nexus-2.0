#!/usr/bin/python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/cli_profiles/hooks/bash_approval.py
# Responsibility:   Implements bash_approval.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Hook PreToolUse (Bash) sesji Kod: zgoda na polecenie albo odmowa z powodem.

Piaskownica Bash Claude Code nie startuje wewnątrz piaskownicy agenta, więc tryb ``acceptEdits``
bez reguły ``allow`` odrzucałby każde polecenie. Hook odmawia poleceń z listy poniżej (każdy człon
potoku i łańcucha, także w ``$(…)`` i ``bash -c``), resztę zatwierdza. Błąd hooka niczego nie
zatwierdza. Wejście: JSON zdarzenia na stdin; wyjście: JSON z ``permissionDecision``.
"""

import json
import re
import shlex
import sys

FORBIDDEN_PROGRAMS = {
    "sudo",
    "su",
    "doas",
    "pkexec",
    "ssh",
    "scp",
    "sftp",
    "rsync",
    "nc",
    "ncat",
    "netcat",
    "socat",
    "telnet",
    "systemctl",
    "curl",
    "wget",
}
FORBIDDEN_SUBCOMMANDS = {
    ("git", "push"),
    ("git", "fetch"),
    ("git", "pull"),
    ("git", "remote"),
    ("npm", "publish"),
}
SHELLS = {"bash", "sh", "dash", "zsh"}
WRAPPERS = {"env", "nohup", "nice", "timeout", "time", "command", "exec", "xargs", "stdbuf"}
MAX_SHELL_DEPTH = 3


def segments(command: str) -> list[list[str]]:
    """Funkcja zwraca człony polecenia powłoki rozdzielone ``&&``, ``||``, ``;``, ``|``, nowym
    wierszem i ``$(…)``."""
    text = re.sub(r"\$\(|`|\)", " ; ", command)
    result = []
    for piece in re.split(r"&&|\|\||[;|\n&]", text):
        try:
            words = shlex.split(piece, comments=True)
        except ValueError:
            words = piece.split()
        if words:
            result.append(words)
    return result


def strip_wrappers(words: list[str]) -> list[str]:
    """Pomija przypisania zmiennych i opakowania (``env``, ``timeout 10``) przed właściwym
    programem."""
    while words and ("=" in words[0] and not words[0].startswith("=") or words[0] in WRAPPERS):
        words = words[1:]
        while words and (words[0].startswith("-") or words[0].replace(".", "").isdigit()):
            words = words[1:]
    return words


def segment_denial(words: list[str], depth: int) -> str:
    """Powód odmowy dla jednego członu polecenia; pusty, gdy człon jest dozwolony."""
    program = words[0].rsplit("/", 1)[-1]
    if program in FORBIDDEN_PROGRAMS:
        return f"polecenie {program} jest w sesji Kod niedostępne"
    if len(words) > 1 and (program, words[1]) in FORBIDDEN_SUBCOMMANDS:
        return f"polecenie {program} {words[1]} jest w sesji Kod niedostępne"
    if program in SHELLS and "-c" in words and depth < MAX_SHELL_DEPTH:
        index = words.index("-c")
        if index + 1 < len(words):
            return denial_reason(words[index + 1], depth + 1)
    return ""


def denial_reason(command: str, depth: int = 0) -> str:
    for words in segments(command):
        words = strip_wrappers(words)
        if not words:
            continue
        reason = segment_denial(words, depth)
        if reason:
            return reason
    return ""


def main() -> int:
    event = json.load(sys.stdin)
    if event.get("tool_name") != "Bash":
        return 0
    command = str((event.get("tool_input") or {}).get("command") or "")
    reason = denial_reason(command)
    decision = {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny" if reason else "allow",
        "permissionDecisionReason": reason or "polecenie w piaskownicy sesji Kod Nexusa",
    }
    print(json.dumps({"hookSpecificOutput": decision}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
