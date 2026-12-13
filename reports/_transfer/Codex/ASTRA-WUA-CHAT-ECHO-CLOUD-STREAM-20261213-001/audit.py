"""Read-only evidence checks. Run with Python 3.12 from repository root."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import sys

assert __debug__
here=Path(__file__).resolve().parent
ev=here/'evidence'
def read(p):
    return json.loads(p.read_bytes())
def sha(data):
    return hashlib.sha256(data).hexdigest()
def normalized(p):
    return p.read_bytes().replace(b'\r\n',b'\n')
refs=read(here/'sources.json')
first=read(ev/'first_candidate'/'sources.json')
base=read(here.parent/'ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/sources.json')
for group in [refs,first,base]:
    assert len(group['files'])==459
    assert group['source_sha256']==sha(json.dumps({k:v['bytes_sha256'] for k,v in group['files'].items()},
                                                 sort_keys=True,separators=(',',':')).encode())
for k,v in refs['files'].items():
    assert sha(normalized(Path(k)))==v['lf_sha256'],k
delta=set(k for k in refs['files'] if refs['files'][k]!=base['files'][k])
assert len(delta)==7 and delta==set(read(here/'changes.json'))
assert {k for k in refs['files'] if refs['files'][k]!=first['files'][k]}=={'web_alarm/ui.py','test_web_alarm_ultra_chat_ui.js'}
review=read(ev/'replay-verify.json')
assert review['candidate']==refs['source_sha256'] and review['baseline']==base['source_sha256'] and review['result']=='PASS'
runs=read(ev/'runs.json')
logs=runs['entries']
def log(label):
    return normalized(here/logs[label]['log']).decode()
def ok(label):
    assert logs[label]['exit']==0,label
    return log(label)
for label,r in logs.items():
    assert sha(normalized(here/r['log']))==r['sha256'],label
    if r['kind']=='tests' and r['exit']==0:
        assert 'OFFLINE_NETWORK_DENIALS=0' in log(label)
assert sorted(k for k,r in logs.items() if r['exit'])==sorted(read(ev/'package_notes.json')['nonzero'])
for key in ('redStream','redUI'):
    clone=read(ev/'red_replay'/(key+'.json'))
    assert clone['exit']==logs[key]['exit']==1 and [s.split(' in ')[0] for s in clone['summary']]==[s.split(' in ')[0] for s in logs[key]['summary']]
    assert clone['files']==logs[key]['files']
assert '# fail 4' in log('redUI') and "None != 'Начало 🌱'" in log('redStream')
assert 'Прервано' in log('redRecovery') and '# pass 96' in ok('greenRecovery')
assert ok('astControls').count('REJECTED web_alarm.')==5
assert 'changed reconciliation AST' in log('old-pins') and 'REACHES_POLICY' in log('old-policy')
assert 'ok=True violations=0' in ok('final-s1')
assert json.loads(ok('final-s2'))['counts']['run']==73
assert '# pass 251' in ok('final-ui') and '# fail 0' in ok('final-ui') and '# skipped 0' in ok('final-ui')
assert 'test_permanent_cmd_chat_flow_and_cleanup' in log('core-bridge') and 'FAILED (failures=1, skipped=1)' in log('core-bridge')
assert 'Project Python is missing' in log('core-bridge') and ' ... ok' in ok('cmd-activation')
skips=[]
for tag in ['turns','stage5','core-bridge']:
    skips += [row.split(' ')[0] for row in log(tag).splitlines() if ' ... skipped' in row]
assert len(skips)==3 and all(test in ok('early-guard') for test in skips)
assert [json.loads(v)['event'] for v in (ev/'logs/early-guard.guard.txt').read_text('utf8').splitlines()]==[
    'socket.connect','socket.getaddrinfo','credential_read']*3
for key,n in runs['python_runs'].items():
    if key=='core-bridge':
        assert n==76
    else:
        body=ok(key)
        if key!='final-s2':
            assert int(re.search(r'Ran (\d+) tests?',body).group(1))-runs['skips_recovered'].get(key,0)==n
assert sum(runs['python_runs'].values())==616
assert all(' ... ok' in r for r in ok('ordinary-http').splitlines() if 'PublicationAuthorityTests.' in r)
assert 'PASS 2 windows no messages' in ok('edgeVisibility3')
assert 'PASS restored visibility without automatic switch' in ok('edgeVisibility3')
assert 'PASS live status overrides' in ok('edgeRecovery2') and 'PASS 1 POST / 1 attempt / 2 new RAW' in ok('edgeRecovery2')
for label in ['edgeQuiet','edgeRecovery2','edgeVisibility3']:
    assert logs[label]['source']==refs['source_sha256']
for tag in ['edgeRedVisibility3','edgeVisibility3']:
    states={row.split(' ',2)[1]:json.loads(row.split(' ',2)[2]) for row in ok(tag).splitlines() if row.startswith('VIS ')}
    assert states['before']['listed'] and all(s['draft'] for s in states.values())
    assert not states['hidden']['listed'] and not states['hidden']['disabled'] and states['disabled']['disabled']
    assert ('по-прежнему' in states['hidden']['note'])==(tag=='edgeVisibility3')
    assert all('по-прежнему' not in states[x]['note'] for x in ('profile','disabled'))
for label in ('h77','h78-ui','h78-readonly','h78-loop','final-h77','final-h78-ui','final-reopen79'):
    ok(label)
assert ok('final-h78-ui').count("PASS fresh window")==4
for tag in ['green'+str(n)+'-ordering79' for n in range(1,6)]+['green-projection79','green-retry-control79']:
    rows=[json.loads(line) for line in ok(tag).splitlines() if line.startswith('{"second"')]
    assert len(rows)==3 and all(r['latest_preserved'] and r['posts']==r['attempts']==2 for r in rows)
assert ok('green-retry-control79').count('No Origin HTTP 403, no change or transport: 5/5')==3
assert 'WinError 10053' in log('green-control79')
matrix,doc=runpy.run_path(str(here/'timings.py'))['build'](ev/'logs/edgeRed7.txt',ev/'logs/edgeQuiet.txt')
assert read(ev/'matrix.json')==matrix and (here/'timings.md').read_text('utf8')==doc
shots=list((ev/'screens').rglob('*.png'))
assert len(shots)==38
for f in shots:
    data=f.read_bytes()
    assert data.startswith(b'\x89PNG') and struct.unpack('>II',data[16:24])==(1450,1040)
if (here/'manifest.json').exists():
    manifest=read(here/'manifest.json')
    for path,ref in manifest['files'].items():
        f=here/path
        assert sha(f.read_bytes() if f.suffix=='.png' else normalized(f))==ref['lf_sha256'],path
print(json.dumps(dict(task_id=here.name,result='PASS',scope='OFFLINE / author, no provider calls',
    source_sha256=refs['source_sha256'],files_verified=459,changed=7,logs=len(logs),python=616,
    js=251,early_guard_recovered=len(skips),cmd_recovered=1,ast_mutations_rejected=5,
    screenshots=len(shots),timing_pairs=4,ordering_pairs=15,control79_initial='WinError 10053',
    control79_retry='PASS',review='NOT VERIFIED',ci='NOT RUN',real=0),indent=2))
