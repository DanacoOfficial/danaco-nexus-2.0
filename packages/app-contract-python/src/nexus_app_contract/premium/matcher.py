# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/src/nexus_app_contract/premium/matcher.py
# Responsibility:   Implements matcher.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rozpoznawanie żądań do hostów i tras usług Premium na podstawie `premium-targets.json`."""

import json
import posixpath
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from nexus_app_contract.targets import validate_targets


@dataclass(frozen=True)
class Target:
    id: str
    host: str
    base_path: str
    api_prefix: str


def _normalized_path(path: str) -> str:
    decoded = unquote(path)
    normalized = posixpath.normpath(decoded) if decoded else "/"
    if decoded.endswith("/") and not normalized.endswith("/"):
        normalized += "/"
    return normalized if normalized.startswith("/") else f"/{normalized}"


def _under(path: str, prefix: str) -> bool:
    return path == prefix.rstrip("/") or path.startswith(prefix.rstrip("/") + "/")


class EgressTargets:
    def __init__(self, document: Mapping[str, Any]) -> None:
        errors = validate_targets(document)
        if errors:
            raise ValueError(f"premium-targets.json niezgodny ze schematem: {errors[0]}")
        self.targets = tuple(Target(**target) for target in document["targets"])

    def find(self, url: str) -> Target | None:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        path = _normalized_path(parts.path)
        for target in self.targets:
            if _under(path, target.api_prefix):
                return target
        for target in self.targets:
            if host == target.host and (not target.base_path or _under(path, target.base_path)):
                return target
        return None


def load_targets(path: Path) -> EgressTargets:
    return EgressTargets(json.loads(path.read_text(encoding="utf-8")))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
