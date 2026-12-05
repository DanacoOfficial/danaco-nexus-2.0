# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/idempotency.py
# Responsibility:   Implements idempotency.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`Idempotency-Key` (overview.md, załącznik „Konwencje API”, sekcja „Idempotencja”): UUID od klienta, odpowiedź zapisana na 24 h, powtórka bez skutku."""

import hashlib
import re
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Protocol

from nexus_api_contracts.problems import ProblemError

HEADER = "Idempotency-Key"
REPLAYED_HEADER = "Idempotent-Replayed"
TTL_SECONDS = 24 * 3600
IN_PROGRESS_RETRY_SECONDS = 1
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)


@dataclass(frozen=True)
class StoredResponse:
    status: int
    headers: Mapping[str, str]
    body: bytes


@dataclass
class Record:
    fingerprint: str
    response: StoredResponse | None
    expires_at: float


class IdempotencyStore(Protocol):
    def reserve(self, scope: str, fingerprint: str, ttl: float) -> Record | None:
        """Rezerwuje klucz; zwraca istniejący, nieprzeterminowany zapis albo `None`, gdy zarezerwowano nowy."""

    def complete(self, scope: str, response: StoredResponse) -> None: ...

    def release(self, scope: str) -> None: ...


class InMemoryIdempotencyStore:
    """Magazyn w pamięci procesu; składnik w produkcji podaje własny magazyn w swojej bazie."""

    def __init__(self, clock: Callable[[], float] = time.time):
        self._clock = clock
        self._records: dict[str, Record] = {}
        self._lock = threading.Lock()

    def reserve(self, scope: str, fingerprint: str, ttl: float) -> Record | None:
        with self._lock:
            existing = self._records.get(scope)
            if existing is not None and existing.expires_at > self._clock():
                return existing
            self._records[scope] = Record(fingerprint, None, self._clock() + ttl)
            return None

    def complete(self, scope: str, response: StoredResponse) -> None:
        with self._lock:
            self._records[scope].response = response

    def release(self, scope: str) -> None:
        with self._lock:
            self._records.pop(scope, None)


@dataclass(frozen=True)
class Decision:
    scope: str
    replay: StoredResponse | None

    def replay_headers(self) -> dict[str, str]:
        return {REPLAYED_HEADER: "true"} if self.replay else {}


def _invalid_key(code: str, detail: str) -> ProblemError:
    return ProblemError(
        "validation-failed",
        detail,
        errors=[{"pointer": f"#/header/{HEADER}", "detail": detail, "code": code}],
    )


class IdempotencyGuard:
    def __init__(self, store: IdempotencyStore, ttl: float = TTL_SECONDS):
        self._store = store
        self._ttl = ttl

    def begin(
        self,
        *,
        principal: str,
        method: str,
        path: str,
        key: str | None,
        body: bytes,
        required: bool = True,
    ) -> Decision | None:
        if key is None:
            if required:
                raise _invalid_key(
                    "idempotency_key_required", "Nagłówek Idempotency-Key jest wymagany."
                )
            return None
        if not _UUID.fullmatch(key):
            raise _invalid_key(
                "idempotency_key_invalid", "Idempotency-Key musi być identyfikatorem UUID."
            )
        scope = f"{principal}|{method.upper()} {path}|{key.lower()}"
        fingerprint = hashlib.sha256(body).hexdigest()
        existing = self._store.reserve(scope, fingerprint, self._ttl)
        if existing is None:
            return Decision(scope, None)
        if existing.fingerprint != fingerprint:
            raise ProblemError(
                "idempotency-key-reused",
                "Ten klucz idempotencji został już użyty z inną treścią żądania.",
            )
        if existing.response is None:
            raise ProblemError(
                "conflict",
                "Żądanie z tym kluczem jest jeszcze przetwarzane.",
                conflict="idempotency_in_progress",
                retry_after_seconds=IN_PROGRESS_RETRY_SECONDS,
            )
        return Decision(scope, existing.response)

    def complete(self, decision: Decision, response: StoredResponse) -> None:
        self._store.complete(decision.scope, response)

    def release(self, decision: Decision) -> None:
        self._store.release(decision.scope)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
