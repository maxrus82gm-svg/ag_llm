"""Isolated ordinary server: 75 origin denials and one lost final response.
This intentional abort is a control. It does not explain an earlier, uninstrumented timeout."""
from pathlib import Path
import hashlib,threading,os,time,json,struct,socket
from unittest.mock import patch
from http.client import HTTPConnection
from test_web_alarm_ordinary_application import CloudRuApplicationTests
from web_alarm.server import _JsonHandler
from ultra_budget_ledger import BudgetLedger
import context_storage as core
box=Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve()
assert __debug__ and Path.cwd().parent==box.parent
origin=time.perf_counter()
def event(name,**kw):
    print("TIMELINE",json.dumps(dict(at_ms=round(1000*(time.perf_counter()-origin),3),event=name,**kw)),flush=True)
f=CloudRuApplicationTests('test_standard_uses_configured_cloudru_through_shared_turn')
f.setUp()
try:
    server,read,write,base,ws,cid=f.app()
    f.select(server,write,base)
    root=Path(f.api.registry.get(ws).workspace_root)
    assert root.resolve().is_relative_to(box)
    wid=core.read_workspace_identity_bounded(root)['workspace_id']
    ledger=BudgetLedger(root,wid)
    def before():
        return {p.relative_to(root):hashlib.sha256(p.read_bytes()).digest() for p in root.rglob('*') if p.is_file()}
    files=before()
    for i in range(75):
        code,error=f.http(server,'POST',base+'/turns',f.body(),{k:v for k,v in write.items() if k.lower()!='origin'})
        assert code==403 and error['error']['code']=='ultra_chat_forbidden'
    assert files==before() and not ledger.recover().attempts and not [m for m,_,_ in f.calls if m=='POST']
    event('no_origin',requests=75,status=403,attempts=0,writes=0)
    ready=threading.Event()
    release=threading.Event()
    finished=threading.Event()
    send=_JsonHandler._send_json
    serve=_JsonHandler._run
    def track(self):
        try:return serve(self)
        finally:
            if self.command=='POST' and self.path==base+'/turns':finished.set()
    def write_json(self,status,payload):
        if self.command=='POST' and self.path==base+'/turns' and status==200:
            assert payload['state']=='SUCCEEDED'
            event('result_committed')
            ready.set()
            assert release.wait(5)
        try:
            event('write',status=status)
            return send(self,status,payload)
        except OSError as err:
            event('delivery_error',winerror=getattr(err,'winerror',None))
            raise
    body=f.body()
    with patch.object(_JsonHandler,'_run',track),patch.object(_JsonHandler,'_send_json',write_json):
        conn=HTTPConnection('127.0.0.1',server.server_port,timeout=12)
        event('client_POST',f5=False)
        conn.request('POST',base+'/turns',json.dumps(body).encode(),{'Content-Type':'application/json',**write})
        try:
            assert ready.wait(22)
            conn.sock.setsockopt(socket.SOL_SOCKET,socket.SO_LINGER,struct.pack('HH',1,0))
            conn.close()
            event('client_closed')
        finally:release.set()
        assert finished.wait(5)
    status,turn=f.http(server,'GET',base+'/turns/by-key/'+body['idempotency_key'],headers=read)
    assert status==200 and turn['state']=='SUCCEEDED'
    assert len(ledger.recover().attempts)==len([m for m,_,_ in f.calls if m=='POST'])==1
    assert len(core.read_chat_history_bounded(root,cid)['messages'])==2
    event('verified',status=status,rows=2,attempts=1,calls=1)
finally:
    event('server_cleanup')
    f.doCleanups()
    event('server_stopped')

