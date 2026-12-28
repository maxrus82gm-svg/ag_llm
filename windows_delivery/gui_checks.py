"""Installed GUI/supervisor acceptance. Tests never bypass native ACL or TCP identity."""
import ctypes as ct
from ctypes import wintypes as wt
import json
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import time
import uuid
from unittest.mock import patch

import deferred_checks as t
from delivery import Delivery, ManagedApp, read_json, sha


def committed_receipt_recovery():
    """A full or read-only file outbox must not lose a committed ACK."""
    from unittest.mock import patch
    import sqlite3
    client = t.D/'work'/'w62gui'/t.RUN.name/'colibri'/'Client_Ultra_LLM'
    sys.path.insert(0, str(client))
    import chat_store as store
    import client_maintenance as cm
    root = t.BASE/'receipt-recovery'
    root.mkdir()
    key = ('test-node', 's1', 'qa-model')
    profile = {'manager_id':key[0]}
    rid = uuid.uuid4().hex
    reply = 'durable test'
    t.must(store.claim_request(root,rid,key,'question')=='new','claim')
    with patch.object(store, '_history', side_effect=sqlite3.OperationalError('rollback')):
        try:
            store.append_exchange(root,*key,'question',reply,request_id=rid)
        except sqlite3.OperationalError:
            pass
        else:
            raise AssertionError('transaction did not roll back')
    t.must(not cm._receipt_rows(root,key[0]),'ACK before commit')
    store.append_exchange(root,*key,'question',reply,request_id=rid)
    out = root/'maintenance-acks'
    out.write_text('busy',encoding='utf8')
    with patch.object(cm,'exchange',return_value=profile) as send:
        t.must(cm.commit_ack(root,profile,key[1],rid,reply)=='storage_error','ignored outbox failure')
        t.must(not send.called and len(cm._receipt_rows(root,key[0]))==1,'lost transaction')
        out.rename(root/'preserved-marker')
        cm.maintenance_status(root,{'manager_id':'test-node-alt'})
        t.must(send.call_count==1 and len(cm._receipt_rows(root,key[0]))==1,'wrong Manager')
        send.reset_mock()
        cm.maintenance_status(root,profile)
        cm.maintenance_status(root,profile)
        acks=[c.args[2] for c in send.call_args_list if c.args[1]=='/v1/maintenance/ack']
        t.must(acks==[dict(request_id=rid,slot_id='s1',reply_sha256=hashlib.sha256(reply.encode()).hexdigest())],
               'missing, repeated or different ACK')
        t.must(not cm._receipt_rows(root,key[0]),'unretired receipt')
    return {'rollback':True,'recovered':len(acks),'wrong_manager':False}


def closed_json_view():
    """A disconnected view cannot cause a second HTTP response."""
    from unittest.mock import Mock
    client = t.D/'work'/'w62gui'/t.RUN.name/'colibri'/'Client_Ultra_LLM'
    sys.path.insert(0, str(client))
    import web_client as web
    handler = web.make_handler(t.BASE, lambda: 1, 'test')
    for failure in (ConnectionAbortedError,ConnectionResetError,BrokenPipeError):
        for at_headers in (True,False):
            h=Mock(close_connection=False)
            (h._headers if at_headers else h.wfile.write).side_effect=failure()
            handler._send_json(h,200,{'ok':True})
            t.must(h.close_connection and h._headers.call_count==1 and
                   h.wfile.write.call_count==int(not at_headers),'disconnect handling')
    h=Mock(close_connection=False)
    h.wfile.write.side_effect=PermissionError()
    try:
        handler._send_json(h,200,{})
    except PermissionError:
        return {'closed_views':6,'other_error_propagated':True}
    raise AssertionError('unrelated error hidden')


