"""Read-only evidence checks. Run with Python 3.12 from the repository root."""
import hashlib
import json
from pathlib import Path
import re

here = Path(__file__).resolve().parent
proof = here/'evidence'
assert __debug__ and here.parent == Path.cwd()/'reports'

def load(f):
    return json.loads(f.read_bytes())

def sha(b):
    return hashlib.sha256(b).hexdigest()

def norm(p):
    data = p.read_bytes()
    return data if p.suffix == '.png' else data.replace(b'\r\n', b'\n')

pin = load(here/'sources.json')
old = load(here.parent/'ASTRA-WUA-CHAT-ECHO-CLOUD-STREAM-20261213-001/sources.json')
changed = {'web_alarm/ui.py', 'test_web_alarm_ultra_chat_ui.js'}
for key,entry in pin['files'].items():
    assert sha(norm(Path(key))) == entry['lf_sha256'], key
    assert (entry != old['files'][key]) == (key in changed), key
for name,dep in load(proof/'dependencies.json').items():
    assert sha(norm(Path(name))) == dep['lf_sha256'], name
assert len(pin['files'])==459 and set(pin['files'])==set(old['files'])
identity = sha(json.dumps({f:r['bytes_sha256'] for f,r in pin['files'].items()},sort_keys=True,separators=(',',':')).encode())
assert pin['source_sha256']==identity==load(proof/'replay-verify.json')['candidate']
assert old['source_sha256']==load(proof/'replay-verify.json')['baseline']
assert set(load(here/'changes.json'))==set(load(here/'rollback.json'))==changed
runs=load(proof/'runs.json')
entries=runs['entries']
for group,rec in runs['groups'].items():
    assert rec['source_sha256']==identity and rec['before_and_after']==459
    for label,rc in rec['results'].items():
        assert entries[label]['exit']==rc and entries[label]['source_sha256']==identity
def log(name):
    return (here/entries[name]['log']).read_text('utf8')
assert all(log(k) for k in entries)
assert {n for n,r in entries.items() if r['exit']}=={'edgeRed1','redA','redExtended','redRisk','redWindows','redFinal','redReplay','ordinary-http','turns'}
assert 'tests=18 ok=True violations=0' in log('s1')
s2=json.loads(log('s2'))
assert s2['gate']['status']=='PASS' and not s2['isolation_violations'] and not s2['problems']
assert not any(load(proof/'ast.json')['intersections'].values())
assert 'OFFLINE_NETWORK_DENIALS=0' in log('ntfs')
assert all(entries[n]['source_sha256']==identity for n in ('ui','ntfs','early-guard','candidate3','edgeGreen1','edgeGreen2','edgeRecovery1'))
assert entries['edgeRed1']['source_sha256']==old['source_sha256']
assert entries['redFinal']['files']['web_alarm/ui.py']==old['files']['web_alarm/ui.py']['bytes_sha256']
assert entries['redFinal']['files']['test_web_alarm_ultra_chat_ui.js']==pin['files']['test_web_alarm_ultra_chat_ui.js']['bytes_sha256']
assert 'WinError 5' in log('turns') and 'WinError 5' in log('ordinary-http')
distinct=set()
passed=set()
unresolved={}
for label,info in runs['python_runs'].items():
    content=log(label) if label!='s2' else (proof/'logs/s2-tests.txt').read_text('utf8')
    tests=list(re.finditer(r'^test\w+ \(([\w.]+)(?:\)|\s)',content,re.M))
    assert len(tests)==info['collected']==int(re.search(r'^Ran (\d+) tests? in',content,re.M)[1])
    for i,match in enumerate(tests):
        section=content[match.start():tests[i+1].start() if i+1<len(tests) else len(content)]
        outcomes=re.findall(r'(?: \.\.\. |^)(ok|skipped|ERROR|FAIL)(?:$| )',section,re.M)
        assert len(outcomes)==1
        key=match[1]
        if label not in ('ntfs','early-guard'):
            distinct.add(key)
            if outcomes[0]!='ok':
                unresolved[key]=outcomes[0]
        if outcomes[0]=='ok':
            passed.add(key)
