"""Shared writer contract of the Ultra storage (CLAUDE-WUA-CHAT-S2-SHARED-STORAGE-001, programme No.37 stage 2).

Every fixture is a disposable Workspace in TEMP. Oracles are independent of the code under test: raw bytes and
hashes of the files on disk, directory listings by os.scandir/os.lstat, JSON parsed here, and real child processes
(two writers, a lock holder that is killed, a writer that dies in the middle of a publication). Windows junctions
need no privilege and run here; a file symlink needs one and is skipped honestly when missing.
"""
from __future__ import annotations

import hashlib
import errno
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

import context_storage as cs

ROOT = Path(cs.__file__).resolve().parent
CHILD = "import sys, os, time, json\nsys.path.insert(0, sys.argv[1])\nimport context_storage as cs\nfrom pathlib import Path\n"


def snapshot(base: Path) -> dict[str, tuple]:
    """Names, kinds, sizes, lstat mtimes and content hashes; never descends into links or junctions."""
    result: dict[str, tuple] = {}
    stack = [base]
    while stack:
        folder = stack.pop()
        with os.scandir(folder) as entries:
            for entry in entries:
                st = os.lstat(entry.path)
                rel = Path(entry.path).relative_to(base).as_posix()
                if cs._is_link_or_reparse(st):
                    result[rel] = ("link", st.st_mtime_ns)
                elif entry.is_dir(follow_symlinks=False):
                    result[rel] = ("dir",)
                    stack.append(Path(entry.path))
                else:
                    result[rel] = ("file", st.st_size, st.st_mtime_ns, hashlib.sha256(Path(entry.path).read_bytes()).hexdigest())
    return result


def without_lock(snap: dict[str, tuple]) -> dict[str, tuple]:
    return {k: v for k, v in snap.items() if "/locks" not in "/" + k}


def mid(n: int) -> str:
    return "msg_" + f"{n:032x}"


def cid(n: int) -> str:
    return "chat_" + f"{n:032x}"


class ProcessDiagnosticTests(unittest.TestCase):
    def test_failed_child_retains_full_stderr_in_the_assertion(self):
        with patch.dict(os.environ, {'PYTHONUTF8':'1'}):
            fixture=Base();fixture.setUp()
            try:
                child=fixture.spawn("sys.stderr.write('OPERATION_START_MARKER:'+'x'*3000+'\\n')\nraise cs.WorkspaceBusyError()\n")
                with self.assertRaises(AssertionError) as caught:fixture.finish(child)
                self.assertIn('OPERATION_START_MARKER:',str(caught.exception))
                self.assertIn('context_storage.WorkspaceBusyError',str(caught.exception))
            finally:fixture._cleanup()

    def test_child_interpreter_matches_the_utf8_pipe_even_with_legacy_locale(self):
        # A parent -X utf8 does not propagate that flag to its children. The fixture's UTF-8 pipes need it too.
        with patch.dict(os.environ, {'PYTHONUTF8':'0'}):
            os.environ.pop('PYTHONIOENCODING',None)
            fixture=Base()
            fixture.setUp()
            try:
                child=fixture.spawn("print(json.dumps({'utf8':sys.flags.utf8_mode,'stderr':sys.stderr.encoding}))\n")
                info=json.loads(fixture.finish(child))
                self.assertEqual(info['utf8'],1,'child startup must explicitly select UTF-8 for the UTF-8 pipes')
                self.assertEqual(info['stderr'].lower().replace('-',''),'utf8')
                child=fixture.spawn("raise cs.WorkspaceBusyError()\n")
                out,err=child.communicate(timeout=15)
                self.assertEqual(child.returncode,1)
                self.assertIsInstance(err,str)
                self.assertIn('context_storage.WorkspaceBusyError',err)
                self.assertIn('Workspace занят',err)
            finally:fixture._cleanup()


class Base(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="wa_s2_store_")).resolve()
        self.junctions: list[Path] = []
        self.children: list[subprocess.Popen] = []
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        for child in self.children:
            if child.poll() is None:
                child.kill()
            child.communicate(timeout=30)
        for link in reversed(self.junctions):
            try:
                os.rmdir(link)
            except OSError:
                pass
        shutil.rmtree(self.base, ignore_errors=True)

    def junction(self, target: Path, link: Path) -> None:
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
        self.junctions.append(link)

    def workspace(self, name: str = "w", title: str = "Диалог") -> tuple[Path, str, str]:
        root = self.base / name
        root.mkdir()
        workspace_id = cs.ensure_workspace_storage(root)["workspace_id"]
        chat = cs.create_chat(root, title)["chat_id"]
        return root, workspace_id, chat

    def spawn(self, code: str, *args) -> subprocess.Popen:
        child = subprocess.Popen([sys.executable, "-B", "-X", "utf8", "-c", CHILD + code, str(ROOT), *map(str, args)],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        self.children.append(child)
        return child

    def finish(self, child: subprocess.Popen, timeout: float = 120) -> str:
        out, err = child.communicate(timeout=timeout)
        self.assertEqual(child.returncode, 0, err)
        return out

    def wait_for(self, path: Path, timeout: float = 60) -> None:
        deadline = time.monotonic() + timeout
        while not path.exists():
            if time.monotonic() > deadline:
                self.fail("a child process did not reach its step")
            time.sleep(0.01)

    @staticmethod
    def messages(root: Path, chat: str) -> dict[str, dict]:
        folder = root / ".ultra" / "chats" / chat / "messages"
        return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in folder.iterdir() if p.name.endswith(".json")}

    @staticmethod
    def card(root: Path, chat: str) -> dict:
        return json.loads((root / ".ultra" / "chats" / chat / "metadata.json").read_text(encoding="utf-8"))

    @staticmethod
    def leftovers(root: Path) -> list[str]:
        return sorted(str(p.relative_to(root)) for p in (root / ".ultra").rglob("*") if p.name.endswith(".tmp"))


