"""Isolated OFFLINE pytest runner for the final M1-10 evidence task."""

from __future__ import annotations

import ipaddress
import os
from pathlib import Path
import sys


TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
RUNTIME = TASK_DIR / "runtime"
RUNTIME.mkdir(parents=True, exist_ok=True)

for variable, child in {
    "TEMP": "temp",
    "TMP": "temp",
    "TMPDIR": "temp",
    "LOCALAPPDATA": "local",
    "APPDATA": "app",
}.items():
    path = RUNTIME / child
    path.mkdir(exist_ok=True)
    os.environ[variable] = str(path)

for variable in ("GIGACHAT_CREDENTIALS", "GIGACHAT_SCOPE", "GIGACHAT_ACCESS_TOKEN"):
    os.environ[variable] = ""
os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
sys.path.insert(0, str(ROOT))


def guard(event, args):
    if event in {"socket.connect", "socket.getaddrinfo"}:
        host = args[1][0] if event == "socket.connect" else args[0]
        if host not in (None, "localhost"):
            try:
                loopback = ipaddress.ip_address(host).is_loopback
            except ValueError:
                loopback = False
            if not loopback:
                raise RuntimeError("OFFLINE: external network forbidden")
    if event == "subprocess.Popen":
        command = args[1]
        text = " ".join(command) if isinstance(command, (list, tuple)) else str(command)
        tokens = {Path(token.strip('"')).stem.lower() for token in text.split()}
        if tokens & {"git", "gh"}:
            raise RuntimeError("OFFLINE: Git/GitHub forbidden")


sys.addaudithook(guard)


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main(sys.argv[1:]))
