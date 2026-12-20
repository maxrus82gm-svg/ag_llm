"""Navigate to a fresh real 2k Workspace, then F5, then one distant thumb jump."""
import sys
import json
import os
import time
import subprocess
from pathlib import Path
from types import SimpleNamespace
import context_storage as core
from test_web_alarm_ordinary_application import ApplicationTests
from web_alarm.server import UI_VERSION

box=Path(os.environ['CODEX_REVIEW_SANDBOX']).resolve()
out=Path(sys.argv[1])
assert __debug__ and box.parent==Path.cwd().parent and out.parent==box.parent
out.mkdir()
browser='chrome' if 'Chrome' in out.name else 'edge'
case=ApplicationTests()
try:
    case.setUp()
    ws,cid=case.create_chat('synthetic')
    root=Path(case.api.registry.get(ws).workspace_root)
    assert root.resolve().is_relative_to(box)
    wid=core.read_workspace_identity_bounded(root)['workspace_id']
    folder=root/'.ultra'/'chats'/cid/'messages'
    for i in range(1,2001):
        mid=f'msg_{i:032d}'
        item=dict(schema_version=1,chat_id=cid,workspace_id=wid,message_id=mid,raw_seq=i,
                  created_at=f'2026-01-01T00:{i//60:02d}:{i%60:02d}Z',role='user' if i%2 else 'assistant',
                  original_text='a'+str(i)+' Проверка строки.'*8)
        (folder/(mid+'.json')).write_bytes(json.dumps(item,ensure_ascii=False).encode())
    import threading
    def track(name):
        old=getattr(core,name)
        def timed(*args,**kwargs):
            began=time.perf_counter()
            try:return old(*args,**kwargs)
            finally:print('IO',name,threading.get_ident(),round((began-start)*1000,1),round((time.perf_counter()-began)*1000,1),flush=True)
        setattr(core,name,timed)
    for name in ['read_chat_history_bounded','_cold_history_reads','list_chats_bounded']:
        track(name)
    start=time.perf_counter()
    server=case.serve()
    server.web_alarm_instance={'profile':'standard','ui_version':UI_VERSION}
    server.web_alarm_launch=SimpleNamespace(standard=True)
    print('READY_MS',1000*(time.perf_counter()-start),flush=True)
    cmd=['node', Path(__file__).with_suffix('.cjs'),box/'edge',
         f'http://127.0.0.1:{server.server_port}/#chat',out,browser,json.dumps(dict(workspace=ws,chat=cid))]
    result=subprocess.run(cmd,capture_output=True,timeout=140,creationflags=subprocess.CREATE_NO_WINDOW,
                           env={**os.environ,**getattr(sys,'_browser_os_paths',{})})
    print(result.stdout.decode('utf8','replace'),flush=True)
    assert result.returncode==0
finally:case.doCleanups()

