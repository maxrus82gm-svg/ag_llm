"""Stop the first test HTTP server, reopen the exact same synthetic registry in a clean Python process."""
import json
import os
from pathlib import Path
import subprocess
import sys
from web_alarm.server import WebAlarmApi

sandbox = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
guard = "reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py"


def project(cards, mids):
    return [dict(last_output=c["last_output"], last_reply_at=c["last_reply_at"],
                 previous=c["last_diagnostic_reply"], indicator=c["api"]["indicator"],
                 success=c["api"]["last_success_at"], reason=c["api"]["reason"])
            for mid in mids for c in cards if c["model_id"] == mid]


if len(sys.argv) > 1:
    root = Path(sys.argv[1]).resolve()
    assert root.is_relative_to(sandbox)
    api = WebAlarmApi(root)
    status, data = api.dispatch("GET", "/ultra/model-cards")
    assert status == 200
    print(json.dumps(dict(child=os.getpid(), read=project(data["cards"], sys.argv[2:]))))
else:
    from test_web_alarm_api_model_diagnostics import ModelDiagnostics
    case = ModelDiagnostics("test_completed_diagnostic_publishes_late_without_replacing_newer_result")
    case.setUp()
    try:
        case.test_completed_diagnostic_publishes_late_without_replacing_newer_result()
        api = case.case.api
        status, data = api.dispatch("GET", "/ultra/model-cards")
        assert status == 200
        mids = [c["model_id"] for c in data["cards"] if c.get("last_output")]
        before = project(data["cards"], mids)
        assert sorted(c["indicator"] for c in before) == ["GREEN", "RED_CROSS", "UNKNOWN"]
        assert len(case.observed) == 6
        snapshot = case.cards.checks_path.read_bytes()
        case.server.shutdown()
        case.server.server_close()
        path = (case.case.root / "registry").resolve()
        args = [sys.executable, "-B", "-X", "utf8", guard, "script", str(Path(__file__).resolve()), str(path), *mids]
        data = json.loads(subprocess.check_output(args, timeout=50))
        assert data["child"] != os.getpid()
        assert before == data["read"] and snapshot == case.cards.checks_path.read_bytes()
        print(json.dumps(dict(fresh_python=True, server_stopped=True, matches=3, read_only=True, reads=before),
                         ensure_ascii=False))
    finally:
        case.doCleanups()
