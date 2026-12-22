"""37.301: real process loss, synthetic STANDARD and fresh HTTP readers on Windows."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import httpx
import test_web_alarm_chat_recovery as h

ANSWER = "Ответ 🌱"


def interrupt(folder, phase):
    """Exit inside the real request, leaving the same registry for both restarts."""
    tempfile.tempdir = str(folder)
    fixture = h.ordinary.CloudRuApplicationTests("test_standard_uses_configured_cloudru_through_shared_turn")
    fixture.setUp()

    def exchange(request):
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": h.WIRE_MODEL}]})
        assert request.method == "POST"
        with (folder / "calls").open("ab") as stream:
            stream.write(b"1")
        events = [
            dict(model=h.WIRE_MODEL, choices=[dict(index=0, delta=dict(content=ANSWER), finish_reason="stop")]),
            dict(choices=[], usage=dict(prompt_tokens=5, completion_tokens=7, total_tokens=12)),
        ]
        data = "".join("data: " + json.dumps(e, ensure_ascii=False) + "\n\n" for e in events)
        return httpx.Response(200, headers={"Content-Type": "text/event-stream"}, text=data + "data: [DONE]\n\n")

    publish, commit = h.rw.Draft.publish, h.TurnService._commit
    drafts = []

    def capture(draft, text):
        publish(draft, text)
        drafts.append(draft)
        if phase == "ack":
            h.until(lambda: draft.confirmed == len(ANSWER.encode()))
            os._exit(41)

    def write_raw(root, turn, role, text):
        if role == "assistant":
            h.until(lambda: drafts and drafts[-1].confirmed == len(ANSWER.encode()))
            if phase == "pre":
                os._exit(42)
        commit(root, turn, role, text)
        if role == "assistant" and phase == "post":
            os._exit(43)

    with patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport",
               side_effect=lambda **kw: httpx.MockTransport(exchange)):
        server, _, write, base, ws, cid = fixture.app(factory=False)
        h.register_standard(server)
        cards = fixture.api.model_cards
        cards.save_external_api(dict(base_revision=cards.external_api()["revision"],
                                     title="Synthetic STANDARD", api_key="SYNTHETIC-only-87", timeout_seconds=30))
        fixture.select(server, write, base)
        root, wid = server.web_alarm_ultra_chat._writable_workspace(h.core, ws)
        body = fixture.body()
        registry = fixture.api.registry.storage_root
        case = [str(registry), str(root), wid, cid, base, body]
        (folder / "case").write_text(json.dumps(case), encoding="utf8")
        with patch.object(h.rw.Draft, "publish", capture), \
             patch.object(h.TurnService, "_commit", staticmethod(write_raw)), \
             patch.object(h.rw, "discard", side_effect=lambda key: os._exit(44)):
            fixture.http(server, "POST", base + "/turns", body, write, timeout=30)
        raise AssertionError("crash point not reached")


@unittest.skipUnless(os.name == "nt", "Windows DPAPI")
class Restart(unittest.TestCase):
    def check(self, phase, expected_exit):
        case = h.StandardRestart()
        self.addCleanup(case.doCleanups)
        case.setUp()
        folder = case.folder
        child = subprocess.run([sys.executable, "-B", "-m", "h87_restart", str(folder), phase],
                               capture_output=True, timeout=55)
        self.assertEqual(child.returncode, expected_exit, child.stderr[-1000:])
        reg, path, wid, cid, base, body = json.loads((folder / "case").read_bytes())
        root = Path(path).resolve()
        self.assertTrue(root.is_relative_to(folder) and Path(reg).resolve().is_relative_to(folder))
        key = body["idempotency_key"]
        tid = h.identities(wid, cid, key)["turn_id"]
        ledger = h.BudgetLedger(root, wid)
        attempts = ledger.recover().attempts
        complete = phase != "ack"
        state = "SUCCEEDED" if complete else "UNKNOWN"
        self.assertEqual([a.state for a in attempts], ["KNOWN_TERMINAL" if complete else "SENT"])
        self.assertEqual((folder / "calls").read_bytes(), b"1")

        def rows():
            return h.core.read_chat_history_bounded(root, cid)["messages"]

        def snapshot():
            return {p: hashlib.sha256(p.read_bytes()).digest() for p in root.rglob("*") if p.is_file()}

        initial = h.runs.load_run_summary(root, tid, cid)["turn"]
        self.assertEqual(initial["state"], "SUCCEEDED" if phase == "cleanup" else "ATTEMPTING")
        self.assertEqual(len(rows()), 2 if phase in ("post", "cleanup") else 1)
        events = h.runs.load_stream_records(root, tid, "SERVER")
        self.assertEqual(sum(e["event"] == "turn_result" for e in events), int(complete))
        self.assertEqual(h.rw.recover(h.rw.identity(root, initial)), (ANSWER, "ok"))
        print("REACHED", phase, child.returncode, initial["state"], len(rows()), attempts[0].state, flush=True)

        def check_view(view):
            self.assertEqual((view["turn_id"], view["attempt_id"], view["state"]),
                             (tid, initial["attempt_id"], state))
            self.assertEqual(view["answer"], ANSWER if complete else None)
            if complete:
                self.assertNotIn("draft_answer", view)
                self.assertEqual(view["usage"]["total_tokens"], 12)
            else:
                self.assertEqual(view["draft_answer"], ANSWER)

        for restart in (1, 2):
            case.f.api = h.ordinary.WebAlarmApi(Path(reg))
            server = case.start()
            _, read, write = case.f.tokens(server)
            before = snapshot()
            for suffix in ("by-key/" + key, "latest", tid):
                code, reply = case.f.http(server, "GET", base + "/turns/" + suffix, headers=read)
                self.assertEqual(code, 200)
                check_view(reply.get("turn", reply))
            code, history = case.f.http(server, "GET", base + "/messages", headers=read)
            self.assertEqual(code, 200)
            self.assertEqual([m["text"] for m in history["messages"]], [body["text"]] + ([ANSWER] if complete else []))
            usage = history["usage_summary"]
            self.assertEqual(usage["attempts"], 1)
            self.assertEqual(usage["known"]["total_tokens"], 12 if complete else 0)
            self.assertEqual(usage["last"]["state"], state)
            self.assertEqual(usage["last"]["turn_id"], tid)
            self.assertEqual(snapshot(), before)
            code, replay = case.f.http(server, "POST", base + "/turns", body, write)
            self.assertEqual(code, 200)
            check_view(replay)
            self.assertEqual(case.f.http(server, "POST", base + "/turns",
                                         dict(body, text="conflict"), write)[0], 409)
            self.assertEqual([m["role"] for m in rows()], ["user"] + (["assistant"] if complete else []))
            self.assertEqual(ledger.recover().attempts, attempts)
            self.assertEqual(h.runs.load_stream_records(root, tid, "SERVER"), events)
            self.assertEqual((folder / "calls").read_bytes(), b"1")
            case.no_sender.assert_not_called()
            print("CHECKED", phase, restart, state, "GET=3 read_only=1 replay=1 conflict=409 calls=1 ledger=1", flush=True)

    def test_before_raw(self):
        self.check("pre", 42)

    def test_after_raw(self):
        self.check("post", 43)

    def test_before_cleanup(self):
        self.check("cleanup", 44)

    def test_ack_without_result(self):
        self.check("ack", 41)


if __name__ == "__main__":
    interrupt(Path(sys.argv[1]), sys.argv[2])
