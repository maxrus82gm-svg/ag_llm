"""37.302. Disposable Windows profile only, via offline_runner.py script."""
import functools
import http.client
import http.server
import io
import json
import os
from contextlib import contextmanager
from pathlib import Path
import struct
import subprocess
import sys
import threading
import time
from unittest.mock import patch

import test_web_alarm_chat_recovery as h
from web_alarm import chat_recovery_writer as rw


trace_lock = threading.Lock()


def observe(cls, name, side):
    call = getattr(cls, name)

    @functools.wraps(call)
    def track(self, *args, **kw):
        def mark(event, status=None):
            port = self.server.server_address[1] if side == 'server' else self.port
            with trace_lock, open(os.environ["H87_TRACE"], "a", encoding="ascii") as out:
                print(time.monotonic_ns(), os.getpid(), side, port, name, event, status, file=out)
        mark("begin", args[0] if args and name in ("request", "send_response") else None)
        try:
            reply = call(self, *args, **kw)
        except OSError as error:
            mark(type(error).__name__, getattr(error, "winerror", None))
            raise
        mark("end", getattr(reply, "status", None))
        return reply
    setattr(cls, name, track)


for name in ("request", "getresponse"):
    observe(http.client.HTTPConnection, name, "client")
for name in ("send_response", "end_headers", "handle_one_request"):
    observe(http.server.BaseHTTPRequestHandler, name, "server")


