from nexus_builder_domain.storage.limits import MEGABYTE, SiteLimits


def test_defaults_follow_architecture() -> None:
    limits = SiteLimits()
    assert MEGABYTE == 1_048_576
    assert limits.max_site_bytes == 200 * 1_048_576
    assert limits.max_file_bytes == 50 * 1_048_576
    assert limits.max_text_bytes == 2 * 1_048_576
    assert (limits.max_files, limits.max_depth, limits.max_versions) == (2000, 8, 50)
