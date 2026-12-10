"""Use via offline_runner script. Timers overlap. No sleeping to induce contention."""
import contextlib, collections, json, os, sys, tempfile, threading, time, subprocess
from pathlib import Path
from unittest.mock import patch
import context_storage as cs, run_store as runs
from web_alarm.turn_service import TurnService
from web_alarm.ordinary_chat_bridge import OrdinaryCoreAdapter
clock=time.perf_counter
runner='reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'

def peer(root,ch):
    timing=[]
    original=cs._workspace_writer_lock
    @contextlib.contextmanager
    def track(anchor):
        t=clock()
        row={}
        timing.append(row)
        try:
            with original(anchor):
                got=clock()
                row['wait']=1000*(got-t)
                try:yield
                finally:row['hold']=1000*(clock()-got)
        finally:
            row.setdefault('wait',1000*(clock()-t))
    cs._workspace_writer_lock=track
    print('ready',flush=True)
    assert input()=='go'
    t=clock()
    try:
        result=cs.append_raw_message(root,ch,'user','peer')
        assert json.loads(Path(result['path']).read_bytes())['raw_seq']==result['raw_seq']
        state='committed'
    except cs.WorkspaceBusyError: state='busy'
    print(json.dumps(dict(state=state,locks=timing,ms=round(1000*(clock()-t),3))),flush=True)

def seed(root,ch,n,auto):
    sample=cs.append_raw_message(root,ch,'user','x'*128)
    folder=Path(sample.pop('path')).parent
    for i in range(2,n+1):
        mid='msg_'+format(i,'032x')
        (folder/(mid+'.json')).write_bytes(cs._json_bytes(dict(sample,message_id=mid,raw_seq=i)))
    card=folder.parent/'metadata.json'
    meta=dict(json.loads(card.read_bytes()),raw_seq_reserved=n)
    if auto:meta['web_auto_title_pending']=True
    else:meta.pop('web_auto_title_pending',None)
    card.write_bytes(cs._json_bytes(meta))
    cs._raw_scans.clear()  # synthetic fixture only, discard even the empty seed observation
    return sum(a.stat().st_size for a in folder.glob('*.json'))