def manual_gate():
    sys.path.insert(0,str(t.R/'windows_delivery'/'colibri'))
    from maintenance import Gate,GateError,write
    home=t.BASE/'manual-gate';home.mkdir();cfg=home/'manager.json'
    principal=dict(client_id='K1',sha256='a'*64,update_programs=True,allowed_slots=['s1'])
    config=dict(manager_id='test',clients=[principal]);write(cfg,config)
    nonce=uuid.uuid4().hex;idle=[False]
    with patch.dict(os.environ,{'NEUROPOLIS_CORE_NONCE':nonce}):
        gate=Gate(home,cfg,config,lambda:idle[0]);job=gate.begin(principal,'s1',uuid.uuid4().hex)
        write(home/'manual-stop.json',{'nonce':'0'*32});gate.advance();gate.admission()
        write(home/'manual-stop.json',{'nonce':nonce});gate.advance()
        try:gate.admission();raise AssertionError('new work after drain')
        except GateError as e:t.must(e.reason=='manual_stop_draining',e.reason)
        t.must(not (home/'manual-stop-ready.json').exists(),'early stop')
        digest='b'*64;gate.expect_reply(job,digest);gate.complete(job,True)
        gate.ack(principal,dict(request_id=job.split(':')[1],slot_id='s1',reply_sha256=digest))
        t.must(not (home/'manual-stop-ready.json').exists(),'scheduler not idle')
        idle[0]=True;gate.advance();t.must(read_json(home/'manual-stop-ready.json')=={'nonce':nonce},'no stop readiness')
        return {'stale_nonce_ignored':True,'admission_closed':True,'waited_for_ack':True,'waited_for_scheduler':True}


def lock_contention():
    import contextlib
    import core_supervisor as supervisor
    from delivery import Rejected, atomic
    home=t.BASE/'lock-contention';home.mkdir();config=home/'manager.json'
    atomic(config,{'bind_host':'127.0.0.1'});atomic(home/'maintenance.json',{'phase':'ready','request':{'id':'one'}})
    calls=[]
    class D:
        profile=home
        @contextlib.contextmanager
        def lock(self):
            calls.append('lock')
            if calls.count('lock')==2:raise Rejected('delivery_busy')
            if calls.count('lock')==3:atomic(home/'supervisor-stop.json',{'stop':True})
            yield
        def state(self):return {'active':'A','pending':None}
    class Child:
        def poll(self):return None
    class SimCore:
        proc=Child()
        def __init__(self,*args):pass
        def start(self,release):calls.append('start:'+release);return True
        def stop(self):calls.append('stop');return True
        def log(self,**kw):calls.append(kw['event'])
    with patch.object(supervisor,'Core',SimCore),patch.object(supervisor,'evidence',return_value={'permission':False}):
        supervisor.run_owned(D(),config)
    t.must(calls==['lock','start:A','lock','delivery_busy_wait','lock','stop'],calls)
    return {'busy_did_not_stop_owned_core':True,'retried_same_owner':True,'calls':calls}


def retained_outcome():
    """A repeated READY must never change a completed request's verdict."""
    import contextlib
    import core_supervisor as supervisor
    from delivery import atomic
    home=t.BASE/'outcome';home.mkdir();cfg=home/'manager.json'
    marker=home/'supervisor-stop.json';out=home/'maintenance-outcome.json'
    atomic(cfg,{'bind_host':'127.0.0.1'})
    atomic(home/'maintenance.json',{'phase':'ready','request':{'id':'same'}})
    class D:
        profile=home
        def lock(self):return contextlib.nullcontext()
        def state(self):return {'active':'A','pending':None,'used':['same'],'approval':None}
    class Core:
        def __init__(self,*args):self.proc=self
        def poll(self):return None
        def start(self,release):return True
        def stop(self):return True
    def finish(*args):
        atomic(marker,{'stop':True})
        return {'permission':True}
    with patch.object(supervisor,'Core',Core), patch.object(supervisor,'evidence',finish), patch.object(supervisor.time,'sleep',finish):
        for phase in ('updated','rolled_back','cancelled','rejected'):
            record={'id':'same','phase':phase,'active':'B' if phase=='updated' else 'A'}
            atomic(out,record)
            supervisor.run_owned(D(),cfg)
            t.must(read_json(out)==record,'overwritten outcome: '+phase)
        atomic(out,{'id':'older','phase':'updated'})
        supervisor.run_owned(D(),cfg)
        t.must(read_json(out)=={'id':'same','phase':'rejected'},'unrelated outcome masked a replay')
    return {'preserved':4,'different_id_checked':True}


