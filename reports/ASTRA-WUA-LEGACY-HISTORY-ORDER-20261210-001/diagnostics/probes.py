"""All inputs synthetic. Observations assert the behaviour of #770 (including defects)."""
import contextlib,hashlib,itertools,json,os,shutil,subprocess,sys,tempfile,time,uuid
from pathlib import Path
from unittest.mock import patch
import context_storage as c
from test_web_alarm_ordinary_application import ApplicationTests, WebAlarmApi, MODEL_ID, s5
from web_alarm.turn_service import identities
T='2026-01-01T00:00:00.000000+00:00'
F='RUN STATUS: FAILED\nLegacy failure'
def emit(label,**kw): print(json.dumps(dict(case=label,**kw),ensure_ascii=False),flush=True)
def digest(b): return hashlib.sha256(b).hexdigest()
def tree(root):
    return {p.relative_to(root).as_posix():(digest(p.read_bytes()),p.stat().st_mtime_ns) if p.is_file() else 'dir'
            for p in root.rglob('*')}
def signature(x): return digest(json.dumps(x,sort_keys=True).encode())
def mid(n): return 'msg_'+format(n,'032x')
def folder(r,ch): return r/'.ultra/chats'/ch/'messages'
def put(r,ch,n,role,text):
    return c.commit_raw_message(r,ch,mid(n),role,text)
