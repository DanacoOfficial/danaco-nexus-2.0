# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/storage/test_limits.py
# Responsibility:   Implements test_limits.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from nexus_builder_domain.storage.limits import MEGABYTE, SiteLimits


def test_defaults_follow_architecture() -> None:
    limits = SiteLimits()
    assert MEGABYTE == 1_048_576
    assert limits.max_site_bytes == 200 * 1_048_576
    assert limits.max_file_bytes == 50 * 1_048_576
    assert limits.max_text_bytes == 2 * 1_048_576
    assert (limits.max_files, limits.max_depth, limits.max_versions) == (2000, 8, 50)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
