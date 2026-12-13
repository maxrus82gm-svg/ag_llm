"""Instrument the original browser, HTTP, Turn, RAW and ledger paths on synthetic Windows data."""
import asyncio
import contextlib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import httpx
import context_storage as core
from test_web_alarm_ordinary_application import CloudRuApplicationTests
from web_alarm.server import UI_VERSION, _JsonHandler
from web_alarm.cloudru_transport import BASE_URL, WIRE_MODEL
from web_alarm.turn_service import TurnService as T
from web_alarm.ordinary_chat_bridge import OrdinaryCoreAdapter
from ultra_budget_ledger import BudgetLedger

clock = time.perf_counter
here = Path(__file__).resolve().parent
output = Path(sys.argv[1]).resolve()
assert __debug__ and output.parent == Path.cwd().parent and os.environ.get("CODEX_REVIEW_SANDBOX")
profile = Path(os.environ["CODEX_REVIEW_SANDBOX"]) / "edge"
assert not profile.exists()
output.mkdir(exist_ok=False)
baseline = Path.cwd().name == "base"
from test_web_alarm_api_model_diagnostics import ModelDiagnostics, draft, selection, ROUTE, SECOND, cloudru_model_id

case=ModelDiagnostics()
case.setUp()
try:
    c, server=case.case,case.server
    server.web_alarm_instance["ui_version"]=UI_VERSION
    def save(**fields):
        status, saved=c.http(server,"POST",ROUTE,
            dict(base_revision=case.cards.external_api()["revision"],**fields),case.write)
        assert status==200,status
        return saved
    owner=save(new_api_profile="Личный")["saved_api_profile"]
    pid=save(api_profile=owner,connection=draft(diagnostic_limit_chars=1000,title="Cloud demo",api_key="SYNTHETIC-only-visibility"),
             selections=[selection(x,True,True) for x in (WIRE_MODEL,SECOND)])["saved_profile_id"]
    mid=cloudru_model_id(pid,WIRE_MODEL)
    assert c.http(server,"POST",case.base+"/model",{"model_ref":mid},case.write)[0]==200
    ws,chat_id=case.base.split("/")[-3::2]
    args=["node",here/"visibility.cjs",profile,"http://127.0.0.1:%s/#chat"%server.server_port,output,
          ws,chat_id,owner,mid,str(int(baseline))]
    job=subprocess.run(args,capture_output=True,timeout=195,creationflags=subprocess.CREATE_NO_WINDOW,
                       env={**os.environ,**getattr(sys,"_browser_os_paths",{})})
    print(job.stdout.decode("utf8","replace"),flush=True)
    assert not case.observed
    assert job.returncode==0
    print("PASS synthetic / no provider calls")
finally:
    case.doCleanups()
