"""One side of the interleaved HDD test. Only typed synthetic choices are accepted."""
import json
import os
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import context_storage as core
from test_web_alarm_colibri_standard_wiring import StandardWiringTests
from ultra_budget_ledger import BudgetLedger
from web_alarm.cloudru_transport import MODEL_ID
from web_alarm.standard_live import prepare_personal_chat

scope = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
assert __debug__ and scope.parent == Path.cwd().parent and scope.name.startswith("alternate")
case = StandardWiringTests()
case.setUp()
try:
    personal, root, wid = prepare_personal_chat(case.api)
    assert Path(root).resolve().is_relative_to(scope)
    case.api.model_cards.save_external_api(dict(base_revision=case.api.model_cards.external_api()['revision'],
        title="Synthetic link", api_key="SYNTHETIC-only-90", timeout_seconds=30))
    server = case.serve()
    server.web_alarm_instance = {'profile': 'standard'}
    server.web_alarm_launch = SimpleNamespace(standard=True)
    _, read_headers, write_headers = case.tokens(server)
    path = f'/ultra/chat/workspaces/{personal.workspace_id}/chats'
    cid = 'chat_'+uuid4().hex
    assert case.http(server, 'POST', path, dict(chat_id=cid, initialize_workspace=True), write_headers)[0] == 201
    url = f'{path}/{cid}/model'
    models = dict(pro='gigachat_2_pro', ultra='gigachat_ultra', cloud=MODEL_ID,
                  local=case.bridge.targets[0]['target_id'])
    assert case.http(server, 'POST', url, {'model_ref': models['pro']}, write_headers)[0] == 200
    print('ALTERNATE READY', flush=True)
    service = server.web_alarm_ultra_chat
    original = service.chat_model
    fsync = os.fsync
    clock = time.perf_counter
    tracked = threading.local()
    result = []
    def choose(ws, cid, *args):
        if not args:
            return original(ws, cid)
        tracked.pulses = []
        start = clock()
        try:
            return original(ws, cid, *args)
        finally:
            result.append(dict(server=(clock()-start)*1000, writes=len(tracked.pulses),
                               fsync=sum(tracked.pulses)))
            tracked.pulses = None
    def flush(fd):
        start = clock()
        try:
            return fsync(fd)
        finally:
            if getattr(tracked, "pulses", None) is not None:
                tracked.pulses.append((clock()-start)*1000)
    previous = 'pro'
    with patch.object(service, 'chat_model', choose), patch.object(os, 'fsync', flush):
        for command in sys.stdin:
            selected = command.strip()
            if selected == 'verify':
                assert not case.posts and not core.load_chat_messages(root, cid)
                assert not BudgetLedger(root,wid).recover().attempts
                view = case.http(server, 'GET', url, headers=read_headers)[1]
                assert view['model_ref']==models[previous] and view['persisted'] and view['enrolled']
                print('ALTERNATE PASS owner, saved model, zero dispatch, zero RAW, zero spend', flush=True)
                break
            assert selected in models and selected != previous
            begin = clock()
            status, view = case.http(server, 'POST', url, {'model_ref': models[selected]}, write_headers)
            end = clock()
            assert status==200 and view['model_ref']==models[selected] and view['persisted'] and view['enrolled']
            assert len(result)==1 and result[0]['writes']==1
            print('ALTERNATE ROW '+json.dumps(dict(previous=previous, selected=selected, http=(end-begin)*1000, **result.pop())), flush=True)
            previous=selected
finally:
    case.doCleanups()
