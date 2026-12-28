"""W61D local acceptance; real installed programs, synthetic loopback engine."""
import concurrent.futures
import hashlib
import http.server as http_server
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
import uuid

from delivery import Delivery, atomic, read_json, sha

R=Path(__file__).resolve().parent.parent
D=R/'_ultra_agent_test'/'W61D'; RUN_BASE=D/'run'/'w62gui'; RUN=Path(os.environ.get('W61D_BUILD_DIR',str(RUN_BASE))).resolve()
REPORT_BASE=R/'reports'/'_local'/'SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001';REPORT=Path(os.environ.get('W61D_TEST_REPORT_DIR',str(REPORT_BASE/('run-'+uuid.uuid4().hex[:12])))).resolve()
if not RUN.is_relative_to(RUN_BASE.resolve()) or not REPORT.is_relative_to(REPORT_BASE.resolve()):raise ValueError('test paths outside W61D scope')
(RUN/'temp').mkdir(exist_ok=True);REPORT.mkdir(exist_ok=True,parents=True)
BASE=RUN/('matrix-'+uuid.uuid4().hex[:8]); BASE.mkdir()
ROWS=[]; ROOTS={}
ENV={**os.environ,'TEMP':str(RUN/'temp'),'TMP':str(RUN/'temp'),'PYTHONDONTWRITEBYTECODE':'1','PYTHONUTF8':'1'}
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}))


def must(ok,message):
    if not ok:raise AssertionError(str(message))


def case(name,kind,fn):
    start=time.monotonic()
    try: result={'status':'PASS','evidence':fn()}
    except Exception as exc:result={'status':'FAIL','evidence':repr(exc)}
    row={'name':name,'kind':kind,**result,'seconds':round(time.monotonic()-start,2)}
    ROWS.append(row);print(json.dumps(row,ensure_ascii=True),flush=True);atomic(REPORT/'deferred-results.json',ROWS)


def wait(fn,timeout=40):
    end=time.monotonic()+timeout;last=None
    while time.monotonic()<end:
        try:
            last=fn()
            if last:return last
        except (OSError,ValueError,KeyError):pass
        time.sleep(.15)
    raise TimeoutError(repr(last))


def cmd(args,label,timeout=180):
    p=subprocess.run([str(x) for x in args],cwd=RUN,env=ENV,capture_output=True,timeout=timeout)
    (REPORT/(label+'.log')).write_bytes(p.stdout+b'\nSTDERR\n'+p.stderr)
    return p


def install(roles,root,label):
    # Studio payload has many fsynced files; on HOME the three-role install
    # exceeded 180 s under concurrent I/O. Preserve that timeout evidence,
    # permit a longer diagnostic run without weakening the assertions.
    r=cmd([RUN/'Setup.exe','--root',root,'--roles',','.join(roles)],label,timeout=360)
    must(r.returncode==0,(r.returncode,r.stdout[-600:],r.stderr[-600:]));data=json.loads(r.stdout)
    must(data['result']=='installed',data)
    return data


def matrix(roles):
    label='-'.join(roles);root=BASE/('\u041f\u0440\u043e\u0431\u0430 '+label);ROOTS[label]=root
    result=install(roles,root,'components-'+label)
    got={p.name for p in root.iterdir() if p.is_dir()};must(got==set(roles),got)
    for role in roles:
        must((root/role/'Data').is_dir(),role)
        if role=='Manager':must(Delivery(root/role).state()['active']=='A','A is not installed')
        else:must((root/role/'Program'/'runtime'/'python.exe').is_file(),role)
    return {'roles':sorted(got),'root':str(root),'versions':sorted(result['roles'])}


def repeat():
    root=ROOTS['Client'];sent=root/'Client'/'Data'/'retain.txt';sent.write_text('client-data')
    install(['Client','Studio'],root,'repeat-add');must(sent.read_text()=='client-data','lost data')
    must({x.name for x in root.iterdir() if x.is_dir()}=={'Client','Studio'},'bad roles')
    return {'preserved':sha(sent),'added':'Studio'}


