"""Child entry. Extra loopback-only boundary for BOTH unmodified runner paths."""
import atexit, ipaddress, json, os, runpy, sys, tempfile, uuid
from pathlib import Path
assert sys.flags.dont_write_bytecode and sys.flags.optimize == 0
root=Path.cwd().resolve()
box=Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve()
assert root.name in ('s','g') and box.parent==root.parent and Path(os.environ['TEMP']).resolve().is_relative_to(box)
sys.path.insert(0,str(root))
denied=[]
watch=None
writes=[]
def audit(event,args):
    if event in ('socket.connect','socket.bind','socket.sendto','socket.getaddrinfo','socket.gethostbyname'):
        host=args[0] if event in ('socket.getaddrinfo','socket.gethostbyname') else args[-1]
        if isinstance(host,tuple): host=host[0]
        if isinstance(host,bytes): host=host.decode('ascii','replace')
        try: ok=host=='localhost' or ipaddress.ip_address(host).is_loopback
        except ValueError: ok=False
        if not ok:
            denied.append(event)
            raise PermissionError('offline')
    if watch is not None and (event in ('os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.truncate','os.utime','os.chmod') or
        event=='open' and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)):
        for path in args[:2 if event in ('os.rename','os.link','os.symlink') else 1]:
            if isinstance(path,(str,bytes)) and Path(os.fsdecode(path)).absolute().is_relative_to(watch):
                writes.append([event,Path(os.fsdecode(path)).name])
                if len(writes)==1:
                    f=sys._getframe(1)
                    stack=[]
                    while f:
                        stack.append([Path(f.f_code.co_filename).name,f.f_code.co_name,f.f_lineno])
                        f=f.f_back
                    print(json.dumps(dict(case='first_mutator',stack=stack)),flush=True)
sys.addaudithook(audit)
atexit.register(lambda:print('NETWORK_DENIALS='+str(len(denied))))
mode,*args=sys.argv[1:]
if mode in ('probe','profile'):
    import probes
    if mode=='profile': args=['profile']
    probes.main(sys.modules[__name__],*args)
    assert not denied
    sys.exit(0)
target='test_web_alarm_ordinary_application.ApplicationTests.test_standard_legacy_history_without_test_turn_is_readable_and_unchanged'
if mode in ('red','clock_control','id_control','rollback','all_equal'):
    import context_storage as c
    assert Path(c.__file__).resolve().parent==root
    # Change only the two input sources at their RAW call sites. No test, sort,
    # storage function, HTTP result, clock outside RAW or temp UUID is replaced.
    ids=iter('123' if mode=='id_control' else '132')
    ticks=iter(dict(red='011',clock_control='012',id_control='011',rollback='021',all_equal='000')[mode])
    real_clock=c._utc_now_iso
    class UUIDs:
        def uuid4(self):
            if sys._getframe(1).f_code is c.append_raw_message.__code__:
                return uuid.UUID(next(ids)+'0000000-0000-4000-8000-000000000000')
            return uuid.uuid4()
        def __getattr__(self,key): return getattr(uuid,key)
    def clock():
        f=sys._getframe(1)
        if f.f_code is not c.commit_raw_message.__code__: return real_clock()
        t='2026-01-01T00:00:00.00000'+next(ticks)+'+00:00'
        print('RAW_INPUT',json.dumps([f.f_locals['original_text'],t,f.f_locals['message_id']],ensure_ascii=False),flush=True)
        return t
    c.uuid=UUIDs()
    c._utc_now_iso=clock
if mode=='bench':
    import context_storage as c, time, statistics
    with tempfile.TemporaryDirectory() as d:
        r=Path(d)
        ch=c.create_chat(r)['chat_id']
        appends=[]
        for n in range(1,1025):
            start=time.perf_counter_ns()
            c.append_raw_message(r,ch,'assistant','x'*128)
            appends.append((time.perf_counter_ns()-start)/1e6)
            if n in (32,256,1024):
                samples=[]
                for _ in range(3):
                    start=time.perf_counter_ns()
                    page=c.read_chat_history_bounded(r,ch)
                    samples.append(round((time.perf_counter_ns()-start)/1e6,2))
                    assert not page['excluded'] and len(page['messages'])==n
                print(json.dumps(dict(n=n,bytes=page['bytes_read'],read_ms=samples,
                    median_last_32_append_ms=round(statistics.median(appends[-32:]),2))),flush=True)
    assert not denied
    sys.exit(0)
if mode=='m16':
    selectors=['test_web_alarm_model_cards.Http.test_m16_http_only_for_the_local_page_and_no_secret_anywhere']
elif mode=='storage':
    selectors=['test_ultra_chat_read.HistoryTests','test_ultra_chat_read.LimitTests','test_ultra_chat_read.ReadOnlyTests',
               'test_ultra_chat_storage.FormatTests','test_ultra_chat_storage.RawIdempotencyTests',
               'test_ultra_chat_storage.ConcurrencyTests.test_two_processes_commit_one_message_id',
               'test_web_alarm_ultra_chat_turn_service.TurnTests.test_process_exit_recovery_and_raw_identity',
               'test_web_alarm_ultra_chat_s5.OfflineChatTests.test_explicit_repeat_recovers_pending_result']
elif mode=='suite':
    selectors=(['test_web_alarm_standard_live','test_web_alarm_live_bootstrap','test_web_alarm_gigachat_multimodel',
                'test_web_alarm_gigachat_live_control','test_web_alarm_ordinary_application','test_web_alarm_external_api',
                'test_web_alarm_model_cards'] if root.name=='s' else ['test_web_alarm_ultra_chat','test_web_alarm_ordinary_application'])
else: selectors=[target]
print('LAYOUT',root.name,'MODE',mode,'SELECTORS',*selectors,flush=True)
if root.name=='g':
    runner=root/'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
    sys.argv=[str(runner),'tests',*selectors]
    runpy.run_path(str(runner),run_name='__main__')
else:
    assert not (root/'reports').exists()
    sys.argv=['unittest','-v',*selectors]
    runpy.run_module('unittest',run_name='__main__',alter_sys=True)
