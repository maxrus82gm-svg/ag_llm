"""Task-local offline unittest runner with isolated writable environment."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import ipaddress
import os
from pathlib import Path
import sys
import unittest


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNTIME = HERE / "runtime"
LOG = ROOT / "reports" / "_local" / "CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003" / "affected.log"
for variable, subdirectory in {
    "TEMP": "temp", "TMP": "temp", "TMPDIR": "temp",
    "LOCALAPPDATA": "local", "APPDATA": "app",
}.items():
    target = RUNTIME / subdirectory
    target.mkdir(parents=True, exist_ok=True)
    os.environ[variable] = str(target)
for variable in ("GIGACHAT_CREDENTIALS", "GIGACHAT_SCOPE", "GIGACHAT_ACCESS_TOKEN"):
    os.environ[variable] = ""
sys.path.insert(0, str(ROOT))


def guard(event, args):
    if event in {"socket.connect", "socket.getaddrinfo"}:
        host = args[1][0] if event == "socket.connect" else args[0]
        if host not in (None, "localhost"):
            try:
                allowed = ipaddress.ip_address(host).is_loopback
            except ValueError:
                allowed = False
            if not allowed:
                raise RuntimeError("OFFLINE external network refused")
    if event == "subprocess.Popen":
        command = args[1]
        text = " ".join(command) if isinstance(command, (list, tuple)) else str(command)
        if {Path(word.strip('"')).stem.lower() for word in text.split()} & {"git", "gh"}:
            raise RuntimeError("Git/GitHub refused")


sys.addaudithook(guard)
LOG.parent.mkdir(parents=True, exist_ok=True)
with LOG.open("w", encoding="utf-8") as stream:
    with redirect_stdout(stream), redirect_stderr(stream):
        result = unittest.main(module=None, argv=[sys.argv[0], *sys.argv[1:]], exit=False,
                               verbosity=2).result
        stream.write(f"\nRESULT tests={result.testsRun} failures={len(result.failures)} "
                     f"errors={len(result.errors)} skipped={len(result.skipped)}\n")
print(f"tests={result.testsRun} failures={len(result.failures)} "
      f"errors={len(result.errors)} skipped={len(result.skipped)} log={LOG.relative_to(ROOT)}")
raise SystemExit(0 if result.wasSuccessful() else 1)
