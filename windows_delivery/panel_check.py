"""Exercise the installed WinForms panel in a fresh acceptance directory."""
import ctypes as ct
from ctypes import wintypes as wt
import json
from pathlib import Path
import subprocess
import time


def check_stop_panel(delivery, manager):
    """Address only this test's panel. Never send keystrokes or move the mouse."""
    if manager.session.exists():
        raise AssertionError("expected a fresh installation")
    initial = delivery.status()
    user = ct.WinDLL("user32", use_last_error=True)
    callback = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    wm_gettext, wm_close, bm_click = 0x000D, 0x0010, 0x00F5
    timeout = 45

    def owned(hwnd):
        pid = wt.DWORD()
        user.GetWindowThreadProcessId(wt.HWND(hwnd), ct.byref(pid))
        return pid.value == panel.pid and panel.poll() is None

    def controls(parent=None):
        found = []

        @callback
        def visit(hwnd, _):
            if owned(hwnd) and user.IsWindowVisible(wt.HWND(hwnd)):
                found.append(hwnd)
            return True

        user.EnumChildWindows(wt.HWND(parent), visit, 0)
        return found

    def text(hwnd):
        buf = ct.create_unicode_buffer(16384)
        if not user.SendMessageTimeoutW(wt.HWND(hwnd), wm_gettext, len(buf), buf,
                                        2, 2000, ct.byref(ct.c_size_t())):
            raise AssertionError("panel did not answer WM_GETTEXT")
        return buf.value

    def post(hwnd, message):
        if not owned(hwnd) or not user.PostMessageW(wt.HWND(hwnd), message, 0, 0):
            raise AssertionError("panel unavailable")

    def wait_for(read, name):
        deadline = time.monotonic() + timeout
        while panel.poll() is None and time.monotonic() < deadline:
            value = read()
            if value:
                return value
            time.sleep(.05)
        raise AssertionError(f"panel timeout or exit ({panel.poll()}): {name}")

    def snapshot():
        return {text(h): h for h in controls(window)}

    def response(expected):
        # Read the detail first. The summary can still show the previous command.
        def read():
            for raw in snapshot():
                if raw.startswith(("{", "Rejected:")):
                    data = json.loads(raw[raw.index("{"):])
                    if expected == "launched" and data.get("result") == "rejected":
                        raise AssertionError("Manager launch rejected: " + str(data.get("reason")))
                    if data.get("result") == expected:
                        return data
        data = wait_for(read, expected)
        label = next((v for v in snapshot() if v.startswith("Application:")), "")
        if label.rpartition("|")[2].strip() != expected:
            raise AssertionError(f"details={expected}, summary={label!r}")
        for key in ("app_version", "kit_version", "last_success"):
            if not initial[key] or initial[key] not in label:
                raise AssertionError(f"missing {key} in {label!r}")
        return data

    window = None
    panel = subprocess.Popen([delivery.root / "NeuropolisDelivery.exe"], cwd=delivery.root)
    try:
        window = wait_for(lambda: next((h for h in controls() if "installation and updates" in text(h)), None),
                          "control form")
        response(initial["result"])
        post(snapshot()["Launch Manager"], bm_click)
        response("launched")
        if not manager.ready("A"):
            raise AssertionError("A did not open")
        session = json.loads(manager.session.read_bytes())
        post(snapshot()["Stop Manager"], bm_click)
        response("stopped")
        if manager.session.exists() or manager._live(session["pid"], Path(session["exe"])) is not False:
            raise AssertionError("stop did not confirm process and session exit")
        # A rejected command must also replace the previous successful status.
        with delivery.lock():
            post(snapshot()["Stop Manager"], bm_click)
            failure = response("rejected")
            if failure.get("reason") != "delivery_busy":
                raise AssertionError(failure)
        return {"results": ["launched", "stopped", "rejected"], "reason": failure["reason"],
                "kit": initial["kit_version"], "last_success": initial["last_success"]}
    finally:
        try:
            if window and owned(window):
                post(window, wm_close)
            panel.wait(timeout=5)
        finally:
            if manager.session.exists() and not manager.stop():
                raise AssertionError("cleanup of test Manager failed")