def boundaries(t):
    for size, count in [(524288, 16), (12, 32)]:
        q = rw.Backlog()
        expected = {}
        for i in range(count):
            ids = h.identities(t.key[1], t.key[2], h.uuid4().hex)
            key = rw.identity(t.root, dict(workspace_id=t.key[1], chat_id=t.key[2], binding_sha256="e"*64, **ids))
            text = f"{i:02d}" + "я" * ((size - 2) // 2)
            with q.reserve(key[:4], size):
                d = rw.Draft(key)
                d.publish(text, defer=True)
                q.remember(d)
            expected[key] = text.encode()
        with t.assertRaisesRegex(BufferError, "recovery_buffer_full"), q.reserve(("extra",), 1):
            t.fail("overflow")
        assert len(q.items) == len(expected) == count and not q.reserved and not q.evicted
        for key, data in expected.items():
            assert q.read(key)["draft_answer"].encode() == data
        print("LIMIT bytes", size * count, "slots", count, "extra byte refused, all intact")


def short_write(t):
    # Real file descriptor and lock. Cut within the UTF-8 bytes of the second frame.
    a, b = "first 98", "🌱 ещё 2"
    one = rw._frame(1, a.encode(), rw._seed(t.key))
    two = rw._frame(2, b.encode(), one[-32:])
    open_fd = os.fdopen

    @contextmanager
    def partial(*args, **kwargs):
        with open_fd(*args, **kwargs) as f:
            write = f.write
            with patch.object(f, "write", lambda data: write(data[:len(one) + rw._HEADER.size + 1])):
                yield f

    def serve(frames, sink):
        buf = json.dumps(t.key).encode() + b"\n" + struct.pack(">I", len(frames)) + frames
        rw._serve(io.BytesIO(buf), sink)

    sink = io.BytesIO()
    with patch.object(os, "fdopen", partial), t.assertRaisesRegex(OSError, "short_write"):
        serve(one + two, sink)
    assert sink.getvalue() == struct.pack(">I", 0) + rw._seed(t.key)
    assert rw.recover(t.key) == (a, "tail")
    q = rw.Backlog()
    d = rw.Draft(t.key)
    for part in (a, b):
        d.publish(part, defer=True)
    q.remember(d)
    q.retry()
    assert not q.unsaved() and rw.recover(t.key) == (a + b, "ok")
    third = rw._frame(3, b"x", two[-32:])
    for bad in (two, rw._frame(4, b"x", two[-32:]), third[:-1] + bytes([third[-1] ^ 1])):
        with t.assertRaisesRegex(ValueError, "bad_frame"):
            serve(bad, io.BytesIO())
        assert t.path.read_bytes() == one + two
    print("SHORT_WRITE partial UTF8, no receipt, retry bytes exact, duplicate/gap/digest refused")


def view(server, browser, selection, sample, phase):
    args = ["node", Path(__file__).with_suffix(".cjs"), browser,
            f"http://127.0.0.1:{server.server_port}/#chat", phase, json.dumps(selection), json.dumps(sample)]
    result = subprocess.run(args, timeout=105, env={**os.environ, **sys._browser_os_paths})
    result.check_returncode()


def scenario(t, browser):
    t.setUp()
    f = t.f
    t.original = f.factory._cloudru_fixture
    server, read, write, base, root, wid, cid = t.fixture()
    h.register_standard(server)
    queue = server.web_alarm_ultra_chat._drafts
    other = "chat_" + h.uuid4().hex
    chats = base.rsplit("/", 1)[0]
    assert f.http(server, "POST", chats, {"chat_id": other}, write)[0] == 201
    second = chats + "/" + other
    f.select(server, write, second)
    ledger = h.BudgetLedger(root, wid)
    code, prior = f.http(server, "POST", base + "/turns", f.body(), write, timeout=30)
    assert (code, prior["state"], prior["answer"]) == (200, "SUCCEEDED", "Привет")
    old = {p: p.read_bytes() for p in (root / ".ultra" / "chats" / cid / "messages").glob("*.json")}
    assert len(old) == 2 and not list(root.rglob("ordinary.draft"))
    calls, cases = [], []
    count = 17 if browser == "chrome" else 2
    selection = dict(workspace=base.split("/")[4], chat=cid)
    shutdown = dict(confirmation="SHUTDOWN WEB ALARM")

    def answer(n):
        return f"№{n:02d} · Ёж 🌱\nе\u0308  конец {n}"

    async def exchange(req):
        if req.method == "GET":
            return await t.original.exchange(req)
        assert req.method == "POST"
        calls.append(answer(len(calls) + 1))

        async def chunks(text):
            for part in (text[:5], text[5:]):
                event = dict(model=h.WIRE_MODEL, choices=[dict(index=0, delta=dict(content=part))])
                yield ("data: " + json.dumps(event, ensure_ascii=False) + "\n\n").encode()
            raise TimeoutError("synthetic interrupted reply")

        return h.FakeReply(200, "text/event-stream", chunks(calls[-1]))

    def check(saved):
        for i, (path, user, turn) in enumerate(cases, 1):
            code, row = f.http(server, "GET", path, headers=read)
            assert (code, row["state"], row["user_message_id"], row["turn_id"]) == (200, "UNKNOWN", user, turn)
            data = answer(i).encode()
            assert row["draft_answer"].encode() == data and row["answer"] is None
            assert row["confirmed_bytes"] == (len(data) if saved else 0)
            assert row["recovery_status"] == ("confirmed" if saved else "unsaved")
        assert len(set(x[2] for x in cases)) == len(cases) == len(calls) == len(ledger.recover().attempts) - 1
        print("BYTES", len(cases), "unique", sum(len(x.encode()) for x in calls), "saved", saved,
              "calls", len(calls), "ledger_new", len(cases), flush=True)

    f.factory._cloudru_fixture = h.CloudRuFixture(f.key, exchange)
    with patch.object(rw.Draft, "_open", side_effect=OSError(28, "disk full")):
        for i in range(1, count + 2):
            path = (base if i <= count else second) + "/turns"
            body = dict(f.body(), text=f"Запрос {i}")
            code, end = f.http(server, "POST", path, body, write, timeout=30)
            assert (code, end.get("state")) == (200, "UNKNOWN"), (code, end.get("error", {}).get("code"))
            cases.append((path + "/by-key/" + body["idempotency_key"], end["user_message_id"], end["turn_id"]))
            if i >= 15 or i == count + 1:
                check(False)
            if i in (count, count + 1):
                code, error = f.http(server, "POST", "/ui/shutdown", shutdown, write)
                assert (code, error["error"]["code"]) == (409, "chat_recovery_unsaved")
                assert not server.web_alarm_shutdown_tracker["stopping"]
                print("EXIT", i, "409 chat_recovery_unsaved")
        sample = [[cid, cases[0][1], answer(1)], [other, cases[-1][1], answer(count + 1)]]
        view(server, browser, selection, sample, "unsaved")
        check(False)
        with queue.lock:
            keys = {key[3]: key for key in queue.items}
        assert len(keys) == len(cases)
    h.until(lambda: not queue.unsaved(), 90)
    for i, (_, _, turn) in enumerate(cases, 1):
        assert rw.recover(keys[turn]) == (answer(i), "ok")
    check(True)
    view(server, browser, selection, sample, "confirmed")
    check(True)
    for chat, rows in [(cid, cases[:-1]), (other, cases[-1:])]:
        history = h.core.read_chat_history_bounded(root, chat)["messages"]
        prefix = ["user", "assistant"] if chat == cid else []
        assert [r["role"] for r in history] == prefix + ["user"] * len(rows)
        raw = root / ".ultra" / "chats" / chat / "messages"
        assert set(raw.glob("*.json")) == {raw / (user + ".json") for _, user, _ in rows} | {p for p in old if p.parent == raw}
    assert all(p.read_bytes() == data for p, data in old.items())
    assert f.http(server, "POST", "/ui/shutdown", shutdown, write)[0] == 202
    print("EXIT saved 202, history exact, no extra attempts")


if __name__ == "__main__":
    box = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
    mode = sys.argv[1]
    assert __debug__ and os.name == "nt" and box.parent == Path.cwd().parent
    assert mode in ("limits", "chrome", "edge")
    case = h.Recovery() if mode == "limits" else h.HttpRecovery()
    try:
        if mode == "limits":
            case.setUp()
            boundaries(case)
            short_write(case)
        else:
            scenario(case, mode)
    finally:
        case.doCleanups()
    print("CHECKED", mode)
