"""HOME acceptance. All writes stay in W61D/run and local report directory."""
import copy
import hashlib
import http.server
import json
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import threading
import time
import uuid

from delivery import Delivery, ManagedApp, Rejected, atomic, read_json, sha, verify, FILES
from panel_check import check_stop_panel

R = Path(__file__).resolve().parent.parent
RUN_BASE = R / "_ultra_agent_test" / "W61D" / "run" / "w62gui"
RUN = Path(os.environ.get("W61D_BUILD_DIR",str(RUN_BASE))).resolve()
REPORT_BASE=R / "reports" / "_local" / "SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001"
REPORT = Path(os.environ.get("W61D_TEST_REPORT_DIR",str(REPORT_BASE/("run-"+uuid.uuid4().hex[:12])))).resolve()
if not RUN.is_relative_to(RUN_BASE.resolve()) or not REPORT.is_relative_to(REPORT_BASE.resolve()):raise ValueError("test paths outside W61D scope")
RESULTS = []


def case(name, kind, fn):
    t = time.monotonic()
    try:
        value = fn()
        result = {"name": name, "kind": kind, "status": "PASS", "evidence": value}
    except Exception as e:
        result = {"name": name, "kind": kind, "status": "FAIL", "evidence": repr(e)}
    result["seconds"] = round(time.monotonic() - t, 3)
    RESULTS.append(result)
    print(json.dumps(result, ensure_ascii=True), flush=True)
    atomic(REPORT / "results.json", RESULTS)
    return result["status"] == "PASS"


def must(condition, text):
    if not condition:
        raise AssertionError(text)


def reject(fn, reason):
    try:
        fn()
    except Rejected as e:
        must(reason in str(e), str(e))
        return str(e)
    raise AssertionError("expected rejection: " + reason)


def command(args, label):
    p = subprocess.run([str(x) for x in args], capture_output=True, timeout=180, cwd=RUN,
                       env={**os.environ, "TEMP": str(RUN / "temp"), "TMP": str(RUN / "temp")})
    (REPORT / (label + ".log")).write_bytes(p.stdout + b"\nSTDERR\n" + p.stderr)
    must(p.returncode == 0, f"exit={p.returncode} {p.stdout[-500:]!r} {p.stderr[-500:]!r}")
    return json.loads(p.stdout)


class FixtureManager:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = []

    def stop(self):
        self.calls.append("stop")
        return True

    def start(self, release):
        self.calls.append("start:" + release)
        return not (self.fail and release == "B")


IDLE = lambda: {"permission": True, "jobs": ["saved", "saved"]}
ACTIVE = lambda: {"permission": True, "jobs": ["running", "saved"]}


def check_deferred_after_extract(d, evidence, expected):
    """Work can resume while the verified release is being prepared."""
    manager = FixtureManager()
    ident = uuid.uuid4().hex
    before = d.approve(ident)
    steps = iter([IDLE(), evidence])
    first = d.tick(lambda: next(steps), manager)
    must(first["result"] == expected and first["active"] == "A"
         and not first["pending"] and not manager.calls, first)
    persisted = Delivery(d.root).state()
    must(persisted["approval"] == before["approval"] and
         persisted["restarts"] == before["restarts"], persisted)
    saved = d.tick(IDLE, manager)
    must(saved["active"] == "B" and saved["result"] == "updated", saved)
    again = d.tick(IDLE, manager)
    must(again["active"] == "B" and again["restarts"] == before["restarts"] + 1
         and again["approval"] is None and again["used"].count(ident) == 1
         and manager.calls == ["stop", "start:B"], again)
    return {"deferred": expected, "calls": manager.calls, "replayed": False}


