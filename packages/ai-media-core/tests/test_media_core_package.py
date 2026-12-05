# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/tests/test_media_core_package.py
# Responsibility:   Implements test_media_core_package.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import subprocess
import sys

import nexus_media

ISOLATION_CHECK = (
    "import sys, nexus_media; "
    "sys.exit(any(name.startswith(('nexus_video', 'nexus_audio')) for name in sys.modules))"
)


def test_version_comes_from_package_metadata() -> None:
    assert nexus_media.__version__ == "0.0.0"


def test_package_imports_without_modules_using_it() -> None:
    result = subprocess.run([sys.executable, "-c", ISOLATION_CHECK], check=False)
    assert result.returncode == 0

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
