# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/test_idempotency.py
# Responsibility:   Implements test_idempotency.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from nexus_api_contracts import idempotency
from nexus_api_contracts.problems import ProblemError

KEY = "0f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b"
RESPONSE = idempotency.StoredResponse(201, {"Content-Type": "application/json"}, b"{}")


def guard(clock=None):
    store = idempotency.InMemoryIdempotencyStore(clock=clock or (lambda: 0.0))
    return idempotency.IdempotencyGuard(store)


def begin(g, body=b"a", key=KEY, **kwargs):
    return g.begin(principal="u1", method="post", path="/x", key=key, body=body, **kwargs)


def test_first_request_proceeds_and_repeat_replays_stored_response():
    g = guard()
    decision = begin(g)
    assert decision.replay is None
    g.complete(decision, RESPONSE)
    again = begin(g)
    assert again.replay == RESPONSE
    assert again.replay_headers() == {"Idempotent-Replayed": "true"}


def test_same_key_with_other_body_is_rejected():
    g = guard()
    g.complete(begin(g), RESPONSE)
    with pytest.raises(ProblemError) as error:
        begin(g, body=b"b")
    assert error.value.code == "idempotency-key-reused"


def test_request_in_progress_gives_conflict_with_retry_after():
    g = guard()
    begin(g)
    with pytest.raises(ProblemError) as error:
        begin(g)
    assert error.value.code == "conflict"
    assert error.value.extensions["retry_after_seconds"] == 1


def test_released_key_can_be_reused():
    g = guard()
    decision = begin(g)
    g.release(decision)
    assert begin(g).replay is None


def test_record_expires_after_ttl():
    now = [0.0]
    g = guard(clock=lambda: now[0])
    g.complete(begin(g), RESPONSE)
    now[0] = idempotency.TTL_SECONDS + 1
    assert begin(g).replay is None


def test_scope_separates_principals_and_paths():
    g = guard()
    g.complete(begin(g), RESPONSE)
    other = g.begin(principal="u2", method="POST", path="/x", key=KEY, body=b"a")
    assert other.replay is None


@pytest.mark.parametrize("key", [None, "nie-uuid"])
def test_missing_or_invalid_key_is_validation_error(key):
    with pytest.raises(ProblemError) as error:
        begin(guard(), key=key)
    assert error.value.code == "validation-failed"


def test_optional_key_may_be_absent():
    assert begin(guard(), key=None, required=False) is None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
