"""Additional isolated HOME acceptance. Requires a freshly built W61D kit."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from unittest.mock import patch
import uuid

import deferred_checks as t
from delivery import Delivery, ManagedApp, Rejected, atomic, read_json, sha
from core_supervisor import run
from deferred_checks import BASE, REPORT, RUN, ENV, must, wait
import unified


def rollback(reverse=False):
    t.matrix(('Manager','Client'))
    return t.real_case(check_duplicate=True,fail_release=True,reverse=reverse)


def faults():
    folder=BASE/'faults'
    folder.mkdir()
    app=ManagedApp(Delivery(folder))
    app.d.profile.mkdir()
    app.d.control.mkdir()
    slot=app.d.control/uuid.uuid4().hex
    slot.mkdir()
    app.failed(slot,'A','electron_exited',pid=101,exit_code=-2147483645)
    report=read_json(slot/'exit.json')
    must(report['exit_hex']=='0x80000003' and report['exit_hex'] in app.last_failure,'missing status')
    atomic(app.session,{'test':'stale or active standalone session'})
    try:run(app.d,app.d.profile/'manager.json')
    except Rejected as err:must(str(err)=='standalone_session_present',err)
    else:raise AssertionError('second owner accepted')
    role=folder/'Client'
    for part in ('Data','Program'):
        p=role/part
        p.mkdir(parents=True)
        (p/'marker').write_bytes(b'original')
    atomic(role/'version.json',{'version':'original'})
    stage=BASE/'stage'
    (stage/'support').mkdir(parents=True)
    shutil.copyfile(RUN/'support'/'trust.json',stage/'support'/'trust.json')
    shutil.copytree(RUN/'role-packages'/'Client',stage/'roles'/'Client')
    with patch.object(unified,'atomic',side_effect=PermissionError('version write')):
        try:unified.install(folder,stage,'Client')
        except PermissionError as e:must(str(e)=='version write',e)
        else:raise AssertionError('write failure ignored')
    must(read_json(role/'version.json')=={'version':'original'},'version lost')
    must(all((role/p/'marker').read_bytes()==b'original' for p in ('Data','Program')),'prior install lost')
    must(not list(role.glob('.incoming-*')) and not list(role.glob('.previous-*')),'stale paths')
    sys.path.insert(0,str(t.D/'work'/'w62gui'/RUN.name/'colibri'/'Client_Ultra_LLM'))
    import client_maintenance as cm
    profile={'manager_id':'node-1'}
    rid=uuid.uuid4().hex
    with patch.object(cm,'exchange',side_effect=OSError('lost ACK')) as send:
        with patch.object(cm.os,'replace',side_effect=PermissionError):
            must(cm.commit_ack(folder,profile,'s1',rid,'saved')=='storage_error','false ACK')
            must(not send.called,'sent before durable outbox')
        must(cm.commit_ack(folder,profile,'s1',rid,'saved')=='pending','lost ACK')
    ack=folder/'maintenance-acks'/('node-1-'+rid+'.json')
    other=ack.with_name('node-1-alt-'+rid+'.json')
    shutil.copyfile(ack,other)
    with patch.object(cm,'exchange',return_value={'manager_id':'node-1'}) as send:
        cm.maintenance_status(folder,profile)
        must(send.call_count==2 and not ack.exists() and other.exists(),'cross-node retry')
        must(send.call_args_list[0].args[2]['reply_sha256']==hashlib.sha256(b'saved').hexdigest(),'wrong ack')
    return {'early_exit':report,'standalone_guard':True,'failure_restores_program_and_data':True,
            'ack_write_failure':True,'ack_recovered':True,'prefix_collision_isolated':True}


def five_nodes():
    engines=[];clients=[];nodes=[];processes=[];profiles=[[],[]]
    pool=concurrent.futures.ThreadPoolExecutor(3)
    try:
        def start(i):
            mid='node-'+str(i)
            where=BASE/mid
            roles=('Manager','Client') if i==1 else ('Manager',)
            t.install(roles,where,'setup-'+mid)
            d=Delivery(where/'Manager')
            e=t.Engine(mid);engines.append(e)
            port=t.free_port()
            tokens=[uuid.uuid4().hex+uuid.uuid4().hex for _ in range(2)]
            cfg=dict(manager_id=mid,display_name='W62 '+mid,bind_host='127.0.0.1',listen_port=port,
                     colibri_root=str(d.profile),models_root=str(d.profile),cert_file=str(RUN/'support'/'loopback-ca.pem'),
                     key_file=str(RUN/'private-test-keys'/'tls-key.pem'),allowed_client_ips=['127.0.0.1'],
                     slots=[dict(slot_id='slot1',api_port=e.port,protected=True)],
                     clients=[dict(client_id='K'+str(k+1),sha256=hashlib.sha256(token.encode()).hexdigest(),
                                   allowed_slots=['slot1'],update_programs=(k==0 and i!=3),control_models=False)
                              for k,token in enumerate(tokens)])
            atomic(d.profile/'manager.json',cfg)
            for row,token in zip(profiles,tokens):row.append((mid,port,token))
            nodes.append(d)
            args=[d.support/'python.exe','-I','-B',d.support/'core_supervisor.py','--root',d.root]
            if i in (1,3):args+=['--feed',RUN/'packages'/'B']
            with (REPORT/(mid+'.log')).open('wb') as f:
                p=subprocess.Popen(args,cwd=d.support,env=ENV,stdout=f,stderr=f,creationflags=subprocess.CREATE_NO_WINDOW)
            processes.append((d,p))
            def ready():
                if p.poll() is not None:raise RuntimeError(mid+' exited')
                events=(d.profile/'core-events.jsonl').read_text().splitlines()
                return next((json.loads(line)['pid'] for line in events if json.loads(line)['event']=='ready'),None)
            return wait(ready,70)
        initial=[]
        for i in range(1,6):
            initial.append(start(i))
            print('ready',i,initial[-1],flush=True)
        d,p=processes[-1]
        atomic(d.profile/'supervisor-stop.json',{'stop':True})
        must(p.wait(timeout=50)==0,'offline node did not stop')
        root=BASE/'node-1'/'Client'
        for k,rows in enumerate(profiles):
            name='K'+str(k+1)
            clients.append(t.Client(root/'Program',root/'Data'/name,name,rows))
        first,second=clients
        def inventory(client):
            status,data=client.get('/api/maintenance')
            must(status==200 and len(data['managers'])==5,'node count')
            return {row['manager_id']:row for row in data['managers']}
        view=inventory(first);other=inventory(second)
        must(view['node-5']['phase']=='unavailable' and other['node-5']['phase']=='unavailable','missing offline')
        must(all(view['node-'+str(i)]['phase']!='unavailable' for i in range(1,5)),'online not found')
        must(not view['node-3']['can_update'] and not any(x['can_update'] for x in other.values()),'bad grants')
        request=dict(manager_id='node-1',operation='request',id=uuid.uuid4().hex,release='B',
                     manifest_sha256=view['node-1']['offer']['manifest_sha256'])
        must(first.post('/api/maintenance',dict(request,manager_id='node-3'))[0]==403,'grant bypass')
        def chat(client,mid):
            return client.post('/api/chat/send',dict(manager_id=mid,slot_id='slot1',model_id='qa-model',
                             message='local test',request_id=uuid.uuid4().hex))
        active=pool.submit(chat,second,'node-2')
        wait(lambda:engines[1].enter.is_set(),20)
        busy=chat(first,'node-2')
        print('busy',busy[0],str(busy[1])[:100],flush=True)
        must(busy[0] in (409,423,429,503) and engines[1].count==1,'busy slot accepted')
        must(first.post('/api/maintenance',request)[0]==200,'approval rejected')
        wait(lambda:nodes[0].state()['result']=='updated',70)
        must(not active.done() and processes[1][1].poll() is None,'neighbor interrupted')
        engines[1].reply.set()
        must(active.result(timeout=20)[0]==200 and chat(first,'node-2')[0]==200,'neighbor chat failed')
        must(engines[1].count==2,'unexpected generation')
        new=inventory(first)
        must(not new['node-1']['offer'],'stale B')
        restarts=[node.state()['restarts'] for node in nodes]
        must(restarts==[1,0,0,0,0],'unselected node restarted')
        return {'initial_pids':initial,'offline':5,'no_grant':3,'busy':busy[0],'node_2_answers':2,
                'managers_per_client':[len(view),len(other)],'restarts':restarts}
    finally:
        for e in engines:e.reply.set()
        for k in clients:k.close()
        pool.shutdown(wait=True,cancel_futures=True)
        for d,p in processes:
            if p.poll() is None:atomic(d.profile/'supervisor-stop.json',{'stop':True})
        for d,p in processes:p.wait(timeout=55)
        for e in engines:e.close()
        must(all(p.returncode==0 for _,p in processes),'supervisor did not exit cleanly')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    jobs={'faults':faults,'rollback':rollback,'reverse':lambda:rollback(True),'nodes':five_nodes}
    parser.add_argument('test',choices=jobs)
    which=parser.parse_args().test
    must(not (REPORT/'deferred-results.json').exists(),'fresh W61D_TEST_REPORT_DIR required')
    t.case(which,'MIXED',jobs[which])
    sys.exit(int(t.ROWS[0]['status']!='PASS'))
