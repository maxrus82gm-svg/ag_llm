import hashlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from queue import Queue, Empty
import runpy
import socket
import subprocess
import tempfile
from threading import Thread
import time

base = Path(__file__).resolve().parent
runpy.run_path(str(base / "offline_runner.py"))
runtime = Path(tempfile.gettempdir()) / "cmd-smoke"
runtime.mkdir(exist_ok=True)
hook = runtime / "hook"
hook.mkdir(exist_ok=True)
(hook / "sitecustomize.py").write_text(
    """import ipaddress
import os
from pathlib import Path
import sys
import webbrowser
import winreg

for name in ("GIGACHAT_CREDENTIALS", "GIGACHAT_SCOPE", "GIGACHAT_ACCESS_TOKEN"):
    os.environ[name] = ""
assert Path(os.environ["LOCALAPPDATA"]).is_relative_to(Path(os.environ["WUA_TEST_STORAGE_PARENT"]))

def offline(event, args):
    if event in ("socket.connect", "socket.getaddrinfo"):
        host = args[1][0] if event == "socket.connect" else args[0]
        if host not in (None, "localhost") and not ipaddress.ip_address(host).is_loopback:
            raise RuntimeError("OFFLINE child: external network forbidden")
    if event == "winreg.QueryValue" and args[1] in ("GIGACHAT_CREDENTIALS", "GIGACHAT_SCOPE"):
        raise RuntimeError("OFFLINE child: reading real credentials forbidden")

sys.addaudithook(offline)
webbrowser.open = lambda *args, **kwargs: False
""",
    encoding="utf-8")
os.environ["PYTHONPATH"] = str(hook)
os.environ["WUA_TEST_STORAGE_PARENT"] = str(runtime.parent.parent)
with socket.socket() as reserve:
    reserve.bind(("127.0.0.1", 0))
    standard_port = reserve.getsockname()[1]
os.environ["WEB_ALARM_PORT"] = str(standard_port)


def open_cmd(name):
    out = (runtime / (name + ".log")).open("wb")
    process = subprocess.Popen([os.environ["COMSPEC"], "/d", "/c", str(Path.cwd() / name)],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    queue = Queue()
    def reader():
        for line in iter(process.stdout.readline, b""):
            out.write(line)
            out.flush()
            queue.put(line.decode("utf-8", "replace"))
        out.close()
    Thread(target=reader, daemon=True).start()
    return process, queue


def request(port, path, body=None, headers=None):
    conn = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        conn.request("GET" if body is None else "POST", path, body,
                     headers or {})
        response = conn.getresponse()
        text = response.read().decode("utf-8")
        return response.status, json.loads(text) if "json" in response.getheader("Content-Type", "") else text
    finally:
        conn.close()


def healthy(port):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        try:
            status, caps = request(port, "/ui/ultra-chat/capability")
            if status == 200:
                return caps["turn_test"]
        except OSError:
            time.sleep(.15)
    raise RuntimeError("isolated launcher did not serve capability")


standard, _ = open_cmd("Start_WebAlarm_Standard.cmd")
try:
    caps = healthy(standard_port)
    assert caps["provider_state"] == "INACTIVE" and not caps["real_available"]
    status, page = request(standard_port, "/")
    assert status == 200 and "<title>Студия Нейрополис</title>" in page
    _, caps = request(standard_port, "/ui/ultra-chat/write-capability")
    caps = caps["ultra_chat_write"]
    code, _ = request(standard_port, "/ui/shutdown", json.dumps({"confirmation":"SHUTDOWN WEB ALARM"}), {
        "Content-Type": "application/json", "Origin": f"http://127.0.0.1:{standard_port}",
        caps["header"]: caps["token"]})
    assert code == 202
    assert standard.wait(timeout=15) == 0
finally:
    if standard.poll() is None:
        standard.kill()

test, lines = open_cmd("Start_WebAlarm_Test.cmd")
try:
    deadline = time.monotonic() + 30
    marker = None
    while time.monotonic() < deadline:
        try:
            line = lines.get(timeout=.3)
        except Empty:
            continue
        if line.startswith("ORDINARY_TEST_READY "):
            marker = json.loads(line.split(" ", 1)[1])
            break
    assert marker and not marker["browser_opened"] and not marker["real_available"]
    from urllib.parse import urlsplit
    test_port = urlsplit(marker["url"]).port
    assert healthy(test_port)["core_bridge"]
    assert request(test_port, "/ultra/model-cards")[0] == 404
    _, test_cap = request(test_port, "/ui/ultra-chat/write-capability")
    test_cap = test_cap["ultra_chat_write"]
    assert request(test_port, "/ultra/model-cards/indication",
                   '{"base_revision":0,"reset":true}',
                   {"Content-Type":"application/json","Origin":f"http://127.0.0.1:{test_port}",
                    test_cap["header"]:test_cap["token"]})[0] == 404
    assert not (Path(marker["root"]) / "registry/ultra/model_settings.json").exists()
    test.stdin.write(b"\n")
    test.stdin.flush()
    assert test.wait(timeout=15) == 0
    assert not Path(marker["root"]).exists()
finally:
    if test.poll() is None:
        test.kill()
print(json.dumps({"standard_cmd":"PASS", "test_cmd":"PASS", "scope":"isolated startup, local capability and exit",
                  "provider_calls":0, "test_evm_indication":"GET/POST denied; no settings file"}))