def raw(r,ch): return c.read_chat_history_bounded(r,ch)['messages']
def texts(rows): return [m['text'] for m in rows]
def tk(r,ch): return [m['original_text'] for m in c.load_chat_messages(r,ch)]
def child(*args):
    return subprocess.Popen([sys.executable,'-B','-X','utf8',E.__file__,'probe',*map(str,args)],
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8')
def collect(p):
    s=p.communicate(timeout=70)[0]
    assert p.returncode==0 and 'NETWORK_DENIALS=0' in s,s
    return json.loads(next(z for z in s.splitlines() if z.startswith('{"case":')))
@contextlib.contextmanager
def observe(base):
    before=tree(base)
    E.writes.clear()
    E.watch=base
    try: yield
    finally:
        E.watch=None
        after=tree(base)
        emit('read_audit',before=signature(before),after=signature(after),entries=len(before),writes=E.writes[:12],count=len(E.writes))
        assert before==after and not E.writes
def get(case,server,headers,ws,ch,query='limit=50'):
    return case.http(server,'GET',f'/ultra/chat/workspaces/{ws}/chats/{ch}/messages?'+query,headers=headers)
def reopen(base,ws,ch):
    a=ApplicationTests()
    a.root=Path(base)
    a.api=WebAlarmApi(a.root/'registry')
    try:
        server=a.serve()
        _,h,_=a.tokens(server)
        before=tree(a.root)
        E.watch=a.root
        status,page=get(a,server,h,ws,ch)
        E.watch=None
        assert before==tree(a.root) and not E.writes
        emit('fresh_interpreter',status=status,order=texts(page['messages']),page_hash=signature(page),writes=len(E.writes))
    finally: a.doCleanups()
def wait_for(predicate):
    deadline=time.monotonic()+30
    while not predicate():
        if time.monotonic()>deadline: raise TimeoutError('worker rendezvous')
        time.sleep(.01)  # process barrier only, never between appends
def writer(r,ch,d,n):
    r,d,n=Path(r),Path(d),int(n)
    publish=c._publish_new_file
    def observed(anchor,parts,payload):
        publish(anchor,parts,payload)
        # Still inside shared writer lock after successful publication.
        with (d/'trace').open('a',encoding='utf8') as f: print(json.loads(payload)['original_text'],file=f)
    (d/str(n)).touch()
    wait_for(lambda:(d/'start').exists())
    with patch.object(c,'_utc_now_iso',return_value=T),patch.object(c,'_publish_new_file',observed):
        result=put(r,ch,n,'user',str(n))
    emit('writer',created=result['created'])
def parallel(base):
    r=base/'parallel'; r.mkdir()
    ch=c.create_chat(r)['chat_id']
    d=base/'barrier'; d.mkdir()
    with patch.object(c,'_utc_now_iso',return_value=T): put(r,ch,99,'user','first')
    ps=[child('writer',r,ch,d,n) for n in range(1,5)]
    wait_for(lambda:all((d/str(n)).exists() for n in range(1,5)))
    (d/'start').touch()
    assert all(collect(p)['created'] for p in ps)
    sequence=['first']+(d/'trace').read_text(encoding='utf8').splitlines()
    order=texts(raw(r,ch))
    assert sorted(sequence)==sorted(order) and len(set(order))==5 and order==tk(r,ch) and sequence!=order
    emit('four_process_writers',publication=sequence,read=order,files=len(list(folder(r,ch).glob('*.json'))))
def twins(base):
    r=base/'seed'; r.mkdir()
    ch=c.create_chat(r)['chat_id']
    outputs=[]
    for i,order in enumerate(((1,3,2),(1,2,3))):
        target=base/str(i)
        shutil.copytree(r,target)
        with patch.object(c,'_utc_now_iso',return_value=T):
            for n in order: put(target,ch,n,'user' if n==1 else 'assistant',{1:'Q',3:'A',2:F}[n])
        files={p.name:digest(p.read_bytes()) for p in folder(target,ch).glob('*.json')}
        outputs.append(files)
        emit('indistinguishable',written=order,raw_hashes=files,read=texts(raw(target,ch)))
    assert outputs[0]==outputs[1] and len(outputs[0])==3
def natural(a):
    t=[c._utc_now_iso() for _ in range(25000)]
    from datetime import datetime
    ticks=[round((datetime.fromisoformat(y)-datetime.fromisoformat(x)).total_seconds()*1e6) for x,y in zip(t,t[1:])]
    emit('clock',samples=len(t),distinct=len(set(t)),equal_adjacent=ticks.count(0),
         min_positive_us=min((x for x in ticks if x>0),default=None),backwards=sum(x<0 for x in ticks),time_info=vars(time.get_clock_info('time')))
    ws,ch=a.create_chat('natural')
    r=Path(a.api.registry.get(ws).workspace_root)
    s=a.serve(); _,h,_=a.tokens(s)
    ties=bad=exact=0
    witness=None
    for i in range(32):
        if i: ch=c.create_chat(r)['chat_id']
        rec=[c.append_raw_message(r,ch,role,text) for role,text in [('user','Q'),('assistant','A'),('assistant',F)]]
        order=texts(raw(r,ch))
        stamps=[m['created_at'] for m in rec]
        ties+=len(set(stamps))<3
        bad+=order!=['Q','A',F]
        if order==['Q',F,'A']:
            exact+=1
            if witness is None:
                status,page=get(a,s,h,ws,ch)
                assert status==200 and texts(page['messages'])==order
                witness=dict(written=[(m['original_text'],m['created_at'],m['message_id']) for m in rec],http=order)
    emit('unmodified_fast_appends',triples=32,tied_triples=ties,wrong_order=bad,exact_symptom=exact,witness=witness)
def legacy(a):
    ws,ch=a.create_chat('legacy')
    r=Path(a.api.registry.get(ws).workspace_root)
    records=[(1,'user','Q'),(3,'assistant','A'),(2,'assistant',F)]
    with patch.object(c,'_utc_now_iso',return_value=T):
        for row in records: put(r,ch,*row)
    files=folder(r,ch)
    ordered=sorted(files.glob('*.json'))
    for i,p in enumerate(reversed(ordered)):
        os.utime(p,(1700000000+i,1700000000+i))
    assert all('producer' not in json.loads(p.read_bytes()) for p in ordered)
    oldscan=c._scan_directory
    oldglob=Path.glob
    with patch.object(c,'_scan_directory',lambda *x,**k:list(reversed(sorted(oldscan(*x,**k))))), \
         patch.object(Path,'glob',lambda *x,**k:iter(sorted(oldglob(*x,**k),reverse=True))):
        assert texts(raw(r,ch))==tk(r,ch)==['Q',F,'A']
    server=a.serve(); _,h,_=a.tokens(server)
    strict=a.serve(offline_chat=s5.OfflineUltraChatService(a.api.registry,a.root)); _,th,_=a.tokens(strict)
    with observe(a.root):
        status,page=get(a,server,h,ws,ch)
        assert status==200 and page['history_state']=='complete'
        assert [m['outcome'] for m in page['messages']]==['request','failed','legacy']
        assert get(a,server,h,ws,ch)==(status,page)
        assert get(a,server,{},ws,ch)[0]==403
        failure,detail=get(a,strict,th,ws,ch)
        assert (failure,detail['error']['code'])==(503,'offline_history_invalid')
        assert get(a,server,h,ws,ch,'before='+mid(999))[0]==404
        for limit in (1,2):
            pages=[]; cursor=None
            for _ in range(4):
                code,q=get(a,server,h,ws,ch,'limit='+str(limit)+('&before='+cursor if cursor else ''))
                assert code==200
                pages.append(texts(q['messages']))
                cursor=q['page']['next_before']
                if not cursor: break
            assert not cursor and sum(reversed(pages),[])==['Q',F,'A']
            emit('stable_pages',limit=limit,newest_page_first=pages)
    fresh=collect(child('reopen',a.root,ws,ch))
    assert fresh['page_hash']==signature(page)
    emit('legacy',http=status,order=texts(page['messages']),outcomes=[m['outcome'] for m in page['messages']],
         reversed_scan_glob_and_mtime_same=True,auth_denied=403,unknown_cursor=404,test_denied=detail['error']['code'],fresh=fresh)
    before=tree(files)
    assert not put(r,ch,*records[0])['created']
    try: put(r,ch,1,'user','different')
    except c.StorageWriteError as exc: assert exc.code=='message_id_conflict'
    else: raise AssertionError('conflict accepted')
    assert tree(files)==before
    emit('same_id',replay_created=False,conflict='message_id_conflict',unchanged=True)
    _,newest=get(a,server,h,ws,ch,'limit=1')
    mark=newest['page']['next_before']
    with patch.object(c,'_utc_now_iso',return_value=T): put(r,ch,0,'system','late system')
    _,older=get(a,server,h,ws,ch,'limit=50&before='+mark)
    combined=texts(older['messages']+newest['messages'])
    assert combined==['late system','Q',F,'A'] and older['messages'][0]['outcome']=='service'
    emit('append_between_pages',new_write='late system',combined=combined,issue='appears as older than cursor')
    (files/(mid(42)+'.json')).write_bytes(b'{')
    wrong=json.loads(ordered[0].read_bytes())
    wrong.update(message_id=mid(43),workspace_id='ws_'+'f'*32)
    (files/(mid(43)+'.json')).write_text(json.dumps(wrong),encoding='utf8')
    wrong.update(message_id=mid(44),workspace_id=c.read_workspace_identity_bounded(r)['workspace_id'])
    wrong.pop('created_at')
    (files/(mid(44)+'.json')).write_text(json.dumps(wrong),encoding='utf8')
    (files/'.interrupted.tmp').write_bytes(b'{')
    with observe(a.root):
        code,partial=get(a,server,h,ws,ch)
        assert code==200 and partial['history_state']=='partial' and partial['excluded']=={'damaged':2,'foreign_identity':1}
        assert texts(partial['messages'])==combined
        try: tk(r,ch)
        except RuntimeError: strict_tk=True
        else: raise AssertionError('Tk unexpectedly accepted corrupt JSON')
        try: c.read_chat_history_bounded(r,ch,limits=c.ReadLimits(max_message_files=2))
        except c.StorageReadError as e: assert e.code=='history_too_large'
        else: raise AssertionError('limit ignored')
        emit('partial',state=partial['history_state'],excluded=partial['excluded'],valid=len(combined),tk_raised=strict_tk,small_limit='history_too_large')
def modern(a):
    ws,ch,s,cap,h,w,url,r,wid=a.application()
    assert a.http(s,'POST',url+'/model',{'model_ref':MODEL_ID},w)[0]==200
    # Choose real Turn hash keys so the second user sorts before the first,
    # and the first assistant sorts before its own user. No identity patch.
    candidates=[(identities(wid,ch,format(n,'032x')),format(n,'032x')) for n in range(1,101)]
    pair=next((x,y) for x,y in itertools.permutations(candidates,2) if
        x[0]['assistant_message_id']<x[0]['user_message_id'] and y[0]['user_message_id']<x[0]['user_message_id'])
    before=[]
    with patch.object(c,'_utc_now_iso',return_value=T):
        for i,(ids,key) in enumerate(pair):
            body={**a.body('Q'+str(i+1)),'idempotency_key':key,'model_ref':MODEL_ID}
            code,res=a.http(s,'POST',url+'/turns',body,w)
            assert (code,res.get('state'))==(200,'SUCCEEDED'),(code,res.get('state'))
            before.extend([ids['user_message_id'],ids['assistant_message_id']])
    std=a.serve()
    _,sh,_=a.tokens(std)
    with observe(a.root):
        status,page=get(a,std,sh,ws,ch)
        assert status==200
        order=[before.index(m['message_id']) for m in page['messages']]
        assert sorted(order)==[0,1,2,3] and order.index(1)<order.index(0) and order.index(2)<order.index(0)
        context=s.web_alarm_ultra_chat._chat_context(r,ch)
        users=[m['content'] for m in context if m['role']=='user']
        assert users==['Q2','Q1']
    # Separate diagnostic of the unexpected write attempts. Still a failure
    # of the strict no-mutator criterion, even when no directory changed.
    pre=tree(a.root)
    E.writes.clear()
    E.watch=a.root
    try: tc,tp=get(a,s,h,ws,ch)
    finally: E.watch=None
    assert tc==200 and texts(tp['messages'])==texts(page['messages'])
    assert tree(a.root)==pre and E.writes and all(x==['os.mkdir','projects'] for x in E.writes)
    emit('fixture_GET_no_mutator_FAIL',calls=E.writes,unchanged=True,signature=signature(pre))
    again,replay=a.http(s,'POST',url+'/turns',body,w)
    assert again==200 and replay['turn_id']==res['turn_id'] and len(raw(r,ch))==4
    emit('ordinary_two_synthetic_turns',committed=['Q1','A1','Q2','A2'],http=[['Q1','A1','Q2','A2'][i] for i in order],
         context_users=users,context_roles=[m['role'] for m in context],same_turn_replayed=True,raw_count=4)
    import httpx
    seen=[]
    original=httpx.MockTransport.handle_async_request
    async def trace(mock,request):
        seen.append([m['content'] for m in json.loads(request.content)['messages'] if m['role']=='user'])
        return await original(mock,request)
    with patch.object(httpx.MockTransport,'handle_async_request',trace):
        code,res=a.http(s,'POST',url+'/turns',{**a.body('Q3'),'model_ref':MODEL_ID},w)
    assert (code,res.get('state'))==(200,'SUCCEEDED') and seen==[['Q2','Q1','Q3']],(code,res.get('state'),seen)
    emit('mock_wire_only',users=seen)
def test_profile(a):
    ws,ch=a.create_chat('TEST direct service')
    r=Path(a.api.registry.get(ws).workspace_root)
    server=a.serve(offline_chat=a.service)
    cap,h,w=a.tokens(server)
    assert not cap['real_available']
    url=f'/ultra/chat/workspaces/{ws}/chats/{ch}/turns'
    status,res=a.http(server,'POST',url,a.body('profile request'),w)
    assert status==200 and res.get('state')=='SUCCEEDED',(status,res.get('state'))
    with observe(a.root):
        status,page=get(a,server,h,ws,ch)
        assert status==200 and len(page['messages'])==2
        emit('direct_ordinary_core_TEST_service_GET',status=status,roles=[x['role'] for x in page['messages']])
    # Hand-authored historical v1 input, independent of the current writer.
    old=c.create_chat(r)['chat_id']
    d=folder(r,old)
    d.mkdir(exist_ok=True)
    wid=c.read_workspace_identity_bounded(r)['workspace_id']
    std=a.serve()
    _,sh,_=a.tokens(std)
    for i,perm in enumerate(itertools.permutations((1,2,3))):
        for n,role,body in zip(perm,['user','assistant','assistant'],['Q','A',F]):
            (d/(mid(n)+'.json')).write_text(json.dumps(dict(workspace_id=wid,chat_id=old,message_id=mid(n),
                original_text=body,role=role,created_at='2025-01-01T00:00:00+00:00')),encoding='utf8')
        with observe(a.root):
            st,p=get(a,std,sh,ws,old)
            assert st==200 and p['history_state']=='complete'
            got=texts(p['messages'])
            assert got==tk(r,old)==[['Q','A',F][perm.index(n)] for n in (1,2,3)]
            err,why=get(a,server,h,ws,old)
            assert err==503 and why['error']['code']=='offline_history_invalid'
            emit('legacy_without_schema_or_producer',ids=perm,read=got,TEST=err)
    _,p=get(a,std,sh,ws,old,'limit=1')
    cursor=p['page']['next_before']
    (d/(cursor+'.json')).unlink()  # only this disposable, hand-built synthetic fixture
    with observe(a.root):
        code,error=get(a,std,sh,ws,old,'limit=1&before='+cursor)
        status,page=get(a,std,sh,ws,old)
        assert code==404 and error['error']['code']=='cursor_not_found'
        assert status==200 and page['history_state']=='complete' and len(page['messages'])==2
        emit('missing_file',cursor=code,remaining=2,history_state=page['history_state'])
def main(entry,*args):
    global E
    E=entry
    assert Path(c.__file__).resolve().parent==Path.cwd().resolve()
    if args==('profile',):
        a=ApplicationTests()
        try:
            a.setUp()
            test_profile(a)
        finally: assert a.doCleanups()
        return
    if args:
        assert Path(args[1]).resolve().is_relative_to(E.box)
        return {'reopen':reopen,'writer':writer}[args[0]](*args[1:])
    with tempfile.TemporaryDirectory() as td:
        twins(Path(td))
        parallel(Path(td))
    for fn in (natural,legacy,modern):
        a=ApplicationTests()
        try:
            a.setUp()
            fn(a)
            a.oauth.assert_not_called()
        finally: assert a.doCleanups()
    emit('done',unexpected=0)