def http(url,path,body=None,csrf=None):
    h={'Content-Type':'application/json','Origin':url}
    if csrf:h['X-Ultra-CSRF']=csrf
    req=urllib.request.Request(url+path,data=None if body is None else json.dumps(body).encode(),headers=h)
    try:
        with OPENER.open(req,timeout=90) as r:return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read())


class Client:
    def __init__(self,program,profile,name,profiles=None,pause=False,fixture=False):
        self.program=program;self.profile=profile;self.name=name;self.proc=None
        # Use the actual protected-directory admission. No substitute ACL.
        py=program/'runtime'/'python.exe';app=program/'app'
        if fixture:
            # Explicit source-chain fixture like the upstream offline_stream_host:
            # only synthetic credentials; not evidence of protected Client startup.
            must(profile.resolve().is_relative_to(RUN.resolve()) and profiles is not None,'fixture outside W61D')
            profile.mkdir(parents=True,exist_ok=False)
        else:
            result=cmd([py,'-I','-B','-c','import sys; from pathlib import Path; import web_client; web_client.ensure_private_dir(Path(sys.argv[1]))',profile],name+'-private')
            must(result.returncode==0,(result.returncode,result.stderr[-700:]))
        if profiles:
            rows=[]
            for mid,port,token in profiles:
                (profile/(mid+'.token')).write_text(token,encoding='ascii')
                shutil.copyfile(RUN/'support'/'loopback-ca.pem',profile/(mid+'.pem'))
                rows.append({'manager_id':mid,'client_id':name,'endpoint':f'https://127.0.0.1:{port}','ca_cert':mid+'.pem','token_file':mid+'.token'})
            atomic(profile/'managers.json',{'managers':rows})
        if pause:
            # Delay immediately BEFORE the genuine SQLite transaction in a
            # test-owned host. No change to signed installed Client files.
            runner=BASE/('delayed_fixture_client.py' if fixture else 'delayed_client.py')
            tail='''\nimport secrets\nassert 'fixture' in folder.name\nserver=web_client.ExclusiveClientServer(('127.0.0.1',0),None)\nserver.RequestHandlerClass=web_client.make_handler(folder,lambda:server.server_port,secrets.token_urlsafe(32))\n(folder/'.web-client.port').write_text(str(server.server_port),encoding='ascii')\ntry:server.serve_forever()\nfinally:server.server_close()\n''' if fixture else 'web_client.run_server(folder,open_browser=False)\n'
            runner.write_text('''import sys,time\nfrom pathlib import Path\nimport web_client\nfolder=Path(sys.argv[1]); original=web_client.append_exchange\ndef delayed(*a,**k):\n (folder/'before-commit').touch()\n end=time.monotonic()+120\n while not (folder/'allow-commit').exists():\n  if time.monotonic()>end: raise RuntimeError('test_gate_timeout')\n  time.sleep(.05)\n return original(*a,**k)\nweb_client.append_exchange=delayed\n'''+tail,encoding='ascii')
            args=[py,'-I','-B',runner,profile]
        else:args=[py,'-I','-B',app/'web_client.py','--config-dir',profile,'--no-browser']
        self.log=REPORT/(name+'-client.log')
        with self.log.open('wb') as f:self.proc=subprocess.Popen([str(x) for x in args],cwd=app,env=ENV,stdout=f,stderr=f,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            def ready():
                if self.proc.poll() is not None:raise RuntimeError(self.log.read_text(encoding='utf8',errors='replace')[-1000:])
                return (profile/'.web-client.port').read_text() if (profile/'.web-client.port').exists() else None
            self.url='http://127.0.0.1:'+wait(ready,25).strip();self.csrf=http(self.url,'/api/session')[1]['csrf']
        except BaseException:self.close();raise

    def get(self,path):return http(self.url,path)
    def post(self,path,body):return http(self.url,path,body,self.csrf)
    def release(self): (self.profile/'allow-commit').touch()
    def close(self):
        if self.proc and self.proc.poll() is None:
            try:self.release();self.post('/api/shutdown',{});self.proc.wait(timeout=12)
            except Exception:self.proc.terminate();self.proc.wait(timeout=10)


def client_launch():
    root=ROOTS['Client'];c=Client(root/'Client'/'Program',root/'Client'/'Data'/'LaunchProfile','launch-client')
    try:
        status,data=c.get('/api/session');must(status==200,'not ready');return {'pid':c.proc.pid,'http':status}
    finally:c.close()


def studio_launch():
    root=ROOTS['Studio']/'Studio';p=root/'Program';temp=root/'Data'/'Temp';temp.mkdir(exist_ok=True)
    log=REPORT/'studio-launch.log';args=[p/'runtime'/'python.exe','-B','-u','-X','utf8','-m','web_alarm.launcher','--config',p/'app'/'web_alarm'/'delivery_test_config.json','--require-test']
    with log.open('wb') as f:proc=subprocess.Popen([str(x) for x in args],cwd=p/'app',env={**ENV,'TEMP':str(temp),'TMP':str(temp)},stdin=subprocess.PIPE,stdout=f,stderr=f,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        def ready():
            s=log.read_text(encoding='utf8',errors='replace');m=re.search(r'ORDINARY_TEST_READY (\{.*\})',s)
            if m:return json.loads(m.group(1))
            if proc.poll() is not None:raise RuntimeError(s[-1600:])
        row=wait(ready,35);must(row['real_available'] is False,'not offline')
        with OPENER.open(row['url'],timeout=5) as r:must(r.status==200,'Studio HTTP failure')
        proc.stdin.write(b'\n');proc.stdin.flush();must(proc.wait(timeout=15)==0,'Studio shutdown');return {'pid':proc.pid,'offline':True,'http':200}
    finally:
        if proc.poll() is None:
            try:proc.stdin.write(b'\n');proc.stdin.flush();proc.wait(timeout=10)
            except Exception:proc.terminate();proc.wait(timeout=10)


class Engine:
    def __init__(self,name):
        self.name=name;self.busy=0;self.count=0;self.enter=threading.Event();self.reply=threading.Event();owner=self
        class Handler(http_server.BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def out(self,v):
                raw=json.dumps(v).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            def do_GET(self):
                if self.path=='/health':return self.out({'status':'ok','scheduler':{'active':owner.busy,'queued':0,'capacity':1},'context_tokens':32768,'max_tokens':4096})
                if self.path=='/v1/models':return self.out({'data':[{'id':'qa-model'}]})
                self.send_error(404)
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length']));owner.count+=1;owner.busy+=1;owner.enter.set()
                try:
                    if not owner.reply.wait(75):self.send_error(503);return
                    return self.out({'choices':[{'message':{'content':'answer-'+owner.name},'finish_reason':'stop'}],'usage':{'prompt_tokens':7,'completion_tokens':5}})
                finally:owner.busy-=1
        self.server=http_server.ThreadingHTTPServer(('127.0.0.1',0),Handler);self.port=self.server.server_port;threading.Thread(target=self.server.serve_forever,daemon=True).start()
    def close(self):self.reply.set();self.server.shutdown();self.server.server_close()


def free_port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]


def real_case(fixture=False,identity_fixture=False,check_duplicate=False,fail_release=False,reverse=False):
    root=ROOTS['Manager-Client']/'Manager';d=Delivery(root);config=d.profile/'manager.json';engines=[Engine('one'),Engine('two')]
    port=free_port();tokens=[uuid.uuid4().hex+uuid.uuid4().hex for _ in range(2)];slots=['slot1','slot2'];clients=[];proc=None;pool=concurrent.futures.ThreadPoolExecutor(2)
    c={'manager_id':'qa-node','display_name':'W61D isolated','bind_host':'127.0.0.1','listen_port':port,'colibri_root':str(root/'Data'),'models_root':str(root/'Data'),'cert_file':str(RUN/'support'/'loopback-ca.pem'),'key_file':str(RUN/'private-test-keys'/'tls-key.pem'),'allowed_client_ips':['127.0.0.1'],'slots':[{'slot_id':s,'api_port':e.port,'protected':True} for s,e in zip(slots,engines)],'clients':[{'client_id':'K'+str(i+1),'sha256':hashlib.sha256(t.encode()).hexdigest(),'allowed_slots':slots,'update_programs':i==0,'control_models':False} for i,t in enumerate(tokens)]}
    atomic(config,c)
    events=d.profile/'core-events.jsonl';event_offset=len(events.read_text().splitlines()) if events.exists() else 0
    try:
        runner=root/'support'/'core_supervisor.py';env=ENV.copy()
        if identity_fixture:
            must(fixture,'identity fixture requires synthetic profiles')
            # Separate test entrypoints only: exercise the installed scheduler,
            # commit, signed switch and real child process lifecycle despite
            # the HOME native TCP inventory API failing even on our own socket.
            # No release files or production native checks are changed.
            child=BASE/'core_identity_fixture.py';runner=BASE/'supervisor_identity_fixture.py'
            child.write_text('''import json,os,sys\nfrom pathlib import Path\nimport live_manager,core_process\nports=json.loads(os.environ['W61D_FIXTURE_ENGINE_PORTS'])\ndef fixture_identity(port):\n if port not in ports: raise RuntimeError('not a fixture engine')\n return os.getpid(),'legacy-fixture-'+str(port)\nlive_manager._chat_listener=fixture_identity\nraise SystemExit(core_process.main())\n''',encoding='ascii')
            runner.write_text('''import os,sys,subprocess\nfrom pathlib import Path\nimport core_supervisor\noriginal=subprocess.Popen\ndef launch(args,*a,**k):\n if len(args)>3 and Path(args[3]).name=='core_process.py':\n  args=list(args);args[3]=os.environ['W61D_FIXTURE_CORE_ENTRY']\n return original(args,*a,**k)\ncore_supervisor.subprocess.Popen=launch\ncore_supervisor.main()\n''',encoding='ascii')
            env.update(W61D_FIXTURE_ENGINE_PORTS=json.dumps([e.port for e in engines]),W61D_FIXTURE_CORE_ENTRY=str(child))
        launch_args=[str(root/'support'/'python.exe'),'-I','-B',str(runner),'--root',str(root),'--feed',str(RUN/'packages'/'B')]
        if fail_release:launch_args+=['--fail-release','B']
        with (REPORT/'core-supervisor.log').open('wb') as f:proc=subprocess.Popen(launch_args,cwd=root/'support',env=env,stdout=f,stderr=f,creationflags=subprocess.CREATE_NO_WINDOW)
        def ev():return [json.loads(x) for x in events.read_text().splitlines()[event_offset:]] if events.exists() else []
        def ready():
            if proc.poll() is not None:raise RuntimeError((REPORT/'core-supervisor.log').read_text(errors='replace')[-1000:])
            return next((x for x in ev() if x['event']=='ready'),None)
        before=wait(ready,45)
        if check_duplicate:
            repeated=cmd([root/'support'/'python.exe','-I','-B',root/'support'/'core_supervisor.py','--root',root],'duplicate-supervisor')
            must(repeated.returncode!=0 and b'supervisor_already_running' in repeated.stderr,'duplicate supervisor not rejected')
            gui=cmd([root/'NeuropolisDelivery.exe','launch'],'duplicate-gui')
            must(gui.returncode!=0 and b'supervisor_already_running' in gui.stdout,'standalone launch not rejected')
        program=root.parent/'Client'/'Program'
        for i,t in enumerate(tokens):clients.append(Client(program,root.parent/'Client'/'Data'/('K'+str(i+1)+('-fixture-'+uuid.uuid4().hex[:8] if fixture else '')),'K'+str(i+1),[('qa-node',port,t)],pause=True,fixture=fixture))
        k1,k2=clients;status=k1.get('/api/maintenance')[1]['managers'][0];must(status['can_update'] is True,status);must(k2.get('/api/maintenance')[1]['managers'][0]['can_update'] is False,'K2 grant')
        ids=[uuid.uuid4().hex for _ in clients]
        calls=[pool.submit(k.post,'/api/chat/send',{'manager_id':'qa-node','slot_id':s,'model_id':'qa-model','message':'test-'+s,'request_id':i}) for k,s,i in zip(clients,slots,ids)]
        wait(lambda:all(e.enter.is_set() for e in engines),25)
        body={'manager_id':'qa-node','operation':'request','id':uuid.uuid4().hex,'release':'B','manifest_sha256':status['offer']['manifest_sha256']}
        deny=k2.post('/api/maintenance',body);must(deny[0]==403,deny)
        accepted=k1.post('/api/maintenance',body);must(accepted[0]==200,accepted)
        retry=k1.post('/api/maintenance',body);must(retry[0]==200,retry);must(k1.post('/api/maintenance',{**body,'manifest_sha256':'0'*64})[0]==409,'conflict')
        if reverse:
            cancel={'manager_id':'qa-node','operation':'cancel','id':body['id']}
            must(k2.post('/api/maintenance',cancel)[0]==403,'K2 cancelled K1 approval')
            must(k1.post('/api/maintenance',cancel)[0]==200,'cancel refused')
            must(read_json(d.profile/'maintenance.json')['phase']=='cancelled','not cancelled')
            body=dict(body,id=uuid.uuid4().hex)
            must(k1.post('/api/maintenance',body)[0]==200,'second request refused')
        for e in engines:e.reply.set()
        wait(lambda:all((k.profile/'before-commit').exists() for k in clients),25)
        order=(1,0) if reverse else (0,1)
        responses=[None,None]
        for pos,i in enumerate(order):
            if pos:time.sleep(1)
            must(d.state()['restarts']==0,'early restart with '+str(pos)+' commits')
            clients[i].release()
            responses[i]=calls[i].result(timeout=30)
            must(responses[i][0]==200,responses[i])
        a,b=responses
        expected_release='A' if fail_release else 'B';expected_result='rolled_back_interrupted' if fail_release else 'updated'
        wait(lambda:d.state()['active']==expected_release and d.state()['result']==expected_result,100)
        after=ev();must(d.state()['restarts']==1,'restart count');must([e.count for e in engines]==[1,1],'repeated generation')
        bready=next(x for x in after if x['event']=='ready' and x['release']==expected_release and x['pid']!=before['pid']);must(bready['manager_id']==before['manager_id'],'identity')
        if fail_release:must(any(x['event']=='injected_start_failure' and x['release']=='B' for x in after) and not any(x['event']=='start' and x['release']=='B' for x in after),'fault not exercised')
        must(next(i for i,x in enumerate(after) if x['event']=='exit_confirmed' and x['release']=='A')<next(i for i,x in enumerate(after) if x==bready),'overlap')
        hashes=[hashlib.sha256(x[1]['reply'].encode()).hexdigest() for x in (a,b)]
        gate=read_json(d.profile/'maintenance.json');must(sorted(x['reply_sha256'] for x in gate['jobs'].values())==sorted(hashes),'commit hash mismatch')
        histories=[]
        for k,rid,h in zip(clients,ids,hashes):
            dbpath=k.profile/'chat_history.sqlite3'
            with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True) as db:
                must(db.execute("SELECT state FROM chat_requests WHERE request_id=?",(rid,)).fetchone()==('complete',),'request not committed')
                replies=db.execute("SELECT content FROM messages WHERE role='assistant'").fetchall()
                must(len(replies)==1 and hashlib.sha256(replies[0][0].encode()).hexdigest()==h,'SQLite reply mismatch')
            histories.append(sha(dbpath))
        time.sleep(.7);must(d.state()['restarts']==1,'double restart')
        expected_phase='rolled_back' if fail_release else 'updated'
        def visible_outcome():
            views=[k.get('/api/maintenance')[1]['managers'][0] for k in clients]
            if any(v.get('phase')=='rejected' for v in views):raise AssertionError('terminal outcome overwritten')
            if not all(v.get('phase')==expected_phase and not v.get('request') for v in views):return False
            if not fail_release:must(not any(v.get('offer') for v in views),'stale offer after success')
            return True
        wait(visible_outcome,12)
        must(d.state()['restarts']==1,'second restart during observation')
        return {'protected_client_startup':not fixture,'native_listener_identity':not identity_fixture,
                'duplicate_supervisor_denied':check_duplicate,'injected_B_failure':fail_release,
                'commit_order':[clients[i].name for i in order],'cancel_and_resubmit':reverse,
                'before':before,'after':bready,'before_commits':0,'after_one':0,'after_two':1,
                'reply_sha256':hashes,'sqlite_sha256':histories,
                'engine_requests':[e.count for e in engines],'events':after}
    finally:
        for e in engines:e.reply.set()
        for k in clients:k.close()
        pool.shutdown(wait=False,cancel_futures=True)
        if proc and proc.poll() is None:
            atomic(d.profile/'supervisor-stop.json',{'stop':True})
            try:proc.wait(timeout=45)
            except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=10)
        for e in engines:e.close()
        if (d.profile/'core-events.jsonl').is_file():shutil.copyfile(d.profile/'core-events.jsonl',REPORT/'core-events.jsonl')