res=load(proof/'resolution.json')
assert len(unresolved)==8 and set(res['cases'])==set(unresolved)
for key,failure in unresolved.items():
    record=res['cases'][key]
    assert record['resolved'] and record['status']==failure and (key+') ... ok') in log(record['retry'])
assert len(distinct)==344 and passed==distinct
matrix=load(proof/'matrix.json')
assert len(matrix)==18 and sum(m['h81']=='FAIL' for m in matrix)==13
for name in ('redFinal','redReplay','candidate3','ui'):
    results={title:'PASS' if status=='ok' else 'FAIL' for status,title in re.findall(r'^(ok|not ok) \d+ - (H82 .+)$',log(name),re.M)}
    assert len(results)==18
    assert all(results[m['name']]==(m['h81'] if name.startswith('red') else 'PASS') for m in matrix)
    for tag in ['A1','A2']:
        row=json.loads(re.search('^# '+tag+r' (.+)$',log(name),re.M)[1])
        assert row['posts']==row['finalCopies']==1 and row['draft'] and row['readOnly'] and not row['accepted']
        assert row['echo']==row['status']==(not name.startswith('red'))
        if row['echo']:assert row['scrollTop']==113 and row['durable']==2
assert all(('# '+k+' '+str(n)+'\n') in log('ui') for k,n in dict(tests=269,fail=0,skipped=0,cancelled=0,todo=0).items())
assert '# pass 269\n' in log('ui')
for label,info in load(proof/'edge.json').items():
    raw=load(proof/'dom'/(label+'.json'))
    server=json.loads(next(l[7:] for l in log(label).splitlines() if l.startswith('SERVER ')))
    assert 'IDENTITY OK:' in log(label) and server['ms']['dispatch']>=5000
    assert server['saves']==['ACCEPTING','READY','ATTEMPTING','SUCCEEDED'] and server['peer']['during_gap']
    assert server['ids']==raw['ids']==raw['final'][-2:] and server['request']==raw['request']
    assert raw['post_count']==1 and raw['check']==[1,1,False,False]
    assert len(set(raw['older']))==100 and raw['initial']==raw['older'][50:] and len(set(raw['final']))==50
    assert set(raw['ids']).isdisjoint(raw['older'])
    assert raw['before']['rows']==51 and raw['before']['user'] and raw['before']['status']
    after=raw['after']
    assert not after['accepted'] and after['draft'] and after['readOnly'] and after['atEnd'] and after['posts']==1
    assert after['elapsed']<5000 and raw['ms']['first']<raw['ms']['full']
    if label=='edgeRed1':
        assert after['rows']==100 and not after['user'] and not after['status'] and not raw['visible']
    else:
        assert after['rows']==101 and after['id'] and after['user'] and after['status'] and after['copies']==1
        assert raw['visible'] and raw['sameContent'] and abs(raw['shift'])<=1 and entries[label]['exit']==0
    assert info['visible']==raw['visible'] and info['echo_ms']==round(raw['ms']['self']-raw['ms']['action'],2)
for text in ['PASS peer F5 before acceptance','PASS double Enter','PASS live status','PASS 1 POST / 1 mock call / 1 ledger attempt / 2 new RAW']:
    assert text in log('edgeRecovery1')
if (here/'manifest.json').exists():
    items=load(here/'manifest.json')['files']
    for name,item in items.items():
        assert sha(norm(here/name))==item['lf_sha256'],name
print(json.dumps(dict(source_sha256=identity,files=459,changes=sorted(changed),logs=len(entries),python_distinct=len(distinct),
    ntfs_resolved=5,early_resolved=3,js_pass=269,h82_pass=18,h81_h82_fail=13,browser="RED 100 / GREEN 101 x2",recovery="PASS",real_calls=0,result="PASS"),indent=2))
