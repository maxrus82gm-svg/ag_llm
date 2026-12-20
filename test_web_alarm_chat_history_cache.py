"""Windows/portable OFFLINE checks on disposable RAW and the actual read routes."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import context_storage as core
import run_store
from web_alarm.chat_history_cache import HistoryCache
from web_alarm import ultra_chat
from web_alarm.workspace_registry import WorkspaceRegistry


def mid(seq):
    return f"msg_{seq:032d}"


class HistoryTests(unittest.TestCase):
    @unittest.skipUnless(os.name=='nt','Windows RAW read path')
    def test_cold_batches_cover_every_raw_once_with_no_extra_futures(self):
        keys = {mid(i):i+1 for i in range(2051)}
        visited = []
        batches = []
        class Measure(ThreadPoolExecutor):
            def submit(self, op, *args, **kwargs):
                batches.append(args[0])
                return super().submit(op,*args,**kwargs)
        def read(anchor, parts, limit, prior):
            visited.append(parts[-1])
            return (limit,prior)
        with patch('concurrent.futures.ThreadPoolExecutor',Measure), patch.object(core,'_history_file',read):
            values = core._cold_history_reads(None,(),keys)
        self.assertEqual(sorted(visited),sorted(k+'.json' for k in keys))
        self.assertEqual(values,{k:(length,None) for k,length in keys.items()})
        self.assertEqual(len(batches),12)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.root = self.home / "project"
        self.root.mkdir()
        self.wid = core.ensure_workspace_storage(self.root)["workspace_id"]
        self.chat = core.create_chat(self.root, "Example")["chat_id"]
        self.directory = self.root / ".ultra" / "chats" / self.chat / "messages"
        self.registry = WorkspaceRegistry(self.home / "registry")
        self.ws = self.registry.register("Workspace", self.root).workspace_id
        self.service = ultra_chat.UltraChatService(self.registry)
        self.url = f"/ultra/chat/workspaces/{self.ws}/chats/{self.chat}/messages"

    def put(self, seq, **kwargs):
        path = self.directory / (mid(seq) + ".json")
        message = dict(workspace_id=self.wid, chat_id=self.chat, schema_version=1,
                       created_at=f"2026-01-01T00:{seq//60:02d}:{seq%60:02d}Z", role="user",
                       raw_seq=seq, original_text=f"question {seq}", message_id=mid(seq))
        message.update(kwargs)
        path.write_bytes(json.dumps(message, ensure_ascii=False).encode())
        return path

    def get(self, query=""):
        return self.service.route(self.url, query)()

    def test_capacity_direct_jump_and_before_agree_no_warm_payload_read(self):
        size = 0
        for n in (0, 1, 49, 50, 51, 100, 256, 257, 1000, 2000, 2001):
            with self.subTest(n=n):
                for seq in range(size+1, n+1):
                    self.put(seq)
                size = n
                page = self.get()
                if n > 2000:
                    self.assertEqual((page["history_state"], page["reason"]), ("too_large", "history_too_large"))
                    continue
                self.assertEqual(page["total_messages"], n)
                self.assertEqual(page["page"]["offset"], max(0, n-50))
                self.assertEqual(len(page["messages"]), min(n, 50))
                if n == 2000:
                    reader = core._read_handle_bounded
                    def check(anchor, parts, limit, fd):
                        if "messages" in parts:
                            self.fail("unexpected reread of unchanged RAW")
                        return reader(anchor, parts, limit, fd)
                    with patch.object(core, "_read_handle_bounded", check):
                        jump = self.get("offset=6&limit=2")
                        before = self.get(f"before={mid(9)}&limit=2")
                        self.assertEqual(jump, before)
                        self.assertEqual(jump["page"]["offset"], 6)
                        self.assertEqual([x["message_id"] for x in jump["messages"]], [mid(7), mid(8)])
                        self.assertEqual(jump["page"]["version"], page["page"]["version"])

    def test_bad_offset_before_disk_and_direction_under_wire_cap(self):
        for query in ("offset=", "offset=-1", "offset=1&before=", "offset=9&offset=8",
                      "offset=18446744073709551616", "offset=0&limit=0"):
            with self.subTest(query=query), self.assertRaises(ultra_chat.UltraChatError) as caught:
                self.service.route(self.url, query)
            self.assertEqual(caught.exception.status, 400)
        for n in (1, 2, 3):
            self.put(n, original_text=str(n)*700)
        with patch.object(ultra_chat, "MAX_PAGE_BYTES", 1000):
            self.assertEqual([m["text"] for m in self.get()["messages"]], ["3"*700])
            self.assertEqual([m["text"] for m in self.get("offset=0")["messages"]], ["1"*700])

    def test_same_size_time_cross_process_in_place_then_replace(self):
        path = self.put(1)
        first = self.get()
        code = """
