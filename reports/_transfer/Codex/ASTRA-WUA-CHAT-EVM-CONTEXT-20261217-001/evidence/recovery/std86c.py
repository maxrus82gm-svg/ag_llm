from pathlib import Path
import tempfile, time, sys, os, json,subprocess
from unittest.mock import patch
from types import SimpleNamespace
import httpx
import context_storage as core
from web_alarm.turn_service import TurnService as TS, identities
from web_alarm.cloudru_transport import BASE_URL, WIRE_MODEL
from web_alarm.server import WebAlarmApi, UI_VERSION
from test_web_alarm_ordinary_application import CloudRuApplicationTests
from ultra_budget_ledger import BudgetLedger
from web_alarm import chat_recovery_writer as rw
from test_web_alarm_chat_recovery import until
sandbox=Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve()
fixture='test_standard_uses_configured_cloudru_through_shared_turn'
def configure(server):
 server.web_alarm_instance={'profile':'standard','ui_version':UI_VERSION}
 server.web_alarm_launch=SimpleNamespace(standard=True)
def sender(label):
 f=CloudRuApplicationTests(fixture)
 f.setUp()
 f.key='SYNTHETIC-screen-86'
 assert f.root.resolve().is_relative_to(sandbox)
 def exchange(request):
  assert str(request.url)==BASE_URL+('/models' if request.method=='GET' else '/chat/completions')
  if request.method=='GET':return httpx.Response(200,json={'data':[{'id':WIRE_MODEL}]})
  assert request.method=='POST'
  with (sandbox/(label+'.calls')).open('a') as h:h.write('1')
  data=[dict(model=WIRE_MODEL,choices=[dict(index=0,delta=dict(content='Ответ 🌱'), finish_reason='stop')]),dict(choices=[],usage=dict(prompt_tokens=5,completion_tokens=7,total_tokens=12))]
  s=''.join('data: '+json.dumps(x,ensure_ascii=False)+'\n\n' for x in data)+'data: [DONE]\n\n'
  return httpx.Response(200,headers={'Content-Type':'text/event-stream'},text=s)
 try:
  with patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport",side_effect=lambda **opts:httpx.MockTransport(exchange)):
   server,read,write,base,ws,cid=f.app(factory=False)
   configure(server)
   root,wid=server.web_alarm_ultra_chat._writable_workspace(core,ws)
   assert Path(root).resolve().is_relative_to(sandbox)
   f.api.model_cards.save_external_api(dict(base_revision=f.api.model_cards.external_api()['revision'],title='Synthetic STANDARD',api_key=f.key,timeout_seconds=30))
   status,check=f.check_model(server,write)
   assert check.get('outcome')=='CATALOG_VERIFIED',(status,check.get('error',{}).get('code'),check.get('outcome'))
   assert f.http(server,"POST",base+"/model",{"model_ref":f.model},write)[0]==200
   body=f.body()
   (sandbox/(label+'.json')).write_text(json.dumps([str(f.root),str(root),wid,cid,base,body]),'utf8')
   commit=TS._commit
   drafts=[]
   real=rw.Draft.publish
   def save(d,text):
    real(d,text)
    drafts.append(d)
   def fail(root,turn,role,text):
    if role=='assistant' and label=='pre':
     until(lambda:drafts and drafts[-1].confirmed==len('Ответ 🌱'.encode()))
     os._exit(47)
    commit(root,turn,role,text)
    if role=='assistant' and label=='post':
     until(lambda:drafts and drafts[-1].confirmed==len('Ответ 🌱'.encode()))
     os._exit(47)
   with patch.object(TS,'_commit',staticmethod(fail)),patch.object(rw.Draft,'publish',save):
    status,result=f.http(server,'POST',base+'/turns',body,write,timeout=32)
    assert label=='ok' and status==200 and result['state']=='SUCCEEDED',(status,result.get('state'),result.get('error',{}).get('code'))
    os._exit(47)
 finally:f.doCleanups()
def check(label):
 script=Path(__file__).resolve()
 res=subprocess.run([sys.executable,'-B','-X','utf8','reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py','script',str(script),label],capture_output=True,timeout=55)
 assert res.returncode==47,(res.returncode,res.stderr[-800:])
 time.sleep(.45)
 reg,root,wid,cid,base,body=json.loads((sandbox/(label+'.json')).read_text('utf8'))
 root=Path(root)
 assert Path(root).resolve().is_relative_to(sandbox) and Path(reg).resolve().is_relative_to(sandbox)
 f=CloudRuApplicationTests(fixture)
 f.setUp()
 try:
  f.api=WebAlarmApi(Path(reg)/'registry')
  new=f.serve()
  configure(new)
  _,r,w=f.tokens(new)
  key=body['idempotency_key']
  tid=identities(wid,cid,key)['turn_id']
  ts=TS(test_roots=[root])
  with ts._read_session(root,wid,cid):
   turn=ts._load(root,wid,cid,tid)
   records=ts._records(root,turn)
   terminal=ts._offline_evidence(turn,records)
   print('CASE',label,'summary',turn['state'],'event',terminal[0],terminal[1].get('answer'),flush=True)
  def view():
   out=[]
   for sub in ['/turns/by-key/'+key,'/turns/latest','/messages']:
    st,v=f.http(new,'GET',base+sub,headers=r,timeout=15)
    v=v.get('turn') or v
    out.append(dict(status=st,state=v.get('state'),answer=v.get('answer'),draft=v.get('draft_answer'),confirmed=v.get('confirmed_bytes'),messages=[m['role'] for m in v.get('messages',[])],err=v.get('error',{}).get('code')))
   return out
  def count():
   return [len(core.read_chat_history_bounded(root,cid)['messages']),len((sandbox/(label+'.calls')).read_text()),[x.state for x in BudgetLedger(root,wid).recover().attempts]]
  print('REOPEN',view(),count(),flush=True)
  if label!='ok':
   recovered=ts.recover_existing_ordinary(root,wid,cid,body,provider_mode='CLOUDRU_REAL')
   print('SETTLE',recovered['state'],view(),count(),flush=True)
 finally:f.doCleanups()
if len(sys.argv)>1:sender(sys.argv[1])
else:
 with patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport",side_effect=AssertionError('no external calls on restore')):
  for stage in ['ok','pre','post']:check(stage)
