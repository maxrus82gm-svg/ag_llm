"""OFFLINE only. Temporary STANDARD, synthetic DPAPI and synthetic SSE. No live option."""
from pathlib import Path
import tempfile,os,sys,hashlib,threading,subprocess,json,time,uuid,datetime
box=Path(__file__).resolve().parent
repo=Path.cwd()
scratch=Path(sys.argv[1]).resolve()
assert __debug__ and scratch.parent==repo/'reports/_local'
tree=scratch/'final'
out=scratch/'simulated-edge'
for f, item in json.loads((box/'sources.json').read_bytes())['files'].items():
    assert hashlib.sha256((tree/f).read_bytes()).hexdigest()==item['bytes_sha256']
out.mkdir(exist_ok=False)
os.chdir(tree)
sys.path.insert(0,str(tree))
edge_env={k:v for k,v in os.environ.items() if k.upper() in ('USERPROFILE','PROGRAMDATA','APPDATA','LOCALAPPDATA','ALLUSERSPROFILE','USERNAME','USERDOMAIN','HOMEDRIVE','HOMEPATH','PUBLIC')}
for k in list(os.environ):
    if k.upper() not in ('PATH','SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','PATHEXT','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','OS','TEMP','TMP','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMW6432','COMMONPROGRAMFILES','COMMONPROGRAMFILES(X86)','LANG'):
        del os.environ[k]
def sha(data):
    return hashlib.sha256(data).hexdigest()
mid='cloudru_gigachat4_708b'
pid='cloudru-default'
wire='GigaChat/GigaChat-4-708B-A41'
msg='Ответь одним словом «Принято».'
endpoint='https://foundation-models.api.cloud.ru/v1/chat/completions'
receipt=dict(mode='DRY TRANSPORT',started=datetime.datetime.now().astimezone().isoformat(),
             profile='standard',model_id=mid,wire=wire,profile_id=pid,post_count=0,history_included=False)
with tempfile.TemporaryDirectory(prefix="evm-ui-") as tmp:
    path=Path(tmp).resolve()
    for k in ('LOCALAPPDATA','APPDATA','USERPROFILE','HOME','TEMP','TMP'):
        os.environ[k]=str(path)
    tempfile.tempdir=str(path)
    from web_alarm.server import WebAlarmApi,create_server,UI_VERSION
    from web_alarm.launcher import standard_launch
    from web_alarm.instance_control import register,unregister
    from web_alarm.external_api_secrets import write_credential,protect_secret
    from web_alarm.model_cards import SETTINGS_SCHEMA,SCHEMA_VERSION
    from web_alarm.ordinary_provider import _OrdinaryTurnChecker,DIAGNOSTICS
    from web_alarm.turn_service import identities
    from ultra_budget_ledger import BudgetLedger
    import httpx
    api=WebAlarmApi(path/'WebAlarmWorkspace')
    cards=api.model_cards
    owner=uuid.uuid4().hex
    profile=dict(provider='cloudru',protocol='openai-chat',credential_revision=2,credential_id=uuid.uuid4().hex,
                 enabled=True,timeout_seconds=30,diagnostic_limit_chars=1000)
    row=dict(profile_id=pid,provider_model_id=wire)
    revision=2
    sealed=protect_secret('SYNTHETIC-EVM-UI-SESSION')
    profile.update(title='Cloud.ru',api_profile=owner,test_message=msg)
    write_credential(cards.settings_path.parent,profile['credential_id'],sealed)
    cards._write(cards.settings_path,dict(schema=SETTINGS_SCHEMA,version=SCHEMA_VERSION,revision=revision,
        api_profiles={owner:{'title':'Проверка'}},profiles={pid:profile},models={mid:row}))
    assert cards.external_pin(mid) and cards.card(mid)['enabled']
    server=create_server(api,host='127.0.0.1',port=0)
    server.web_alarm_launch=standard_launch()
    register(server,profile=server.web_alarm_launch.name,storage=str(api.storage_root),ui_version=UI_VERSION)
    service=server.web_alarm_ultra_chat
    assert service._registered_standard()
    nonce=[]
    saved_confirm=_OrdinaryTurnChecker.confirm
    def confirm(self,store,identity,preview):
        assert not nonce and identity==mid and preview['api_profile']==owner and preview['provider_model_id']==wire
        assert preview['profile_id']==pid and preview['message']==msg and preview['provider_id']=='cloudru'
        nonce.append(preview['request_id'])
        receipt['preview']=dict(message=msg,length=len(msg),confirmed_profile_and_model=True)
        result=saved_confirm(self,store,identity,preview)
        receipt['outcome']=result['outcome']
        return result
    _OrdinaryTurnChecker.confirm=confirm
    lock=threading.Lock()
    async def once(self,request):
        with lock:
            assert request.method=='POST' and str(request.url)==endpoint and len(nonce)==1
            payload=json.loads(request.content)
            assert payload['model']==wire and payload['messages']==[dict(role='user',content=msg)]
            assert set(payload)<={'model','messages','stream','max_tokens','stream_options','temperature'}
            assert receipt['post_count']==0 and 'authorization' in request.headers
            receipt.update(post_count=1,request=payload,url=endpoint,body_sha256=sha(request.content))
        body=[dict(model=wire,choices=[dict(index=0,delta={'content':'ИМИТАЦИЯ'},finish_reason='stop')]),
              dict(choices=[],usage={'prompt_tokens':10,'completion_tokens':2,'total_tokens':12})]
        class Stream(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield (''.join('data: '+json.dumps(v)+'\n\n' for v in body)+'data: [DONE]\n\n').encode()
        response=httpx.Response(200,headers={'Content-Type':'text/event-stream'},stream=Stream())
        receipt['http_status']=response.status_code
        return response
    httpx.AsyncHTTPTransport.handle_async_request=once
    worker=threading.Thread(target=server.serve_forever,daemon=True)
    worker.start()
    try:
        job=subprocess.run(['node',box/'play_ws.cjs',path/'edge','http://127.0.0.1:%s/#evm'%server.server_port,out,wire,msg],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=170,env={**os.environ,**edge_env},creationflags=subprocess.CREATE_NO_WINDOW)
        receipt.update(browser_exit=job.returncode,ui=job.stdout.decode('utf-8','replace')[:220].strip())
        print(receipt['ui'],job.returncode,flush=True)
        if nonce and receipt['post_count']:
            _,root,wid=service._consent_workspace()
            assert root.is_relative_to(path)
            attempt=identities(wid,DIAGNOSTICS,nonce[0])['attempt_id']
            proof,data=BudgetLedger(root,wid).reservation(attempt)
            receipt.update(ledger=proof.record.state,exact_wire=sha(data["wire_utf8"].encode())==receipt['body_sha256'])
            status=cards.card(mid)
            receipt.update(api=status['api']['reason'],reply=status.get('last_diagnostic_reply','')[:240])
    finally:
        server.shutdown();server.server_close();unregister(server)
        receipt['finished']=datetime.datetime.now().astimezone().isoformat()
        (out/'result.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
        print(receipt.get('outcome'),receipt['post_count'],receipt.get('http_status'),receipt.get('api'),flush=True)
assert receipt['post_count']==1 and receipt['outcome']=='CONFIRMED' and receipt['browser_exit']==0 and receipt['exact_wire'] and not path.exists()
