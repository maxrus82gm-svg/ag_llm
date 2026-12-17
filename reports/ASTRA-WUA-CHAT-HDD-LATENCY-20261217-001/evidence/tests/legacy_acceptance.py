"""Replay a RUN created by the earlier two-step initialization."""
import os
from pathlib import Path
import context_storage as core
import run_store as runs
from test_web_alarm_ordinary_admission import AdmissionTests
from web_alarm.turn_service import identities

scope = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
assert __debug__ and scope.parent == Path.cwd().parent
case = AdmissionTests()
case.setUp()
try:
    ws, cid, root, wid, ledger = case.project()
    assert root.resolve().is_relative_to(scope)
    body = case.body("совместимость с незавершённой записью")
    ids = identities(wid, cid, body["idempotency_key"])
    # The two-step format may already have the task index and empty summary.
    task = runs.ensure_task_index_entry(root, ids["task_block_id"], cid)
    summary = runs.create_run_summary(root, wid, cid, ids["task_block_id"], ids["run_id"])
    assert "turn" not in summary and task["display_id"] == summary["task_display_id"]
    assert not core.load_chat_messages(root, cid) and not ledger.recover().attempts
    result = case.service.submit_turn(ws, cid, body)
    assert result["state"] == "SUCCEEDED" and result["run_id"] == ids["run_id"]
    assert case.service.submit_turn(ws, cid, body) == result
    assert len(ledger.recover().attempts) == 1
    assert len(core.load_chat_messages(root, cid)) == 2
    stored = runs.load_run_summary(root, ids["run_id"], cid)
    assert stored["task_display_id"] == task["display_id"] and stored["run_display_id"] == summary["run_display_id"]
    print("PASS old empty summary reused, unchanged numbering, one attempt, one RAW pair")
finally:
    case.doCleanups()
