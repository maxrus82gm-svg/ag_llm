"""Positive and negative controls for orderly shutdown. Only a temporary server is used."""
import os, threading, time
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from test_web_alarm_chat_recovery import HttpRecovery
from web_alarm.server import _JsonHandler
from ultra_budget_ledger import BudgetLedger
import context_storage

assert __debug__
case=HttpRecovery()
case.setUp()
try:
    case.original=case.f.factory._cloudru_fixture
    server,read,write,base,root,wid,cid=case.fixture()
    assert Path(root).resolve().is_relative_to(Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve())
    orig=_JsonHandler._send_json
    ready=threading.Event()
    release=threading.Event()
    def defer(self,code,body):
        if self.server is server and self.path==base+'/turns':
            assert code==200 and body['state']=='SUCCEEDED'
            ready.set()
            assert release.wait(25)
        return orig(self,code,body)
    def stop():
        return case.f.http(server,'POST','/ui/shutdown',{'confirmation':'SHUTDOWN WEB ALARM'},write,timeout=12)
    with patch.object(_JsonHandler,'_send_json',defer),ThreadPoolExecutor(1) as pool:
        result=pool.submit(case.f.http,server,'POST',base+'/turns',case.f.body(),write,timeout=40)
        try:
            assert ready.wait(23)
            begin=time.monotonic()
            code,data=stop()
            seconds=time.monotonic()-begin
            print('active',seconds,code,data['error']['code'])
            assert code==409 and data['error']['code']=='chat_recovery_pending' and seconds>=3.9
            assert not server.web_alarm_shutdown_tracker['stopping']
        finally:
            release.set()
        assert result.result()[0]==200
    assert stop()[0]==202
    assert len(BudgetLedger(root,wid).recover().attempts)==1
    assert len(context_storage.read_chat_history_bounded(root,cid)['messages'])==2
    print('PASS 409 kept server running; 202 after drain; 1 attempt, 2 RAW')
finally:
    case.doCleanups()
