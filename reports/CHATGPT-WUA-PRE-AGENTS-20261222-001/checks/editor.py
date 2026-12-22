"""STANDARD editor. Use DPAPI on synthetic keys and a disposable server profile only."""
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from test_web_alarm_api_model_diagnostics import ModelDiagnostics, SECOND, cloudru_model_id, confirmation, ROUTE
from test_web_alarm_api_profiles import draft, selection
from web_alarm.model_cards import ModelCardsStoreError

box = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
out = Path(sys.argv[1]).resolve()
assert __debug__ and box.parent == Path.cwd().parent == out.parent and not out.exists()
out.mkdir()
case = ModelDiagnostics("test_exact_context_identity_ledger_replay_and_zero_working_history")
try:
    case.setUp()
    cards = case.cards
    assert cards.settings_path.resolve().is_relative_to(box)
    row = dict(base_revision=cards.external_api()["revision"], api_profile="main",
               connection=draft(None, title="Studio sample", diagnostic_limit_chars=1000,
                                api_key="SYNTHETIC-Studio", test_message="test"),
               selections=[selection(SECOND, True, True, overview=True)])
    status, saved = case.case.http(case.server, "POST", ROUTE, row, case.write)
    assert status == 200
    pid = saved["saved_profile_id"]
    mid = cloudru_model_id(pid, SECOND)
    code, result = case.send(mid, confirmation(cards, mid, 'test'))
    assert code == 200 and result["outcome"] == "CONFIRMED" and len(case.observed) == 1
    save, write = cards.save_external_api, cards._write
    attempts, errors = [], []
    def observe(data):
        connection = data.get("connection") or {}
        title = connection.get("title")
        assert "api_key" not in connection
        attempts.append((data.get("api_profile"), title, connection.get("timeout_seconds")))
        if title != "No disk":
            return save(data)
        previous = cards.settings_path.read_bytes()
        def deny(path, body):
            if path == cards.settings_path:
                errors.append("store")
                raise ModelCardsStoreError("synthetic read-only store")
            write(path, body)
        with patch.object(cards, "_write", deny):
            try:
                return save(data)
            finally:
                assert previous == cards.settings_path.read_bytes()
    with patch.object(cards, "save_external_api", observe):
        cmd = ["node", Path(__file__).with_suffix(".cjs"), "chrome" if "Chrome" in out.name else "edge",
               f"http://127.0.0.1:{case.server.server_port}/#evm", pid, mid, SECOND]
        run = subprocess.run(cmd, env={**os.environ, **getattr(sys, "_browser_os_paths", {})},
                             timeout=240, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        print((run.stdout + run.stderr).decode("utf8","replace"), flush=True)
        print("WRITES", attempts, "REFUSALS", errors, "MOCK", len(case.observed), flush=True)
        assert run.returncode == 0
    assert errors == ["store"] and sum(t=="Saved once" for _,t,_ in attempts) == 1
    assert all(owner == "main" for owner, _, _ in attempts) and len(case.observed) == 1
    directory = cards.external_api()["constructor"]
    p = directory["profiles"][pid]
    assert p["credential_state"] == "VALID" and p["enabled"]
    assert all(directory["models"][mid][flag] for flag in ("chat", "blueprints", "overview"))
    print("PASS persisted, one scripted diagnostic, no automatic generation")
finally:
    case.doCleanups()
