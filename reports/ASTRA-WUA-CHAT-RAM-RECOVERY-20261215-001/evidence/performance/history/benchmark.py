"""Loopback HTTP on an isolated STANDARD factory. Synthetic archival RAW only."""
from hashlib import sha256
import http.client
import json
import math
import os
from pathlib import Path
import statistics
import sys
import tempfile
import time
from unittest.mock import patch

import context_storage as core
from test_web_alarm_ordinary_application import ApplicationTests


def describe(data):
    return dict(n=len(data), median=statistics.median(data),
                p95=sorted(data)[math.ceil(.95 * len(data))-1], maximum=max(data))


def measure():
    assert __debug__ and os.environ.get("CODEX_REVIEW_SANDBOX")
    budget = int(sys.argv[1])
    repetitions = int(sys.argv[2])
    sandbox = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
    if sys.argv[3:] == ["ssd"]:
        sandbox = Path(r"S:\_ultra_agent_test\ASTRA-WUA-CHAT-RAM-RECOVERY-20261215-001\histssd")
        assert sandbox.is_dir() and sandbox.resolve() == sandbox and not sandbox.is_junction()
        tempfile.tempdir = str(sandbox)
    case = ApplicationTests()
    try:
        case.setUp()
        ws, chat = case.create_chat("offline")
        root = Path(case.api.registry.get(ws).workspace_root)
        assert root.is_relative_to(sandbox)
        wid = core.read_workspace_identity_bounded(root)["workspace_id"]
        folder = root / ".ultra" / "chats" / chat / "messages"
        def write(n, changed=False):
            mid = f"msg_{n:032d}"
            data = dict(schema_version=1, chat_id=chat, workspace_id=wid, message_id=mid, raw_seq=n,
                        created_at=f"2026-01-01T00:{n//60:02d}:{n%60:02d}Z",
                        role="user" if n%2 else "assistant",
                        original_text=("b" if changed else "a") + str(n) + " Проверка строки."*8)
            (folder / (mid+".json")).write_bytes(json.dumps(data, ensure_ascii=False).encode())
        for i in range(1, 2001):
            write(i)
        server = case.serve()
        _, headers, _ = case.tokens(server)
        service = server.web_alarm_ultra_chat
        if budget:
            from web_alarm.chat_history_cache import HistoryCache
            service._history_cache = HistoryCache(budget*1024*1024)
        else:
            assert not hasattr(service, "_history_cache")
        url = f"/ultra/chat/workspaces/{ws}/chats/{chat}/messages?limit=50"
        counts = {}
        raw = core._read_up_to
        def observed(fd, limit):
            data = raw(fd, limit)
            if b'"original_text":' in data:
                counts["payload_reads"] += 1
                counts["raw_bytes"] += len(data)
            return data
        rows = []
        def get(label, path, start=None):
            counts.update(payload_reads=0, raw_bytes=0)
            t = time.perf_counter_ns()
            client = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=120)
            try:
                client.request("GET", path, headers=headers)
                response = client.getresponse()
                body = response.read()
                ms = (time.perf_counter_ns()-t)/1e6
            finally:
                client.close()
            assert response.status == 200
            page = json.loads(body)
            if start is not None:
                assert page["history_state"] == "complete" and page["total_messages"] == 2000
                assert [int(m["message_id"][4:]) for m in page["messages"]] == list(range(start, start+50))
            retained = service._history_cache.retained if budget else 0
            assert retained <= budget*1024*1024
            rows.append(dict(label=label, ms=round(ms, 3), http_bytes=len(body), retained=retained, **counts))
            if len(rows) == 1 or len(rows) % 25 == 0:
                print("sample", len(rows), rows[-1], flush=True)
            return page
        with patch.object(core, "_read_up_to", observed):
            get("cold", url, 1951)
            for n in range(repetitions):
                get("repeat", url, 1951)
            for n in range(40):
                start = 1951-50*n
                get("traverse", url+(f"&before=msg_{start+50:032d}" if n else ""), start)
            get("sidebar", "/ultra/chat/sidebar")
            write(2000, True)
            changed = get("replace", url, 1951)
            assert changed["messages"][-1]["text"].startswith("b")
            if budget:
                get("jump", url+"&offset=716", 717)
        summary = {k:describe([r["ms"] for r in rows if r["label"] == k]) for k in ("repeat", "traverse")}
        print("summary", json.dumps(summary))
        files = ["context_storage.py", "web_alarm/ultra_chat.py", "web_alarm/ordinary_provider.py"]
        if budget:
            files.append("web_alarm/chat_history_cache.py")
        print("RESULT", json.dumps(dict(budget_mib=budget, seconds_clock="perf_counter_ns", rows=rows,
            sha256={k:sha256(Path(k).read_bytes()).hexdigest() for k in files}, summary=summary)))
    finally:
        case.doCleanups()


measure()
