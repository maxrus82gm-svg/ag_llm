"""Use the production count and byte caps with valid files of exact length."""
import json
import os
from pathlib import Path
import tempfile

import context_storage as core
from web_alarm.chat_history_cache import HistoryCache
from web_alarm.ultra_chat import _context_read_limits


assert __debug__ and os.environ.get("CODEX_REVIEW_SANDBOX")
tests = []
with tempfile.TemporaryDirectory() as home:
    root = Path(home).resolve()
    assert root.is_relative_to(Path(os.environ["CODEX_REVIEW_SANDBOX"]))
    ws = core.ensure_workspace_storage(root)["workspace_id"]
    cache = HistoryCache()

    def file(seq, length):
        mid = f"msg_{seq:032d}"
        row = dict(schema_version=1, chat_id=chat, workspace_id=ws, role="user", message_id=mid,
                   original_text="Проверка", raw_seq=seq, created_at="2026-01-01T00:00:00Z")
        payload = json.dumps(row, ensure_ascii=False).encode()
        assert len(payload) <= length
        path = root / ".ultra" / "chats" / chat / "messages" / (mid+".json")
        path.write_bytes(payload.ljust(length, b" "))

    def check(profile, field, delta, expected):
        try:
            data = core.read_chat_history_bounded(root, chat, limits=limits, cache=cache, summary=True)
            actual = data["excluded"] or "ok"
            if field == "max_history_bytes" and delta <= 0:
                assert data["bytes_read"] == limits.max_history_bytes + delta
        except core.StorageReadError as error:
            actual = [error.code, error.limit]
        assert expected == actual, (profile, field, delta, expected, actual)
        tests.append(dict(profile=profile, field=field, value=getattr(limits, field)+delta, result=actual))

    for profile, limits in (("context", _context_read_limits()), ("view", core.DEFAULT_READ_LIMITS)):
        chat = core.create_chat(root, profile)["chat_id"]
        for delta in (-1, 0, 1):
            file(1, limits.max_message_bytes + delta)
            check(profile, "max_message_bytes", delta, "ok" if delta < 1 else {"too_large":1})
        n = limits.max_history_bytes // limits.max_message_bytes
        for i in range(1, n+1):
            file(i, limits.max_message_bytes-512)
        for delta in (-1, 0, 1):
            file(n+1, 512*n+delta)
            check(profile, "max_history_bytes", delta, "ok" if delta < 1 else ["history_too_large", "bytes"])
        if profile == "context":
            chat = core.create_chat(root, "Count")["chat_id"]
            for i in range(1, 255):
                file(i, 512)
            for delta in (-1, 0, 1):
                file(256+delta, 512)
                check(profile, "max_message_files", delta, "ok" if delta < 1 else ["history_too_large", "files"])
print("RESULT", json.dumps(tests))
