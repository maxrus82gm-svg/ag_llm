"""Instrument the original selector. No change to HTTP timeout, storage, transport or model."""
import json,sys,os,time,unittest
from pathlib import Path
from unittest.mock import patch
from web_alarm.server import _JsonHandler
from test_web_alarm_colibri_standard_wiring import StandardWiringTests as Case

assert __debug__ and Path.cwd().parent==Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve().parent
epoch=time.monotonic()
def event(tag,**extra):
    print('TRACE',json.dumps(dict(ms=round((time.monotonic()-epoch)*1000,3),what=tag,**extra)),flush=True)
http,send,serve=Case.http,_JsonHandler._send_json,Case.serve
def observed_http(self,server,method,path,*args,**kwargs):
    if not path.endswith('/turns'):return http(self,server,method,path,*args,**kwargs)
    event('CLIENT_BEGIN',method=method)
    try:
        status,body=http(self,server,method,path,*args,**kwargs)
        event('CLIENT_END',status=status,state=body.get('state'),count=len(self.posts))
        return status,body
    except Exception as e:
        event('CLIENT_ERROR',error=type(e).__name__,count=len(self.posts))
        raise
def observed_send(self,status,payload):
    is_turn=self.path.endswith('/turns')
    if is_turn:event('WRITE',status=status,state=payload.get('state'))
    try:return send(self,status,payload)
    except OSError as e:
        event('WRITE_FAILED',status=status,error=type(e).__name__,winerror=getattr(e,'winerror',None))
        raise
def observed_server(self,**kwargs):
    self.addCleanup(event,'SERVER_CLOSED')
    server=serve(self,**kwargs)
    self.addCleanup(event,'CLEANUP_BEGINS')
    return server
with patch.object(Case,'http',observed_http),patch.object(Case,'serve',observed_server),patch.object(_JsonHandler,'_send_json',observed_send):
    result=unittest.TextTestRunner(verbosity=2).run(Case('test_per_chat_target_choice_and_ordered_context'))
    assert result.wasSuccessful()