class FormatTests(Base):
    def test_append_keeps_the_exact_stored_format(self):
        root, workspace_id, chat = self.workspace()
        tb = cs.new_task_block_id()
        producer = {"kind": "llm", "role_id": "main_chat", "run_id": "r1", "model_id": "m", "model_display_name": "M",
                    "provider": "p", "provider_model_id": "P"}
        result = cs.append_raw_message(root, chat, " Assistant ", "ответ\n<b>", producer=producer, task_block_id=tb)
        self.assertNotIn("created", result)
        path = root / ".ultra" / "chats" / chat / "messages" / f"{result['message_id']}.json"
        raw = path.read_bytes()
        stored = json.loads(raw)
        self.assertEqual(list(stored), ["schema_version", "workspace_id", "chat_id", "message_id", "role", "created_at",
                                         "raw_seq", "original_text", "producer", "task_block_id"])
        self.assertEqual(stored["raw_seq"], 1)
        self.assertEqual((stored["schema_version"], stored["workspace_id"], stored["chat_id"], stored["role"],
                          stored["original_text"], stored["producer"], stored["task_block_id"]),
                         (1, workspace_id, chat, "assistant", "ответ\n<b>", producer, tb))
        self.assertEqual(raw, (json.dumps(stored, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        self.assertEqual({k: v for k, v in result.items() if k != "path"}, stored)
        self.assertEqual(Path(result["path"]), path)

    def test_old_records_and_unknown_fields_survive_every_writer(self):
        root, workspace_id, chat = self.workspace()
        card_path = root / ".ultra" / "chats" / chat / "metadata.json"
        card = json.loads(card_path.read_text(encoding="utf-8"))
        card["future_note"] = {"kept": True}
        card_path.write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
        legacy = root / ".ultra" / "chats" / chat / "messages" / f"{mid(1)}.json"
        legacy.write_text(json.dumps({"schema_version": 1, "workspace_id": workspace_id, "chat_id": chat, "message_id": mid(1),
                                      "role": "user", "created_at": "2025-01-01T00:00:00+00:00", "original_text": "старое"},
                                     ensure_ascii=False), encoding="utf-8")
        legacy_bytes = legacy.read_bytes()
        meta = root / ".ultra" / "workspace.json"
        meta_bytes = meta.read_bytes()
        cs.append_raw_message(root, chat, "user", "новое")
        cs.commit_raw_message(root, chat, mid(2), "assistant", "ответ")
        cs.create_chat(root, "Второй", expected_workspace_id=workspace_id)
        renamed = cs.rename_chat(root, chat, "Переименован")
        self.assertEqual(legacy.read_bytes(), legacy_bytes, "an old RAW is never rewritten")
        self.assertEqual(meta.read_bytes(), meta_bytes, "chat writers never touch workspace.json")
        stored = json.loads(card_path.read_text(encoding="utf-8"))
        self.assertEqual(stored, {**card, "title": "Переименован", "raw_seq_reserved": 2})
        self.assertEqual(renamed, stored)
        self.assertEqual([m["original_text"] for m in cs.load_chat_messages(root, chat)], ["старое", "новое", "ответ"])

    def test_newer_or_damaged_formats_are_refused_by_every_writer_without_any_change(self):
        root, workspace_id, chat = self.workspace()
        cs.commit_raw_message(root, chat, mid(1), "user", "текст")
        meta = root / ".ultra" / "workspace.json"
        original = meta.read_bytes()
        writers = {
            "append": lambda: cs.append_raw_message(root, chat, "user", "x"),
            "commit": lambda: cs.commit_raw_message(root, chat, mid(9), "user", "x"),
            "create": lambda: cs.create_chat(root, "x"),
            "create expected": lambda: cs.create_chat(root, "x", expected_workspace_id=workspace_id),
            "rename": lambda: cs.rename_chat(root, chat, "x"),
            "rename workspace": lambda: cs.rename_workspace(root, "x"),
            "project context": lambda: cs.save_project_context(root, "x"),
            "variant": lambda: cs.create_message_context_variant(root, chat, mid(1), "x", source="manual_edit"),
            "restore": lambda: cs.restore_message_raw(root, chat, mid(1)),
            "ensure chat": lambda: cs.ensure_chat(root),
        }
        for label, payload in (("newer", json.dumps({"schema_version": 2, "workspace_id": workspace_id})),
                               ("damaged", "{"), ("bad id", json.dumps({"schema_version": 1, "workspace_id": "x"}))):
            meta.write_text(payload, encoding="utf-8")
            before = snapshot(self.base)
            for name, call in writers.items():
                with self.subTest(case=label, writer=name):
                    with self.assertRaises((cs.StorageWriteError, RuntimeError)):
                        call()
                    self.assertEqual(snapshot(self.base), before)
        meta.write_bytes(original)
        card = root / ".ultra" / "chats" / chat / "metadata.json"
        data = json.loads(card.read_text(encoding="utf-8"))
        for version, code in ((2, "unsupported_version"), ("1", "chat_damaged")):
            card.write_text(json.dumps({**data, "schema_version": version}), encoding="utf-8")
            before = snapshot(self.base)
            for name, call in (("rename", lambda: cs.rename_chat(root, chat, "x")),
                               ("commit", lambda: cs.commit_raw_message(root, chat, mid(9), "user", "x")),
                               ("variant", lambda: cs.create_message_context_variant(root, chat, mid(1), "x", source="manual_edit"))):
                with self.subTest(chat_version=version, writer=name):
                    with self.assertRaises(cs.StorageWriteError) as caught:
                        call()
                    self.assertEqual(caught.exception.code, code)
                    self.assertEqual(snapshot(self.base), before)
        card.write_text(json.dumps({k: v for k, v in data.items() if k != "schema_version"}), encoding="utf-8")
        self.assertEqual(cs.rename_chat(root, chat, "Старый формат")["title"], "Старый формат",
                         "a card without schema_version is an old v1 card and stays writable")

    def test_no_writer_creates_a_workspace_or_chat_on_a_read_error(self):
        bare = self.base / "bare"
        bare.mkdir()
        root, workspace_id, chat = self.workspace()
        for name, call in (("create expected", lambda: cs.create_chat(bare, "x", expected_workspace_id=workspace_id)),
                           ("record", lambda: cs.create_chat_record(bare, "x", chat_id=cid(1), expected_workspace_id=workspace_id)),
                           ("commit", lambda: cs.commit_raw_message(bare, chat, mid(1), "user", "x")),
                           ("append", lambda: cs.append_raw_message(bare, chat, "user", "x")),
                           ("rename", lambda: cs.rename_chat(bare, chat, "x"))):
            with self.subTest(writer=name):
                with self.assertRaises(cs.StorageWriteError) as caught:
                    call()
                self.assertEqual(caught.exception.code, "missing_history")
                self.assertEqual(list(bare.iterdir()), [])
        # workspace.json lost next to an existing history: no new identity for the orphaned chats
        (root / ".ultra" / "workspace.json").unlink()
        before = snapshot(self.base)
        for name, call in (("ensure", lambda: cs.ensure_workspace_storage(root)), ("tk list", lambda: cs.list_chats(root)),
                           ("tk create", lambda: cs.create_chat(root)), ("ensure chat", lambda: cs.ensure_chat(root))):
            with self.subTest(orphan=name):
                with self.assertRaises(cs.StorageWriteError) as caught:
                    call()
                self.assertEqual(caught.exception.code, "missing_workspace_metadata")
                self.assertEqual(without_lock(snapshot(self.base)), without_lock(before))
        self.assertFalse((root / ".ultra" / "workspace.json").exists())

    def test_expected_identity_is_checked_again_under_the_lock(self):
        root, workspace_id, chat = self.workspace()
        other = "ws_" + "f" * 32
        before = snapshot(self.base)
        for name, call in (("create", lambda: cs.create_chat(root, "x", expected_workspace_id=other)),
                           ("rename", lambda: cs.rename_chat(root, chat, "x", expected_workspace_id=other)),
                           ("commit", lambda: cs.commit_raw_message(root, chat, mid(1), "user", "x", expected_workspace_id=other))):
            with self.subTest(writer=name):
                with self.assertRaises(cs.StorageWriteError) as caught:
                    call()
                self.assertEqual(caught.exception.code, "workspace_identity_changed")
        self.assertEqual(snapshot(self.base), before)
        # identity replaced while the writer waited for the lock: refused after the second look
        meta = root / ".ultra" / "workspace.json"
        real = cs._read_workspace_metadata_for_write
        calls = []

        def swap_after_first(anchor):
            value = real(anchor)
            calls.append(1)
            if len(calls) == 1:  # the first look passes; the folder changes while the writer waits for the lock
                meta.write_text(json.dumps({**value, "workspace_id": other}), encoding="utf-8")
            return value
        with patch.object(cs, "_read_workspace_metadata_for_write", side_effect=swap_after_first):
            with self.assertRaises(cs.StorageWriteError) as caught:
                cs.commit_raw_message(root, chat, mid(1), "user", "x", expected_workspace_id=workspace_id)
        self.assertEqual(caught.exception.code, "workspace_identity_changed")
        self.assertFalse((root / ".ultra" / "chats" / chat / "messages" / f"{mid(1)}.json").exists())


class RawIdempotencyTests(Base):
    def test_new_id_same_content_conflict_and_same_text_under_two_ids(self):
        root, workspace_id, chat = self.workspace()
        tb = cs.new_task_block_id()
        first = cs.commit_raw_message(root, chat, mid(1), "user", "вопрос", task_block_id=tb)
        path = root / ".ultra" / "chats" / chat / "messages" / f"{mid(1)}.json"
        raw, st = path.read_bytes(), os.lstat(path)
        self.assertTrue(first["created"])
        again = cs.commit_raw_message(root, chat, mid(1), "user", "вопрос", task_block_id=tb)
        self.assertFalse(again["created"])
        self.assertEqual(again["created_at"], first["created_at"], "the stored result, not a new one")
        self.assertEqual((path.read_bytes(), os.lstat(path).st_mtime_ns), (raw, st.st_mtime_ns), "nothing written")
        producer = {"kind": "llm", "role_id": "main_chat", "run_id": "r", "model_id": "m", "model_display_name": "M",
                    "provider": "p", "provider_model_id": "P"}
        for label, kwargs in (("text", {"original_text": "другой"}), ("role", {"role": "assistant"}),
                              ("task block", {"task_block_id": cs.new_task_block_id()}), ("no task block", {"task_block_id": None}),
                              ("producer", {"producer": producer}), ("whitespace", {"original_text": "вопрос "})):
            with self.subTest(differs=label):
                args = {"role": "user", "original_text": "вопрос", "task_block_id": tb, **kwargs}
                with self.assertRaises(cs.StorageWriteError) as caught:
                    cs.commit_raw_message(root, chat, mid(1), args.pop("role"), args.pop("original_text"), **args)
                self.assertEqual(caught.exception.code, "message_id_conflict")
                self.assertEqual(path.read_bytes(), raw)
        second = cs.commit_raw_message(root, chat, mid(2), "user", "вопрос", task_block_id=tb)
        self.assertTrue(second["created"])
        self.assertEqual(sorted(self.messages(root, chat)), [f"{mid(1)}.json", f"{mid(2)}.json"])
        self.assertEqual([m["message_id"] for m in cs.read_chat_history_bounded(root, chat)["messages"]], [mid(1), mid(2)])

    def test_a_foreign_or_damaged_record_under_the_name_is_a_conflict_never_overwritten(self):
        root, workspace_id, chat = self.workspace()
        folder = root / ".ultra" / "chats" / chat / "messages"
        record = {"schema_version": 1, "workspace_id": workspace_id, "chat_id": chat, "message_id": mid(1), "role": "user",
                  "created_at": "2026-01-01T00:00:00+00:00", "original_text": "текст"}
        cases = (("other workspace", json.dumps({**record, "workspace_id": "ws_" + "e" * 32}).encode(), "message_id_conflict"),
                 ("other chat", json.dumps({**record, "chat_id": cid(5)}).encode(), "message_id_conflict"),
                 ("other name", json.dumps({**record, "message_id": mid(7)}).encode(), "message_id_conflict"),
                 ("no schema", json.dumps({k: v for k, v in record.items() if k != "schema_version"}).encode(), "message_id_conflict"),
                 ("broken json", b"{", "existing_record_damaged"), ("array", b"[]", "existing_record_damaged"),
                 ("bad utf8", b"\xff\xfe", "existing_record_damaged"))
        for label, payload, code in cases:
            with self.subTest(case=label):
                (folder / f"{mid(1)}.json").write_bytes(payload)
                with self.assertRaises(cs.StorageWriteError) as caught:
                    cs.commit_raw_message(root, chat, mid(1), "user", "текст")
                self.assertEqual(caught.exception.code, code)
                self.assertEqual((folder / f"{mid(1)}.json").read_bytes(), payload)
        (folder / f"{mid(1)}.json").write_text(json.dumps(record), encoding="utf-8")
        same = cs.commit_raw_message(root, chat, mid(1), "user", "текст")
        self.assertEqual((same["created"], same["created_at"]), (False, record["created_at"]))
        (folder / f"{mid(2)}.json").mkdir()
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.commit_raw_message(root, chat, mid(2), "user", "текст")
        self.assertEqual(caught.exception.code, "existing_record_damaged")
        self.assertTrue((folder / f"{mid(2)}.json").is_dir())

    def test_input_is_validated_before_anything_is_touched(self):
        root, _, chat = self.workspace()
        before = snapshot(self.base)
        for label, call in (("message id", lambda: cs.commit_raw_message(root, chat, "msg_../x", "user", "x")),
                            ("empty", lambda: cs.commit_raw_message(root, chat, mid(1), "user", "  ")),
                            ("role", lambda: cs.commit_raw_message(root, chat, mid(1), "hacker", "x")),
                            ("too big", lambda: cs.commit_raw_message(root, chat, mid(1), "user", "x" * (cs.MAX_MESSAGE_BYTES + 1))),
                            ("producer", lambda: cs.commit_raw_message(root, chat, mid(1), "user", "x", producer={"kind": "llm"})),
                            ("task block", lambda: cs.commit_raw_message(root, chat, mid(1), "user", "x", task_block_id="tb_x")),
                            ("chat id", lambda: cs.commit_raw_message(root, "chat_..", mid(1), "user", "x"))):
            with self.subTest(case=label):
                with self.assertRaises((ValueError, TypeError)):
                    call()
        self.assertEqual(snapshot(self.base), before)
        with self.assertRaises(cs.ChatNotFoundError):
            cs.commit_raw_message(root, cid(3), mid(1), "user", "x")
        self.assertIsInstance(cs.ChatNotFoundError("x"), FileNotFoundError)

    def test_the_largest_allowed_text_round_trips_byte_exact(self):
        root, _, chat = self.workspace()
        text = ("\"\\\n" + "я") * ((cs.MAX_MESSAGE_BYTES - 16) // 5)
        self.assertLessEqual(len(text.encode("utf-8")), cs.MAX_MESSAGE_BYTES)
        cs.commit_raw_message(root, chat, mid(1), "user", text)
        self.assertFalse(cs.commit_raw_message(root, chat, mid(1), "user", text)["created"])
        self.assertEqual(self.messages(root, chat)[f"{mid(1)}.json"]["original_text"], text)

    def test_legacy_append_still_gives_every_call_its_own_message(self):
        root, _, chat = self.workspace()
        ids = {cs.append_raw_message(root, chat, "user", "одинаково")["message_id"] for _ in range(3)}
        self.assertEqual(len(ids), 3)
        self.assertEqual(len(self.messages(root, chat)), 3)


class PublicationOrderTests(Base):
    def test_cold_read_releases_workspace_and_rechecks_import_before_reserve(self):
        root, wid, ch = self.workspace()
        first = cs.commit_raw_message(root, ch, mid(1), "assistant", "first")
        path = Path(first["path"])
        original = cs._read_file_bounded
        under_lock = []

        def intercept(anchor, parts, limit):
            payload = original(anchor, parts, limit)
            if parts[-1] == path.name:
                under_lock.append(bool(cs._held_writer_locks()))
                if len(under_lock) == 1:
                    # A different writer finishes an import while the cold reader has old bytes.
                    with cs._existing_workspace_writer(root, wid):
                        path.write_bytes(cs._json_bytes(dict(json.loads(payload), raw_seq=7)))
                        card = path.parents[1] / "metadata.json"
                        card.write_bytes(cs._json_bytes(dict(json.loads(card.read_bytes()), title="import")))
            return payload

        with patch.object(cs, "_read_file_bounded", intercept):
            second = cs.commit_raw_message(root, ch, mid(2), "assistant", "next")
        self.assertEqual(under_lock, [False, True])
        self.assertEqual(second["raw_seq"], 8)
        self.assertEqual(self.card(root, ch)["title"], "import")

    def test_directory_replacement_then_second_change_retries_preparation_only_once(self):
        root, wid, ch = self.workspace()
        first = cs.commit_raw_message(root,ch,mid(1),'user','seed')
        folder = Path(first['path']).parent
        template = json.loads(Path(first['path']).read_bytes())
        original = cs._prefetch_raw_positions
        calls = []

        def change(*args):
            observation = original(*args)
            self.assertFalse(cs._held_writer_locks())
            calls.append(True)
            self.assertLessEqual(len(calls),2)
            if len(calls)==1:
                folder.rename(folder.with_name('retired'))
                folder.mkdir()
            n = len(calls)+1
            (folder/(mid(n)+'.json')).write_bytes(cs._json_bytes(dict(template,message_id=mid(n),raw_seq=n*10)))
            return observation

        with patch.object(cs,'_prefetch_raw_positions',change):
            saved=cs.commit_raw_message(root,ch,mid(4),'user','next',expected_workspace_id=wid)
        self.assertEqual(len(calls),2)
        self.assertEqual(saved['raw_seq'],31)
        self.assertEqual([m['raw_seq'] for m in cs.load_chat_messages(root,ch)],[20,30,31])

    def test_duplicate_import_after_preparation_refuses_before_reserving(self):
        root, _, ch = self.workspace()
        cs.commit_raw_message(root,ch,mid(1),'user','first')
        second=cs.commit_raw_message(root,ch,mid(2),'assistant','second')
        path=Path(second['path'])
        original=cs._prefetch_raw_positions
        changed=[]
        def collide(*args):
            result=original(*args)
            if not changed:
                st=path.stat()
                path.write_bytes(cs._json_bytes(dict(json.loads(path.read_bytes()),raw_seq=1)))
                os.utime(path,ns=(st.st_atime_ns,st.st_mtime_ns))
                changed.append(True)
            return result
        with patch.object(cs,'_prefetch_raw_positions',collide), self.assertRaises(cs.StorageWriteError) as error:
            cs.commit_raw_message(root,ch,mid(3),'user','must not publish')
        self.assertTrue(changed)
        self.assertEqual(error.exception.code,'duplicate_raw_seq')
        self.assertEqual(self.card(root,ch)['raw_seq_reserved'],2)
        self.assertFalse((path.parent/(mid(3)+'.json')).exists())

    def test_import_preserving_name_size_and_mtime_cannot_reuse_a_number(self):
        root, _, ch = self.workspace()
        first = cs.append_raw_message(root, ch, "user", "first")
        cs.append_raw_message(root, ch, "assistant", "second")
        path = Path(first["path"])
        st = path.stat()
        imported = dict(json.loads(path.read_bytes()), raw_seq=3)
        path.write_bytes(cs._json_bytes(imported))
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
        self.assertEqual((path.stat().st_size, path.stat().st_mtime_ns), (st.st_size, st.st_mtime_ns))
        self.assertEqual(cs.append_raw_message(root, ch, "user", "next")["raw_seq"], 4)
        self.assertEqual([m["raw_seq"] for m in cs.load_chat_messages(root, ch)], [2, 3, 4])

    def test_writer_reconciles_past_page_limits_and_reuses_only_unchanged_files(self):
        root, _, ch = self.workspace()
        def send(n):
            return cs.commit_raw_message(root, ch, mid(n), "user", str(n))
        first = send(1)
        send(2)
        send(3)
        with self.assertRaises(cs.StorageReadError):
            cs.read_chat_history_bounded(root, ch, limits=cs.ReadLimits(max_message_files=2))
        seen = []
        original = cs._read_file_bounded
        def trace(anchor, parts, limit):
            if parts[-2] == "messages":
                seen.append(parts[-1])
            return original(anchor, parts, limit)
        with patch.object(cs, "_read_file_bounded", trace):
            self.assertEqual(send(4)["raw_seq"], 4)
        self.assertNotIn(mid(1)+".json", seen, "a warm append re-read the entire history")
        # A changed immutable record from an explicit import invalidates the old observation.
        path = Path(first["path"])
        path.write_text(json.dumps(dict(json.loads(path.read_bytes()), raw_seq=101)), encoding="utf-8")
        self.assertEqual(send(5)["raw_seq"], 102)
        path.write_bytes(b"{")
        with self.assertRaises(cs.StorageWriteError):
            send(6)
        self.assertEqual(self.card(root, ch)["raw_seq_reserved"], 102)

    def test_metadata_size_and_unknown_fields_checked_before_publication(self):
        root, _, ch = self.workspace()
        path = root / ".ultra/chats" / ch / "metadata.json"
        card = {**self.card(root, ch), "extra": ""}
        card["extra"] = "x" * (cs.DEFAULT_READ_LIMITS.max_chat_metadata_bytes - len(cs._json_bytes(card)))
        path.write_bytes(cs._json_bytes(card))
        before = snapshot(root)
        with self.assertRaises(cs.StorageWriteError):
            cs.append_raw_message(root, ch, "user", "overflow")
        self.assertEqual(before, snapshot(root))

    def test_equal_and_backwards_clocks_reopen_and_replay(self):
        root, _, chat = self.workspace()
        with patch.object(cs, "_utc_now_iso", side_effect=["2026", "2026", "2025"]):
            for n in (3, 2, 1):
                cs.commit_raw_message(root, chat, mid(n), "user", str(n))
        code = ("r, ch = sys.argv[2:4]\n"
                "print(json.dumps([[m['original_text'] for m in cs.load_chat_messages(r,ch)],"
                "[m['text'] for m in cs.read_chat_history_bounded(r,ch)['messages']]]))")
        self.assertEqual(json.loads(self.finish(self.spawn(code, root, chat))), [["3", "2", "1"]] * 2)
        before = snapshot(root)
        replay = cs.commit_raw_message(root, chat, mid(2), "user", "2")
        self.assertEqual((replay["created"], replay["raw_seq"]), (False, 2))
        self.assertEqual(snapshot(root), before)
        self.assertEqual(self.card(root, chat)["raw_seq_reserved"], 3)

    def test_reservation_survives_title_rename_rollback_import_and_restore(self):
        root, wid, other = self.workspace()
        ch = cs.create_chat_record(root, auto_title=True)["chat"]["chat_id"]
        path = root / ".ultra/chats" / ch / "metadata.json"
        original = {**self.card(root, ch), "ordinary_chat_model": "kept", "future": {"a": 1}}
        path.write_text(json.dumps(original), encoding="utf-8")
        def append(n):
            return cs.commit_raw_message(root, ch, mid(n), "user", "first question")["raw_seq"]
        self.assertEqual(append(1), 1)
        saved = self.card(root, ch)
        self.assertEqual((saved["title"], saved["raw_seq_reserved"]), ("first question", 1))
        copy = self.base / "backup"
        shutil.copytree(root, copy)
        self.assertEqual(append(2), 2)
        path.write_text(json.dumps(saved), encoding="utf-8")  # old plausible counter
        self.assertEqual(append(3), 3)
        path.write_text(json.dumps(original), encoding="utf-8")  # lost counter
        self.assertEqual(append(4), 4)
        cs.rename_chat(root, ch, "changed")
        card = self.card(root, ch)
        self.assertEqual((card["raw_seq_reserved"], card["ordinary_chat_model"], card["future"]), (4, "kept", {"a": 1}))
        msg = path.parent / "messages" / (mid(42) + ".json")
        msg.write_text(json.dumps(dict(self.messages(root, ch)[mid(1)+".json"], message_id=mid(42), raw_seq=99)),
                       encoding="utf-8")
        self.assertEqual(append(5), 100)
        self.assertEqual(cs.commit_raw_message(root, other, mid(1), "user", "independent")["raw_seq"], 1)
        self.assertEqual(cs.commit_raw_message(copy, ch, mid(2), "user", "restored",
                                              expected_workspace_id=wid)["raw_seq"], 2)
        restored, _, _ = self.workspace("independent")
        cs.create_chat(restored, chat_id=ch)
        self.assertEqual(cs.commit_raw_message(restored, ch, mid(1), "tool", "other")["raw_seq"], 1)
        path.unlink()
        before = snapshot(root)
        with self.assertRaises((cs.StorageWriteError, cs.ChatNotFoundError)):
            append(6)
        self.assertEqual(snapshot(root), before)

    def test_bad_counter_and_conflicting_publications_are_never_guessed(self):
        root, _, ch = self.workspace()
        path = root / ".ultra/chats" / ch / "metadata.json"
        for n in (1, 2):
            cs.commit_raw_message(root, ch, mid(n), "user", "x")
        original = path.read_bytes()
        def refused():
            before = snapshot(root)
            with self.assertRaises(cs.StorageWriteError):
                cs.commit_raw_message(root, ch, mid(3), "user", "x")
            self.assertEqual(before, snapshot(root))
        for bad in (False, -1, "7", None, 2.5):
            path.write_text(json.dumps(dict(json.loads(original), raw_seq_reserved=bad)), encoding="utf-8")
            refused()
        path.write_bytes(original)
        file = path.parent / "messages" / (mid(1) + ".json")
        for bad in (2, True, 0, "4", None):
            file.write_text(json.dumps(dict(json.loads(file.read_bytes()), raw_seq=bad)), encoding="utf-8")
            refused()
            with self.assertRaises(cs.StorageWriteError):
                cs.commit_raw_message(root, ch, mid(1), "user", "x")

        # A malformed imported role must not escape reconciliation as an unhandled TypeError.
        file.write_bytes(cs._json_bytes(dict(json.loads(file.read_bytes()), raw_seq=1, role=[])))
        refused()
        self.assertEqual(cs.read_chat_history_bounded(root, ch)["excluded"], {"damaged": 1})

    def test_gap_after_publish_failure_and_failed_reserve(self):
        root, _, ch = self.workspace()
        def send():
            return cs.commit_raw_message(root, ch, mid(7), "user", "text")
        with patch.object(cs.os, "replace", side_effect=OSError(errno.ENOSPC, "full")):
            with self.assertRaises(OSError):
                send()
        self.assertNotIn("raw_seq_reserved", self.card(root, ch))
        with patch.object(cs, "_publish_new_file", side_effect=OSError(errno.ENOSPC, "full")):
            with self.assertRaises(OSError):
                send()
        self.assertEqual(self.messages(root, ch), {})
        self.assertEqual(self.card(root, ch)["raw_seq_reserved"], 1)
        self.assertEqual(send()["raw_seq"], 2)
        self.assertEqual(self.leftovers(root), [])

    def test_death_on_each_side_of_reserve_then_after_publication(self):
        code = """
root, ch, phase, mid = sys.argv[2:]
reserve, publish = cs._replace_verified, cs._publish_new_file
def replace(*args):
    if phase == 'before': os._exit(91)
    reserve(*args)
    if phase == 'reserved': os._exit(91)
def commit(*args):
    publish(*args)
    os._exit(91)
cs._replace_verified, cs._publish_new_file = replace, commit
cs.commit_raw_message(root, ch, mid, 'assistant', 'x')
"""
        for phase, seq in (("before", 1), ("reserved", 2), ("published", 1)):
            root, _, ch = self.workspace(phase)
            child = self.spawn(code, root, ch, phase, mid(1))
            _, err = child.communicate(timeout=45)
            self.assertEqual(child.returncode, 91, err)
            self.assertEqual(len(self.messages(root, ch)), int(phase == "published"))
            result = cs.commit_raw_message(root, ch, mid(1), "assistant", "x")
            self.assertEqual((result["created"], result["raw_seq"]), (phase != "published", seq))
            self.assertEqual(cs.append_raw_message(root, ch, "user", "next")["raw_seq"], seq + 1)


class ChatWriterTests(Base):
    def test_create_with_a_chosen_id_is_idempotent_and_conflicts_are_explicit(self):
        root, workspace_id, _ = self.workspace()
        made = cs.create_chat_record(root, "Веб", chat_id=cid(1), expected_workspace_id=workspace_id)
        card = root / ".ultra" / "chats" / cid(1) / "metadata.json"
        raw = card.read_bytes()
        for title in ("Веб", None, "  Веб  ", ""):
            with self.subTest(repeat=title):
                again = cs.create_chat_record(root, title, chat_id=cid(1), expected_workspace_id=workspace_id)
                self.assertEqual((again["created"], again["chat"]), (False, made["chat"]))
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.create_chat_record(root, "Другой", chat_id=cid(1), expected_workspace_id=workspace_id)
        self.assertEqual(caught.exception.code, "chat_id_conflict")
        self.assertEqual(card.read_bytes(), raw)
        (root / ".ultra" / "chats" / cid(2)).mkdir()
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.create_chat_record(root, "x", chat_id=cid(2), expected_workspace_id=workspace_id)
        self.assertEqual(caught.exception.code, "chat_id_conflict")
        self.assertEqual(list((root / ".ultra" / "chats" / cid(2)).iterdir()), [])
        self.assertEqual(json.loads(raw), {"schema_version": 1, "workspace_id": workspace_id, "chat_id": cid(1),
                                           "title": "Веб", "created_at": made["chat"]["created_at"]})

    def test_default_titles_ignore_damaged_cards_and_the_chat_limit_is_kept(self):
        root, _, first = self.workspace(title="Чат 1")
        broken = cs.create_chat(root)["chat_id"]
        (root / ".ultra" / "chats" / broken / "metadata.json").write_text("{", encoding="utf-8")
        third = cs.create_chat(root)
        self.assertEqual(third["title"], "Чат 2", "a damaged card no longer blocks a new chat (P1 on create)")
        with patch.object(cs, "MAX_CHATS_PER_WORKSPACE", 3):
            before = snapshot(self.base)
            with self.assertRaises(cs.StorageWriteError) as caught:
                cs.create_chat(root, "лишний")
            self.assertEqual(caught.exception.code, "chats_limit_reached")
            self.assertEqual(without_lock(snapshot(self.base)), without_lock(before))

    def test_rename_checks_the_seen_title_ownership_and_keeps_a_repeat_free(self):
        root, workspace_id, chat = self.workspace()
        card = root / ".ultra" / "chats" / chat / "metadata.json"
        cs.rename_chat(root, chat, "Первый", expected_title="Диалог")
        raw, st = card.read_bytes(), os.lstat(card)
        self.assertEqual(cs.rename_chat(root, chat, "Первый", expected_title="Диалог")["title"], "Первый")
        self.assertEqual((card.read_bytes(), os.lstat(card).st_mtime_ns), (raw, st.st_mtime_ns), "a repeat writes nothing")
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.rename_chat(root, chat, "Второй", expected_title="Диалог")
        self.assertEqual(caught.exception.code, "title_changed")
        self.assertEqual(card.read_bytes(), raw)
        data = json.loads(raw)
        card.write_text(json.dumps({**data, "workspace_id": "ws_" + "e" * 32}), encoding="utf-8")
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.rename_chat(root, chat, "Чужой")
        self.assertEqual(caught.exception.code, "foreign_identity")
        with self.assertRaises(cs.ChatNotFoundError):
            cs.rename_chat(root, cid(4), "x")

    def test_titles_are_validated_before_any_write(self):
        root, _, chat = self.workspace()
        before = snapshot(self.base)
        for label, title in (("empty", "  "), ("long", "я" * 201), ("newline", "a\nb"), ("tab", "a\tb"),
                             ("nul", "a\x00b"), ("line separator", "a" + chr(0x2028) + "b"), ("c1", "a" + chr(0x85) + "b")):
            with self.subTest(title=label):
                with self.assertRaises(ValueError):
                    cs.rename_chat(root, chat, title)
                if label != "empty":
                    with self.assertRaises(ValueError):
                        cs.create_chat(root, title)
        self.assertEqual(snapshot(self.base), before)
        self.assertEqual(cs.rename_chat(root, chat, "я" * 200)["title"], "я" * 200)


class LockTests(Base):
    HOLD = ("anchor = cs._write_anchor(Path(sys.argv[2]))\n"
            "with cs._workspace_writer_lock(anchor):\n"
            "    open(sys.argv[3], 'w').close()\n"
            "    time.sleep(float(sys.argv[4]))\n")

    def test_unexpected_os_lock_error_is_not_misreported_as_workspace_busy(self):
        root,_,chat=self.workspace()
        before=without_lock(snapshot(root))
        if os.name=='nt':
            target='context_storage.msvcrt.locking'
        else:
            target='fcntl.flock'
        with patch(target,side_effect=OSError(errno.EBADF,'injected bad descriptor')), patch.object(cs,'WRITER_LOCK_TIMEOUT_SECONDS',.05):
            with self.assertRaises(OSError) as caught:
                cs.commit_raw_message(root,chat,mid(807),'user','must not be published')
        self.assertEqual(caught.exception.errno,errno.EBADF)
        self.assertEqual(cs._held_writer_locks(),{})
        self.assertEqual(before,without_lock(snapshot(root)))
        self.assertTrue(cs.commit_raw_message(root,chat,mid(807),'user','after refusal')['created'])

    def test_reads_take_no_lock_and_create_nothing(self):
        root, _, chat = self.workspace()
        shutil.rmtree(root / ".ultra" / "locks")
        cs.append_raw_message(root, chat, "user", "x")  # recreates the lock folder; reading must not
        shutil.rmtree(root / ".ultra" / "locks")
        before = snapshot(self.base)
        cs.ensure_workspace_storage(root)
        cs.list_chats(root)
        cs.list_existing_chats(root)
        cs.load_chat_messages(root, chat)
        cs.load_chat_working_messages(root, chat)
        cs.load_project_context(root)
        cs.list_chats_bounded(root)
        cs.read_chat_history_bounded(root, chat)
        cs.probe_existing_workspace(root)
        self.assertEqual(snapshot(self.base), before)

    def test_a_held_lock_makes_writers_wait_and_then_refuse_visibly(self):
        root, _, chat = self.workspace()
        held = self.base / "held"
        holder = self.spawn(self.HOLD, root, held, 30)
        self.wait_for(held)
        before = without_lock(snapshot(self.base))
        with patch.object(cs, "WRITER_LOCK_TIMEOUT_SECONDS", 0.4):
            for name, call in (("append", lambda: cs.append_raw_message(root, chat, "user", "x")),
                               ("create", lambda: cs.create_chat(root, "x")),
                               ("rename", lambda: cs.rename_chat(root, chat, "x")),
                               ("project context", lambda: cs.save_project_context(root, "x"))):
                with self.subTest(writer=name):
                    started = time.monotonic()
                    with self.assertRaises(cs.WorkspaceBusyError) as caught:
                        call()
                    self.assertGreaterEqual(time.monotonic() - started, 0.35)
                    self.assertEqual(caught.exception.code, "workspace_busy")
        self.assertEqual(without_lock(snapshot(self.base)), before)
        holder.kill()  # the holder dies with the lock: the OS releases it
        holder.communicate(timeout=30)
        with patch.object(cs, "WRITER_LOCK_TIMEOUT_SECONDS", 5):
            self.assertEqual(cs.rename_chat(root, chat, "После падения")["title"], "После падения")

    def test_a_workspace_can_be_read_and_copied_while_a_writer_holds_the_lock(self):
        root, workspace_id, chat = self.workspace()
        cs.append_raw_message(root, chat, "user", "x")
        held = self.base / "held"
        holder = self.spawn(self.HOLD, root, held, 30)
        self.wait_for(held)
        copy = self.base / "copy"
        shutil.copytree(root, copy)  # every file, the lock file included, stays readable
        self.assertEqual((root / ".ultra" / "locks" / "writer.lock").read_bytes(), b"")
        self.assertEqual(cs.read_chat_history_bounded(copy, chat)["workspace_id"], workspace_id)
        self.assertEqual(cs.commit_raw_message(copy, chat, mid(3), "user", "в копии")["created"], True,
                         "the copy has its own lock, free while the original is held")
        holder.kill()
        holder.communicate(timeout=30)

    def test_a_writer_waits_for_a_short_holder_and_then_succeeds(self):
        root, _, chat = self.workspace()
        held = self.base / "held"
        holder = self.spawn(self.HOLD, root, held, 0.6)
        self.wait_for(held)
        started = time.monotonic()
        cs.commit_raw_message(root, chat, mid(1), "user", "после ожидания")
        self.assertGreaterEqual(time.monotonic() - started, 0.2, "the writer did not wait for the holder")
        self.finish(holder)

    def test_nested_calls_reenter_and_other_threads_wait(self):
        root, _, chat = self.workspace()
        raw = cs.commit_raw_message(root, chat, mid(1), "user", "x")
        started = time.monotonic()
        variant = cs.create_message_context_variant(root, chat, raw["message_id"], "кратко", source="manual_edit")
        self.assertLess(time.monotonic() - started, 5, "a nested writer must not wait for its own lock")
        self.assertEqual(cs.get_message_context_state(root, chat, mid(1))["active_variant_id"], variant["context_variant_id"])
        anchor = cs._write_anchor(root)
        entered, results = threading.Event(), []
        with cs._workspace_writer_lock(anchor):
            with cs._workspace_writer_lock(anchor):  # reentrant in the same thread
                pass

            def other():
                entered.set()
                results.append(cs.commit_raw_message(root, chat, mid(2), "user", "из потока")["created"])
            thread = threading.Thread(target=other)
            thread.start()
            entered.wait(5)
            time.sleep(0.3)
            self.assertEqual(results, [], "another thread wrote while the lock was held")
        thread.join(15)
        self.assertEqual(results, [True])
        self.assertEqual(cs._held_writer_locks(), {})

    def test_the_lock_folder_is_never_a_junction(self):
        root, _, chat = self.workspace()
        other, _, _ = self.workspace("other")
        locks = root / ".ultra" / "locks"
        shutil.rmtree(locks)
        self.junction(other / ".ultra" / "locks", locks)
        before = snapshot(other)
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.append_raw_message(root, chat, "user", "x")
        self.assertEqual(caught.exception.code, "unsafe_storage_link")
        self.assertEqual(snapshot(other), before)

    def test_the_lock_file_is_never_a_symlink_when_the_platform_allows_creating_one(self):
        root, _, chat = self.workspace()
        other, _, _ = self.workspace("other")
        lock = root / ".ultra" / "locks" / "writer.lock"
        lock.unlink()
        try:
            os.symlink(other / ".ultra" / "locks" / "writer.lock", lock)
        except OSError:
            self.skipTest("symlink creation needs a privilege this host does not grant (NOT RUN, junctions covered)")
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.append_raw_message(root, chat, "user", "x")
        self.assertEqual(caught.exception.code, "unsafe_storage_link")


class ConcurrencyTests(Base):
    GO = ("ready, go = Path(sys.argv[3]), Path(sys.argv[4])\nready.write_text('1')\n"
          "while not go.exists():\n    time.sleep(0.002)\n")

    def start_together(self, code: str, count: int, *args) -> list[subprocess.Popen]:
        go = self.base / "go"
        children = []
        for n in range(count):
            ready = self.base / f"ready{n}"
            children.append(self.spawn(self.GO + code, args[0], ready, go, n, *args[1:]))
        for n in range(count):
            self.wait_for(self.base / f"ready{n}")
        go.write_text("1")
        return children

    def test_two_processes_write_raw_create_and_rename_without_losing_anything(self):
        root, _, chat = self.workspace()
        code = ("root, n = sys.argv[2], int(sys.argv[5])\nmade = []\n"
                "for k in range(25):\n"
                "    cs.append_raw_message(root, sys.argv[6], 'user', 'p%d-%d' % (n, k))\n"
                "    if k % 5 == 0:\n        made.append(cs.create_chat(root)['chat_id'])\n"
                "    if k % 3 == 0:\n        cs.rename_chat(root, sys.argv[6], 'p%d-%d' % (n, k))\n"
                "print(json.dumps(made))\n")
        children = self.start_together(code, 2, root, chat)
        made = [json.loads(self.finish(child)) for child in children]
        stored = self.messages(root, chat)
        self.assertEqual(len(stored), 50, "lost RAW")
        self.assertEqual(sorted(m["raw_seq"] for m in stored.values()), list(range(1, 51)))
        self.assertEqual(self.card(root, chat)["raw_seq_reserved"], 50)
        self.assertEqual(sorted(m["original_text"] for m in stored.values()),
                         sorted(f"p{n}-{k}" for n in range(2) for k in range(25)))
        self.assertTrue(all(name == m["message_id"] + ".json" for name, m in stored.items()))
        titles = [self.card(root, c)["title"] for group in made for c in group]
        self.assertEqual(len(titles), 10)
        self.assertEqual(len(set(titles)), 10, "two processes chose the same default title: the listing was not locked")
        self.assertIn(self.card(root, chat)["title"], {"p0-24", "p1-24"})
        self.assertEqual(self.leftovers(root), [])
        self.assertFalse((root / ".ultra" / "chat_staging").exists())

    def test_publication_trace_matches_both_readers_across_processes(self):
        root, _, chat = self.workspace()
        trace = self.base / "trace"
        code = """
root, ch, trace = sys.argv[2], sys.argv[6], Path(sys.argv[7])
publish = cs._publish_new_file
def record(anchor, parts, data):
    publish(anchor, parts, data)
    with trace.open('a', encoding='utf-8') as f:
        print(json.loads(data)['message_id'], file=f)
cs._publish_new_file = record
cs._utc_now_iso = lambda: '2026-01-01T00:00:00+00:00'
for k in range(5, 0, -1):
    cs.commit_raw_message(root, ch, 'msg_' + format(int(sys.argv[5])*10+k, '032x'), 'user', str(k))
"""
        for child in self.start_together(code, 3, root, chat, trace):
            self.finish(child)
        published = trace.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(set(published)), 15)
        self.assertEqual([m["message_id"] for m in cs.read_chat_history_bounded(root, chat)["messages"]], published)
        rows = cs.load_chat_messages(root, chat)
        self.assertEqual([m["message_id"] for m in rows], published)
        self.assertEqual([m["raw_seq"] for m in rows], list(range(1, 16)))

    def test_processes_that_initialise_one_folder_share_one_identity(self):
        root = self.base / "fresh"
        root.mkdir()
        code = "print(cs.ensure_workspace_storage(sys.argv[2])['workspace_id'])\n"
        children = self.start_together(code, 4, root)
        ids = {self.finish(child).strip() for child in children}
        on_disk = json.loads((root / ".ultra" / "workspace.json").read_text(encoding="utf-8"))["workspace_id"]
        self.assertEqual(ids, {on_disk}, "a process returned an identity that is not the stored one")
        self.assertEqual(self.leftovers(root), [])

    def test_two_processes_commit_one_message_id(self):
        root, _, chat = self.workspace()
        for label, texts in (("same", ("одно", "одно")), ("different", ("первый", "второй"))):
            with self.subTest(content=label):
                message_id = mid(len(label))
                code = ("try:\n    r = cs.commit_raw_message(sys.argv[2], sys.argv[6], sys.argv[7], 'user', sys.argv[8 + int(sys.argv[5])])\n"
                        "    print(json.dumps({'created': r['created'], 'text': r['original_text']}))\n"
                        "except cs.StorageWriteError as e:\n    print(json.dumps({'conflict': e.code}))\n")
                for leftover in self.base.glob("ready*"):
                    leftover.unlink()
                (self.base / "go").unlink(missing_ok=True)
                children = self.start_together(code, 2, root, chat, message_id, *texts)
                outcomes = [json.loads(self.finish(child)) for child in children]
                stored = self.messages(root, chat)[f"{message_id}.json"]["original_text"]
                if label == "same":
                    self.assertEqual(sorted(o["created"] for o in outcomes), [False, True])
                else:
                    winners = [o for o in outcomes if "created" in o]
                    self.assertEqual((len(winners), [o.get("conflict") for o in outcomes if "conflict" in o]),
                                     (1, ["message_id_conflict"]))
                    self.assertEqual(stored, winners[0]["text"])

    def test_two_renames_from_the_same_seen_title_never_lose_one_silently(self):
        root, _, chat = self.workspace()
        code = ("try:\n    cs.rename_chat(sys.argv[2], sys.argv[6], 'from-%s' % sys.argv[5], expected_title='Диалог')\n"
                "    print('ok')\nexcept cs.StorageWriteError as e:\n    print(e.code)\n")
        children = self.start_together(code, 2, root, chat)
        outcomes = sorted(self.finish(child).strip() for child in children)
        self.assertEqual(outcomes, ["ok", "title_changed"])
        self.assertIn(self.card(root, chat)["title"], {"from-0", "from-1"})

    def test_ensure_chat_from_two_processes_makes_one_chat(self):
        root = self.base / "w"
        root.mkdir()
        cs.ensure_workspace_storage(root)
        code = "print(cs.ensure_chat(sys.argv[2])['chat_id'])\n"
        children = self.start_together(code, 2, root)
        ids = {self.finish(child).strip() for child in children}
        self.assertEqual(len(ids), 1)
        self.assertEqual(len(list((root / ".ultra" / "chats").iterdir())), 1)


class CrashTests(Base):
    # A child dies (os._exit) at one step of a publication; a fresh process then repeats the operation.
    DIE_AT = ("real = getattr(os, sys.argv[3])\n"
              "def die(*a, **k):\n"
              "    if sys.argv[4] == 'after':\n        real(*a, **k)\n"
              "    os._exit(17)\n"
              "setattr(os, sys.argv[3], die)\n")

    def crash(self, code: str, root: Path, function: str, when: str, *args) -> None:
        child = self.spawn(self.DIE_AT + code, root, function, when, *args)
        child.communicate(timeout=120)
        self.assertEqual(child.returncode, 17, "the child did not die at the intended step")

    def test_crash_before_and_after_raw_publication_then_restart(self):
        root, _, chat = self.workspace()
        publish = "rename" if os.name == "nt" else "link"
        commit = "cs.commit_raw_message(sys.argv[2], sys.argv[5], sys.argv[6], 'user', 'после сбоя')\n"
        self.crash(commit, root, publish, "before", chat, mid(1))
        self.assertEqual(self.messages(root, chat), {}, "a half publication is visible")
        self.assertEqual(len(self.leftovers(root)), 1, "the hidden temporary file of the dead writer")
        self.assertEqual(cs.read_chat_history_bounded(root, chat)["messages"], [])
        self.assertEqual(cs.load_chat_messages(root, chat), [])
        self.assertTrue(cs.commit_raw_message(root, chat, mid(1), "user", "после сбоя")["created"])
        self.crash(commit, root, publish, "after", chat, mid(2))
        self.assertIn(f"{mid(2)}.json", self.messages(root, chat), "published before the crash")
        again = cs.commit_raw_message(root, chat, mid(2), "user", "после сбоя")
        self.assertFalse(again["created"], "the repeat after a restart must not write a second RAW")
        with self.assertRaises(cs.StorageWriteError):
            cs.commit_raw_message(root, chat, mid(2), "user", "иначе")
        self.assertEqual(len(self.messages(root, chat)), 2)
        self.assertEqual([m["text"] for m in cs.read_chat_history_bounded(root, chat)["messages"]], ["после сбоя"] * 2)

    def test_crash_while_a_chat_is_published_leaves_no_visible_half_chat(self):
        root, workspace_id, chat = self.workspace()
        create = "cs.create_chat(sys.argv[2], 'Новый', expected_workspace_id=sys.argv[5])\n"
        self.crash(create, root, "rename", "before", workspace_id)
        self.assertEqual([c["chat_id"] for c in cs.list_existing_chats(root)], [chat])
        self.assertEqual([c["chat_id"] for c in cs.list_chats_bounded(root)["chats"]], [chat])
        staged = list((root / ".ultra" / "chat_staging").iterdir())
        self.assertEqual(len(staged), 1, "the dead writer's staging stays outside the chat list")
        self.assertEqual(cs.create_chat(root, "Новый", expected_workspace_id=workspace_id)["title"], "Новый")
        self.assertEqual(len(cs.list_chats_bounded(root)["chats"]), 2)
        self.crash(create, root, "rename", "after", workspace_id)
        self.assertEqual(sorted(c["title"] for c in cs.list_chats_bounded(root)["chats"]), ["Диалог", "Новый", "Новый"])

    def test_crash_before_and_after_the_metadata_replacement(self):
        root, _, chat = self.workspace()
        rename = "cs.rename_chat(sys.argv[2], sys.argv[5], sys.argv[6])\n"
        self.crash(rename, root, "replace", "before", chat, "Не сохранено")
        self.assertEqual(self.card(root, chat)["title"], "Диалог", "the old card is intact")
        self.assertEqual(len(self.leftovers(root)), 1)
        self.crash(rename, root, "replace", "after", chat, "Сохранено")
        self.assertEqual(self.card(root, chat)["title"], "Сохранено")
        self.assertEqual(cs.rename_chat(root, chat, "Сохранено", expected_title="Диалог")["title"], "Сохранено",
                         "the repeat after a restart is a no-op")

    def test_replacement_blocked_by_an_open_reader_is_retried_then_refused_visibly(self):
        if os.name != "nt":
            self.skipTest("Windows sharing semantics (stage 0, P11/P12)")
        root, _, chat = self.workspace()
        card = root / ".ultra" / "chats" / chat / "metadata.json"
        handle = open(card, "rb")  # a reader that keeps the file open, as stage 0 measured
        timer = threading.Timer(0.25, handle.close)
        timer.start()
        self.assertEqual(cs.rename_chat(root, chat, "После читателя")["title"], "После читателя")
        timer.join()
        raw = card.read_bytes()
        with open(card, "rb"):
            with patch.object(cs, "_REPLACE_RETRY_DELAYS", (0.01, 0.01)):
                with self.assertRaises(PermissionError):
                    cs.rename_chat(root, chat, "Не пройдёт")
        self.assertEqual(card.read_bytes(), raw)
        self.assertEqual(self.leftovers(root), [])

    def test_a_chat_folder_that_cannot_move_yet_is_retried_then_refused_without_leftovers(self):
        root, workspace_id, _ = self.workspace()
        real = os.rename
        refusals = []

        def busy(source, target, limit):
            if Path(target).parent.name == "chats" and len(refusals) < limit:
                refusals.append(1)
                raise PermissionError(13, "a file in the folder is open")
            return real(source, target)
        with patch.object(cs.os, "rename", side_effect=lambda s, t: busy(s, t, 2)):
            made = cs.create_chat(root, "После повтора", expected_workspace_id=workspace_id)
        self.assertEqual((len(refusals), self.card(root, made["chat_id"])["title"]), (2, "После повтора"))
        refusals.clear()
        before = {c["chat_id"] for c in cs.list_chats_bounded(root)["chats"]}
        with patch.object(cs, "_REPLACE_RETRY_DELAYS", (0.01, 0.01)), \
                patch.object(cs.os, "rename", side_effect=lambda s, t: busy(s, t, 99)):
            with self.assertRaises(PermissionError):
                cs.create_chat(root, "Не выйдет", expected_workspace_id=workspace_id)
        self.assertEqual(len(refusals), 3)
        self.assertEqual({c["chat_id"] for c in cs.list_chats_bounded(root)["chats"]}, before)
        self.assertFalse((root / ".ultra" / "chat_staging").exists(), "the staging of the refused chat is removed")

    def test_write_failures_leave_no_record_and_no_temporary_file(self):
        root, _, chat = self.workspace()

        def full_disk(*_args):
            raise OSError(28, "No space left on device")
        with patch.object(cs.os, "write", side_effect=full_disk):
            with self.assertRaises(OSError):
                cs.commit_raw_message(root, chat, mid(1), "user", "x")
        with patch.object(cs.os, "fsync", side_effect=OSError(5, "I/O error")):
            with self.assertRaises(OSError):
                cs.rename_chat(root, chat, "x")
        self.assertEqual((self.messages(root, chat), self.leftovers(root), self.card(root, chat)["title"]), ({}, [], "Диалог"))
        self.assertTrue(cs.commit_raw_message(root, chat, mid(1), "user", "x")["created"])

    def test_a_record_published_by_a_writer_outside_the_lock_is_never_overwritten(self):
        root, workspace_id, chat = self.workspace()
        target = root / ".ultra" / "chats" / chat / "messages" / f"{mid(1)}.json"
        real = cs._read_existing_raw
        calls = []

        def racing_writer(writer, parts):
            calls.append(1)
            if len(calls) == 1:  # the name is free at the check, then a lockless old writer takes it
                target.write_text(json.dumps({"schema_version": 1, "workspace_id": workspace_id, "chat_id": chat,
                                              "message_id": mid(1), "role": "user", "created_at": "2026-01-01T00:00:00+00:00",
                                              "original_text": "чужой"}), encoding="utf-8")
                return None
            return real(writer, parts)
        with patch.object(cs, "_read_existing_raw", side_effect=racing_writer):
            with self.assertRaises(cs.StorageWriteError) as caught:
                cs.commit_raw_message(root, chat, mid(1), "user", "мой")
        self.assertEqual(caught.exception.code, "message_id_conflict")
        self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["original_text"], "чужой")
        self.assertEqual(self.leftovers(root), [])


class PathSafetyTests(Base):
    def test_links_in_the_written_path_are_refused_and_the_target_stays_untouched(self):
        other, _, other_chat = self.workspace("other")
        cs.append_raw_message(other, other_chat, "user", "ЧУЖОЕ")
        writers_of = {"chats": ("commit", "append", "rename", "create", "variant"), "chat": ("commit", "append", "rename", "variant"),
                      "messages": ("commit", "append"), "ultra": ("commit", "append", "rename", "create", "variant")}
        for case, affected in writers_of.items():
            with self.subTest(link=case):
                root = self.base / f"w_{case}"
                root.mkdir()
                workspace_id = cs.ensure_workspace_storage(root)["workspace_id"]
                chat = cs.create_chat(root, "Свой")["chat_id"]
                if case == "chats":
                    shutil.rmtree(root / ".ultra" / "chats")
                    self.junction(other / ".ultra" / "chats", root / ".ultra" / "chats")
                    chat = other_chat
                elif case == "chat":
                    shutil.rmtree(root / ".ultra" / "chats" / chat)
                    chat = other_chat
                    self.junction(other / ".ultra" / "chats" / other_chat, root / ".ultra" / "chats" / chat)
                elif case == "messages":
                    shutil.rmtree(root / ".ultra" / "chats" / chat / "messages")
                    self.junction(other / ".ultra" / "chats" / other_chat / "messages", root / ".ultra" / "chats" / chat / "messages")
                else:
                    shutil.rmtree(root / ".ultra")
                    self.junction(other / ".ultra", root / ".ultra")
                    chat = other_chat
                before = snapshot(other)
                for name, call in (("commit", lambda: cs.commit_raw_message(root, chat, mid(1), "user", "x")),
                                   ("append", lambda: cs.append_raw_message(root, chat, "user", "x")),
                                   ("rename", lambda: cs.rename_chat(root, chat, "x")),
                                   ("create", lambda: cs.create_chat(root, "x", expected_workspace_id=workspace_id)),
                                   ("variant", lambda: cs.restore_message_raw(root, chat, mid(1)))):
                    if name not in affected:
                        continue
                    with self.subTest(link=case, writer=name):
                        with self.assertRaises(Exception) as caught:
                            call()
                        self.assertIn(getattr(caught.exception, "code", None),
                                      {"unsafe_storage_link", "workspace_identity_changed", "foreign_identity"}, repr(caught.exception))
                self.assertEqual(snapshot(other), before, "a write reached the other Workspace")

    def test_a_directory_swapped_after_its_check_is_refused_before_publication(self):
        other, _, other_chat = self.workspace("other")
        root, _, chat = self.workspace()
        messages = root / ".ultra" / "chats" / chat / "messages"
        real = cs._read_existing_raw
        before = snapshot(other)

        def swap(writer, parts):
            os.rmdir(messages)
            self.junction(other / ".ultra" / "chats" / other_chat / "messages", messages)
            return real(writer, parts)
        with patch.object(cs, "_read_existing_raw", side_effect=swap):
            with self.assertRaises(cs.StorageWriteError) as caught:
                cs.commit_raw_message(root, chat, mid(1), "user", "x")
        self.assertEqual(caught.exception.code, "unsafe_storage_link")
        self.assertEqual(snapshot(other), before, "nothing was published into the other Workspace")
        # A swap in the remaining window (after the temporary file is checked, before its rename) is still only
        # detected afterwards by the read-back; the stage 0 contract does not promise defence against another
        # program of the same user (section 9). Simulated here by swapping right before the rename:
        os.rmdir(messages)
        self.junctions.remove(messages)
        messages.mkdir()
        real_rename = os.rename

        def late_swap(source, target):
            if str(target).endswith(f"{mid(2)}.json"):
                shutil.move(str(source), str(other / ".ultra" / "chats" / other_chat / "messages" / Path(source).name))
                os.rmdir(messages)
                self.junction(other / ".ultra" / "chats" / other_chat / "messages", messages)
            return real_rename(source, target)
        if os.name == "nt":
            with patch.object(cs.os, "rename", side_effect=late_swap):
                with self.assertRaises(cs.StorageWriteError) as caught:
                    cs.commit_raw_message(root, chat, mid(2), "user", "x")
            self.assertEqual(caught.exception.code, "unsafe_storage_link", "the read-back must catch the late swap")


class PortabilityTests(Base):
    def test_a_copied_or_moved_workspace_keeps_identity_ids_and_history_and_writes_only_to_itself(self):
        root, workspace_id, chat = self.workspace()
        cs.commit_raw_message(root, chat, mid(1), "user", "до копии")
        cs.append_raw_message(root, chat, "assistant", "ответ")
        original = cs.read_chat_history_bounded(root, chat)
        copy = self.base / "copy" / "nested"
        shutil.copytree(root, copy)
        moved = self.base / "moved"
        shutil.copytree(root, self.base / "to_move")
        os.rename(self.base / "to_move", moved)
        for label, place in (("copy", copy), ("move", moved)):
            with self.subTest(place=label):
                history = cs.read_chat_history_bounded(place, chat)
                self.assertEqual((history["workspace_id"], history["chat"], history["messages"]),
                                 (workspace_id, original["chat"], original["messages"]))
                self.assertEqual([m["message_id"] for m in cs.load_chat_messages(place, chat)],
                                 [m["message_id"] for m in original["messages"]])
                self.assertEqual(cs.probe_existing_workspace(place, workspace_id)["status"], "ok")
        before = snapshot(root)
        anchor = cs._write_anchor(root)
        with cs._workspace_writer_lock(anchor):  # the original is locked: the copy has its own lock file
            box = []
            thread = threading.Thread(target=lambda: box.append(cs.commit_raw_message(copy, chat, mid(2), "user", "в копии")))
            thread.start()
            thread.join(15)
        self.assertEqual(box[0]["created"], True)
        self.assertFalse(box[0]["path"].startswith(str(root) + os.sep))
        cs.rename_chat(moved, chat, "Перемещён")
        self.assertEqual(snapshot(root), before, "a write to a copy changed the original")
        self.assertEqual(self.card(copy, chat)["title"], "Диалог")
        self.assertEqual(self.card(moved, chat)["title"], "Перемещён")



def tree(base: Path) -> dict[str, tuple]:
    """Independent oracle of a folder: every entry with kind, lstat mtime (folders included, so even a file created
    and removed again is seen), size and SHA-256; never descends into links or junctions."""
    result: dict[str, tuple] = {".": ("dir", os.lstat(base).st_mtime_ns)}
    stack = [base]
    while stack:
        folder = stack.pop()
        with os.scandir(folder) as entries:
            for entry in entries:
                st = os.lstat(entry.path)
                rel = Path(entry.path).relative_to(base).as_posix()
                if cs._is_link_or_reparse(st):
                    result[rel] = ("link", st.st_mtime_ns)
                elif entry.is_dir(follow_symlinks=False):
                    result[rel] = ("dir", st.st_mtime_ns)
                    stack.append(Path(entry.path))
                else:
                    result[rel] = ("file", st.st_size, st.st_mtime_ns, hashlib.sha256(Path(entry.path).read_bytes()).hexdigest())
    return result


class MessageContextPathTests(Base):
    """FOLLOWUP-WUA-S2-CONTEXT-PATH-001 / F-01: the message-context writers never write through a link.

    A synthetic Workspace gets one RAW with one Context Variant; then one level of
    .ultra/chats/<chat>/message_context/<message_id>/variants is moved out of the Workspace into a synthetic outside
    folder and replaced by a Windows junction to it. Every writer must refuse with unsafe_storage_link, and the
    outside folder must keep every name, time and byte (oracle: tree())."""

    def fixture(self):
        root, _, chat = self.workspace()
        cs.commit_raw_message(root, chat, mid(1), "user", "исходный текст")
        variant = cs.create_message_context_variant(root, chat, mid(1), "сжатый вариант", source="manual_edit")
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "keep.txt").write_text("чужие данные", encoding="utf-8")
        return root, chat, variant["context_variant_id"], outside

    def context(self, root: Path, chat: str) -> Path:
        return root / ".ultra" / "chats" / chat / "message_context"

    def relink(self, real: Path, target: Path) -> None:
        """Move a real folder of the fixture out of the Workspace and leave a junction to it in its place."""
        shutil.move(str(real), str(target))
        self.junction(target, real)

    def writers(self, root, chat, variant):
        return {"create": lambda: cs.create_message_context_variant(root, chat, mid(1), "новый вариант", source="manual_edit"),
                "create without activation": lambda: cs.create_message_context_variant(root, chat, mid(1), "ещё", source="manual_edit",
                                                                                        activate=False),
                "activate": lambda: cs.activate_message_context_variant(root, chat, mid(1), variant),
                "restore": lambda: cs.restore_message_raw(root, chat, mid(1))}

    def assert_refused_everywhere(self, root, chat, variant, outside, *, code="unsafe_storage_link"):
        for name, call in self.writers(root, chat, variant).items():
            with self.subTest(writer=name):
                outside_before, inside_before = tree(outside), without_lock(snapshot(root))
                with self.assertRaises(cs.StorageWriteError) as caught:
                    call()
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(tree(outside), outside_before, "the outside folder changed")
                self.assertEqual(without_lock(snapshot(root)), inside_before, "the Workspace changed")

    def test_a_junction_at_message_context_is_refused_by_every_writer(self):
        root, chat, variant, outside = self.fixture()
        self.relink(self.context(root, chat), outside / "message_context")
        self.assert_refused_everywhere(root, chat, variant, outside)

    def test_a_junction_at_the_message_folder_is_refused_by_every_writer(self):
        root, chat, variant, outside = self.fixture()
        self.relink(self.context(root, chat) / mid(1), outside / "message")
        self.assert_refused_everywhere(root, chat, variant, outside)

    def test_a_junction_at_variants_is_refused_by_every_writer(self):
        root, chat, variant, outside = self.fixture()
        self.relink(self.context(root, chat) / mid(1) / "variants", outside / "variants")
        self.assert_refused_everywhere(root, chat, variant, outside)

    def test_a_junction_at_message_context_of_a_message_without_context_yet(self):
        root, chat, _, outside = self.fixture()
        cs.commit_raw_message(root, chat, mid(2), "assistant", "второе сообщение")
        (outside / "empty").mkdir()
        self.junction(outside / "empty", self.context(root, chat) / mid(2))
        before = tree(outside)
        for name, call in (("create", lambda: cs.create_message_context_variant(root, chat, mid(2), "x", source="manual_edit")),
                           ("restore", lambda: cs.restore_message_raw(root, chat, mid(2)))):
            with self.subTest(writer=name):
                with self.assertRaises(cs.StorageWriteError) as caught:
                    call()
                self.assertEqual(caught.exception.code, "unsafe_storage_link")
                self.assertEqual(tree(outside), before)

    def test_directory_symlinks_are_refused_when_the_platform_allows_creating_them(self):
        root, chat, variant, outside = self.fixture()
        target = outside / "variants"
        variants = self.context(root, chat) / mid(1) / "variants"
        shutil.move(str(variants), str(target))
        try:
            os.symlink(target, variants, target_is_directory=True)
        except OSError:
            shutil.move(str(target), str(variants))
            self.skipTest("symlink creation needs a privilege this host does not grant (NOT RUN, junctions covered)")
        self.junctions.append(variants)
        self.assert_refused_everywhere(root, chat, variant, outside)

    def test_a_state_file_that_is_a_folder_is_never_written_through(self):
        root, chat, variant, outside = self.fixture()
        state = self.context(root, chat) / mid(1) / "state.json"
        state.unlink()
        state.mkdir()
        before = without_lock(snapshot(root))
        for name, call in self.writers(root, chat, variant).items():
            with self.subTest(state="folder", writer=name):
                with self.assertRaises((cs.StorageWriteError, RuntimeError)):
                    call()
                self.assertEqual(without_lock(snapshot(root)), before)
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.restore_message_raw(root, chat, mid(1))
        self.assertEqual(caught.exception.code, "context_state_damaged")

    def test_a_state_file_symlink_is_refused_when_the_platform_allows_creating_one(self):
        root, chat, variant, outside = self.fixture()
        state = self.context(root, chat) / mid(1) / "state.json"
        state.unlink()
        (outside / "state.json").write_text("{}", encoding="utf-8")
        try:
            os.symlink(outside / "state.json", state)
        except OSError:
            self.skipTest("symlink creation needs a privilege this host does not grant (NOT RUN, folder case covered)")
        before = tree(outside)
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.restore_message_raw(root, chat, mid(1))
        self.assertEqual((caught.exception.code, tree(outside)), ("unsafe_storage_link", before))

    def test_a_link_made_after_the_first_check_is_still_refused_before_any_write(self):
        root, chat, variant, outside = self.fixture()
        real_load = cs.load_raw_message
        for name, call in self.writers(root, chat, variant).items():
            with self.subTest(writer=name):
                context = self.context(root, chat)
                target = outside / f"moved_{len(list(outside.iterdir()))}"
                swapped = []

                def swap_then_load(*args, **kwargs):
                    if not swapped:  # the folder becomes a junction after the writer's first look
                        self.relink(context, target)
                        swapped.append(tree(target))
                    return real_load(*args, **kwargs)
                with patch.object(cs, "load_raw_message", side_effect=swap_then_load):
                    with self.assertRaises(cs.StorageWriteError) as caught:
                        call()
                self.assertEqual(len(swapped), 1, "the swap did not happen inside the writer")
                self.assertEqual(caught.exception.code, "unsafe_storage_link")
                self.assertEqual(tree(target), swapped[0], "the folder moved outside changed")
                # put the real folder back for the next writer (outside stays as the oracle saw it)
                os.rmdir(context)
                self.junctions.remove(context)
                shutil.move(str(target), str(context))
        self.assertEqual(sorted(p.name for p in outside.iterdir()), ["keep.txt"])

    def test_a_chat_folder_swapped_after_the_first_check_gets_nothing_created_inside(self):
        root, _, chat = self.workspace()
        cs.commit_raw_message(root, chat, mid(1), "user", "без контекста")  # no message_context folder yet
        outside = self.base / "outside"
        outside.mkdir()
        chat_dir = root / ".ultra" / "chats" / chat
        real_load = cs.load_raw_message
        for name, call in (("create", lambda: cs.create_message_context_variant(root, chat, mid(1), "x", source="manual_edit")),
                           ("restore", lambda: cs.restore_message_raw(root, chat, mid(1)))):
            with self.subTest(writer=name):
                target = outside / f"chat_{name}"
                seen = []

                def swap_then_load(*args, **kwargs):
                    if not seen:  # the whole chat folder becomes a junction after the writer's first look
                        self.relink(chat_dir, target)
                        seen.append(tree(target))
                    return real_load(*args, **kwargs)
                with patch.object(cs, "load_raw_message", side_effect=swap_then_load):
                    with self.assertRaises(cs.StorageWriteError) as caught:
                        call()
                self.assertEqual(len(seen), 1, "the swap did not happen inside the writer")
                self.assertEqual(caught.exception.code, "unsafe_storage_link")
                self.assertEqual(tree(target), seen[0], "a folder was created inside the swapped chat")
                os.rmdir(chat_dir)
                self.junctions.remove(chat_dir)
                shutil.move(str(target), str(chat_dir))
        self.assertFalse((chat_dir / "message_context").exists())

    def test_an_internal_context_writer_outside_the_workspace_lock_refuses(self):
        root, chat, variant, _ = self.fixture()
        before = without_lock(snapshot(root))
        for name, call in (("restore", lambda: cs._restore_message_raw(root, chat, mid(1))),
                           ("activate", lambda: cs._activate_message_context_variant(root, chat, mid(1), variant)),
                           ("create", lambda: cs._create_message_context_variant(root, chat, mid(1), "x", source="manual_edit",
                                                                                 activate=False))):
            with self.subTest(writer=name):
                with self.assertRaisesRegex(RuntimeError, "вне блокировки"):
                    call()
        self.assertEqual(without_lock(snapshot(root)), before)

    def test_ordinary_folders_keep_working_and_old_data_stays_byte_identical(self):
        root, workspace_id, chat = self.workspace()
        raw = cs.commit_raw_message(root, chat, mid(1), "assistant", "ответ")
        raw_path = Path(raw["path"])
        fixed = {p: p.read_bytes() for p in (raw_path, root / ".ultra" / "workspace.json",
                                             root / ".ultra" / "chats" / chat / "metadata.json")}
        context = self.context(root, chat)
        self.assertFalse(context.exists())
        first = cs.create_message_context_variant(root, chat, mid(1), "первый", source="manual_edit", activate=False)
        self.assertEqual(cs.get_message_context_state(root, chat, mid(1))["active_representation"], "raw")
        first_path = context / mid(1) / "variants" / f"{first['context_variant_id']}.json"
        stored = json.loads(first_path.read_bytes())
        self.assertEqual(first_path.read_bytes(), (json.dumps(stored, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        self.assertEqual({k: v for k, v in first.items() if k != "path"}, stored)
        self.assertEqual(Path(first["path"]), first_path)
        state = cs.activate_message_context_variant(root, chat, mid(1), first["context_variant_id"])
        state_path = context / mid(1) / "state.json"
        self.assertEqual(json.loads(state_path.read_bytes()), state)
        second = cs.create_message_context_variant(root, chat, mid(1), "второй", source="manual_edit",
                                                   parent_variant_id=first["context_variant_id"])
        variants_before = {p.name: p.read_bytes() for p in (context / mid(1) / "variants").iterdir()}
        self.assertEqual(len(variants_before), 2)
        restored = cs.restore_message_raw(root, chat, mid(1))
        self.assertEqual((restored["active_representation"], restored["active_variant_id"]), ("raw", None))
        self.assertEqual({p.name: p.read_bytes() for p in (context / mid(1) / "variants").iterdir()}, variants_before,
                         "a restore must keep every Context Variant")
        cs.activate_message_context_variant(root, chat, mid(1), second["context_variant_id"])
        self.assertEqual(cs.get_message_working_representation(root, chat, mid(1))["text"], "второй")
        self.assertEqual({p: p.read_bytes() for p in fixed}, fixed, "RAW, workspace.json and the chat card are untouched")
        self.assertEqual((cs.read_workspace_identity_bounded(root)["workspace_id"], self.card(root, chat)["chat_id"],
                          json.loads(raw_path.read_bytes())["message_id"]), (workspace_id, chat, mid(1)))
        self.assertEqual(self.leftovers(root), [])

    def test_damaged_or_newer_state_is_handled_explicitly(self):
        root, chat, variant, _ = self.fixture()
        state = self.context(root, chat) / mid(1) / "state.json"
        good = json.loads(state.read_bytes())
        variants = self.context(root, chat) / mid(1) / "variants"
        kept = {p.name: p.read_bytes() for p in variants.iterdir()}
        state.write_text(json.dumps({**good, "schema_version": 2}), encoding="utf-8")
        newer = state.read_bytes()
        before = without_lock(snapshot(root))
        for name, call in self.writers(root, chat, variant).items():
            with self.subTest(newer=name):
                with self.assertRaises((cs.StorageWriteError, RuntimeError)):
                    call()
                self.assertEqual(without_lock(snapshot(root)), before, "a newer state is never overwritten")
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.restore_message_raw(root, chat, mid(1))
        self.assertEqual((caught.exception.code, state.read_bytes()), ("unsupported_version", newer))
        for label, payload in (("broken json", b"{"), ("array", b"[]"), ("other message", json.dumps({**good, "message_id": mid(9)}).encode()),
                               ("unknown representation", json.dumps({**good, "active_representation": "x"}).encode())):
            with self.subTest(damaged=label):
                state.write_bytes(payload)
                for name in ("create", "activate"):
                    before = without_lock(snapshot(root))
                    with self.assertRaises(RuntimeError):
                        self.writers(root, chat, variant)[name]()
                    self.assertEqual(without_lock(snapshot(root)), before)
                repaired = cs.restore_message_raw(root, chat, mid(1))  # the explicit user repair of a damaged pointer
                self.assertEqual((repaired["active_representation"], json.loads(state.read_bytes())), ("raw", repaired))
                self.assertEqual({p.name: p.read_bytes() for p in variants.iterdir()}, kept, "variants survive a repair")


class MessageContextLockTests(Base):
    def test_context_writers_wait_for_another_process_and_refuse_visibly(self):
        root, _, chat = self.workspace()
        cs.commit_raw_message(root, chat, mid(1), "user", "x")
        variant = cs.create_message_context_variant(root, chat, mid(1), "сжато", source="manual_edit")["context_variant_id"]
        held = self.base / "held"
        holder = self.spawn(LockTests.HOLD, root, held, 30)
        self.wait_for(held)
        before = without_lock(snapshot(root))
        with patch.object(cs, "WRITER_LOCK_TIMEOUT_SECONDS", 0.4):
            for name, call in (("create", lambda: cs.create_message_context_variant(root, chat, mid(1), "y", source="manual_edit")),
                               ("activate", lambda: cs.activate_message_context_variant(root, chat, mid(1), variant)),
                               ("restore", lambda: cs.restore_message_raw(root, chat, mid(1)))):
                with self.subTest(writer=name):
                    with self.assertRaises(cs.WorkspaceBusyError):
                        call()
        self.assertEqual(without_lock(snapshot(root)), before)
        holder.kill()
        holder.communicate(timeout=30)
        self.assertEqual(cs.restore_message_raw(root, chat, mid(1))["active_representation"], "raw")

    def test_two_processes_create_variants_and_restore_without_losing_any(self):
        root, _, chat = self.workspace()
        cs.commit_raw_message(root, chat, mid(1), "user", "общий RAW")
        code = ("root, chat, n = sys.argv[2], sys.argv[6], int(sys.argv[5])\nmade = []\n"
                "for k in range(12):\n"
                "    made.append(cs.create_message_context_variant(root, chat, sys.argv[7], 'p%d-%d' % (n, k), source='manual_edit')['context_variant_id'])\n"
                "    if k % 4 == 3:\n        cs.restore_message_raw(root, chat, sys.argv[7])\n"
                "print(json.dumps(made))\n")
        children = self._start(code, root, chat)
        made = [json.loads(self.finish(child)) for child in children]
        variants = self.context_variants(root, chat)
        self.assertEqual(sorted(variants), sorted(v for group in made for v in group), "a Context Variant was lost")
        self.assertEqual(sorted(json.loads((self.ctx(root, chat) / f"{v}.json").read_bytes())["text"] for v in variants),
                         sorted(f"p{n}-{k}" for n in range(2) for k in range(12)))
        state = cs.get_message_context_state(root, chat, mid(1))
        self.assertIn(state["active_representation"], {"raw", "summary"})
        if state["active_representation"] == "summary":
            self.assertIn(state["active_variant_id"], variants)
        self.assertEqual(self.leftovers(root), [])

    def _start(self, code, root, chat):
        go = self.base / "go"
        children = []
        for n in range(2):
            ready = self.base / f"ready{n}"
            children.append(self.spawn(ConcurrencyTests.GO + code, root, ready, go, n, chat, mid(1)))
        for n in range(2):
            self.wait_for(self.base / f"ready{n}")
        go.write_text("1")
        return children

    def ctx(self, root, chat):
        return root / ".ultra" / "chats" / chat / "message_context" / mid(1) / "variants"

    def context_variants(self, root, chat):
        return [p.name[:-5] for p in self.ctx(root, chat).iterdir() if p.name.endswith(".json")]

    def test_a_writer_that_dies_mid_publication_leaves_the_old_state_and_no_visible_half(self):
        root, _, chat = self.workspace()
        cs.commit_raw_message(root, chat, mid(1), "user", "x")
        variant = cs.create_message_context_variant(root, chat, mid(1), "сжато", source="manual_edit")["context_variant_id"]
        state = root / ".ultra" / "chats" / chat / "message_context" / mid(1) / "state.json"
        old = state.read_bytes()
        restore = "cs.restore_message_raw(sys.argv[2], sys.argv[5], sys.argv[6])\n"
        child = self.spawn(CrashTests.DIE_AT + restore, root, "replace", "before", chat, mid(1))
        child.communicate(timeout=120)
        self.assertEqual(child.returncode, 17, "the child did not die at the replacement")
        self.assertEqual(state.read_bytes(), old, "the old state is intact")
        self.assertEqual(len(self.leftovers(root)), 1, "only the hidden temporary file of the dead writer")
        self.assertEqual(cs.get_message_context_state(root, chat, mid(1))["active_variant_id"], variant)
        publish = "rename" if os.name == "nt" else "link"
        create = "cs.create_message_context_variant(sys.argv[2], sys.argv[5], sys.argv[6], 'не дошёл', source='manual_edit')\n"
        child = self.spawn(CrashTests.DIE_AT + create, root, publish, "before", chat, mid(1))
        child.communicate(timeout=120)
        self.assertEqual(child.returncode, 17, "the child did not die at the variant publication")
        variants = root / ".ultra" / "chats" / chat / "message_context" / mid(1) / "variants"
        self.assertEqual([p.name for p in variants.iterdir() if p.name.endswith(".json")], [f"{variant}.json"])
        self.assertEqual(cs.restore_message_raw(root, chat, mid(1))["active_representation"], "raw", "the restart repairs nothing by hand")
        self.assertNotEqual(state.read_bytes(), old)



class ReplaceHardeningTests(Base):
    """FOLLOWUP-WUA-S2-REPLACE-HARDEN-001: rename_workspace, save_project_context (with its revision history) and
    rename_chat publish through the verified writer - the temporary file's real location is checked before any byte
    is written, an existing revision is never overwritten, the replaced file is read back. Oracles: raw bytes, lstat,
    and tree() of a synthetic outside folder; the swap points are the same moments in the old and the new code (the
    temporary-name uuid4() right before the temporary file is opened; _replace_with_retry right before publication)."""

    def fixture(self):
        root, workspace_id, chat = self.workspace()
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "keep.txt").write_text("чужие данные", encoding="utf-8")
        return root, workspace_id, chat, outside

    def relink(self, real: Path, target: Path) -> None:
        # a plain rename: a failed shutil.move would fall back to copy-and-delete inside the Workspace
        os.rename(real, target)
        self.junction(target, real)

    def unlink_back(self, real: Path, target: Path) -> None:
        os.rmdir(real)
        self.junctions.remove(real)
        os.rename(target, real)

    @staticmethod
    def files_only(snap: dict) -> dict:
        """tree() without folder times: names, kinds, sizes, hashes (what a reader of the folder would get)."""
        return {k: v for k, v in snap.items() if v[0] != "dir"}

    def swap_at_uuid(self, call_number: int, real: Path, target: Path, seen: list):
        """uuid4 replacement that swaps ``real`` for a junction at its ``call_number``-th call (then behaves normally)."""
        original = uuid.uuid4
        calls = []

        def fake():
            calls.append(1)
            if len(calls) == call_number and not seen:
                self.relink(real, target)
                seen.append(tree(target))
            return original()
        return patch.object(cs.uuid, "uuid4", side_effect=fake)

    # 1. ordinary use
    def test_ordinary_renames_and_project_context_history_keep_every_byte_and_field(self):
        root, workspace_id, chat, _ = self.fixture()
        raw = cs.commit_raw_message(root, chat, mid(1), "user", "RAW до операций")
        raw_bytes = Path(raw["path"]).read_bytes()
        meta = root / ".ultra" / "workspace.json"
        data = json.loads(meta.read_bytes())
        data["future_field"] = {"kept": True}
        meta.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        renamed = cs.rename_workspace(root, "Новое имя")
        stored = json.loads(meta.read_bytes())
        self.assertEqual((stored, renamed), ({**data, "display_name": "Новое имя"},) * 2)
        self.assertEqual(meta.read_bytes(), (json.dumps(stored, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        context = root / ".ultra" / "project_context.md"
        template = context.read_bytes()
        first = cs.save_project_context(root, "Первый\nконтекст")
        self.assertEqual((first["changed"], context.read_bytes()), (True, "Первый\nконтекст".encode("utf-8")))
        first_revision = Path(first["previous_revision_path"])
        self.assertEqual((first_revision.parent.name, first_revision.read_bytes()), ("project_context_history", template))
        second = cs.save_project_context(root, "Второй")
        self.assertEqual(Path(second["previous_revision_path"]).read_bytes(), "Первый\nконтекст".encode("utf-8"))
        self.assertEqual(first_revision.read_bytes(), template, "an older revision is kept as it was")
        st = os.lstat(context)
        self.assertEqual(cs.save_project_context(root, "Второй"), {"changed": False, "project_context_path": str(context)})
        self.assertEqual((os.lstat(context).st_mtime_ns, len(list(first_revision.parent.iterdir()))), (st.st_mtime_ns, 2))
        context.write_bytes(b"\xef\xbb\xbfold\r\nline\r")  # an outside editor: BOM, CRLF and a lone CR
        third = cs.save_project_context(root, "Третий")
        self.assertEqual(Path(third["previous_revision_path"]).read_bytes(), b"old\nline\n",
                         "the revision keeps the old text as Path.read_text always gave it")
        card = root / ".ultra" / "chats" / chat / "metadata.json"
        card_data = json.loads(card.read_bytes())
        card_data["future_field"] = [1, 2]
        card.write_text(json.dumps(card_data, ensure_ascii=False), encoding="utf-8")
        chat_meta = cs.rename_chat(root, chat, "Переименован", expected_title="Диалог")
        self.assertEqual((json.loads(card.read_bytes()), chat_meta), ({**card_data, "title": "Переименован"},) * 2)
        self.assertEqual((Path(raw["path"]).read_bytes(), cs.read_workspace_identity_bounded(root)["workspace_id"],
                          json.loads(card.read_bytes())["chat_id"]), (raw_bytes, workspace_id, chat))
        self.assertEqual(self.leftovers(root), [])

    # 2. stale title
    def test_a_stale_title_is_refused_without_a_lost_update(self):
        root, _, chat, _ = self.fixture()
        cs.rename_chat(root, chat, "Из другого окна")
        card = root / ".ultra" / "chats" / chat / "metadata.json"
        raw, mtime = card.read_bytes(), os.lstat(card).st_mtime_ns
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.rename_chat(root, chat, "Устаревшее окно", expected_title="Диалог")
        self.assertEqual((caught.exception.code, card.read_bytes(), os.lstat(card).st_mtime_ns),
                         ("title_changed", raw, mtime))

    # 3. links that exist before the call
    def test_a_junction_at_the_history_folder_is_refused_and_nothing_is_written(self):
        root, _, _, outside = self.fixture()
        history = root / ".ultra" / "project_context_history"
        self.relink(history, outside / "history")
        context = root / ".ultra" / "project_context.md"
        before, old = tree(outside), context.read_bytes()
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.save_project_context(root, "новый")
        self.assertEqual((caught.exception.code, tree(outside), context.read_bytes()), ("unsafe_storage_link", before, old))

    def test_a_project_context_hard_linked_to_an_outside_file_is_refused(self):
        root, _, _, outside = self.fixture()
        shared = outside / "shared.md"
        shared.write_text("ЧУЖОЙ ТЕКСТ", encoding="utf-8")
        context = root / ".ultra" / "project_context.md"
        context.unlink()
        os.link(shared, context)
        history = root / ".ultra" / "project_context_history"
        before = tree(outside)
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.save_project_context(root, "новый")
        self.assertEqual(caught.exception.code, "unsafe_storage_link")
        self.assertEqual(tree(outside), before)
        self.assertEqual(list(history.iterdir()), [], "the outside text was not copied into the history")
        self.assertEqual(os.lstat(context).st_nlink, 2, "the link itself was not replaced")

    def test_a_project_context_that_is_a_folder_is_refused_explicitly(self):
        root, _, _, _ = self.fixture()
        context = root / ".ultra" / "project_context.md"
        context.unlink()
        context.mkdir()
        before = without_lock(snapshot(root))
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.save_project_context(root, "новый")
        self.assertEqual((caught.exception.code, without_lock(snapshot(root))), ("project_context_unreadable", before))

    def test_a_project_context_symlink_is_refused_when_the_platform_allows_creating_one(self):
        root, _, _, outside = self.fixture()
        context = root / ".ultra" / "project_context.md"
        context.unlink()
        try:
            os.symlink(outside / "keep.txt", context)
        except OSError:
            self.skipTest("symlink creation needs a privilege this host does not grant (NOT RUN, hard link and junction covered)")
        before = tree(outside)
        with self.assertRaises(cs.StorageWriteError) as caught:
            cs.save_project_context(root, "новый")
        self.assertEqual((caught.exception.code, tree(outside)), ("unsafe_storage_link", before))

    # 4. a folder swapped after the folder checks, before the temporary file is opened
    def test_a_chat_folder_swapped_before_the_temporary_file_gets_no_published_bytes(self):
        root, _, chat, outside = self.fixture()
        chat_dir = root / ".ultra" / "chats" / chat
        target = outside / "chat"
        seen = []
        with self.swap_at_uuid(1, chat_dir, target, seen):
            with self.assertRaises(cs.StorageWriteError) as caught:
                cs.rename_chat(root, chat, "Через подмену")
        self.assertEqual((len(seen), caught.exception.code), (1, "unsafe_storage_link"))
        self.assertEqual(self.files_only(tree(target)), self.files_only(seen[0]),
                         "no byte was published into the swapped-in folder")
        self.unlink_back(chat_dir, target)
        self.assertEqual(self.card(root, chat)["title"], "Диалог")

    def test_a_history_folder_swapped_before_the_temporary_file_gets_no_revision(self):
        root, _, _, outside = self.fixture()
        history = root / ".ultra" / "project_context_history"
        context = root / ".ultra" / "project_context.md"
        old = context.read_bytes()
        target = outside / "history"
        seen = []
        with self.swap_at_uuid(2, history, target, seen):  # 1: revision name, 2: its temporary file
            with self.assertRaises(cs.StorageWriteError) as caught:
                cs.save_project_context(root, "новый")
        self.assertEqual((len(seen), caught.exception.code), (1, "unsafe_storage_link"))
        self.assertEqual(self.files_only(tree(target)), self.files_only(seen[0]), "no revision was published outside")
        self.assertEqual(context.read_bytes(), old, "the context is not replaced after a refused revision")
        self.unlink_back(history, target)

    def test_the_ultra_folder_cannot_be_swapped_while_its_lock_is_held_on_windows(self):
        # Characterisation: workspace.json and project_context.md live in .ultra itself, and .ultra holds the open lock
        # file; Windows refuses to move a folder with an open file in it, so the swap attempt fails and the write is
        # the normal one. On a platform that allows the move, the write must be refused instead.
        root, _, _, outside = self.fixture()
        ultra = root / ".ultra"
        target = outside / "ultra"
        outcome = []
        original = uuid.uuid4

        def fake():
            if not outcome:
                try:
                    os.rename(ultra, target)
                except OSError:
                    outcome.append("blocked")
                else:
                    self.junction(target, ultra)
                    outcome.append("moved")
            return original()
        with patch.object(cs.uuid, "uuid4", side_effect=fake):
            try:
                cs.rename_workspace(root, "Под замком")
                result = "written"
            except cs.StorageWriteError as exc:
                result = exc.code
        if outcome == ["blocked"]:
            self.assertEqual(result, "written")
            self.assertEqual(json.loads((ultra / "workspace.json").read_bytes())["display_name"], "Под замком")
            self.assertEqual(sorted(p.name for p in outside.iterdir()), ["keep.txt"])
        else:
            self.assertEqual(result, "unsafe_storage_link")
            self.unlink_back(ultra, target)

    # 4b. the residual: a swap after the temporary file is checked and before it is published
    def test_a_swap_after_the_last_check_is_detected_by_the_read_back_not_prevented(self):
        root, _, chat, outside = self.fixture()
        chat_dir = root / ".ultra" / "chats" / chat
        target = outside / "chat"
        real = cs._replace_with_retry

        def swap_then_replace(source, destination):
            self.relink(chat_dir, target)
            return real(source, destination)
        with patch.object(cs, "_replace_with_retry", side_effect=swap_then_replace):
            with self.assertRaises(cs.StorageWriteError) as caught:
                cs.rename_chat(root, chat, "Поздняя подмена")
        self.assertEqual(caught.exception.code, "unsafe_storage_link", "the write must not be reported as a success")
        # OPEN residual, characterised: the new card was published in the swapped-in folder.
        self.assertEqual(json.loads((target / "metadata.json").read_bytes())["title"], "Поздняя подмена")
        self.unlink_back(chat_dir, target)

    def test_a_temporary_file_reported_elsewhere_by_the_os_is_never_published(self):
        # Negative oracle of the location check itself: the OS answer for the temporary file is made foreign.
        root, _, chat, _ = self.fixture()
        real = cs._final_path_of_fd

        def elsewhere(fd):
            path = real(fd)
            return "Z:\\elsewhere\\" + os.path.basename(path) if path.endswith(".tmp") else path
        context = root / ".ultra" / "project_context.md"
        writers = {"rename workspace": lambda: cs.rename_workspace(root, "Где-то"),
                   "project context": lambda: cs.save_project_context(root, "Где-то"),
                   "project context without a revision": lambda: cs.save_project_context(root, "Где-то"),
                   "rename chat": lambda: cs.rename_chat(root, chat, "Где-то")}
        for name, call in writers.items():
            with self.subTest(writer=name):
                if name == "project context without a revision":
                    # an empty old text: no revision, only the replacement of project_context.md itself (deleting the
                    # file instead would make ensure_workspace_storage publish a template first and refuse there)
                    context.write_bytes(b"")
                before = without_lock(snapshot(root))
                with patch.object(cs, "_final_path_of_fd", side_effect=elsewhere):
                    with self.assertRaises(cs.StorageWriteError) as caught:
                        call()
                self.assertEqual((caught.exception.code, without_lock(snapshot(root))), ("unsafe_storage_link", before))

    # 5. failures
    def test_write_failures_leave_the_old_bytes_and_no_temporary_files(self):
        root, _, chat, _ = self.fixture()
        meta = root / ".ultra" / "workspace.json"
        context = root / ".ultra" / "project_context.md"
        card = root / ".ultra" / "chats" / chat / "metadata.json"
        history = root / ".ultra" / "project_context_history"
        old = {p: p.read_bytes() for p in (meta, context, card)}
        cases = (("fsync", "fsync", OSError(5, "I/O error")), ("write", "write", OSError(28, "No space left")),
                 ("replace", "replace", PermissionError(13, "held by a reader")))
        for label, function, error in cases:
            for name, call in (("rename workspace", lambda: cs.rename_workspace(root, "Сбой")),
                               ("project context", lambda: cs.save_project_context(root, "Сбой")),
                               ("rename chat", lambda: cs.rename_chat(root, chat, "Сбой"))):
                with self.subTest(failure=label, writer=name):
                    with patch.object(cs, "_REPLACE_RETRY_DELAYS", (0.01,)), patch.object(cs.os, function, side_effect=error):
                        with self.assertRaises(OSError):
                            call()
                    self.assertEqual({p: p.read_bytes() for p in old}, old)
                    self.assertEqual(self.leftovers(root), [])
        revisions = sorted(p.name for p in history.iterdir())
        with patch.object(cs, "_REPLACE_RETRY_DELAYS", (0.01,)), \
                patch.object(cs.os, "rename" if os.name == "nt" else "link", side_effect=PermissionError(13, "busy")):
            with self.assertRaises(PermissionError):
                cs.save_project_context(root, "Ревизия не опубликована")
        self.assertEqual((context.read_bytes(), sorted(p.name for p in history.iterdir())), (old[context], revisions),
                         "no revision and no new context when the revision cannot be published")
        self.assertEqual(self.leftovers(root), [])

    def test_a_reader_holding_the_file_is_waited_for_then_refused_visibly(self):
        root, _, _, _ = self.fixture()
        context = root / ".ultra" / "project_context.md"
        handle = open(context, "rb")
        timer = threading.Timer(0.25, handle.close)
        timer.start()
        self.assertTrue(cs.save_project_context(root, "После читателя")["changed"])
        timer.join()
        old = context.read_bytes()
        with open(context, "rb"):
            with patch.object(cs, "_REPLACE_RETRY_DELAYS", (0.01, 0.01)):
                with self.assertRaises(PermissionError):
                    cs.save_project_context(root, "Не пройдёт")
        self.assertEqual(context.read_bytes(), old)
        self.assertEqual(self.leftovers(root), [])

    def test_a_writer_killed_mid_replacement_leaves_the_old_bytes(self):
        root, _, chat, _ = self.fixture()
        files = {"rename_workspace": root / ".ultra" / "workspace.json",
                 "save_project_context": root / ".ultra" / "project_context.md",
                 "rename_chat": root / ".ultra" / "chats" / chat / "metadata.json"}
        calls = {"rename_workspace": "cs.rename_workspace(sys.argv[2], 'Не дошло')\n",
                 "save_project_context": "cs.save_project_context(sys.argv[2], 'Не дошло')\n",
                 "rename_chat": "cs.rename_chat(sys.argv[2], sys.argv[5], 'Не дошло')\n"}
        for name, code in calls.items():
            with self.subTest(writer=name):
                old = files[name].read_bytes()
                child = self.spawn(CrashTests.DIE_AT + code, root, "replace", "before", chat)
                child.communicate(timeout=120)
                self.assertEqual(child.returncode, 17, "the child did not die at the replacement")
                self.assertEqual(files[name].read_bytes(), old, "the old bytes are intact")
        self.assertEqual(cs.rename_workspace(root, "После рестарта")["display_name"], "После рестарта")
        self.assertTrue(cs.save_project_context(root, "После рестарта")["changed"])
        self.assertEqual(cs.rename_chat(root, chat, "После рестарта")["title"], "После рестарта")

    # 6. an existing revision is never overwritten
    def test_an_existing_revision_name_is_never_overwritten(self):
        root, _, _, _ = self.fixture()
        history = root / ".ultra" / "project_context_history"
        context = root / ".ultra" / "project_context.md"
        fixed = uuid.UUID(int=7)
        with patch.object(cs, "_compact_utc_stamp", return_value="20261101T000000_000000Z"), \
                patch.object(cs.uuid, "uuid4", return_value=fixed):
            name = f"project_context_20261101T000000_000000Z_{fixed.hex[:8]}.md"
            (history / name).write_bytes(b"EARLIER REVISION")
            old = context.read_bytes()
            with self.assertRaises(cs.StorageWriteError) as caught:
                cs.save_project_context(root, "новый")
        self.assertEqual(caught.exception.code, "revision_exists")
        self.assertEqual(((history / name).read_bytes(), context.read_bytes()), (b"EARLIER REVISION", old))
        self.assertEqual(self.leftovers(root), [])


class ReplaceConcurrencyTests(Base):
    def _start(self, code, root, count=2):
        go = self.base / "go"
        children = []
        for n in range(count):
            children.append(self.spawn(ConcurrencyTests.GO + code, root, self.base / f"ready{n}", go, n))
        for n in range(count):
            self.wait_for(self.base / f"ready{n}")
        go.write_text("1")
        return children

    def test_two_processes_save_project_context_without_losing_a_revision(self):
        root, _, _ = self.workspace()
        template = (root / ".ultra" / "project_context.md").read_text(encoding="utf-8")
        code = ("for k in range(10):\n"
                "    cs.save_project_context(sys.argv[2], 'p%s-%d' % (sys.argv[5], k))\n")
        for child in self._start(code, root):
            self.finish(child)
        final = (root / ".ultra" / "project_context.md").read_text(encoding="utf-8")
        texts = {f"p{n}-{k}" for n in range(2) for k in range(10)}
        revisions = [p.read_text(encoding="utf-8") for p in (root / ".ultra" / "project_context_history").iterdir()]
        self.assertIn(final, texts)
        self.assertEqual(len(revisions), 20, "every save of a new text keeps exactly one previous revision")
        self.assertEqual(sorted(revisions + [final]), sorted(texts | {template}), "a previous text was lost")
        self.assertEqual(self.leftovers(root), [])

    def test_two_processes_rename_the_workspace_and_keep_its_identity_and_fields(self):
        root, workspace_id, _ = self.workspace()
        meta = root / ".ultra" / "workspace.json"
        data = json.loads(meta.read_bytes())
        data["future_field"] = "kept"
        meta.write_text(json.dumps(data), encoding="utf-8")
        code = ("for k in range(10):\n"
                "    cs.rename_workspace(sys.argv[2], 'w%s-%d' % (sys.argv[5], k))\n")
        for child in self._start(code, root):
            self.finish(child)
        stored = json.loads(meta.read_bytes())
        self.assertIn(stored["display_name"], {f"w{n}-{k}" for n in range(2) for k in range(10)})
        self.assertEqual({k: v for k, v in stored.items() if k != "display_name"},
                         {k: v for k, v in data.items() if k != "display_name"})
        self.assertEqual(cs.read_workspace_identity_bounded(root)["workspace_id"], workspace_id)
        self.assertEqual(self.leftovers(root), [])


if __name__ == "__main__":
    unittest.main()
