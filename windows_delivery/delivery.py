"""Offline x64 delivery controller. No external service or developer runtime required.

The scheduler adapter is deliberately fail-closed; fixtures supply explicit idle
evidence. The installed controller never assumes missing work state means idle.
"""
import argparse
import contextlib
import datetime as dt
import hashlib
import http.client
import json
import msvcrt
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import ssl
import subprocess
import sys
import time
import uuid
import zipfile
from urllib.parse import urlsplit

APP = "0.3.0"
PRODUCT = "NeuropolisManager"
KIT = {"A": "1.0.0-test.A", "B": "1.0.0-test.B"}
FILES = ("manifest.json", "manifest.sig", "package.zip", "package.sig")
MAX_MANIFEST = 2 * 1024 * 1024
MAX_PACKAGE = 1024 * 1024 * 1024


class Rejected(Exception):
    pass


@contextlib.contextmanager
def owner_lock(path):
    """Serialize standalone commands and the long-lived supervisor."""
    with path.open("a+b") as f:
        if f.tell() == 0:
            f.write(b"0")
            f.flush()
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as e:
            raise Rejected("supervisor_already_running") from e
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def restricted_token():
    """Diagnostic only. Never change permissions or log the user's identity."""
    import ctypes as c
    from ctypes import wintypes as wt
    try:
        api = c.WinDLL("advapi32", use_last_error=True)
        kernel = c.WinDLL("kernel32", use_last_error=True)
        token = wt.HANDLE()
        if not api.OpenProcessToken(wt.HANDLE(-1), 0x0008, c.byref(token)):
            return None
        try:
            c.set_last_error(0)
            restricted = api.IsTokenRestricted(token)
            return bool(restricted) if restricted or not c.get_last_error() else None
        finally:
            kernel.CloseHandle(token)
    except (AttributeError, OSError):
        return None


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def atomic(path, value):
    path = Path(path)
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with tmp.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(value, f, ensure_ascii=False, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(40):
            try:os.replace(tmp, path);break
            except PermissionError:
                if attempt==39:raise
                time.sleep(.025)
    finally:
        tmp.unlink(missing_ok=True)


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def signature(digest, sig, trust):
    # Strict RSASSA-PKCS1-v1_5/SHA-256 (RFC 8017), fixed pinned modulus.
    n, e = int(trust["n"], 16), int(trust["e"])
    k = (n.bit_length() + 7) // 8
    s = int.from_bytes(sig, "big")
    if k < 256 or len(sig) != k or s >= n:
        raise Rejected("signature")
    encoded = pow(s, e, n).to_bytes(k, "big")
    tail = bytes.fromhex("3031300d060960864801650304020105000420") + digest
    if encoded != b"\x00\x01" + b"\xff" * (k - len(tail) - 3) + b"\x00" + tail:
        raise Rejected("signature")


def safe_rel(name):
    p = PurePosixPath(name)
    if (str(p) != name or p.is_absolute() or not p.parts or
            any(x in (".", "..") or x[-1:] in (".", " ") or
                re.search(r'[<>:"\\|?*\x00-\x1f]', x) or
                re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", x, re.I)
                for x in p.parts)):
        raise Rejected("unsafe_package_path")
    return p


def copy_source(feed, name, dst, limit, trust_dir):
    if feed.lower().startswith("https://"):
        u = urlsplit(feed)
        if (u.hostname not in ("127.0.0.1", "localhost") or u.username or u.password
                or u.query or u.fragment or not u.port):
            raise Rejected("non_loopback_https")
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_verify_locations(cafile=str(trust_dir / "loopback-ca.pem"))
        conn = http.client.HTTPSConnection(u.hostname, u.port, context=context, timeout=15)
        try:
            conn.request("GET", u.path.rstrip("/") + "/" + name)
            response = conn.getresponse()
            if response.status != 200:
                raise Rejected("http_status")
            count = stream(response, dst, limit)
            length = response.getheader("Content-Length")
            if length is None or count != int(length):
                raise Rejected("truncated_download")
        finally:
            conn.close()
    else:
        if "://" in feed or str(feed).startswith(("\\\\", "//")):
            raise Rejected("unsupported_source")
        with (Path(feed) / name).open("rb") as f:
            stream(f, dst, limit)


def stream(src, dst, limit):
    count = 0
    with dst.open("xb") as f:
        while chunk := src.read(1024 * 1024):
            count += len(chunk)
            if count > limit:
                raise Rejected("download_limit")
            f.write(chunk)
        f.flush()
        os.fsync(f.fileno())
    return count


def verify(folder, trust_dir):
    trust = read_json(trust_dir / "trust.json")
    raw = (folder / "manifest.json").read_bytes()
    if len(raw) > MAX_MANIFEST:
        raise Rejected("manifest_size")
    signature(hashlib.sha256(raw).digest(), (folder / "manifest.sig").read_bytes(), trust)
    m = json.loads(raw)
    r = m.get("release")
    if (m.get("product") != PRODUCT or m.get("architecture") != "win-x64"
            or m.get("app_version") != APP or r not in KIT or m.get("kit_version") != KIT[r]
            or m.get("from") != (None if r == "A" else "A")):
        raise Rejected("incompatible_release")
    package = folder / "package.zip"
    if package.stat().st_size != m["size"] or package.stat().st_size > MAX_PACKAGE:
        raise Rejected("package_size")
    digest = sha(package)
    if digest != m["sha256"]:
        raise Rejected("package_hash")
    signature(bytes.fromhex(digest), (folder / "package.sig").read_bytes(), trust)
    if not isinstance(m.get("files"), dict) or not m["files"]:
        raise Rejected("manifest_inventory")
    with zipfile.ZipFile(package) as z:
        seen = set()
        for i in z.infolist():
            safe_rel(i.filename)
            mode = (i.external_attr >> 16) & 0o170000
            if i.is_dir() or mode not in (0, 0o100000) or i.filename.casefold() in seen:
                raise Rejected("unsafe_package_entry")
            seen.add(i.filename.casefold())
            meta = m["files"].get(i.filename)
            if not meta or i.file_size != meta["size"]:
                raise Rejected("package_inventory")
        if len(seen) != len(m["files"]):
            raise Rejected("package_inventory")
    return m


class Delivery:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.support = self.root / "support"
        self.state_path = self.root / "state.json"
        self.profile = self.root / "Data"
        self.releases = self.root / "releases"
        self.cache = self.root / "cache"
        self.control = self.root / "control"
        self.temps = self.root / "Temp"

    @contextlib.contextmanager
    def lock(self):
        self.root.mkdir(parents=True, exist_ok=True)
        with (self.root / ".delivery.lock").open("a+b") as f:
            if f.tell() == 0:
                f.write(b"0")
                f.flush()
            f.seek(0)
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as e:
                raise Rejected("delivery_busy") from e
            try:
                yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)

    def state(self):
        return read_json(self.state_path)

    def save(self, s):
        atomic(self.state_path, s)

    def extract(self, folder, m, *, free=None, fail=None):
        dest = self.releases / m["release"]
        if dest.exists():
            self.check_installed(dest, m)
            return dest
        needed = sum(x["size"] for x in m["files"].values()) + 64 * 1024 * 1024
        if (shutil.disk_usage(self.root).free if free is None else free) < needed:
            raise Rejected("insufficient_space")
        stage = self.releases / (".stage-" + uuid.uuid4().hex)
        stage.mkdir(parents=True)
        try:
            with zipfile.ZipFile(folder / "package.zip") as z:
                for i, member in enumerate(z.infolist()):
                    dst = stage.joinpath(*safe_rel(member.filename).parts)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(member) as f:
                        stream(f, dst, member.file_size)
                    if sha(dst) != m["files"][member.filename]["sha256"]:
                        raise Rejected("extracted_hash")
                    if fail == "extract" and i == 0:
                        raise Rejected("interrupted_extraction")
            self.check_installed(stage, m)
            os.replace(stage, dest)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
        return dest

    @staticmethod
    def check_installed(dest, m):
        actual = {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}
        if actual != set(m["files"]):
            raise Rejected("installed_inventory")
        for name, meta in m["files"].items():
            p = dest.joinpath(*safe_rel(name).parts)
            if p.stat().st_size != meta["size"] or sha(p) != meta["sha256"]:
                raise Rejected("installed_hash")

    def install(self, folder):
        m = verify(folder, self.support)
        if m["release"] != "A":
            raise Rejected("setup_requires_A")
        for p in (self.profile, self.releases, self.cache, self.control, self.temps):
            p.mkdir(exist_ok=True)
        s = self.state() if self.state_path.exists() else {}
        if s:
            if s["active"] in KIT:
                self.check_installed(self.releases / s["active"], verify(
                    self.cache / ("A" if s["active"] == "A" else
                                  s.get("active_package", "missing")), self.support))
                return {**self.status(), "result": "already_installed"}
        self.extract(folder, m)
        # Verifying the bundled A is not a check of an update source.
        a = self.cache / "A"
        if not a.exists():
            shutil.copytree(folder, a)
        verify(a, self.support)
        self.save({"active": "A", "last_success": None, "candidate": None,
                   "approval": None, "used": s.get("used", []), "pending": None, "restarts": s.get("restarts", 0),
                   "result": "installed"})
        return self.status()

    def check(self, feed):
        s = self.state()
        if s.get("pending"):
            raise Rejected("recovery_required")
        feed = os.fspath(feed)
        tmp = self.cache / (".download-" + uuid.uuid4().hex)
        tmp.mkdir()
        try:
            for name in FILES:
                copy_source(feed, name, tmp / name,
                            MAX_PACKAGE if name == "package.zip" else MAX_MANIFEST, self.support)
            m = verify(tmp, self.support)
            if m["release"] == s["active"]:
                # A successful check supersedes the offer from a previous source.
                s.update(last_success=stamp(), result="up_to_date", candidate=None, approval=None)
                self.save(s)
                return self.status()
            if m["from"] != s["active"]:
                raise Rejected("incompatible_base")
            fingerprint = sha(tmp / "manifest.json")
            key = "verified-" + fingerprint
            dest = self.cache / key
            if dest.exists():
                verify(dest, self.support)
            else:
                os.replace(tmp, dest)
            if s["candidate"] != key:
                s["approval"] = None
            s.update(candidate=key, last_success=stamp(), result="available")
            self.save(s)
            return self.status()
        finally:
            if tmp.exists():
                shutil.rmtree(tmp)

    def approve(self, id_, seconds=3600):
        s = self.state()
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", id_) or not 1 <= seconds <= 86400:
            raise Rejected("invalid_approval")
        if id_ in s["used"]:
            raise Rejected("repeated_id")
        if not s["candidate"] or s["approval"] or s["pending"]:
            raise Rejected("no_candidate_or_existing_approval")
        m = verify(self.cache / s["candidate"], self.support)
        s["approval"] = {"id": id_, "release": m["release"], "candidate": s["candidate"],
                         "expires": time.time() + seconds}
        s["used"].append(id_)
        s["result"] = "waiting"
        self.save(s)
        return self.status()

    def cancel(self):
        s = self.state()
        s["approval"] = None
        s["result"] = "cancelled"
        self.save(s)
        return self.status()

    def status(self):
        s = self.state()
        return {**s, "app_version": APP, "kit_version": KIT.get(s["active"]),
                "profile": str(self.profile)}

    def allowed(self, s, scheduler):
        a = s.get("approval")
        if not a:
            return "no_approval"
        if a["expires"] <= time.time():
            return "expired"
        evidence = scheduler()
        if not isinstance(evidence, dict) or evidence.get("permission") is not True:
            return "revoked" if isinstance(evidence, dict) and evidence.get("permission") is False else "unknown"
        # Node gate owns the same admission lock as Manager chat/restart.
        # The token is bound to the persisted request and signed candidate.
        if "quiescent" in evidence:
            if evidence.get("id") != a["id"] or evidence.get("candidate") != a["candidate"]:
                return "revoked"
            return "ok" if evidence["quiescent"] is True else "waiting" if evidence["quiescent"] is False else "unknown"
        if evidence.get("jobs") != ["saved", "saved"]:
            return "waiting" if evidence.get("jobs") in (["running", "saved"], ["saved", "running"], ["running", "running"]) else "unknown"
        return "ok"

    def recover(self, manager, result="rolled_back_interrupted"):
        s = self.state()
        if s["pending"]:
            # A pending transaction never authorizes another B start. It is
            # rolled back, even if a candidate had already reached readiness.
            old = s["pending"]["old"]
            # The transaction may have stopped before the first quit request,
            # or after A was restored but before the final state write.
            running = getattr(manager, "ready", lambda release: False)
            if not running(old):
                if not manager.stop():
                    raise Rejected("candidate_stop_unconfirmed")
                s.update(approval=None, result="restoring")
                self.save(s)
                if not manager.start(old):
                    s["result"] = "rollback_start_failed"
                    self.save(s)
                    raise Rejected("rollback_start_failed")
            s.update(active=old, pending=None, approval=None, result=result)
            self.save(s)
        return self.status()

    def tick(self, scheduler, manager, *, free=None, fail=None):
        s = self.state()
        if s["pending"]:
            return self.recover(manager)
        condition = self.allowed(s, scheduler)
        if condition != "ok":
            if condition in ("expired", "revoked"):
                s["approval"] = None
            s["result"] = condition
            self.save(s)
            return self.status()
        a = s["approval"]
        folder = self.cache / a["candidate"]
        if "verified-" + sha(folder / "manifest.json") != a["candidate"]:
            raise Rejected("changed_candidate")
        m = verify(folder, self.support)
        if m["release"] != a["release"] or m["from"] != s["active"]:
            raise Rejected("changed_candidate")
        self.extract(folder, m, free=free, fail=fail)
        # Re-read both authorization and work evidence after potentially slow I/O.
        s = self.state()
        same_request = (s.get("approval") == a and s.get("candidate") == a["candidate"]
                        and s["active"] == m["from"])
        condition = self.allowed(s, scheduler) if same_request else "permission_changed"
        if condition != "ok":
            # A is still running. New work or missing evidence delays the same
            # request, without extending it or authorizing a switch.
            if condition not in ("waiting", "unknown"):
                s["approval"] = None
            s["result"] = "permission_changed" if condition == "revoked" else condition
            self.save(s)
            return self.status()
        old, target = s["active"], a["release"]
        # There must be a durable recovery record before A can exit.
        s["pending"] = {"id": a["id"], "old": old, "target": target}
        s["result"] = "stopping"
        self.save(s)
        if not manager.stop():
            raise Rejected("stop_unconfirmed")
        current = self.state()
        if current.get("approval") != a or self.allowed(current, scheduler) != "ok":
            return self.recover(manager, "permission_changed")
        s["result"] = "starting"
        s["restarts"] += 1
        self.save(s)
        if fail == "after_journal":
            raise Rejected("interrupted_switch")
        if not manager.start(target):
            return self.recover(manager)
        if fail == "after_start":
            raise Rejected("interrupted_after_start")
        current = self.state()
        if current.get("approval") != a or self.allowed(current, scheduler) != "ok":
            return self.recover(manager)
        s.update(active=target, active_package=a["candidate"], pending=None, approval=None, candidate=None, result="updated")
        self.save(s)
        return self.status()

    def uninstall(self, manager):
        if not manager.stop():
            raise Rejected("stop_unconfirmed")
        for p in (self.releases, self.cache):
            if p.exists():
                shutil.rmtree(p)
        s = self.state()
        s.update(active=None, candidate=None, approval=None, pending=None, result="uninstalled_data_retained")
        self.save(s)
        return self.status()


