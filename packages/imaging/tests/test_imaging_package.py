import subprocess
import sys

ISOLATION_CHECK = (
    "import sys, nexus_imaging; "
    "sys.exit(any(name.startswith('nexus_studio') for name in sys.modules))"
)


def test_package_imports_without_other_modules() -> None:
    result = subprocess.run([sys.executable, "-c", ISOLATION_CHECK], check=False)
    assert result.returncode == 0
