from nexus_studio_domain import API_PREFIX, COMPONENT_ID, INTERNAL_API_PREFIX


def test_prefixes_follow_component_id() -> None:
    assert API_PREFIX == f"/api/{COMPONENT_ID}/v1"
    assert INTERNAL_API_PREFIX == f"{API_PREFIX}/internal"