import os,sys,pathlib
f=pathlib.Path(sys.argv[1])
t=f.stat().st_mtime_ns
target=f if sys.argv[2]=='direct' else f.with_suffix('.tmp')
target.write_bytes(f.read_bytes().replace(sys.argv[3].encode(),sys.argv[4].encode()))
os.utime(target,ns=(t,t))
if f!=target: os.replace(target,f)
"""
        for kind, old, new in (("direct", "question", "updated1"), ("replace", "updated1", "updated2")):
            subprocess.run([sys.executable, "-B", "-c", code, str(path), kind, old, new],
                           check=True, timeout=30)
            current = self.get()
            self.assertEqual(current["messages"][0]["text"], new+" 1")
            self.assertNotEqual(first["page"]["version"], current["page"]["version"])
            first = current

    def test_partial_corruption_duplicate_and_import_outside_window(self):
        old = self.put(1)
        self.put(2)
        self.put(3)
        self.assertEqual(self.get("limit=1")["total_messages"], 3)
        self.put(1, raw_seq=2)
        for _ in range(2):
            broken = self.get("limit=1")
            self.assertEqual(broken["excluded"], {"duplicate_raw_seq": 2})
            self.assertEqual(broken["total_messages"], 1)
        old.write_bytes(b"{")
        self.assertEqual(self.get()["excluded"], {"damaged": 1})
        self.put(1, workspace_id="ws_"+"0"*32)
        self.assertEqual(self.get()["excluded"], {"foreign_identity": 1})
        self.put(1, schema_version=999)
        self.assertEqual(self.get()["excluded"], {"unsupported_version": 1})
        old.unlink()
        self.assertEqual(self.get()["total_messages"], 2)
        self.put(4, original_text="imported")
        self.assertEqual(self.get()["messages"][-1]["text"], "imported")

    def test_clone_same_workspace_id_and_replaced_registration(self):
        path = self.put(1)
        self.assertEqual(self.get()["messages"][0]["text"], "question 1")
        clone = self.home / "other"
        shutil.copytree(self.root, clone)
        (clone/path.relative_to(self.root)).write_bytes(path.read_bytes().replace(b"question", b"distinct"))
        other = self.registry.register("Other", clone)
        with patch.object(self.service, "_registration", return_value=other):
            self.assertEqual(self.get()["messages"][0]["text"], "distinct 1")
        with patch.object(self.service, "_registration",
                          side_effect=ultra_chat.UltraChatError(403, "denied", "unregistered")):
            with self.assertRaises(ultra_chat.UltraChatError):
                self.get()
        self.assertEqual(self.get()["messages"][0]["text"], "question 1")

    def test_every_hit_requires_read_access_and_no_new_hardlink(self):
        path = self.put(1)
        self.get()
        if os.name == "nt":
            # Exclusive handle prevents even a read. No rights change on disk.
            import _winapi
            owner = _winapi.CreateFile(str(path), core._GENERIC_READ, 0, 0,
                                       core._OPEN_EXISTING, core._FLAG_OPEN_REPARSE_POINT, 0)
            try:
                self.assertEqual(self.get()["messages"], [])
            finally:
                _winapi.CloseHandle(owner)
        self.assertEqual(len(self.get()["messages"]), 1)
        copy = self.home / "alias"
        os.link(path, copy)
        self.assertEqual(self.get()["excluded"], {"unsafe_storage_link": 1})
        copy.unlink()
        self.assertEqual(len(self.get()["messages"]), 1)

    def test_legacy_task_classification_tracks_index_only_and_answer_on_other_page(self):
        block = core.new_task_block_id()
        run = "run_" + block[3:15]
        self.put(1, task_block_id=block)
        self.put(2, task_block_id=block, role="assistant")
        run_store.create_run_summary(self.root, self.wid, self.chat, block, run)
        self.assertEqual(self.get("offset=0&limit=1")["messages"][0]["outcome"], "request")
        old = self.get("limit=1")
        self.assertEqual(old["messages"][0]["outcome"], "unknown")
        run_store.update_run_summary_index(self.root, run, {"run_status": "FAILED"})
        new = self.get("limit=1")
        self.assertEqual(new["messages"][0]["outcome"], "failed")
        self.assertEqual(old["page"]["version"], new["page"]["version"])  # RAW only

    def test_index_only_oversize_hot_range_immutability_and_eviction(self):
        cache = self.service._history_cache = HistoryCache(256 * 1024)
        for i in range(1, 8):
            self.put(i, original_text=str(i)*90000)
        self.get("offset=0&limit=1")
        self.assertLessEqual(cache.retained, cache.budget)
        self.assertGreater(cache.retained, 0)
        self.assertEqual(self.get("limit=1")["messages"][0]["text"], "7"*90000)
        with patch.object(core, "_read_file_bounded", wraps=core._read_file_bounded) as read:
            self.assertEqual(self.get("limit=1")["messages"][0]["text"], "7"*90000)
            self.assertFalse(any("messages" in call.args[1] for call in read.call_args_list))
        full = core.read_chat_history_bounded(self.root, self.chat, cache=cache)
        full["messages"][0].update(text="mutated", role="assistant")
        self.assertEqual(self.get("offset=0&limit=1")["messages"][0]["text"], "1"*90000)
        cache.budget = 1
        self.put(8)
        self.assertEqual(self.get()["total_messages"], 8)
        self.assertEqual(cache.retained, 0)

    def test_context_limits_independent_from_warm_view_and_exact_bytes(self):
        first = self.put(1)
        other = self.put(2)
        self.get()
        cache = self.service._history_cache
        total = first.stat().st_size + other.stat().st_size
        for limits, what in ((core.ReadLimits(max_message_files=1), "files"),
                             (core.ReadLimits(max_history_bytes=total-1), "bytes")):
            with self.assertRaises(core.StorageReadError) as caught:
                core.read_chat_history_bounded(self.root, self.chat, cache=cache, limits=limits)
            self.assertEqual(caught.exception.limit, what)
        parts = ("chats", self.chat, "messages", first.name)
        with core._reuse_history_payloads(cache):
            with self.assertRaises(core.StorageReadError):
                core.read_ultra_json_bounded(self.root, parts, max_bytes=first.stat().st_size-1)
            self.assertEqual(core.read_ultra_json_bounded(self.root, parts, max_bytes=first.stat().st_size),
                             json.loads(first.read_bytes()))
            self.put(1, original_text="changed!")
            self.assertEqual(core.read_ultra_json_bounded(self.root, parts, max_bytes=100000)["original_text"],
                             "changed!")
        self.assertIsNone(core._history_reads.cache)

    def test_two_windows_cannot_publish_mutable_or_wrong_ranges(self):
        for i in range(1, 13):
            self.put(i)
        def fetch(n):
            data = self.get(f"offset={n}&limit=1")
            result = data["messages"][0]["text"]
            data["messages"][0]["text"] = "modified"
            return result
        with ThreadPoolExecutor(max_workers=2) as pool:
            got = list(pool.map(fetch, range(12)))
        self.assertEqual(got, [f"question {n}" for n in range(1, 13)])
        self.assertEqual([m["text"] for m in self.get()["messages"]], got)
