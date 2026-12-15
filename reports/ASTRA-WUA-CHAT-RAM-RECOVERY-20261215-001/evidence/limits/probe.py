"""Reproduce the two short-question refusals on unmodified H85 and the candidate."""
import json
import os
from pathlib import Path

from test_web_alarm_ordinary_application import ApplicationTests, BudgetLedger, core


assert __debug__ and Path.cwd().parent == Path(os.environ["CODEX_REVIEW_SANDBOX"]).parent
for label, count, size in (("after-long-answer", 1, 2049), ("after-16-pairs", 16, 1)):
    case = ApplicationTests("test_model_settings_and_workspace_isolation")
    try:
        case.setUp()
        ws, cid, server, _, read, write, base, root, wid = case.application()
        case.fixture.body = json.dumps({"choices": [{"message": {
            "role": "assistant", "content": "x"*size}}]}).encode()
        for i in range(count):
            status, response = case.http(server, "POST", base+"/turns", case.body("x"), write, timeout=180)
            assert status == 200 and response["state"] == "SUCCEEDED", (i, status, response.get("error"))
        user = case.body("?")
        status, response = case.http(server, "POST", base+"/turns", user, write, timeout=180)
        settings = case.http(server, "GET", base+"/settings", headers=read)[1]
        system = (root/core.ULTRA_DIRNAME/core.PROJECT_CONTEXT_NAME).read_text("utf-8")
        print(json.dumps(dict(case=label, user_utf8=1, assistant_utf8=size,
                next_messages=2*count+1+int(bool(system.strip())), message_cap=2048, count_cap=32,
                synthetic_posts=len(case.fixture.requests), attempts=len(BudgetLedger(root,wid).recover().attempts),
                limits_in_settings="limits" in settings, status=status,
                error=response.get("error")), ensure_ascii=False), flush=True)
        assert status == 400 and len(case.fixture.requests) == count
    finally:
        case.doCleanups()