class ManagedApp:
    """Only a process explicitly started with our per-install nonce may be stopped."""
    def __init__(self, delivery):
        self.d = delivery
        self.session = delivery.control / "session.json"
        self.last_failure = None

    def failed(self, slot, release, reason, **fields):
        record = dict(release=release, stage="before_ready", reason=reason,
                      launcher_restricted=restricted_token(), **fields)
        if "exit_code" in fields:
            record["exit_hex"] = "0x%08X" % (fields["exit_code"] & 0xffffffff)
        self.last_failure = reason + " " + record.get("exit_hex", "") + " control/" + slot.name
        atomic(slot / "exit.json", record)
        return False

    def _live(self, pid, path):
        import ctypes as c
        from ctypes import wintypes as w
        k = c.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k.OpenProcess.restype = w.HANDLE
        k.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD)]
        k.CloseHandle.argtypes = [w.HANDLE]
        k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
        k.WaitForSingleObject.restype = w.DWORD
        # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION. A terminated
        # process can still have an open handle and no queryable image.
        h = k.OpenProcess(0x00100000 | 0x1000, False, pid)
        if not h:
            return False if c.get_last_error() == 87 else None
        try:
            status = k.WaitForSingleObject(h, 0)
            if status == 0:  # WAIT_OBJECT_0
                return False
            if status != 258:  # only WAIT_TIMEOUT means still running
                return None
            buff = c.create_unicode_buffer(32768)
            size = w.DWORD(len(buff))
            if not k.QueryFullProcessImageNameW(h, 0, buff, c.byref(size)):
                return None
            return os.path.normcase(buff.value) == os.path.normcase(str(path))
        finally:
            k.CloseHandle(h)

    def ready(self, release):
        if not self.session.exists():
            return False
        s = read_json(self.session)
        exe = self.d.releases / release / "NeuropolisManager.exe"
        if (release not in KIT or Path(s["exe"]) != exe or
                not re.fullmatch(r"[0-9a-f]{32}", s["nonce"])):
            return False
        slot = self.d.control / s["nonce"]
        marker = slot / "ready.json"
        return (not (slot / "quit.json").exists() and marker.is_file() and
                read_json(marker) == {"pid": s["pid"], "nonce": s["nonce"],
                                      "release": release, "window": True} and
                self._live(s["pid"], exe) is True)

    def start(self, release, gui=True):
        self.last_failure = None
        if self.session.exists():
            s = read_json(self.session)
            existing = self._live(s["pid"], Path(s["exe"]))
            if existing is True and gui and s.get("gui"):
                shell_release = Path(s["exe"]).parent.name
                if not self.ready(shell_release):
                    self.last_failure = "existing_gui_not_ready"
                    return False
                atomic(self.d.control / s["nonce"] / "show.json", {"nonce": s["nonce"]})
                return True
            if existing is not False:
                # Launch is idempotent and must not initiate an unapproved stop.
                return False
            self.session.unlink(missing_ok=True)
        if release not in KIT:
            return False
        s = self.d.state()
        candidate = (s.get("approval") or {}).get("candidate") or s.get("active_package")
        try:
            m = verify(self.d.cache / ("A" if release == "A" else candidate), self.d.support)
            if m["release"] != release:
                return False
            self.d.check_installed(self.d.releases / release, m)
        except Exception as e:
            atomic(self.d.control / "launch-validation-error.json", {"reason": repr(e), "release": release})
            return False
        exe = self.d.releases / release / "NeuropolisManager.exe"
        nonce = uuid.uuid4().hex
        slot = self.d.control / nonce
        slot.mkdir(parents=True)
        env = os.environ.copy()
        for key in ("TEMP", "TMP", "APPDATA", "LOCALAPPDATA"):
            private = self.d.temps / key
            private.mkdir(exist_ok=True)
            env[key] = str(private)
        env.update(NEUROPOLIS_DEV_PROFILE=str(self.d.profile), NEUROPOLIS_DELIVERY_CONTROL=str(slot),
                   NEUROPOLIS_DELIVERY_NONCE=nonce)
        if gui: env["NEUROPOLIS_GUI_DELIVERY"] = str(self.d.root)
        else: env.pop("NEUROPOLIS_GUI_DELIVERY", None)
        # Log Chromium errors before Electron has initialized the app profile.
        env.update(ELECTRON_ENABLE_LOGGING="1", ELECTRON_LOG_FILE=str(slot / "chromium.log"))
        try:
            with (slot / "app.log").open("wb") as out:
                proc = subprocess.Popen([str(exe)], cwd=exe.parent, env=env, stdout=out, stderr=out,
                                        creationflags=subprocess.CREATE_NO_WINDOW)
            atomic(self.session, {"pid": proc.pid, "exe": str(exe), "nonce": nonce, "gui": gui})
            ready = slot / "ready.json"
            deadline = time.monotonic() + 35
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    self.session.unlink(missing_ok=True)
                    return self.failed(slot, release, "electron_exited", pid=proc.pid,
                                       exit_code=proc.returncode, exe=str(exe))
                if ready.exists():
                    try:
                        r = read_json(ready)
                        if r == {"pid": proc.pid, "nonce": nonce, "release": release, "window": True}:
                            return True
                    except (OSError, ValueError):
                        pass
                time.sleep(.15)
            return self.failed(slot, release, "readiness_timeout", pid=proc.pid)
        except OSError as e:
            return self.failed(slot, release, "launch_io_error", error=repr(e), exe=str(exe))

    def stop(self):
        if not self.session.exists():
            return True
        s = read_json(self.session)
        if not re.fullmatch(r"[0-9a-f]{32}", s["nonce"]):
            return False
        exe = Path(s["exe"])
        if exe not in [self.d.releases / r / "NeuropolisManager.exe" for r in KIT]:
            return False
        live = self._live(s["pid"], exe)
        if live is False:
            self.session.unlink(missing_ok=True)
            return True
        if live is None:
            return False
        atomic(self.d.control / s["nonce"] / "quit.json", {"nonce": s["nonce"]})
        until = time.monotonic() + 20
        while time.monotonic() < until:
            if self._live(s["pid"], exe) is False:
                self.session.unlink(missing_ok=True)
                return True
            time.sleep(.15)
        return False


