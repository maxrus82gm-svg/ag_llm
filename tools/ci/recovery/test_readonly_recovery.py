"""D7 endpoint and reader/writer contracts on synthetic, disposable roots."""
import json
import threading
from unittest.mock import patch

from test_web_alarm_ultra_chat import Base, CAP, HEADER, cs, snapshot
from web_alarm.turn_service import read_chat_snapshot
from web_alarm.ultra_chat import UltraChatError


class ReadOnlyRecoveryTests(Base):
    def case(self):
        server = self.start()
        root, ws, chat = self.project(server, "p")
        cs.append_raw_message(root, chat, "user", "synthetic history")
        return server, root, ws, chat

    @staticmethod
    def chat_path(ws, chat):
        return f"/ultra/chat/workspaces/{ws}/chats/{chat}"

    @staticmethod
    def remove_fixture_lock(root):
        lock = root / ".ultra" / "locks" / "writer.lock"
        lock.unlink()
        lock.parent.rmdir()

    def test_capability_creates_no_store_lock(self):
        server, _, _, _ = self.case()
        before = snapshot(self.base)
        for _ in range(2):
            self.assertTrue(server.token())
            self.assertEqual(snapshot(self.base), before, "capability changed storage")

    def test_history_with_existing_lock_is_read_only(self):
        server, _, ws, chat = self.case()
        token = server.token()
        before = snapshot(self.base)
        for _ in range(2):
            code, page = server.get(self.chat_path(ws, chat) + "/messages", token)
            self.assertEqual((code, page["messages"][0]["text"]), (200, "synthetic history"))
            self.assertEqual(snapshot(self.base), before, "history changed storage")

    def test_missing_writer_lock_stays_absent(self):
        server, root, ws, chat = self.case()
        self.remove_fixture_lock(root)
        token = server.token()
        before = snapshot(self.base)
        route = self.chat_path(ws, chat)
        code, page = server.get(route + "/messages", token)
        self.assertEqual((code, page["history_state"], page["outcome_source"]), (200, "complete", "no_run_index"))
        self.assertIs(page["usage_summary"]["available"], False)
        self.assertNotIn("known", page["usage_summary"])
        self.assertEqual(server.get(route + "/turns/latest", token), (200, {"turn": None, "text": None}))
        for suffix in ("/model", "/settings"):
            self.assertEqual(server.get(route + suffix, token)[0], 200)
        self.assertEqual(snapshot(self.base), before, "missing writer lock was created by GET")

    def test_invalid_index_has_no_zero_counters_or_repair(self):
        server, root, ws, chat = self.case()
        token = server.token()
        path = root / ".ultra" / "audit" / "index.json"
        path.parent.mkdir(exist_ok=True)
        for raw in (b"{", b'{"schema_version":99,"revision":0,"runs":{},"tasks":{}}'):
            with self.subTest(raw=raw):
                path.write_bytes(raw)
                before = snapshot(self.base)
                code, data = server.get(self.chat_path(ws, chat) + "/messages", token)
                self.assertEqual((code, len(data["messages"]), data["outcome_source"]), (200, 1, "run_index_unavailable"))
                self.assertIs(data["usage_summary"]["available"], False)
                self.assertNotIn("known", data["usage_summary"])
                self.assertEqual(snapshot(self.base), before)

    def test_foreign_chat_metadata_is_refused(self):
        server, root, ws, chat = self.case()
        other, _, _ = self.project(server, "other")
        other_id = cs.read_workspace_identity_bounded(other)["workspace_id"]
        path = root / ".ultra" / "chats" / chat / "metadata.json"
        raw = json.loads(path.read_bytes())
        path.write_text(json.dumps({**raw, "workspace_id": other_id}, ensure_ascii=False), encoding="utf-8")
        token = server.token()
        before = snapshot(self.base)
        code, _ = server.get(self.chat_path(ws, chat) + "/settings", token)
        self.assertEqual(code, 503, "foreign chat metadata was accepted")
        self.assertEqual(snapshot(self.base), before)

    def test_reparse_lock_directory_is_refused(self):
        server, root, ws, chat = self.case()
        self.remove_fixture_lock(root)
        other, _, _ = self.project(server, "other")
        self.junction(other / ".ultra" / "locks", root / ".ultra" / "locks")
        token = server.token()
        before = snapshot(self.base)
        code, _ = server.get(self.chat_path(ws, chat) + "/settings", token)
        self.assertEqual(code, 503, "reparse lock directory was accepted")
        self.assertEqual(snapshot(self.base), before)

    def test_read_only_handle_serializes_the_real_writer(self):
        _, root, _, chat = self.case()
        wid = cs.read_workspace_identity_bounded(root)["workspace_id"]
        trying = threading.Event()
        finished = threading.Event()
        errors = []
        exact_lock = cs._try_lock_byte

        def write():
            try:
                cs.append_raw_message(root, chat, "user", "synthetic concurrent write")
            except Exception as error:
                errors.append(type(error).__name__)
            finally:
                finished.set()

        writer = threading.Thread(target=write, daemon=True)

        def observe(handle):
            if threading.current_thread() is writer:
                trying.set()
            return exact_lock(handle)

        with patch.object(cs, "_try_lock_byte", observe):
            try:
                with read_chat_snapshot(root, wid, chat):
                    writer.start()
                    self.assertTrue(trying.wait(4), "writer did not reach the shared lock")
                    self.assertFalse(finished.wait(0.15), "writer bypassed the existing read-held lock")
            finally:
                writer.join(6)
        self.assertTrue(finished.is_set())
        self.assertEqual(errors, [])
        self.assertEqual(len(cs.read_chat_history_bounded(root, chat)["messages"]), 2)

    def test_first_writer_that_creates_lock_refuses_optimistic_read(self):
        _, root, _, chat = self.case()
        wid = cs.read_workspace_identity_bounded(root)["workspace_id"]
        self.remove_fixture_lock(root)
        with self.assertRaises(UltraChatError) as conflict:
            with read_chat_snapshot(root, wid, chat):
                cs.append_raw_message(root, chat, "user", "synthetic first writer")
        self.assertEqual(conflict.exception.status, 503)
        self.assertEqual(len(cs.read_chat_history_bounded(root, chat)["messages"]), 2)
