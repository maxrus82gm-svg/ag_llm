"""Memory and payload reread stress: 24 MiB logical text, isolated historical chat."""
import gc
import json
import os
from pathlib import Path
import tempfile
import time
import tracemalloc
from unittest.mock import patch

import context_storage as core
from web_alarm.chat_history_cache import HistoryCache


assert __debug__ and os.environ.get("CODEX_REVIEW_SANDBOX")
with tempfile.TemporaryDirectory() as home:
    root = Path(home).resolve()
    assert root.is_relative_to(Path(os.environ["CODEX_REVIEW_SANDBOX"]))
    ws = core.ensure_workspace_storage(root)["workspace_id"]
    chat = core.create_chat(root, "Stress")["chat_id"]
    folder = root / ".ultra" / "chats" / chat / "messages"
    for i in range(1, 257):
        mid = f"msg_{i:032d}"
        row = dict(schema_version=1, chat_id=chat, workspace_id=ws, role="user", message_id=mid,
                   original_text="x"*98304, raw_seq=i, created_at="2026-01-01T00:00:00Z")
        (folder / (mid+".json")).write_bytes(json.dumps(row).encode())
    reads = []
    original = core._read_handle_bounded
    def observe(anchor, parts, limit, fd):
        raw = original(anchor, parts, limit, fd)
        if "messages" in parts:
            reads.append(len(raw))
        return raw
    results = []
    for budget in (16, 32, 64):
        gc.collect()
        tracemalloc.start()
        cache = HistoryCache(budget*1024*1024)
        with patch.object(core, "_read_handle_bounded", observe):
            for start in (206, 206, 0, 0, 206):
                reads.clear()
                before = time.perf_counter()
                page = core.read_chat_history_bounded(root, chat, cache=cache, page=(start, 50))
                ms = round(1000*(time.perf_counter()-before), 2)
                assert page["total_messages"] == 256 and len(page["messages"]) == 50
                assert page["messages"][0]["message_id"] == f"msg_{start+1:032d}"
                assert all(x["text"] == "x"*98304 for x in page["messages"])
                del page
                gc.collect()
                current, peak = tracemalloc.get_traced_memory()
                assert cache.retained <= cache.budget
                results.append(dict(budget=budget, start=start, read_count=len(reads), read_bytes=sum(reads),
                                    ms=ms, retained=cache.retained, python_traced=current, peak=peak))
            del cache
        tracemalloc.stop()
    print("RESULT", json.dumps(results))