def gate_case():
    sys.path.insert(0,str(R/'windows_delivery'/'colibri'))
    from maintenance import Gate,GateError,write
    folder=BASE/'gate-simulation';folder.mkdir();config=folder/'manager.json'
    k1={'client_id':'K1','sha256':'1'*64,'update_programs':True,'allowed_slots':['s1','s2']}
    k2={'client_id':'K2','sha256':'2'*64,'update_programs':False,'allowed_slots':['s1','s2']}
    cfg={'manager_id':'qa-gate','clients':[k1,k2]};write(config,cfg)
    candidate={'node':'qa-gate','from':'A','release':'B','candidate':'verified-test','manifest_sha256':'3'*64}
    write(folder/'maintenance-offer.json',candidate);idle=[False];g=Gate(folder,config,cfg,lambda:idle[0])
    one,two=uuid.uuid4().hex,uuid.uuid4().hex
    a=g.begin(k1,'s1',one);b=g.begin(k2,'s2',two)
    req={'id':uuid.uuid4().hex,'release':'B','manifest_sha256':'3'*64}
    try:g.request(k2,req);raise AssertionError('K2 accepted')
    except GateError as e:must(e.status==403,e.reason)
    g.request(k1,req);g.request(k1,req)
    g.expect_reply(a,'5'*64);g.expect_reply(b,'4'*64)
    g.complete(a,True);g.complete(b,True)
    g.ack(k2,{'request_id':two,'slot_id':'s2','reply_sha256':'4'*64});must(g.s['phase']=='waiting_saved_results',g.s['phase'])
    g.ack(k1,{'request_id':one,'slot_id':'s1','reply_sha256':'5'*64});must(g.s['phase']=='waiting_scheduler',g.s['phase'])
    idle[0]=True;g.advance();must(g.s['phase']=='ready','not ready')
    try:g.begin(k2,'s2',uuid.uuid4().hex);raise AssertionError('new work admitted')
    except GateError as e:must(e.reason=='maintenance_waiting_restart',e.reason)
    g.ack(k1,{'request_id':one,'slot_id':'s1','reply_sha256':'5'*64});must(g.s['phase']=='ready','repeat changed state')
    g=Gate(folder,config,cfg,lambda:idle[0]);must(g.s['phase']=='ready','not durable')
    write(config,{**cfg,'clients':[dict(k1,update_programs=False),k2]});g.advance();must(g.s['phase']=='revoked','revoke failed');g.admission()
    return {'K2_denied':True,'both_acks_reverse_order':True,'queue_unknown_wait':True,'admission_closed':True,'duplicate_ack':True,'durability':True,'revocation_reopens':True}


