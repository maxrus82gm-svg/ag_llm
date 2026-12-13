"""H80: Edge on a temporary loopback Ordinary instance, only synthetic HTTP streams."""
import hashlib
from datetime import datetime, timezone
from unittest.mock import patch
import time

import run_store
from web_alarm.turn_service import TurnService
import json
import os
from pathlib import Path
import subprocess
import sys
import httpx
from test_web_alarm_api_model_diagnostics import ModelDiagnostics, SECOND, cloudru_model_id, reply
from test_web_alarm_api_profiles import draft, selection
from test_web_alarm_api_constructor import ROUTE
from ultra_budget_ledger import BudgetLedger

here = Path(__file__).resolve().parent
output = Path(sys.argv[1]).resolve()
assert __debug__ and output.parent == Path.cwd().parent and os.environ.get("CODEX_REVIEW_SANDBOX")
output.mkdir(exist_ok=False)
profile = Path(os.environ["CODEX_REVIEW_SANDBOX"]) / "edge"
assert not profile.exists()
events = []
sequence = ("a1", "denied", "a2", "timeout", "a3", "b3")
message = "Ответь одним словом. Тест OFFLINE."


class BrowserCase(ModelDiagnostics):
    def exchange(self, req):
        self.assertEqual((req.method, str(req.url)), ("POST", "https://foundation-models.api.cloud.ru/v1/chat/completions"))
        data = json.loads(req.content)
        self.assertEqual(data["model"], SECOND)
        self.assertEqual(data["messages"], [{"role": "user", "content": message}])
        self.assertTrue(req.headers["authorization"] == "Bearer SYNTHETIC-Trial")
        key = sequence[len(events)]
        events.append(dict(step=key, payload_sha256=hashlib.sha256(req.content).hexdigest(),
                           model=SECOND, message_exact=True, authentication="synthetic", method=req.method))
        if key == "denied":
            return httpx.Response(401, text="PRIVATE-PROVIDER-BODY")
        if key == "timeout":
            raise httpx.ReadTimeout("PRIVATE-PROVIDER-BODY")
        return reply(SECOND, f"Ответ А{key[1]} · OFFLINE" if key.startswith("a") else "Ответ Б3 · OFFLINE")


submit = TurnService.submit


def barrier(instance, root, wid, chat_id, body):
    result = submit(instance, root, wid, chat_id, body)
    seq = len(events)
    assert seq >= 1 and seq <= 6
    end = run_store.load_stream_records(root, result["turn_id"], "SERVER")[-1]
    events[-1]["completed"] = datetime.fromtimestamp(end["timestamp"], timezone.utc).isoformat()
    (output / ("turn%d" % seq)).write_text(events[-1]["completed"], "utf8")
    if seq % 2:
        deadline = time.monotonic() + 55
        while not (output / ("release%d" % seq)).exists():
            if time.monotonic() > deadline:
                raise AssertionError("B did not finish in its own window")
            time.sleep(.025)
    return result


case = BrowserCase("test_diagnostic_result_is_current_across_reopen_chat_and_replay")
case.setUp()
try:
    from web_alarm.server import UI_VERSION
    case.server.web_alarm_instance["ui_version"] = UI_VERSION
    print("SYNTHETIC_LAUNCHER_UI", UI_VERSION)
    pid = case.register("Trial")
    mid = cloudru_model_id(pid, SECOND)
    case.case.api.dispatch("POST", ROUTE, dict(base_revision=case.cards.external_api()["revision"], api_profile="main",
        connection=draft(pid, title="Trial", diagnostic_limit_chars=1000, test_message=message),
        selections=[selection(SECOND, True, overview=True)]))
    chats = lambda: case.server.web_alarm_ultra_chat.chats(case.personal.workspace_id)["chats"]
    before = chats()
    with patch.object(TurnService, "submit", barrier):
        job = subprocess.run(["node", here/"edge.cjs", profile, "http://127.0.0.1:%s/#evm" % case.server.server_port,
                          output, SECOND, message, pid, mid], capture_output=True, timeout=235,
                         env={**os.environ, **getattr(sys, "_browser_os_paths", {})},
                         creationflags=subprocess.CREATE_NO_WINDOW)
    if job.returncode:
        for line in job.stderr.decode("utf8", "replace").splitlines():
            if "debugging" in line.lower() or "devtools" in line.lower():
                print(line[:200])
    print(job.stdout.decode("utf8", "replace"), flush=True)
    print("EDGE_EXIT", job.returncode, "MOCK_POSTS", len(events), flush=True)
    assert job.returncode == 0
    assert len(events) == len(sequence) and before == chats()
    state = BudgetLedger(case.root, case.wid).recover()
    assert len(state.attempts) == len(events)
    assert case.cards.card(mid)["last_output"]["text"] == "Ответ Б3 · OFFLINE"
    c = case.cards.card(mid)
    rec = case.cards._checks()["checks"][c["connection_id"]]
    assert [r["at"] for r in rec["history"]] == [e["completed"] for e in events]
    assert len(set(rec["seen_chat_turn_ids"])) == 6
    assert [r["outcome"] for r in rec["history"]] == ["CONFIRMED","FAILED","CONFIRMED","UNKNOWN","CONFIRMED","CONFIRMED"]
    print(json.dumps(dict(events=events, attempts=len(state.attempts), working_history_equal=True,
                          isolation="loopback+MockTransport", mode="OFFLINE"), ensure_ascii=False))
finally:
    case.doCleanups()