def reopen_ready_guard():
    from delivery import atomic
    home=t.BASE/'shell-guard';home.mkdir();d=Delivery(home);d.control.mkdir()
    slot=d.control/('a'*32);slot.mkdir();app=ManagedApp(d)
    exe=d.releases/'A'/'NeuropolisManager.exe'
    atomic(app.session,{'pid':101,'nonce':'a'*32,'exe':str(exe),'gui':True})
    with patch.object(app,'_live',return_value=True):
        t.must(not app.start('A') and app.last_failure=='existing_gui_not_ready' and not (slot/'show.json').exists(),'false reopen success')
        atomic(slot/'ready.json',{'pid':101,'nonce':'a'*32,'release':'A','window':True})
        t.must(app.start('B') and read_json(slot/'show.json')=={'nonce':'a'*32},'same ready shell not reopened')
    return {'unready_shell_denied':True,'ready_shell_reused_after_core_release_changed':True}


def pending_gui_guard():
    from delivery import open_gui, Rejected
    from unittest.mock import Mock
    state={'active':'A','pending':{'old':'A','new':'B'}}
    d=Mock();d.state.return_value=state;d.status.return_value=dict(state)
    app=Mock();app.start.return_value=True
    try:open_gui(d,app,False);raise AssertionError('legacy pending allowed')
    except Rejected as e:t.must(str(e)=='recovery_required',str(e))
    t.must(open_gui(d,app,True)['result']=='gui_opened','configured shell cannot open')
    app.start.assert_called_once_with('A',gui=True)
    d.recover.assert_not_called();d.save.assert_not_called()
    t.must(state['pending']=={'old':'A','new':'B'},'transaction changed')
    return {'native_pending_preserved':True,'legacy_pending_denied':True,'core_recovery_not_delegated_to_shell':True}


def install():
    root=t.BASE/'gui-install';t.install(('Manager','Client'),root,'gui-setup');return Delivery(root/'Manager')


def shell(d):
    manager=ManagedApp(d);user=ct.WinDLL('user32',use_last_error=True)
    cb=ct.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
    def win(pid):
        matches=[]
        @cb
        def visit(hwnd,_):
            v=wt.DWORD();user.GetWindowThreadProcessId(hwnd,ct.byref(v))
            if v.value==pid:
                title=ct.create_unicode_buffer(256);user.GetWindowTextW(hwnd,title,256)
                if 'Manager' in title.value:matches.append(hwnd)
            return True
        user.EnumWindows(visit,0);return next(iter(matches),None)
    def launch(label):
        p=t.cmd([d.root/'NeuropolisDelivery.exe','open-gui'],label,timeout=60)
        t.must(p.returncode==0,('gui_launch',p.returncode,p.stdout[-500:],p.stderr[-500:]));return read_json(manager.session)
    try:
        session=launch('gui-open');pid=session['pid'];hwnd=t.wait(lambda:win(pid),10)
        t.must(user.IsWindowVisible(hwnd),'window not visible')
        t.must(user.PostMessageW(hwnd,0x112,0xf020,0),'minimize dispatch')
        t.wait(lambda:not user.IsWindowVisible(hwnd) or user.IsIconic(hwnd),10)
        t.must(launch('gui-reopen')['pid']==pid,'second process')
        t.wait(lambda:user.IsWindowVisible(hwnd) and not user.IsIconic(hwnd),10)
        t.must(user.PostMessageW(hwnd,0x10,0,0),'close dispatch')
        t.wait(lambda:not user.IsWindowVisible(hwnd),10)
        t.must(launch('gui-after-close')['pid']==pid,'close changed shell')
        t.wait(lambda:user.IsWindowVisible(hwnd),10)
        return {'pid':pid,'minimize':True,'close_hides':True,'reopen_same_pid':True,'explicit_exit_through_owned_launcher':manager.stop()}
    finally:
        for path in d.control.rglob('*'):
            if path.is_file() and path.name in ('exit.json','app.log','chromium.log'):
                (t.REPORT/(path.parent.name+'-'+path.name)).write_bytes(path.read_bytes())
        if manager.session.exists():t.must(manager.stop(),'owned shell cleanup')


