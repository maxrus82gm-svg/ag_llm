"""From repo root: python -B -X utf8 .../run.py scratch label layout kind [selectors]."""
from pathlib import Path
import json,sys,hashlib,os,re,subprocess,time,shutil
root=Path.cwd()
here=Path(__file__).resolve().parent
scratch=Path(sys.argv[1]).resolve()
label,layout,kind,*args=sys.argv[2:]
cwd=scratch/layout
assert (scratch.parent==(root/'reports/_local').resolve() or scratch.name=='ssd87' or (scratch.parent.name=='_ultra_agent_test' and scratch.name==here.parents[1].name)) and (cwd/'context_storage.py').is_file()
logs=scratch/'logs'
logs.mkdir(exist_ok=True)
assert not (logs/(label+'.raw')).exists()
box=scratch/('b'+hashlib.sha256(label.encode()).hexdigest()[:5])
box.mkdir()
env={k:v for k,v in os.environ.items() if k.upper() in
     {'SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','PATH','PATHEXT','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','OS'}}
for k in ('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','USERPROFILE','HOME'):
    p=box/('temp' if k.startswith('T') else k.lower())
    p.mkdir(exist_ok=True)
    env[k]=str(p)
ext='reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001'
d7='reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001'
env.update(CODEX_REVIEW_SANDBOX=str(box),PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',
           PYTHONUTF8='1',PYTHONIOENCODING='utf8',PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',
           PYTHONPATH=os.pathsep.join(map(str,[cwd,cwd/d7,cwd/ext,here])),GIGACHAT_CREDENTIALS='',GIGACHAT_SCOPE='')
cmd=[sys.executable,'-B','-X','utf8']
if kind=='early':
    guard=cwd/'reports/CODEX-WUA-CHAT-ORDINARY-CORE-BRIDGE-001/guard'
    assert (guard/'sitecustomize.py').is_file()
    env.update(ORDINARY_GUARD_LOG=str(logs/(label+'.guard')),ORDINARY_GUARD_NETWORK='loopback',
               ORDINARY_GUARD_ROOT=str(cwd),PYTHONPATH=str(guard)+os.pathsep+env['PYTHONPATH'])
    cmd+=['-c',"import sys,unittest; assert 'sitecustomize' in sys.modules; unittest.main(module=None,verbosity=2)",*args]
elif kind=='tests': cmd+=[ext+'/offline_runner.py','tests',*args]
elif kind=='bench': cmd+=[ext+'/offline_runner.py','script',str(here/'bench.py')]
elif kind=='h71': cmd+=[str(here/'entry.py'),*args]
elif kind=='js': cmd=[shutil.which('node'),'--test',*args]
elif kind=='direct': cmd+=args
else: raise ValueError(kind)
start=time.monotonic()
with (logs/(label+'.raw')).open('wb') as out:
    result=subprocess.run(cmd,cwd=cwd,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=1800)
raw=(logs/(label+'.raw')).read_bytes()
s=raw.decode('utf8','replace').replace('\r\n','\n')
def clean(s):
    for path,tag in [(scratch,'<scratch>'),(root,'<repo>'),(Path(sys.base_prefix),'<python>'),(Path.home(),'<home>')]:
        for slash in ('\\\\','\\','/'):
            s=re.sub(re.escape(str(path).replace('\\',slash)),tag,s,flags=re.I)
    return s
s=clean(s)
info=dict(label=label,layout=layout,kind=kind,args=args,cmd=[clean(k) for k in cmd],exit=result.returncode,
          seconds=round(time.monotonic()-start,2),raw_sha256=hashlib.sha256(raw).hexdigest(),
          files={n:hashlib.sha256((cwd/n).read_bytes()).hexdigest() for n in
          ('context_storage.py','web_alarm/turn_service.py','web_alarm/agent_loop.py','web_alarm/ordinary_provider.py',
           'web_alarm/ultra_chat.py','test_ultra_chat_storage.py','test_ultra_chat_read.py','test_web_alarm_ordinary_application.py',
           'test_web_alarm_ultra_chat.py','test_web_alarm_ultra_chat_turn_service.py','test_web_alarm_ultra_chat_turn_http.py',
           'test_web_alarm_ultra_chat_s5_recovery.py','test_web_alarm_agent_chat.py')},
          summary=re.findall(r'^(?:Ran \d+ tests?.*|FAILED \(.+\)|OK(?: \(.+\))?|(?:OFFLINE_)?NETWORK_DENIALS=\d+|# (?:tests|pass|fail|skipped|cancelled|todo) \d+|S1_STATIC_SOURCE_ONLY_RESULT.*)$',s,re.M))
(logs/(label+'.txt')).write_text(s,encoding='utf8',newline='\n')
(logs/(label+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
print(label,info['exit'],info['seconds'],info['summary'],flush=True)
sys.exit(result.returncode)