def measure(root,ch,other,service,send,mode,n,volume,phase,index):
    main=threading.get_ident()
    elapsed=collections.Counter()
    counts=collections.Counter()
    holds=[]
    waits=[]
    depth=0
    fired=[]
    child=None
    if mode!='ordinary':
        child=subprocess.Popen([sys.executable,'-B','-X','utf8',runner,'script',str(Path(__file__).resolve()),
            'peer',str(root),other],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        assert child.stdout.readline().strip()=='ready'
    def add(k,t):
        elapsed[k]+=clock()-t
        counts[k]+=1
    def trigger(where):
        if not fired and child:
            fired.append([where,depth])
            print('go',file=child.stdin,flush=True)
    lock=cs._workspace_writer_lock
    @contextlib.contextmanager
    def timed_lock(anchor):
        nonlocal depth
        if threading.get_ident()!=main:
            with lock(anchor):yield
            return
        start=clock()
        with lock(anchor):
            got=clock()
            depth+=1
            if depth==1:waits.append(got-start)
            try:yield
            finally:
                depth-=1
                if not depth:holds.append(clock()-got)
    class Owner:
        def __init__(self,l):self.l=l
        def __enter__(self):
            t=clock();self.l.acquire();add('owner_wait',t);self.start=clock()
        def __exit__(self,*args):self.l.release();add('owner_hold',self.start)
    with contextlib.ExitStack() as stack:
        stack.enter_context(patch.object(cs,'_workspace_writer_lock',timed_lock))
        if mode=='ordinary':stack.enter_context(patch.object(service,'_owner_lock',Owner(service._owner_lock)))
        def wrap(obj,name,key):
            fn=getattr(obj,name)
            def call(*args,**kw):
                if threading.get_ident()!=main:return fn(*args,**kw)
                tag="metadata_replace" if name=="_replace_verified" and args[1][-1]=="metadata.json" else key
                if name=='_read_file_bounded':
                    if 'messages' not in args[1]:return fn(*args,**kw)
                    trigger('raw-read')
                    tag='payload'
                t=clock()
                try:return fn(*args,**kw)
                finally:
                    add(tag,t)
                    if depth:add(tag+'_locked',t)
            stack.enter_context(patch.object(obj,name,call))
        for name,key in [('_prefetch_raw_positions','prefetch'),('_scan_raw_positions','scan'),
                         ('_raw_file_stamp','stamp'),('_read_file_bounded','payload'),
                         ('_reserve_raw_seq','reserve_inclusive'),('_replace_verified','replace'),
                         ('_publish_new_file','publish'),('_web_first_title','title'),
                         ('read_chat_history_bounded','history')]:wrap(cs,name,key)
        for name in ('load_run_summary','load_workspace_run_index','recover_run_records','save_run_summary'):
            if hasattr(runs,name):wrap(runs,name,'runs')
        wrap(OrdinaryCoreAdapter,'freeze','freeze')
        if mode=='ordinary':wrap(service,'_chat_context','context')
        t=clock()
        try:
            result=send(index)
            state=result['state']
        except Exception as exc:
            state=type(exc).__name__+'/'+str(getattr(exc,'code',''))
            if mode!='ordinary' or n+index*2<=256:raise
        total=clock()-t
    outcome=None
    if child:
        if not fired:trigger('after-return')
        line=child.stdout.readline()
        assert child.wait(timeout=45)==0
        outcome=json.loads(line)
    if mode!='ordinary' or n+index*2<=256:assert state=='SUCCEEDED',state
    ms=lambda x:round(x*1000,3)
    print(json.dumps(dict(mode=mode,n=n,bytes=volume,phase=phase,state=state,total=ms(total),
        hold_ms=list(map(ms,holds)),wait_ms=list(map(ms,waits)),ms={k:ms(v) for k,v in elapsed.items()},
        calls=dict(counts),peer_trigger=fired,peer=outcome)),flush=True)

def trial(mode,n):
    with contextlib.ExitStack() as stack:
        if mode=='ordinary':
            import test_web_alarm_ordinary_application as app
            fixture=app.ApplicationTests()
            fixture.setUp()
            stack.callback(fixture.doCleanups)
            ws,ch,server,_,_,write,base,root,wid=fixture.application()
            assert fixture.http(server,'POST',base+'/model',{'model_ref':app.MODEL_ID},write)[0]==200
            service=server.web_alarm_ultra_chat
            def send(i):return service.submit_turn(ws,ch,dict(idempotency_key=format(i+1,'032x'),text='q',model_ref=app.MODEL_ID))
        else:
            root=Path(stack.enter_context(tempfile.TemporaryDirectory()))
            wid=cs.ensure_workspace_storage(root)['workspace_id']
            ch=cs.create_chat(root)['chat_id']
            service=TurnService(test_roots=[root])
            def send(i):return service.submit(root,wid,ch,dict(idempotency_key=format(i+1,'032x'),text='q',
                model_ref='local-test:v1',context_ref='empty:v1',config_ref='test-only:v1'))
        other=cs.create_chat(root)['chat_id']
        volume=seed(root,ch,n,mode=='title')
        for phase,index in [('cold',0),('replay',0),('warm',1),('warm',2)]:
            if mode=='ordinary' and n>256 and phase!='cold':break
            measure(root,ch,other,service,send,mode,n,volume,phase,index)
        if mode!='ordinary':
            folder=root/'.ultra/chats'/ch/'messages'
            positions=sorted(json.loads(a.read_bytes())['raw_seq'] for a in folder.glob('*.json'))
            assert positions==list(range(1,n+7))
if sys.argv[1]=='peer':peer(*sys.argv[2:])
else:trial(sys.argv[1],int(sys.argv[2]))
