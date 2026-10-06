from nexus_cloud import ports

COMPONENT_PORT_BLOCK = range(9290, 9300)


def test_ports_are_distinct_and_in_component_block() -> None:
    used = [ports.API_PORT, ports.INTERNAL_PORT, ports.NEXTCLOUD_PORT]
    assert len(set(used)) == len(used)
    assert all(port in COMPONENT_PORT_BLOCK for port in used)


def test_api_prefix_is_versioned() -> None:
    assert ports.API_PREFIX == "/api/cloud/v1"
