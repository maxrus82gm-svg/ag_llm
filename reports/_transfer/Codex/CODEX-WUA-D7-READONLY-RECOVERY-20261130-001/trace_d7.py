"""Per-request disk diff and first-write stacks for the unchanged D7 fixture."""
import json
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace

import test_web_alarm_ultra_chat as d7


def main():
    case = d7.DataTests()
    case.setUp()
    active = []
    events = []

    def track(event, args):
        if not active:
            return
        if event == "open":
            flags = args[2]
            if not isinstance(flags, int) or not flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                return
        elif event not in {"os.mkdir", "os.remove", "os.rmdir", "os.rename", "os.utime", "os.truncate"}:
            return
        if not args or not isinstance(args[0], (str, os.PathLike)):
            return
        path = Path(os.path.abspath(args[0]))
        if not path.is_relative_to(case.base):
            return
        stack = traceback.extract_stack()[:-1]
        events.append({"action": event, "path": path.relative_to(case.base).as_posix(),
                       "stack": [f"{Path(f.filename).name}:{f.lineno}:{f.name}" for f in stack[-24:]]})

    sys.addaudithook(track)
    try:
        server = case.start()
        other, _, other_chat = case.project(server, "other")
        root, wa_id, chat = case.project(server, "p")
        d7.cs.append_raw_message(root, chat, "user", "synthetic")
        case.junction(other / ".ultra" / "chats" / other_chat, root / ".ultra" / "chats" / other_chat)
        _, bare_id, _ = case.project(server, "bare", history=False)
        base = f"/ultra/chat/workspaces/{wa_id}"
        paths = [d7.CAP, "/ultra/chat/workspaces", base + "/chats", f"/ultra/chat/workspaces/{bare_id}/chats",
                 base + f"/chats/{chat}/messages", base + f"/chats/{other_chat}/messages",
                 f"/ultra/chat/workspaces/{bare_id}/chats/{chat}/messages", "/ultra/chat/workspaces?x=1", d7.CAP]
        if sys.argv[1:] == ["colibri-status"]:
            paths = [d7.CAP, "/ui/colibri"]
            server.server.web_alarm_launch = SimpleNamespace(standard=True)
            server.server.web_alarm_instance = {"profile": "standard"}
        before_all = d7.snapshot(case.base)
        token = None
        observations = []
        for path in paths:
            before = d7.snapshot(case.base)
            events.clear()
            active.append(path)
            try:
                status, _, raw = server.request("GET", path, {d7.HEADER: token} if token else {})
            finally:
                active.clear()
            if not token:
                token = json.loads(raw)["ultra_chat"]["token"]
            after = d7.snapshot(case.base)
            observations.append({"method": "GET", "path": path, "status": status,
                                 "created": {p: after[p] for p in sorted(after.keys() - before.keys())},
                                 "removed": {p: before[p] for p in sorted(before.keys() - after.keys())},
                                 "changed": {p: {"before": before[p], "after": after[p]} for p in sorted(before.keys() & after.keys())
                                             if before[p] != after[p]}, "write_attempts": list(events)})
        print(json.dumps({"unchanged": d7.snapshot(case.base) == before_all, "requests": observations}, indent=2))
    finally:
        case.doCleanups()


if __name__ == "__main__":
    main()
