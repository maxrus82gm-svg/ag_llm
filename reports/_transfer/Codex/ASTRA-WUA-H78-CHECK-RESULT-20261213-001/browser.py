"""H79: Edge on a temporary loopback Ordinary instance, only synthetic HTTP streams."""
import hashlib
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
sequence = ("first", "answer-a", "denied", "timeout", "answer-b")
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
        if key in ("first", "denied"):
            return httpx.Response(401, text="PRIVATE-PROVIDER-BODY")
        if key == "timeout":
            raise httpx.ReadTimeout("PRIVATE-PROVIDER-BODY")
        return reply(SECOND, "Ответ А · OFFLINE" if key == "answer-a" else "Ответ Б · OFFLINE")


case = BrowserCase("test_diagnostic_result_is_current_across_reopen_chat_and_replay")
case.setUp()
try:
    pid = case.register("Trial")
    mid = cloudru_model_id(pid, SECOND)
    case.case.api.dispatch("POST", ROUTE, dict(base_revision=case.cards.external_api()["revision"], api_profile="main",
        connection=draft(pid, title="Trial", diagnostic_limit_chars=1000, test_message=message),
        selections=[selection(SECOND, True, overview=True)]))
    chats = lambda: case.server.web_alarm_ultra_chat.chats(case.personal.workspace_id)["chats"]
    before = chats()
    job = subprocess.run(["node", here/"edge.cjs", profile, "http://127.0.0.1:%s/#evm" % case.server.server_port,
                          output, SECOND, message, pid, mid], capture_output=True, timeout=165,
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
    assert case.cards.card(mid)["last_output"]["text"] == "Ответ Б · OFFLINE"
    print(json.dumps(dict(events=events, attempts=len(state.attempts), working_history_equal=True,
                          isolation="loopback+MockTransport", mode="OFFLINE"), ensure_ascii=False))
finally:
    case.doCleanups()