def client_profile():
    root=t.BASE/'private-client';t.install(('Client',),root,'gui-client-setup')
    client=root/'Client';program=client/'Program';py=program/'runtime'/'python.exe'
    profile=client/'Data'/'Profile'
    probe=t.cmd([py,'-I','-B','-c',
        'from pathlib import Path; import sys; from web_client import ensure_private_dir; p=Path(sys.argv[1]); ensure_private_dir(p); ensure_private_dir(p); print("PRIVATE_DIRECTORY_READY")',profile],'native-client-private')
    t.must(probe.returncode==0 and b'PRIVATE_DIRECTORY_READY' in probe.stdout,('protected Client creation/readback',probe.returncode,probe.stderr[-500:]))
    insecure=client/'Data'/'insecure';insecure.mkdir();marker=insecure/'sentinel.txt';marker.write_text('preserve',encoding='utf8')
    denied=t.cmd([py,'-I','-B','-c','from pathlib import Path; import sys; from web_client import ensure_private_dir; ensure_private_dir(Path(sys.argv[1]))',insecure],'native-client-unprotected-rejected')
    t.must(denied.returncode!=0 and marker.read_text(encoding='utf8')=='preserve','unprotected existing profile changed or accepted')
    c=t.Client(program,profile,'gui-native-client')
    try:
        t.must(c.get('/api/session')[0]==200,'installed Client session not ready')
        return {'protected_create_and_readback':True,'existing_profile_reused':True,'insecure_profile_denied':True,'client_http':200,'pid':c.proc.pid}
    finally:c.close()


