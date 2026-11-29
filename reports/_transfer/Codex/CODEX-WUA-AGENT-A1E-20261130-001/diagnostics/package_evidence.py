"""Task-specific, sanitized author evidence; never copies runtime/user data."""
import difflib
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

TASK='CODEX-WUA-AGENT-A1E-20261130-001'
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
TREE=ROOT/'_ultra_agent_test'/'AG0006_INTEGRATION'
REPORT=ROOT/'reports'/TASK
LOCAL=ROOT/'reports'/'_local'/TASK
TRANSFER=ROOT/'reports'/'_transfer'/'Codex'/TASK
BASE='fa76646416a6ae9aed8dec92344c951ca71ec5ce'
MERGE='934fc44d9e37858171067af1addabb0ec3864ce5'
DOCS=['Документация/Агентская система Студии Нейрополис.md',
      'Документация/План исполнения агентской системы.md',
      'Документация/Реестр задач агентской системы.md']
SOURCE=['web_alarm/agent_tool_runtime.py','web_alarm/agent_loop.py',
        'web_alarm/agent_legacy_read.py','web_alarm/agent_provider_codec.py',
        'web_alarm/ordinary_provider.py','web_alarm/turn_service.py','web_alarm/ultra_chat.py',
        'web_alarm/ui.py','test_web_alarm_agent_chat.py','test_web_alarm_ultra_chat_ui.js',
        'test_web_alarm_agent_tool_runtime.py','test_web_alarm_agent_loop.py',
        'test_web_alarm_agent_legacy_read.py','test_web_alarm_agent_provider_codec.py',
        'test_web_alarm_colibri_standard_wiring.py','test_web_alarm_colibri_bridge_transport.py',
        'test_web_alarm_ordinary_application.py','test_web_alarm_ultra_chat_turn_service.py',
        'test_web_alarm_ordinary_core_bridge.py','test_web_alarm_ultra_connections.py','test_web_alarm_launcher.py',
        'server.py','context_storage.py','run_store.py','model_registry.py','ordinary_chat_service.py',
        'web_alarm/ordinary_chat_bridge.py','web_alarm/colibri_owner_lease.py','web_alarm/workspace_registry.py',
        'web_alarm/server.py','web_alarm/colibri_contract_v1/openapi.yaml',
        'Start_WebAlarm_Standard.cmd','Start_WebAlarm_Test.cmd']+DOCS

def sha(b): return hashlib.sha256(b).hexdigest()
def git(*args):
    return subprocess.check_output(['git','-c','core.quotepath=false','-C',str(TREE),*args])
def write_once(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.read_bytes()!=data: raise ValueError('Existing evidence differs: '+str(path))
    if not path.exists(): path.write_bytes(data)
def copy(src,dst): write_once(dst,src.read_bytes())
def packed_json(value): return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
def sanitize(data):
    value=data.decode('utf-8-sig')
    value=re.sub(r'C:[\\/]Users[\\/][^\\/\s]+',r'<USER_PROFILE>',value,flags=re.I)
    return value.encode('utf-8')
def seal(folder):
    files=[{'path':p.relative_to(folder).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
           for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='manifest.json']
    (folder/'manifest.json').write_bytes(packed_json({'schema':'codex-transfer-manifest-v1',
        'task_id':TASK,'status':'AUTHOR BOUNDED OFFLINE PASS / LIVE HOLD','algorithm':'SHA-256','files':files}))
    return len(files)

assert git('rev-parse','HEAD').decode().strip()==MERGE
assert git('branch','--show-current').decode().strip()=='integration/agent-chat-ag0006'
source_rows=[]
for name in SOURCE:
    b=(TREE/name).read_bytes()
    source_rows.append({'path':name,'bytes':len(b),'sha256':sha(b),
                        'git_blob':git('hash-object','--path='+name,name).decode().strip()})
    copy(TREE/name,TRANSFER/'source'/name)
write_once(REPORT/'source_manifest.json',packed_json({'schema':'codex-source-manifest-v1','task_id':TASK,
    'base':BASE,'merge':MERGE,'parents':[BASE,'0bd7236260af76d45def09a75dba8872f910b456'],
    'files':source_rows}))
new=Path('test_web_alarm_agent_chat.py')
new_patch=''.join(difflib.unified_diff([], (TREE/new).read_text(encoding='utf-8-sig').splitlines(keepends=True),
                                     fromfile='/dev/null',tofile='b/'+new.as_posix())).encode('utf-8')
for name,rev in [('final-local.diff',BASE),('integration-only.diff',MERGE)]:
    raw=git('diff','--binary',rev,'--',*[p for p in SOURCE if p!=new.as_posix()])+new_patch
    write_once(LOCAL/name,raw)
    write_once(REPORT/name,sanitize(raw))
write_once(REPORT/'merge_result.json',packed_json({'merge':MERGE,
    'parents':git('show','-s','--format=%P',MERGE).decode().split(),
    'merge_base':'06c5fde44484251cffbf0cfb782b826964068f34','conflicts':0,'pushed':False,
    'source_main_unchanged':True,'source_code_committed':False,
    'merge_changed_paths':git('diff','--name-only',BASE,MERGE).decode().splitlines()}))
logs=[]
for src in sorted(LOCAL.glob('*.log')):
    b=src.read_bytes();clean=sanitize(b)
    copy_name=src.name
    write_once(REPORT/'evidence'/copy_name,clean)
    write_once(TRANSFER/'logs'/copy_name,clean)
    logs.append({'name':copy_name,'local_original_sha256':sha(b),'sanitized_sha256':sha(clean),
                 'sanitization':'profile path replacement only; content/counts retained'})
write_once(REPORT/'log_provenance.json',packed_json({'task_id':TASK,'files':logs}))
for src in sorted(REPORT.glob('*')):
    if src.is_file() and src.name not in ('manifest.json','handoff_task.md','task_record.json','finish_receipt.md'):
        copy(src,TRANSFER/src.name)
for name in ('offline_runner.py','negative_control.py','package_evidence.py'):
    copy(HERE/name,TRANSFER/'diagnostics'/name)
for name in ('handoff_task.md','task_record.json','finish_receipt.md'):
    if (REPORT/name).exists(): copy(REPORT/name,TRANSFER/'finish'/name)
for name in ('finish.json','finish_check.json'):
    if (LOCAL/name).exists():
        write_once(REPORT/'evidence'/name,sanitize((LOCAL/name).read_bytes()))
        write_once(TRANSFER/'finish'/name,sanitize((LOCAL/name).read_bytes()))
print(json.dumps({'report_files':seal(REPORT),'transfer_files':seal(TRANSFER),'source_files':len(source_rows)}))
