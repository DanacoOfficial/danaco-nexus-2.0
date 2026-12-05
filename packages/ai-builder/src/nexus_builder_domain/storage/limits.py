# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_domain/storage/limits.py
# Responsibility:   Implements limits.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Limity magazynu stron; wartości domyślne z rozdziału „Limity i rozliczenie zużycia” architektury modułu."""

from dataclasses import dataclass

MEGABYTE = 1024 * 1024


@dataclass(frozen=True)
class SiteLimits:
    max_site_bytes: int = 200 * MEGABYTE
    max_file_bytes: int = 50 * MEGABYTE
    max_text_bytes: int = 2 * MEGABYTE
    max_files: int = 2000
    max_depth: int = 8
    max_versions: int = 50

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
