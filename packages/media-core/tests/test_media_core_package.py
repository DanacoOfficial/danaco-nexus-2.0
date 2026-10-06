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
