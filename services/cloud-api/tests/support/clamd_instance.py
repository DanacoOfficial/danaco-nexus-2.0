# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/support/clamd_instance.py
# Responsibility:   Implements clamd_instance.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Prywatny demon ClamAV z jedną sygnaturą testową; nie dotyka demona systemowego.

Profil AppArmor wiąże się ze ścieżką `/usr/sbin/clamd` i blokuje odczyt konfiguracji z katalogu
tymczasowego, dlatego instancja uruchamia roboczą kopię pliku wykonywalnego z własnego katalogu.
"""

import shutil
import subprocess
import tempfile
import time
from pathlib import Path

CLAMD = shutil.which("clamd") or ("/usr/sbin/clamd" if Path("/usr/sbin/clamd").exists() else None)
SIGNATURE = "Nexus.Cloud.Probe:0:*:6e6578757363"
STARTUP_ATTEMPTS = 200


def available() -> bool:
    return CLAMD is not None


class ClamdInstance:
    def __init__(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="nx-cloud-clamd-"))
        self.socket = str(self.root / "clamd.sock")
        self._process: subprocess.Popen[bytes] | None = None

    def start(self) -> None:
        (self.root / "db").mkdir(exist_ok=True)
        (self.root / "db" / "probe.ndb").write_text(SIGNATURE + "\n", encoding="utf-8")
        executable = self.root / "clamd"
        shutil.copy2(str(CLAMD), executable)
        config = self.root / "clamd.conf"
        config.write_text(
            f"LocalSocket {self.socket}\nDatabaseDirectory {self.root / 'db'}\n"
            f"Foreground yes\nLogFile {self.root / 'clamd.log'}\nPidFile {self.root / 'pid'}\n",
            encoding="utf-8",
        )
        self._process = subprocess.Popen(
            [str(executable), "-c", str(config)], stdout=subprocess.DEVNULL
        )
        for _ in range(STARTUP_ATTEMPTS):
            if Path(self.socket).exists():
                return
            time.sleep(0.1)
        raise AssertionError("clamd nie utworzył gniazda")

    def stop(self) -> None:
        if self._process is not None:
            self._process.terminate()
            self._process.wait(timeout=30)
            self._process = None

    def destroy(self) -> None:
        self.stop()
        shutil.rmtree(self.root, ignore_errors=True)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