def open_gui(d, manager, native_profile):
    # A configured profile recovers the *core* through its supervisor, never
    # through the Electron shell. Leave its pending transaction untouched.
    state = d.state()
    if state['pending'] and not native_profile:
        raise Rejected('recovery_required')
    if not manager.start(state['active'], gui=True):
        raise Rejected(manager.last_failure or 'launch_failed')
    return {**d.status(), 'result': 'gui_opened'}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", required=True)
    p.add_argument("command", choices=("install", "check", "status", "approve", "cancel", "tick", "launch", "open-gui", "stop", "uninstall"))
    p.add_argument("value", nargs="?")
    a = p.parse_args()
    d = Delivery(a.root)
    try:
        with d.lock(), contextlib.ExitStack() as stack:
            native_profile = (d.profile / 'manager-core-v1' / 'manager.json').exists()
            gui_open = a.command == 'open-gui' or (native_profile and a.command == 'launch')
            if a.command != 'status' and not gui_open and d.profile.is_dir():
                stack.enter_context(owner_lock(d.profile / "supervisor-owner.lock"))
                stack.enter_context(owner_lock(d.profile / "core-owner.lock"))
            manager = ManagedApp(d)
            if native_profile and a.command in ("approve", "cancel", "tick", "check"):
                raise Rejected("use_manager_gui")
            if a.command == "install":
                result = d.install(Path(a.value))
            elif a.command == "check":
                result = d.check(a.value)
            elif a.command == "approve":
                result = d.approve(a.value)
            elif a.command == "cancel":
                result = d.cancel()
            elif a.command == "tick":
                # The real scheduler has not yet supplied a durable adapter.
                result = d.tick(lambda: None, manager)
            elif gui_open:
                result = open_gui(d, manager, native_profile)
            elif a.command == "launch":
                if d.state()["pending"]:
                    result = d.recover(manager)
                elif not manager.start(d.state()["active"]):
                    raise Rejected(manager.last_failure or "launch_failed")
                else:
                    result = {"result": "launched", **{k: v for k, v in d.status().items() if k != "result"}}
            elif a.command == "stop":
                if not manager.stop():
                    raise Rejected("stop_unconfirmed")
                result = {"result": "stopped"}
            elif a.command == "uninstall":
                result = d.uninstall(manager)
            else:
                result = d.status()
        print(json.dumps(result, ensure_ascii=True))
        return 0
    except Exception as e:
        print(json.dumps({"result": "rejected", "reason": str(e), "type": type(e).__name__}, ensure_ascii=True))
        return 1


if __name__ == "__main__":
    sys.exit(main())
