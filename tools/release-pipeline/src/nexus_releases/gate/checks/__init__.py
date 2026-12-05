# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Kontrole jakości; import pakietu rejestruje wszystkie kontrole."""

from . import (  # noqa: F401
    accessibility,
    analysis,
    app_registry,
    build,
    cleanup,
    code_size,
    contracts,
    dependencies,
    environment,
    free_without_ai,
    internal_packages,
    language,
    languages,
    migrations,
    package_versions,
    python,
    scripts,
    secrets_scan,
    template_files,
    testing,
    tool_versions,
)
