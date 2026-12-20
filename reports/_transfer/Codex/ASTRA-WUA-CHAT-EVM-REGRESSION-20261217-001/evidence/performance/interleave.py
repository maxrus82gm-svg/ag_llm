"""Alternate two pinned builds on M. The children only use the OFFLINE fixture."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from contextlib import ExitStack

repo = Path.cwd().resolve()
evidence = Path(__file__).resolve().parents[1]
work = Path(sys.argv[1]).resolve()
assert __debug__ and work in (repo/'reports'/'_local'/evidence.parent.name, Path('S:/_ultra_agent_test')/evidence.parent.name)
tail = sys.argv[2]
assert tail.isalnum()
order = ['ultra','pro','ultra','cloud','ultra','local','cloud','local','pro']
versions = ('base','final')
opts = dict(text=True, encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW,
            bufsize=1, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
prefix = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'

def check(root):
    pin = json.loads((work/(root.name+'.json')).read_bytes())
    for name,value in pin["files"].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==value['bytes_sha256'],name
    return pin["source_sha256"]

with ExitStack() as stack:
    endpoints={}
    for v in versions:
        root=work/v
        pin=check(root)
        print('ALTERNATE PIN',v,pin,flush=True)
        scope=work/('alternate'+tail+v)
        scope.mkdir()
        env={k:vv for k,vv in os.environ.items() if k.upper() in
             {'SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','PATH','PATHEXT','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','OS'}}
        for k in ('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','USERPROFILE','HOME'):
            folder=scope/('temp' if k.startswith('T') else k.lower())
            folder.mkdir(exist_ok=True)
            env[k]=str(folder)
        env.update(CODEX_REVIEW_SANDBOX=str(scope), PYTHONNOUSERSITE='1',
                   PYTHONUTF8='1', PYTHONIOENCODING='utf8', PYTHONDONTWRITEBYTECODE='1',
                   PIP_NO_INDEX='1', PYTHONPATH=str(root), GIGACHAT_CREDENTIALS='')
        err=stack.enter_context((scope/'stderr.txt').open('x',encoding='utf-8'))
        p=subprocess.Popen([sys.executable,'-B','-X','utf8',prefix,'script',str(evidence/'performance/choice_child.py')],
                           cwd=root, env=env, stderr=err, **opts)
        def abort(process, name):
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=10)
        stack.callback(abort,p,v)
        endpoints[v]=p
    for v,p in endpoints.items():
        assert p.stdout.readline().strip()=='ALTERNATE READY',v
    for n,selected in enumerate(order*6):
        alternating=versions if (n+(tail=='Reverse'))%2==0 else tuple(reversed(versions))
        for v in alternating:
            p=endpoints[v]
            p.stdin.write(selected+'\n')
            p.stdin.flush()
            line=p.stdout.readline()
            assert line.startswith('ALTERNATE ROW '),(n,v,p.poll(),line[:40])
            print('ALT',json.dumps(dict(n=n, build=v, **json.loads(line[14:]))),flush=True)
    for v,p in endpoints.items():
        p.stdin.write('verify\n')
        p.stdin.flush()
        result=p.stdout.readline()
        assert result.startswith('ALTERNATE PASS') and p.wait(timeout=10)==0,(v,p.returncode)
        check(work/v)
        print(v,result.strip(),flush=True)
