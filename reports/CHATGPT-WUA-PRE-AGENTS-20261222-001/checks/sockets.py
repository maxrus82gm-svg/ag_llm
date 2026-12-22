"""Observe real loopback sockets. Emit metadata only. No forced exception or live provider."""
import hashlib
import json
import os
import socketserver
import sys
import threading
import time
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from test_web_alarm_api_model_diagnostics import ModelDiagnostics, SECOND, cloudru_model_id, confirmation, ROUTE
from test_web_alarm_colibri_standard_wiring import StandardWiringTests as Managed
from web_alarm.server import _JsonHandler

clock = time.monotonic
start = clock()
assert __debug__ and Path.cwd().parent == Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve().parent


def event(tag, **info):
    print("TRACE", json.dumps(dict(ms=round(1000*(clock()-start), 2), event=tag, **info)), flush=True)


def denied():
    c = ModelDiagnostics("test_exact_context_identity_ledger_replay_and_zero_working_history")
    try:
        c.setUp()
        pid = c.register()
        mid = cloudru_model_id(pid, SECOND)
        model = "/ultra/model-cards/" + mid + "/check"
        data = {ROUTE:dict(catalog_profile=pid, base_revision=c.cards.external_api()["revision"]),
                model:dict(preview=confirmation(c.cards, mid))}
        port = c.server.server_port
        digest = lambda: hashlib.sha256(c.cards.settings_path.read_bytes()).digest()
        old = digest()
        send, close = _JsonHandler._send_json, c.server.shutdown_request
        for path, body in data.items():
            kind = "catalog" if path == ROUTE else "diagnostic"
            raw = json.dumps(body).encode()
            for mode in ("usual", "body_after_decision", "read_control"):
                stats = {}
                for i in range(12):
                    decided, posted, done = (threading.Event() for _ in range(3))
                    sent = []
                    def observe(handler, status, payload):
                        assert status == 403 and handler.path == path
                        decided.set()
                        if mode != "usual":
                            assert posted.wait(5)
                        if mode == "read_control":
                            assert handler.rfile.read(len(raw)) == raw
                        send(handler, status, payload)
                        sent.append(status)
                        if not i:
                            event("server_write", kind=kind, mode=mode, status=status)
                    def finished(sock):
                        close(sock)
                        if not i:
                            event("server_closed", kind=kind, mode=mode)
                        done.set()
                    with patch.object(_JsonHandler, "_send_json", observe), patch.object(c.server, "shutdown_request", finished):
                        h = HTTPConnection("127.0.0.1", port, timeout=12)
                        step = "headers"
                        try:
                            if mode == "usual":
                                h.request("POST", path, raw, {"Content-Type":"application/json"})
                            else:
                                h.putrequest("POST", path)
                                h.putheader("Content-Type", "application/json")
                                h.putheader("Content-Length", str(len(raw)))
                                h.endheaders()
                                assert decided.wait(5)
                                h.send(raw)
                                if not i:
                                    event("client_sent_after_decision", kind=kind, mode=mode, size=len(raw))
                                posted.set()
                                assert done.wait(5)
                            r = h.getresponse()
                            step = "read"
                            assert r.status == 403 and json.loads(r.read())["error"]["code"] == "model_cards_forbidden"
                            key = "403"
                        except OSError as e:
                            key = str(getattr(e, "winerror", None))
                            event("client_error", kind=kind, mode=mode, i=i, step=step, code=key)
                            assert key in ("10053", "10054") and mode != "read_control"
                        finally:
                            h.close()
                        assert done.wait(5) and sent == [403] and not c.observed and old == digest()
                        stats[key] = stats.get(key, 0) + 1
                event("denied", kind=kind, mode=mode, stats=stats, server_403=12, provider=0)
    finally:
        c.doCleanups()


def delayed():
    case = Managed("test_per_chat_target_choice_and_ordered_context")
    send, http, writer = _JsonHandler._send_json, Managed.http, socketserver._SocketWriter.write
    committed, closed, finished = (threading.Event() for _ in range(3))
    pending, writes = [], []
    def socket_write(w, buf):
        try:
            return writer(w, buf)
        except OSError as e:
            event("socket_write_failure", error=type(e).__name__, winerror=getattr(e, "winerror", None))
            raise
    def observed(handler, status, payload):
        if handler.path.endswith("/turns") and handler.command == "POST":
            writes.append(status)
            if len(writes) == 4:
                assert status == 200 and payload["state"] == "SUCCEEDED"
                event("committed_before_headers", posts=len(case.posts))
                committed.set()
                assert closed.wait(16)
                time.sleep(.2)
                event("late_response", status=status)
                try:
                    return send(handler, status, payload)
                finally:
                    finished.set()
        return send(handler, status, payload)
    def client(self, server, method, path, body=None, headers=None, **kw):
        if method == "POST" and path.endswith("/turns") and body["text"] == "second":
            event("client_begin", timeout=12)
            try:
                return http(self, server, method, path, body, headers, **kw)
            except TimeoutError:
                event("client_timeout_closed", committed=committed.is_set())
                closed.set()
                assert committed.is_set() and finished.wait(5)
                code, turn = http(self, server, "GET", path+"/by-key/"+body["idempotency_key"], headers=read)
                event("lookup", status=code, state=turn.get("state"), posts=len(case.posts))
                assert code == 200 and turn["state"] == "SUCCEEDED"
                pending.append(1)
                return code, turn
        return http(self, server, method, path, body, headers, **kw)
    app = Managed.application
    def application(self):
        nonlocal read
        result = app(self)
        read = result[3]
        return result
    read = None
    with patch.object(Managed, "application", application), patch.object(Managed, "http", client), \
            patch.object(_JsonHandler, "_send_json", observed), patch.object(socketserver._SocketWriter, "write", socket_write):
        try:
            case.setUp()
            case.test_per_chat_target_choice_and_ordered_context()
            assert pending == [1] and writes == [403, 200, 403, 200] and len(case.posts) == 2
            event("single_lookup_no_repost", status=writes)
        finally:
            case.doCleanups()


if __name__ == "__main__":
    {"denied":denied, "delayed":delayed}[sys.argv[1]]()
    print("CONTROL COMPLETE", sys.argv[1])