def negative_setup():
    root=BASE/'existing-content';root.mkdir();marker=root/'existing.txt';marker.write_text('leave unchanged')
    p=cmd([RUN/'Setup.exe','--root',root,'--roles','Client'],'reject-existing-content')
    must(p.returncode!=0 and sorted(x.name for x in root.iterdir())==['existing.txt'] and marker.read_text()=='leave unchanged','unsafe root changed')
    p=cmd([RUN/'Setup.exe','--root',BASE/'invalid-roles','--roles','Client,Client'],'reject-duplicate-role')
    must(p.returncode!=0,'duplicate roles accepted')
    return {'nonempty_root_rejected':True,'existing_data_preserved':sha(marker),'duplicate_role_rejected':True}


def occupied_port(root):
    # Explicit fixture node in an otherwise unused test Manager-only install.
    d=Delivery(root);config=d.profile/'manager.json';must(not config.exists(),'not a fresh profile')
    with socket.socket() as busy:
        busy.bind(('127.0.0.1',0));busy.listen();port=busy.getsockname()[1]
        atomic(config,{'manager_id':'qa-busy','display_name':'busy test','bind_host':'127.0.0.1','listen_port':port,'colibri_root':str(d.profile),'models_root':str(d.profile),'cert_file':str(RUN/'support'/'loopback-ca.pem'),'key_file':str(RUN/'private-test-keys'/'tls-key.pem'),'allowed_client_ips':['127.0.0.1'],'slots':[{'slot_id':'s1','api_port':free_port(),'protected':True}],'clients':[{'client_id':'qa','sha256':'1'*64,'allowed_slots':['s1']}]})
        r=cmd([root/'support'/'python.exe','-I','-B',root/'support'/'core_supervisor.py','--root',root],'busy-port-supervisor',timeout=50)
        must(r.returncode!=0 and b'core_start_failed' in r.stderr,'occupied bind not rejected')
        logs=[p.read_text(encoding='utf8',errors='replace') for p in d.control.rglob('core.log')]
        must(any('10048' in x or '10013' in x for x in logs),'no bind error evidence')
        must(d.state()['active']=='A' and d.state()['restarts']==0,'state changed')
        return {'bind_refused':True,'active':'A','restarts':0,'port':port}


def main():
    case('durable gate early, duplicate, revoke and monitor','SIM',gate_case)
    first=[('Manager','Client'),('Client',),('Studio',)]
    for roles in first:case('install '+','.join(roles),'REAL',lambda roles=roles:matrix(roles))
    case('two real Client commits, no early/double core launch','MIXED',lambda:real_case(check_duplicate=True))
    case('repeat restore/add and retention','REAL',repeat)
    case('installed Client launch','REAL',client_launch)
    case('installed Studio --require-test','REAL',studio_launch)
    for count in (1,2,3):
        for roles in itertools.combinations(('Manager','Client','Studio'),count):
            if roles not in first:case('install '+','.join(roles),'REAL',lambda roles=roles:matrix(roles))
    case('nonempty path and duplicate role refused','REAL',negative_setup)
    case('occupied port preserves A','REAL',lambda:occupied_port(ROOTS['Manager']/'Manager'))
    return int(any(r['status']!='PASS' for r in ROWS))


if __name__=='__main__':sys.exit(main())
