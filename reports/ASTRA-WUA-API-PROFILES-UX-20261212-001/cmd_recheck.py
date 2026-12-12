"""Run only the physical TEST CMD case on an isolated Windows profile, without network setup."""
from pathlib import Path
import json
import os
import subprocess
import sys
import verify

box=Path(sys.argv[1]).resolve()
layout=box/'a'
assert __debug__ and sys.platform=='win32' and box.parent==(Path.cwd()/'reports/_local').resolve()
layout.mkdir(parents=True,exist_ok=False)
src=json.loads((verify.here/'sources.json').read_bytes())
files=src['files']
assert len(files)==458
for name,item in files.items():
    data=Path(name).read_bytes()
    assert verify.sha(data)==item['bytes_sha256'], name
    dest=layout/name
    assert dest.resolve().is_relative_to(layout)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)
env={k:v for k,v in os.environ.items() if k.upper() in {
    'PATH','SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','PATHEXT','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','OS'}}
for key in ('TMP','TEMP','TMPDIR','APPDATA','LOCALAPPDATA','HOME','USERPROFILE'):
    folder=box/'cmd-env'/('temp' if key.startswith('T') else key.lower())
    folder.mkdir(exist_ok=True,parents=True)
    env[key]=str(folder)
env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
setup=Path('reports/CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001/diagnostics/launcher_env.py')
exe=[sys.executable,'-B','-X','utf8']
def invoke(cmd):
    proc=subprocess.run(cmd, check=True, env=env, capture_output=True, encoding='utf8')
    return proc.stdout.strip()

assert not (layout/'.venv').exists()
dep_check=invoke(exe+['-m','pip','check'])
invoke(exe+[str(setup),str(layout)])
smoke='''import sys, json, importlib.metadata as m, httpx, win32api, win32con, win32security
print(json.dumps([sys.version.split()[0], m.version('httpx'), m.version('pywin32')]))'''
probes=[json.loads(invoke([str(name),'-B','-X','utf8','-c',smoke]))
        for name in (sys.executable,layout/'.venv/Scripts/python.exe')]
assert probes[0]==probes[1]==['3.12.10','0.28.1','312']
print(dep_check,probes,flush=True)
kind,args='tests','test_web_alarm_ordinary_test_activation.ActivationTests.test_permanent_cmd_chat_flow_and_cleanup'
code=subprocess.run(exe+[str(verify.runner),str(box),'cmd-recheck','a',kind,*args.split()],env=env).returncode
assert all(verify.sha((layout/name).read_bytes())==v['bytes_sha256'] for name,v in files.items())
receipt=dict(source_sha256=src['source_sha256'],before_and_after=len(files),versions=probes,pip=dep_check,
             setup=setup.as_posix(),setup_sha256=verify.sha(setup.read_bytes()),results={'cmd-recheck':code})
with (box/'cmd-recheck.json').open('x',encoding='utf8') as out:
    json.dump(receipt,out,indent=2)
print(json.dumps(receipt),flush=True)
sys.exit(code)
