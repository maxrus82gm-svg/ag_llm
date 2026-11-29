import ipaddress
import os
import pathlib
import sys

scratch = pathlib.Path(__file__).resolve().parent
runtime = scratch.parent / "scratch" / os.environ.get("WUA_OFFLINE_RUN", "pc")
runtime.mkdir(parents=True, exist_ok=True)
for var, child in {"TEMP": "temp", "TMP": "temp", "TMPDIR": "temp",
                   "LOCALAPPDATA": "local", "APPDATA": "app"}.items():
    path = runtime / child
    path.mkdir(exist_ok=True)
    os.environ[var] = str(path)
for var in ("GIGACHAT_CREDENTIALS", "GIGACHAT_SCOPE", "GIGACHAT_ACCESS_TOKEN"):
    os.environ[var] = ""
os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
sys.path.insert(0, str(scratch.parents[1]))

def guard(event, args):
    if event in {"socket.connect", "socket.getaddrinfo"}:
        host = args[1][0] if event == "socket.connect" else args[0]
        if host not in (None, "localhost") and not ipaddress.ip_address(host).is_loopback:
            raise RuntimeError("OFFLINE: external network forbidden")
    if event == "subprocess.Popen":
        tokens = {pathlib.Path(token.strip('"')).stem.lower() for token in str(args[1]).split()}
        if tokens & {"git", "gh"}:
            raise RuntimeError("OFFLINE: Git/GitHub forbidden")
sys.addaudithook(guard)

if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main(sys.argv[1:]))

