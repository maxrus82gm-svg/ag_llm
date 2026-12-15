"""The H85 implementation must fail both assertions. No network calls."""
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

import context_storage as core
from web_alarm.ultra_chat import UltraChatService, UltraChatError
from web_alarm.workspace_registry import WorkspaceRegistry

assert __debug__ and os.environ.get("CODEX_REVIEW_SANDBOX")
with tempfile.TemporaryDirectory() as home:
    root = Path(home).resolve()
    assert root.is_relative_to(Path(os.environ["CODEX_REVIEW_SANDBOX"]))
    workspace = root / "synthetic"
    workspace.mkdir()
    registry = WorkspaceRegistry(root / "registry")
    wa = registry.register("Synthetic", workspace).workspace_id
    ws = core.ensure_workspace_storage(workspace)["workspace_id"]
    chat = core.create_chat(workspace, "Offline")["chat_id"]
    for i in range(1, 52):
        mid = f"msg_{i:032d}"
        row = dict(schema_version=1, chat_id=chat, workspace_id=ws, role="user", message_id=mid,
                   original_text=str(i), raw_seq=i, created_at="2026-01-01T00:00:00Z")
        (workspace/".ultra"/"chats"/chat/"messages"/(mid+".json")).write_bytes(json.dumps(row).encode())
    service = UltraChatService(registry)
    path = f"/ultra/chat/workspaces/{wa}/chats/{chat}/messages"
    page = service.route(path, "")()
    reads = []
    original = core._read_up_to
    def observe(fd, maximum):
        raw = original(fd, maximum)
        if b'"original_text"' in raw:
            reads.append(len(raw))
        return raw
    with patch.object(core, "_read_up_to", observe):
        assert service.route(path, "")() == page
    try:
        first = service.route(path, "offset=0&limit=1")()["messages"][0]["text"]
    except UltraChatError as exc:
        first = exc.code
    print("repeat_raw_reads", len(reads), "offset_first", first)
    assert len(reads) == 0 and first == "1"