def worker(d):
    runtime=d.releases/'A'/'resources'/'python';env={**t.ENV,'NEUROPOLIS_GUI_DELIVERY':str(d.root)}
    for key in ('APPDATA','LOCALAPPDATA'):
        loc=d.temps/key;loc.mkdir(exist_ok=True);env[key]=str(loc)
    def request(label,obj):
        p=subprocess.run([runtime/'python.exe','-I','-B',runtime/'core'/'desktop_host.py',d.profile,'worker'],input=(json.dumps({'v':1,**obj})+'\n').encode(),capture_output=True,env=env,cwd=runtime,timeout=105)
        # Do not publish raw diagnostic logs or config material.
        (t.REPORT/(label+'.log')).write_bytes(p.stdout+b'\nSTDERR\n'+p.stderr)
        t.must(p.returncode==0,(label,p.returncode,p.stderr[-450:]));return json.loads(p.stdout)
    state=request('native-profile-read',{'op':'read'});t.must(state.get('state')=='stopped',state)
    engine=t.BASE/'synthetic-colibri';(engine/'c').mkdir(parents=True)
    for path in ('ULTRA-CONTROL.py','c/openai_server.py'):(engine/path).touch()
    (engine/'c/version.py').write_text("__version__='2.1.0'",'utf8')
    cli="import sys\nprint('colibri 2.1.0' if '--version' in sys.argv else 'serve --ctx --port --model')\nsys.exit(0)\n"
    cli+='\n'.join(f'common.add_argument({f!r})' for f in ('--model','--ram','--ctx','--gpu','--cap','--ngen','--no-tune-profile','--no-think','--host','--port','--model-id','--kv-slots','--max-queue','--queue-timeout'))+'\n'+'\n'.join(f'def {n}(): pass' for n in ('serve_pidfile','serve_stopfile','_watch_stop_file'))
    (engine/'c/coli').write_text(cli,'utf8');models=t.BASE/'models';models.mkdir()
    engines=[t.Engine('gui-one'),t.Engine('gui-two')]
    try:
        fields=dict(manager_id='gui-test',display_name='GUI test',colibri_root=str(engine),models_root=str(models),bind_host='127.0.0.1',listen_port=0,allowed_client_ips=[],slots=[dict(slot_id='slot'+str(i+1),api_port=v.port,protected=True) for i,v in enumerate(engines)],tls_mode='auto',cert_file='',key_file='',renew=False,client_id='K1',client_digest=hashlib.sha256(uuid.uuid4().hex.encode()).hexdigest(),doctor_model='',doctor_engine='',client_chat=True,client_update=True)
        def act(label,op,before,**extra):return request(label,dict(op=op,revision=before['revision'],instance=before['instance'],**extra))
        saved=act('native-save-auto','save',state,fields=fields);t.must(saved.get('configured') and saved['fields']['listen_port']>=1024,saved.get('error'))
        config=d.profile/'manager-core-v1'/'manager.json';before=sha(config)
        failed=act('native-invalid-config','save',saved,fields={**fields,'client_id':'','client_digest':'','models_root':str(models/'missing')});t.must(failed.get('error')=='models_unavailable' and sha(config)==before,'failed folder validation or changed config')
        after=request('native-profile-reopen',{'op':'read'});t.must(after['revision']==saved['revision'],'configuration lost')
        second=act('native-K2-grant','save',after,fields={**fields,'listen_port':saved['fields']['listen_port'],'client_id':'K2','client_digest':hashlib.sha256(uuid.uuid4().hex.encode()).hexdigest(),'client_update':False})
        t.must(second.get('configured') and not second.get('error'),'second grant failed')
        grants={row['client_id']:row for row in read_json(config)['clients']}
        t.must(grants['K1']['update_programs'] is True and grants['K2']['update_programs'] is False and grants['K2']['snapshot_only'] is False,'grant role mismatch')
        after=second
        legacy=t.cmd([d.root/'NeuropolisDelivery.exe','check',t.RUN/'packages'/'B'],'native-legacy-route-guard')
        t.must(legacy.returncode!=0 and b'use_manager_gui' in legacy.stdout,'legacy delivery mutation was admitted for configured GUI')
        started=act('native-start','start',after);t.must(started.get('state')=='running',started.get('error'))
        # No sleep or retry. Once start succeeds, the first check must be
        # usable and must prove this feed, not an earlier cached candidate.
        feed=t.RUN/'packages'/'B'
        checked=request('native-update-check',{'op':'update-check','source':str(feed)})
        t.must(not checked.get('error') and checked.get('pid')==started['pid'],checked.get('error') or 'core changed during check')
        details=checked.get('delivery',{})
        t.must(details.get('available')=='B' and details.get('offer')=={'release':'B','manifest_sha256':sha(feed/'manifest.json')},'missing signed B offer')
        stopped=act('native-stop','stop',checked)
        t.must(stopped.get('state')=='stopped' and stopped.get('pid') is None,stopped.get('error') or 'stop not confirmed')
        return {'auto_port':saved['fields']['listen_port'],'configuration_preserved':True,'core_pid':started['pid'],'signed_offer':True}
    finally:
        # Cleanup only this test's known supervisor. The regular stop request
        # should drain; the test marker is a private teardown for a failed probe.
        if (d.profile/'supervisor-owner.lock').exists():
            from delivery import atomic
            atomic(d.profile/'supervisor-stop.json',{'stop':True})
            time.sleep(2)
        for e in engines:e.close()


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('type',choices=('manual','installed','client'));a=p.parse_args()
    if a.type=='manual':
        t.case('transactional receipt after file outage','MIXED',committed_receipt_recovery)
        t.case('closed JSON view cannot report a store error','SIM',closed_json_view)
        t.case('local manual drain and nonce binding','SIM',manual_gate)
        t.case('delivery lock contention retains same supervisor','SIM',lock_contention)
        t.case('completed outcome survives delayed gate consumption','SIM',retained_outcome)
        t.case('reopen requires a ready owned GUI','SIM',reopen_ready_guard)
        t.case('configured shell cannot recover core transaction','SIM',pending_gui_guard)
    elif a.type=='client':t.case('installed Client native protected creation, rejection and startup','REAL',client_profile)
    else:
        d=install();t.case('installed Electron shell minimize/close/reopen','REAL',lambda:shell(d))
        t.case('protected native installed Manager setup/start/check','REAL',lambda:worker(d))
    sys.exit(int(any(x['status']!='PASS' for x in t.ROWS)))