def main():
    REPORT.mkdir(parents=True, exist_ok=True)
    (RUN / "temp").mkdir(exist_ok=True)
    root = RUN / ("Установка Менеджера " + uuid.uuid4().hex[:8])
    setup = RUN / "Setup.exe"
    pkg = RUN / "packages"
    d = Delivery(root)
    manager = ManagedApp(d)
    atomic(REPORT / "installation.json", {"root": str(root), "setup": str(setup)})
    def install():
        s = command([setup, "--root", root], "setup")
        must(s["active"] == "A" and s["result"] == "installed", s)
        must(s.get("initial_check") == "available" and s["candidate"] and s["last_success"], s)
        must(s["approval"] is None and s["restarts"] == 0, s)
        return s
    if not case("Setup.exe x64, Unicode/spaces, embedded runtime", "real", install):
        return 1
    launcher = root / "NeuropolisDelivery.exe"
    def repeat():
        s = command([setup,"--root",root],"setup-repeat")
        must(s["result"] == "already_installed" and s["active"] == "A", s)
        return s
    case("repeat Setup", "real", repeat)
    case("installed launcher status and date", "real", lambda: command([launcher,"status"],"status"))
    def no_source():
        folder = RUN / ("standalone-" + uuid.uuid4().hex[:8])
        folder.mkdir()
        solo = folder / setup.name
        shutil.copyfile(setup, solo)
        location = folder / "Manager"
        s = command([solo, "--root", location], "no-feed")
        must(s["initial_check"] == "no_local_source" and s["active"] == "A", s)
        must(s["last_success"] is None and s["candidate"] is None, s)
        removed = command([location / "NeuropolisDelivery.exe", "uninstall"], "no-feed-remove")
        must(removed["active"] is None and not (location / "releases").exists(), removed)
        solo.unlink()
        return {"source": s["initial_check"], "last_success": s["last_success"]}
    case("standalone A reports no update check when a source is absent", "real", no_source)
    # Keep a clean private profile and deterministic fixture records. No model calls.
    fixture = d.profile / "acceptance-fixture"
    fixture.mkdir()
    expected = {}
    for name, value in {"profile.json": {"profile":"isolated"}, "history.json": {"items":[{"id":"job-1","result":"kept"}]},
                        "settings.json": {"theme":"dark"}, "rights.json":{"update":True}, "generation.json":{"count":1}}.items():
        atomic(fixture / name, value)
        expected[name] = sha(fixture/name)
    case("Stop Manager updates the panel on success and rejection", "real",
         lambda: check_stop_panel(d, manager))

    def real_launch():
        s = command([launcher,"launch"],"launch-A")
        must(s["active"] == "A", s)
        sess = read_json(manager.session)
        marker = read_json(d.control / sess["nonce"] / "ready.json")
        must(marker["release"] == "A" and marker["window"] is True, marker)
        return marker
    case("real Manager A window, isolated NEUROPOLIS_DEV_PROFILE", "real", real_launch)
    def held_handle():
        if not manager.session.exists():
            real_launch()
        import ctypes as ct
        from ctypes import wintypes as wt
        kernel = ct.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
        kernel.OpenProcess.restype = wt.HANDLE
        kernel.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
        kernel.CloseHandle.argtypes = [wt.HANDLE]
        pid = read_json(manager.session)["pid"]
        handle = kernel.OpenProcess(0x00100000, False, pid)
        must(handle, "A handle unavailable")
        try:
            must(kernel.WaitForSingleObject(handle, 0) == 258, "A not running")
            must(manager.stop(), "clean stop with open handle not confirmed")
            must(kernel.WaitForSingleObject(handle, 0) == 0 and not manager.session.exists(),
                 "stop claimed while A still running")
        finally:
            kernel.CloseHandle(handle)
        must(manager.start("A") and manager.ready("A"), "A restart failed")
        return {"exited": pid, "active": read_json(manager.session)["pid"]}
    case("A exits while an observer retains its process handle", "real", held_handle)
    def current_feed():
        ident = uuid.uuid4().hex
        d.approve(ident)
        s = d.check(str(pkg / "A"))
        must(s["active"] == "A" and s["result"] == "up_to_date", s)
        must(s["approval"] is None and s["candidate"] is None and ident in s["used"], s)
        return s["result"]
    case("current release replaces previous offer and approval", "real", current_feed)
    def file_check():
        s = command([launcher,"check",pkg/"B"],"check-file")
        must(s["active"] == "A" and s["candidate"] and s["last_success"], s)
        return s
    case("file source check does not install", "real", file_check)
    if not d.state().get("candidate"):
        return 1
    def https_check():
        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self,*a,**kw):
                super().__init__(*a,directory=str(pkg/"B"),**kw)
            def log_message(self, fmt, *args):
                with (REPORT/"https.log").open("a",encoding="utf-8") as f:
                    f.write((fmt%args)+"\n")
        server = http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(RUN/"support"/"loopback-ca.pem"),str(RUN/"private-test-keys"/"tls-key.pem"))
        server.socket = ctx.wrap_socket(server.socket,server_side=True)
        t = threading.Thread(target=server.serve_forever,daemon=True); t.start()
        try:
            s=d.check(f"https://127.0.0.1:{server.server_port}")
            must(s["active"]=="A" and s["candidate"],s)
            return {"result":s["result"],"port":server.server_port,"last_success":s["last_success"]}
        finally:
            server.shutdown(); server.server_close(); t.join()
    case("real test HTTPS loopback with private CA", "real", https_check)
    def network_cut():
        class Cut(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length","100000")
                self.end_headers(); self.wfile.write(b"truncated"); self.wfile.flush(); self.close_connection=True
            def log_message(self,*args): pass
        server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Cut)
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(RUN/"support"/"loopback-ca.pem"),str(RUN/"private-test-keys"/"tls-key.pem"))
        server.socket=ctx.wrap_socket(server.socket,server_side=True)
        t=threading.Thread(target=server.serve_forever,daemon=True); t.start(); previous=d.state()
        try:
            reason=reject(lambda:d.check(f"https://127.0.0.1:{server.server_port}"),"truncated_download")
            must(d.state()==previous,"failed check changed state"); return reason
        finally:
            server.shutdown(); server.server_close(); t.join()
    case("HTTPS response interrupted, no candidate change", "real", network_cut)
    baseline = d.state()
    fake = FixtureManager()
    def reset():
        # Test fixture only. Keeps the durable used-ID list and restart count.
        s = d.state(); s.update(active="A",approval=None,candidate=baseline["candidate"],pending=None,result="fixture_reset"); d.save(s)
    def approve():
        ident = uuid.uuid4().hex
        d.approve(ident)
        return ident
    def waiting():
        reset(); ident=approve(); s=d.tick(ACTIVE,fake)
        must(s["result"]=="waiting" and s["approval"]["id"]==ident and s["active"]=="A" and not fake.calls,s)
        must(Delivery(root).state()["approval"]["id"]==ident,"persisted approval missing")
        return s
    case("two work streams, persisted waiting", "simulation", waiting)
    def cancel():
        reset(); ident=approve(); d.cancel(); s=d.tick(IDLE,fake)
        must(s["result"]=="no_approval" and s["active"]=="A",s)
        reject(lambda:d.approve(ident),"repeated_id")
        return s
    case("cancel and repeated approval ID", "simulation", cancel)
    def revoked():
        reset(); approve(); s=d.tick(lambda:{"permission":False,"jobs":["saved","saved"]},fake)
        must(s["result"]=="revoked" and s["approval"] is None and s["active"]=="A",s)
        return s
    case("permission revoked", "simulation", revoked)
    def expired():
        reset(); approve(); s=d.state(); s["approval"]["expires"]=time.time()-1; d.save(s); s=d.tick(IDLE,fake)
        must(s["result"]=="expired" and s["approval"] is None and s["active"]=="A",s)
        return s
    case("approval expired", "simulation", expired)
    def unknown():
        reset(); approve(); s=d.tick(lambda:None,fake)
        must(s["result"]=="unknown" and s["active"]=="A",s)
        return s
    case("unknown activity fails closed", "simulation", unknown)
    def lost():
        reset(); approve(); s=d.state(); s["approval"]=None; d.save(s); s=d.tick(IDLE,fake)
        must(s["result"]=="no_approval" and s["active"]=="A",s)
        return s
    case("lost confirmation", "simulation", lost)
    def low_disk():
        reset(); approve(); reason=reject(lambda:d.tick(IDLE,fake,free=0),"insufficient_space")
        must(d.state()["active"]=="A","changed release")
        return reason
    case("insufficient disk space fault injection", "simulation", low_disk)
    def interrupted_extract():
        reset(); approve(); reason=reject(lambda:d.tick(IDLE,fake,fail="extract"),"interrupted_extraction")
        must(d.state()["active"]=="A" and not list(d.releases.glob(".stage-*")),"stage not recovered")
        return reason
    case("interruption during extraction", "simulation", interrupted_extract)
    def damaged():
        bad=RUN/("bad-"+uuid.uuid4().hex[:8]); bad.mkdir()
        for n in FILES:
            if n=="package.zip": (bad/n).write_bytes(b"corrupt")
            else: shutil.copyfile(pkg/"B"/n,bad/n)
        from_state=d.state()
        reason=reject(lambda:d.check(str(bad)),"package_size")
        must(d.state()==from_state,"failed check changed state")
        return reason
    case("truncated/damaged local package", "real", damaged)
    def bad_signature():
        from cryptography.hazmat.primitives.asymmetric import padding, rsa
        from cryptography.hazmat.primitives import hashes
        bad=RUN/("wrong-signature-"+uuid.uuid4().hex[:8]); bad.mkdir()
        shutil.copyfile(pkg/"B"/"manifest.json",bad/"manifest.json")
        alien=rsa.generate_private_key(public_exponent=65537,key_size=3072)
        (bad/"manifest.sig").write_bytes(alien.sign((bad/"manifest.json").read_bytes(),padding.PKCS1v15(),hashes.SHA256()))
        reason=reject(lambda:verify(bad,d.support),"signature")
        return reason
    case("untrusted manifest signature", "real", bad_signature)
    def corrupt_full():
        bad=RUN/("corrupt-full-"+uuid.uuid4().hex[:8]); shutil.copytree(pkg/"B",bad)
        with (bad/"package.zip").open("r+b") as f:
            b=f.read(1); f.seek(0); f.write(bytes([b[0]^0xff]))
        return reject(lambda:verify(bad,d.support),"package_hash")
    case("same-size package corruption", "real", corrupt_full)
    def wrong_package_sig():
        bad=RUN/("wrong-pkg-signature-"+uuid.uuid4().hex[:8]); shutil.copytree(pkg/"B",bad)
        (bad/"package.sig").write_bytes(b"\x01"*384)
        return reject(lambda:verify(bad,d.support),"signature")
    case("wrong package signature with correct digest", "real", wrong_package_sig)
    def abrupt():
        reset(); approve(); f=FixtureManager(); reason=reject(lambda:d.tick(IDLE,f,fail="after_journal"),"interrupted_switch")
        must(d.state()["pending"] and d.state()["active"]=="A",d.state())
        s=Delivery(root).recover(f)
        must(s["active"]=="A" and not s["pending"] and s["result"]=="rolled_back_interrupted",s)
        return {"reason":reason,"calls":f.calls,"result":s["result"]}
    case("interruption after durable journal", "simulation", abrupt)
    def rollback():
        reset(); approve(); f=FixtureManager(fail=True); s=d.tick(IDLE,f)
        must(s["active"]=="A" and s["result"]=="rolled_back_interrupted" and f.calls==["stop","start:B","stop","start:A"], {"state":s,"calls":f.calls})
        return {"calls":f.calls,"result":s["result"]}
    case("B startup failure, automatic rollback A", "simulation", rollback)
    def after_start():
        reset(); approve(); f=FixtureManager(); reject(lambda:d.tick(IDLE,f,fail="after_start"),"interrupted_after_start")
        s=d.recover(f); must(s["active"]=="A" and f.calls.count("start:B")==1,s)
        return f.calls
    case("interruption after B starts: no B replay", "simulation", after_start)
    def recheck():
        reset(); approve(); f=FixtureManager(); choices=iter([IDLE(),{"permission":False,"jobs":["saved","saved"]}]); s=d.tick(lambda:next(choices),f)
        must(s["active"]=="A" and s["result"]=="permission_changed" and not f.calls,s)
        return s["result"]
    case("permission recheck immediately before replacement", "simulation", recheck)
    def defer(evidence, expected):
        reset()
        return check_deferred_after_extract(d, evidence, expected)
    case("new work during preparation keeps approval until saved", "simulation",
         lambda: defer(ACTIVE(), "waiting"))
    case("missing work evidence during preparation keeps approval without stopping A", "simulation",
         lambda: defer(None, "unknown"))
    def during_stop():
        reset()
        ident = approve()
        class Interrupted(FixtureManager):
            def stop(self):
                journal = d.state()["pending"]
                must(journal and journal["old"] == "A" and journal["id"] == ident, journal)
                raise Rejected("interrupted_during_stop")
        reject(lambda: d.tick(IDLE, Interrupted()), "interrupted_during_stop")
        f = FixtureManager()
        s = Delivery(root).recover(f)
        must(s["active"] == "A" and not s["pending"] and not s["approval"], s)
        must(f.calls == ["stop", "start:A"], f.calls)
        return f.calls
    case("recovery journal exists before stopping A", "simulation", during_stop)
    def failed_restore():
        reset()
        ident = approve()
        class NoRestart(FixtureManager):
            def start(self, release):
                must(release == "A", release)
                return False
        steps = iter([IDLE(), IDLE(), {"permission": False, "jobs": ["saved", "saved"]}])
        reject(lambda: d.tick(lambda: next(steps), NoRestart()), "rollback_start_failed")
        s = d.state()
        must(s["pending"]["id"] == ident and not s["approval"] and
             s["result"] == "rollback_start_failed", s)
        f = FixtureManager()
        s = Delivery(root).recover(f)
        must(s["active"] == "A" and not s["pending"] and f.calls == ["stop", "start:A"], s)
        reject(lambda: d.approve(ident), "repeated_id")
        return f.calls
    case("revoked after stop, failed A restore remains recoverable", "simulation", failed_restore)
    def live_recovery():
        reset()
        if not manager.session.exists():
            real_launch()
        ident = approve()
        must(manager.ready("A"), "A not running before interruption")
        reject(lambda: d.tick(IDLE, manager, fail="after_start"), "interrupted_after_start")
        must(manager.ready("B") and d.state()["pending"]["id"] == ident, "B was not ready")
        s = command([launcher, "launch"], "recover-live")
        must(s["result"] == "rolled_back_interrupted" and s["active"] == "A", s)
        must(manager.ready("A") and not s["pending"] and not s["approval"], s)
        pid = read_json(manager.session)["pid"]
        must(d.tick(IDLE, manager)["result"] == "no_approval", "approval replay")
        must(read_json(manager.session)["pid"] == pid, "duplicate restart")
        return {"restored_A": pid, "result": s["result"]}
    case("real A and B, interrupted after B opens, recover once", "mixed", live_recovery)
    def actual_update():
        reset(); ident=approve(); before=d.state()["restarts"]
        s=d.tick(ACTIVE,manager); must(s["active"]=="A" and s["result"]=="waiting",s)
        s=d.tick(IDLE,manager)
        must(s["active"]=="B" and s["restarts"]==before+1 and s["result"]=="updated",s)
        sess=read_json(manager.session); marker=read_json(d.control/sess["nonce"]/"ready.json")
        must(marker["release"]=="B" and marker["window"],marker)
        again=d.tick(IDLE,manager); must(again["restarts"]==before+1 and again["active"]=="B",again)
        reject(lambda:d.approve(ident),"repeated_id")
        return {"marker":marker,"state":s,"no_replay":True}
    case("real A to B restart using simulated saved-work authorization", "mixed", actual_update)
    def saved_event():
        reset(); ident=approve(); f=FixtureManager(); before=d.state()["restarts"]
        jobs=fixture/"two-streams.json"
        atomic(jobs,{"permission":True,"jobs":["running","running"],"results":{}})
        def observer(): return read_json(jobs)
        for i in range(2):
            x=observer(); x["jobs"][i]="saved"; x["results"][str(i)]="durable-result-"+str(i); atomic(jobs,x)
            s=d.tick(observer,f)
            if i==0: must(s["result"]=="waiting" and f.calls==[],s)
        must(s["active"]=="B" and s["result"]=="updated" and s["restarts"]==before+1 and f.calls==["stop","start:B"],s)
        again=d.tick(observer,f); must(again["restarts"]==before+1 and f.calls==["stop","start:B"],again)
        must(len(observer()["results"])==2 and ident in again["used"],again)
        return {"calls":f.calls,"results":observer()["results"],"state":s}
    case("durable two-stream save event triggers exactly one simulated A to B", "simulation", saved_event)
    def profile():
        actual={n:sha(fixture/n) for n in expected}; must(actual==expected,actual)
        return actual
    case("profile/history/settings/rights/generation fixture unchanged", "simulation", profile)
    def uninstall():
        s=command([launcher,"uninstall"],"uninstall")
        must(s["active"] is None and not d.releases.exists() and d.profile.exists(),s)
        profile(); return s
    case("uninstall releases, preserve profile", "real", uninstall)
    def reinstall():
        s=command([setup,"--root",root],"reinstall")
        must(s["active"]=="A" and s["used"] and s["result"]=="installed",s); profile(); return s
    case("reinstall retains data and replay ledger", "real", reinstall)
    case("final remove releases", "real", uninstall)
    if manager.session.exists():
        case("cleanup owned Manager only", "real", manager.stop)
    return int(any(x["status"]!="PASS" for x in RESULTS))


if __name__ == "__main__":
    sys.exit(main())
