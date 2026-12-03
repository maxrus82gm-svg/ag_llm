"""Addressed test entrypoint for a disposable source tree."""
import ipaddress
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest


def main():
    mode, *selectors = sys.argv[1:]
    root = Path.cwd()
    sys.path.insert(0, str(root))
    sandbox = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
    arena = Path(os.environ["CODEX_REVIEW_ARENA"]).resolve()
    if (not root.resolve().is_relative_to(arena)
            or not sandbox.is_relative_to(arena / "runtime")):
        raise RuntimeError("source tree must be in the task sandbox")
    sandbox.mkdir(parents=True, exist_ok=True)
    for name in ("TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME"):
        target = sandbox / ("temp" if name in {"TEMP", "TMP", "TMPDIR"} else name.lower())
        target.mkdir(exist_ok=True)
        os.environ[name] = str(target)
    tempfile.tempdir = os.environ["TEMP"]
    for key in tuple(os.environ):
        if any(item in key.upper() for item in ("GIGACHAT", "CLOUDRU", "API_KEY", "PROXY")):
            os.environ.pop(key)
    attempted = []

    def offline(event, args):
        if event not in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto"}:
            return
        host = args[0] if event in {"socket.getaddrinfo", "socket.gethostbyname"} else args[-1]
        if isinstance(host, tuple):
            host = host[0]
        if isinstance(host, bytes):
            host = host.decode("ascii", errors="replace")
        try:
            allowed = host in (None, "localhost") or ipaddress.ip_address(host).is_loopback
        except ValueError:
            allowed = False
        if not allowed:
            attempted.append(event)
            raise OSError("OFFLINE guard denied external socket/DNS")

    sys.addaudithook(offline)
    if mode == "script":
        script, *args = selectors
        sys.argv = [script, *args]
        runpy.run_path(script, run_name="__main__")
        return 0
    if mode == "module":
        module, *args = selectors
        sys.argv = [module, *args]
        runpy.run_module(module, run_name="__main__", alter_sys=True)
        return 0
    sys.path.insert(1, str(Path(__file__).resolve().parent))
    suite = unittest.defaultTestLoader.loadTestsFromNames(selectors)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(f"OFFLINE_NETWORK_DENIALS={len(attempted)}")
    return 0 if result.testsRun and result.wasSuccessful() and not attempted else 1


if __name__ == "__main__":
    raise SystemExit(main())
