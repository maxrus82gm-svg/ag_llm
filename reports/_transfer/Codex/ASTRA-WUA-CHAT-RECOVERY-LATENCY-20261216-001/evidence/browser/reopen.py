"""Restart a disposable STANDARD owner and inspect its browser before any subsequent send."""
import os,sys,subprocess,json,time
from pathlib import Path
from test_web_alarm_chat_recovery import StandardRestart

box=Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve()
assert box.parent==Path.cwd().parent and __debug__ and sys.argv[1] in ('edge','chrome')
for phase in ('pre','post'):
    t=StandardRestart()
    try:
        t.setUp()
        t.interrupt(phase)
        server=t.start()
        folder=box/phase
        folder.mkdir()
        assert len(t.ledger.recover().attempts)==1
        selection=dict(workspace=t.base.split('/')[4],chat=t.cid)
        stored=dict(key=t.body['idempotency_key'],model=t.body['model_ref'],text=t.body['text'])
        args=['node',Path(__file__).with_suffix('.cjs'),folder/'edge',f'http://127.0.0.1:{server.server_port}/#chat',
              folder,sys.argv[1],json.dumps(selection),json.dumps(stored),phase]
        result=subprocess.run(args,capture_output=True,timeout=80,creationflags=subprocess.CREATE_NO_WINDOW,
                     env={**os.environ,**getattr(sys,'_browser_os_paths',{})})
        print(phase,result.stdout.decode('utf8','replace'),flush=True)
        assert result.returncode==0
        t.verify(t.start())
        print(phase,'PASS, provider calls still 1',flush=True)
    finally:t.doCleanups()


