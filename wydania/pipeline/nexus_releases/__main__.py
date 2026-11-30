# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Punkt wejścia `python -m nexus_releases`."""

from __future__ import annotations

import sys

from .cli import main

sys.exit(main())
