"""Crash only the synthetic child. No physical loss-of-power test."""
from pathlib import Path
import os,json,sys,subprocess
from unittest.mock import patch
from test_web_alarm_ordinary_application import ApplicationTests
from web_alarm.server import WebAlarmApi
from web_alarm.ordinary_provider import OrdinaryApplicationChatService, OrdinaryProviderFactory
from ultra_budget_ledger import BudgetLedger
import context_storage

box=Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve()
assert __debug__ and box.parent == Path.cwd().parent
def reopen():
    data=json.loads((box/'fixture.json').read_bytes())
    directory=Path(data['registry']).resolve()
    assert directory.is_relative_to(box)
    api=WebAlarmApi(directory)
    return OrdinaryApplicationChatService(api.registry, OrdinaryProviderFactory(), api=api),data['ws'],data['cid']

if len(sys.argv)>1:
    phase=sys.argv[1]
    assert phase in ('before','after')
    chat,workspace,cid=reopen()
    def before(fd):
        os._exit(51)
    original=context_storage._replace_verified
    def after(*args):
        original(*args)
        os._exit(52)
    with (patch('os.fsync',before) if phase=='before' else patch.object(context_storage,'_replace_verified',after)):
        chat.chat_model(workspace,cid,{'model_ref':'gigachat_2_max'})
    raise AssertionError('no interruption')

test=ApplicationTests()
test.setUp()
try:
    ws,cid=test.create_chat('synthetic crash')
    (box/'fixture.json').write_text(json.dumps(dict(registry=str(test.api.registry.storage_root),ws=ws,cid=cid)),encoding='utf-8')
    chat,workspace,cid=reopen()
    chat.chat_model(workspace,cid,{'model_ref':'gigachat_2_pro'})
    root,wid=chat._writable_workspace(context_storage,workspace)
    assert Path(root).resolve().is_relative_to(box)
    for phase,code,model in [('before',51,'gigachat_2_pro'),('after',52,'gigachat_2_max')]:
        result=subprocess.run([sys.executable,'-B','-X','utf8','reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py','script',str(Path(__file__).resolve()),phase],
                              capture_output=True,timeout=60)
        assert result.returncode==code,result.stderr[-900:]
        chat,workspace,cid=reopen()
        info=chat.chat_model(workspace,cid)
        assert info['model_ref']==model and info['enrolled'] and info['persisted'],info
        assert not BudgetLedger(root,wid).recover().attempts
        assert not context_storage.load_chat_messages(root,cid)
        print(phase,'child',code,'reopen',model,'0 calls / 0 RAW',flush=True)
finally:
    test.doCleanups()
