"""The other six A/B combinations. Defer precisely the write of A after capturing its evidence."""
import json
from unittest.mock import patch
from test_web_alarm_api_model_diagnostics import ModelDiagnostics, SECOND, cloudru_model_id, confirmation
from ultra_budget_ledger import BudgetLedger
from web_alarm.ordinary_provider import DIAGNOSTICS
from web_alarm.turn_service import identities

outcome = {"denied":"FAILED", "timeout":"UNKNOWN", "answer":"CONFIRMED"}
status = {"denied":"RED_CROSS", "timeout":"UNKNOWN", "answer":"GREEN"}


def pair(a, b):
    case = ModelDiagnostics("test_parallel_diagnostics_follow_completion_not_request_order")
    case.setUp()
    try:
        mid = cloudru_model_id(case.register("Pair"), SECOND)
        p, q = confirmation(case.cards, mid), confirmation(case.cards, mid)
        turn_a = identities(case.wid, DIAGNOSTICS, p["request_id"])["turn_id"]
        updates = []
        case.mode = a
        with patch.object(case.cards, "_record", side_effect=lambda *args: updates.append(args)):
            assert case.send(mid, p)[1]["outcome"] == outcome[a]
        assert len(updates) == 1
        case.mode = b
        assert case.send(mid, q)[1]["outcome"] == outcome[b]
        current = case.cards.card(mid)
        assert current["api"]["indicator"] == status[b]
        assert case.cards._record(*updates[0])
        final = case.cards.card(mid)
        assert final["last_output"] == current["last_output"] and final["api"]["indicator"] == status[b]
        record = case.cards._checks()["checks"][final["connection_id"]]
        assert [x["turn_id"] for x in record["history"]] == [turn_a, identities(case.wid, DIAGNOSTICS, q["request_id"])["turn_id"]]
        assert [x["outcome"] for x in record["history"]] == [outcome[a], outcome[b]]
        snapshot = case.cards.checks_path.read_bytes()
        ledger = BudgetLedger(case.root, case.wid)
        budget = ledger.recover()
        for request in (q, p):
            assert case.send(mid, request)[0] == 200
        assert case.cards.checks_path.read_bytes() == snapshot
        assert ledger.recover() == budget and len(case.observed) == len(budget.attempts) == 2
        print(json.dumps(dict(A=a, B=b, posts=2, attempts=2, preserved=True,
                              at=final["last_output"]["at"], indicator=final["api"]["indicator"])), flush=True)
    finally:
        case.doCleanups()


for first in ("denied", "timeout"):
    for second in ("answer", "timeout", "denied"):
        pair(first, second)
