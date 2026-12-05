# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_ports.py
# Responsibility:   Implements test_ports.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from nexus_cloud import ports

COMPONENT_PORT_BLOCK = range(9290, 9300)


def test_ports_are_distinct_and_in_component_block() -> None:
    used = [ports.API_PORT, ports.INTERNAL_PORT, ports.NEXTCLOUD_PORT]
    assert len(set(used)) == len(used)
    assert all(port in COMPONENT_PORT_BLOCK for port in used)


def test_api_prefix_is_versioned() -> None:
    assert ports.API_PREFIX == "/api/cloud/v1"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
