"""Disconnect before three EVM GET responses. Both sides are loopback and synthetic."""
from http.client import HTTPConnection
import os
from pathlib import Path
import socketserver
from threading import Event
import time
from unittest.mock import patch

from test_web_alarm_api_model_diagnostics import ModelDiagnostics
from web_alarm.server import _JsonHandler

assert __debug__ and Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve().parent == Path.cwd().parent
c = ModelDiagnostics("test_exact_context_identity_ledger_replay_and_zero_working_history")
try:
    c.setUp()
    c.register()
    send, write = _JsonHandler._send_json, socketserver._SocketWriter.write
    for path in ("/ultra/connections", "/ultra/model-cards", "/ultra/model-cards/external-api"):
        ready, closed, done = Event(), Event(), Event()
        statuses, failures = [], []
        finish = c.server.shutdown_request
        def record(tag, *more):
            print(time.monotonic_ns(), path, tag, *more, flush=True)
        def observed(handler, status, payload):
            statuses.append(status)
            record("server_status", status)
            ready.set()
            assert closed.wait(5)
            time.sleep(.15)
            return send(handler, status, payload)
        def writer(w, data):
            try:
                return write(w, data)
            except OSError as exc:
                failures.append(getattr(exc,"winerror",None))
                record("server_write_error", type(exc).__name__, failures[-1])
                raise
        def end(sock):
            finish(sock)
            done.set()
        with patch.object(_JsonHandler, "_send_json", observed), patch.object(socketserver._SocketWriter, "write", writer), \
                patch.object(c.server, "shutdown_request", end):
            client = HTTPConnection("127.0.0.1", c.server.server_port, timeout=12)
            client.request("GET", path, headers=c.read)
            assert ready.wait(6)
            client.close()
            record("client_closed")
            closed.set()
            assert done.wait(6)
        assert statuses == [200], statuses
        assert len(failures) == 1 and failures[0] in (10053,10054), failures
        status, _ = c.case.http(c.server, "GET", path, headers=c.read)
        record("client_next_request",status)
        assert status == 200 and not c.observed
    print("PASS EVM closed reads 3/3")
finally:
    c.doCleanups()
