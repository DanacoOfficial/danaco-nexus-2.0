# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/stripe/metrics.py
# Responsibility:   Implements metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Metryki wywołań Stripe w formacie tekstowym Prometheus (liczniki i histogram czasu)."""

from __future__ import annotations

from collections import defaultdict

BUCKETS = (0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 20.0)

_requests: defaultdict[tuple[str, str, str], int] = defaultdict(int)
_durations: defaultdict[tuple[str, str], list[float]] = defaultdict(
    lambda: [0.0, 0.0, *([0.0] * len(BUCKETS))]
)


def record(method: str, path_template: str, status: str, seconds: float) -> None:
    """Zlicza wywołanie; `status` to kod HTTP albo `network_error`."""
    _requests[(method, path_template, status)] += 1
    state = _durations[(method, path_template)]
    state[0] += 1
    state[1] += seconds
    for index, bound in enumerate(BUCKETS):
        if seconds <= bound:
            state[2 + index] += 1


def reset() -> None:
    _requests.clear()
    _durations.clear()


def render() -> str:
    lines = ["# TYPE nexus_billing_stripe_requests_total counter"]
    for (method, path, status), count in sorted(_requests.items()):
        labels = f'method="{method}",path_template="{path}",status="{status}"'
        lines.append(f"nexus_billing_stripe_requests_total{{{labels}}} {count}")
    lines.append("# TYPE nexus_billing_stripe_request_duration_seconds histogram")
    for (method, path), state in sorted(_durations.items()):
        base = f'method="{method}",path_template="{path}"'
        for index, bound in enumerate(BUCKETS):
            lines.append(
                f'nexus_billing_stripe_request_duration_seconds_bucket{{{base},le="{bound}"}} '
                f"{int(state[2 + index])}"
            )
        lines.append(
            f'nexus_billing_stripe_request_duration_seconds_bucket{{{base},le="+Inf"}} {int(state[0])}'
        )
        lines.append(f"nexus_billing_stripe_request_duration_seconds_sum{{{base}}} {state[1]}")
        lines.append(
            f"nexus_billing_stripe_request_duration_seconds_count{{{base}}} {int(state[0])}"
        )
    return "\n".join(lines) + "\n"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
