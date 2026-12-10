# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/support/valkey_instance.py
# Responsibility:   Implements valkey_instance.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Prawdziwa instancja Valkey (AOF, `noeviction`) na gnieździe uniksowym."""

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import valkey

VALKEY = shutil.which("valkey-server")
STARTUP_ATTEMPTS = 400


def available() -> bool:
    return VALKEY is not None


class ValkeyInstance:
    def __init__(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="nx-chat-vk-"))
        self.socket = str(self.root / "v.sock")
        self._process: subprocess.Popen[bytes] | None = None

    def start(self) -> None:
        arguments = [
            str(VALKEY),
            "--port",
            "0",
            "--unixsocket",
            self.socket,
            "--unixsocketperm",
            "700",
            "--dir",
            str(self.root),
            "--appendonly",
            "yes",
            "--maxmemory",
            "128mb",
            "--maxmemory-policy",
            "noeviction",
            "--save",
            "",
            "--logfile",
            str(self.root / "log"),
        ]
        self._process = subprocess.Popen(arguments, stdout=subprocess.DEVNULL)
        for _ in range(STARTUP_ATTEMPTS):
            if os.path.exists(self.socket) and self._responds():
                return
            time.sleep(0.05)
        raise AssertionError("Valkey nie zakończył ładowania danych")

    def _responds(self) -> bool:
        try:
            with valkey.Valkey(unix_socket_path=self.socket) as probe:
                return bool(probe.ping())
        except valkey.exceptions.ValkeyError:
            return False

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
