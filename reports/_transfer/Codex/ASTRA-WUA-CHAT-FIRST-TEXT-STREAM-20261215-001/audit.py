"""Read-only evidence verification from repository root with Python 3.12."""
import hashlib
import json
from pathlib import Path
import re
import sys
import runpy

here=Path(__file__).resolve().parent
proof=here/'evidence'
assert __debug__ and here.parent==Path.cwd()/'reports'

def load(path):
    return json.loads(path.read_bytes())

def sha(data):
    return hashlib.sha256(data).hexdigest()

def norm(p):
    data=p.read_bytes()
    return data if p.suffix=='.png' else data.replace(b'\r\n',b'\n')

src=load(here/'sources.json')
old=load(here.parent/'ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001/sources.json')
assert len(src['files'])==459 and set(src['files'])==set(old['files'])
identity=sha(json.dumps({f:r['bytes_sha256'] for f,r in src['files'].items()},sort_keys=True,separators=(',',':')).encode())
assert src['source_sha256']==identity==load(proof/'replay-verify.json')['candidate']
assert old['source_sha256']==load(proof/'replay-verify.json')['baseline']==load(proof/'provenance.json')['source_sha256']
assert load(proof/'replay-verify.json')['result']=='PASS'
for name,row in {**src['files'],**load(proof/'dependencies.json')}.items():
    assert sha(norm(Path(name)))==row['lf_sha256'],name
changed=sorted(name for name,v in src['files'].items() if v!=old['files'][name])
assert len(changed)==11 and changed==sorted(load(here/'changes.json'))==sorted(load(here/'rollback.json'))
assert changed==sorted(load(proof/'ast/source-map.json'))
assert not load(here/'rollback_added.json')
assert load(proof/'compile.json')['sha256']==src['files']['web_alarm/ui.py']['bytes_sha256']
runs=load(proof/'runs.json')
entries=runs['entries']
def log(key):
    return (here/entries[key]['log']).read_text('utf-8')
assert all(log(k) for k in entries)
for group,info in runs['groups'].items():
    assert info['source_sha256']==identity and info['before_and_after']==459
    for name,value in info['results'].items():
        assert value==entries[name]['exit'] and entries[name]['source_sha256']==identity
assert 'tests=18 ok=True violations=0' in log('s1')
s2=json.loads(log('s2'))
assert s2['gate']['status']=='PASS' and not s2['isolation_violations'] and s2['counts']['run']==73
assert 'FAILED' in log('oldS1') and 'FAILED' in log('oldS2')
assert 'self.assertNotEqual(original, altered)' in log('devS1')
assert 'PASS 8 in-memory negative controls' in log('finalControls')
assert 'PASS 11 ' in log('protocol')
def ast_report(label):
    return json.loads(log(label).splitlines()[0][4:])
before=ast_report('astBefore')
drift=ast_report('astFinalDrift')
after=ast_report('finalControls')
expected=load(proof/'ast/approved.json')
assert len(expected)==12
for module in after:
    assert not before[module]['drift'] and drift[module]['drift'] and not after[module]['drift']
    assert after[module]['pins']==after[module]['json']==after[module]['effective']==drift[module]['pins']
    assert after[module].get('references')==before[module].get('references')
    assert after[module]['policy']==drift[module]['policy']
for item in expected:
    name,key=item['module'],item['key']
    if item['section']=='inline_override':
        assert Path(name).read_text('utf8').count(item['new'])==1
        name='web_alarm.ordinary_chat_bridge'
    if item['section']=='policy_gates':
        x,y=before[name]['policy'],after[name]['policy']
    else:
        x,y=before[name]['pins'][key],after[name]['pins'][key]
    assert x==item['old'] and y==item['new'] and x!=y
assert '# tests 315\n' in log('ui') and '# pass 315\n' in log('ui') and '# fail 0\n' in log('ui')
for prefix,amount in [('H82',18),('H83',15),('H84',23),('H85',8)]:
    assert len(re.findall(r'^ok \d+ - '+prefix+' ',log('ui'),re.M))==amount
assert '# fail 7\n' in log('redNode') and 'Ran 8 tests' in log('redPython')
assert 'FAILED (failures=10)' in log('redPython') and 'False is not True' in log('redPython')
distinct=set()
passed=set()
unresolved={}
for label,info in runs['python_runs'].items():
    content=log(label) if label!='s2' else (proof/'runs/s2-tests.txt').read_text('utf8')
    tests=list(re.finditer(r'^test\w+ \(([\w.]+)(?:\)|\s)',content,re.M))
    assert len(tests)==info['collected']==int(re.search(r'^Ran (\d+) tests? in',content,re.M)[1]),label
    for i,match in enumerate(tests):
        section=content[match.start():tests[i+1].start() if i+1<len(tests) else len(content)]
        outcomes=re.findall(r'(?: \.\.\. |^)(ok|skipped|ERROR|FAIL)(?:$| )',section,re.M)
        assert len(outcomes)==1
        key=match[1]
        if label in runs['first']:
            distinct.add(key)
            if outcomes[0]!='ok':
                unresolved[key]=outcomes[0]
        if outcomes[0]=='ok':
            passed.add(key)
res=load(proof/'resolution.json')
assert set(res['cases'])==set(unresolved)
for key,failure in unresolved.items():
    record=res['cases'][key]
    assert record['resolved'] and record['status']==failure and (key+') ... ok') in log(record['retry']),key
assert len(distinct)==res['distinct'] and not distinct-passed
assert sum('FirstText' in k for k in distinct)==8
metrics=runpy.run_path(str(here/'metrics.py'))
samples=metrics['measurements']()
assert samples==load(proof/'samples.json')
assert metrics['summary'](samples)==load(proof/'distribution.json')
assert len(samples)==192 and sum(d['barrier'] for d in samples)==6
assert all(d['metrics']['distinct_visible_lengths']>=2 for d in samples if d['version']=='after')
edge=load(proof/'edge-regression.json')
for label,rec in edge.items():
    raw=load(proof/'dom'/(label+'.json'))
    assert entries[label]['exit']==0 and entries[label]['source_sha256']==identity
    assert raw['visible'] and raw['post_count']==1 and 'IDENTITY OK:' in log(label)
    assert 'POST=1 mock=1 ledger=1 old=224 new=2 unique=226' in log(label)
    assert raw['ids']==raw['final'][-2:]
    if 'Network' in label or 'Lookup' in label:
        assert [raw['after'][tag]['oldVisible'] for tag in ('after_reload','after_status','after_older','after_refresh')]==[50,50,100,50]
        assert all(w['copies']==w['answer']==1 and w['cleared'] for w in raw['terminal'])
        assert raw['peer']['lookups'][1]==[404,'turn_not_found']
        assert all(v['correct'] and v['draft'] and v['locked'] and v['older'] for v in raw['after'].values())
        if 'Network' in label:
            assert raw['cdp']['reason']=='ConnectionClosed' and raw['cdp']['newDocument'] and raw['cdp']['failed']==1
            assert raw['peer']['lookups'][0]==[None,'TypeError'] and raw['draft']==dict(cleared=True,saved=True)
        else:
            assert raw['peer']['lookups'][0]==[503,'turn_storage_unavailable']
    else:
        assert raw['olderFirst']==label.endswith('C1')
        assert len(set(raw['older']))==100 and raw['after']['rows']==101 and raw['after']['status'] and raw['after']['copies']==1
        assert abs(raw['shift'])<=1 and raw['sameContent'] and not raw['after']['accepted']
assert len(edge)==4
for tag in ('PASS double Enter','PASS peer F5 before acceptance','PASS live status','PASS 1 POST / 1 mock call / 1 ledger attempt / 2 new RAW'):
    assert tag in log('edgeGreenRecovery1')
for tag,good in [('edgeRedSwitch1',False),('edgeGreenSwitch1',True)]:
    fact=load(proof/'dom'/(tag+'.json'))
    assert fact['limited']==fact['reopen']==good and fact['rates']==int(good) and fact['posts']==2
    assert fact['model']=='gigachat_ultra' and len(set(fact['ids']))==3
    assert 'VERIFIED 2 explicit POST / 2 attempts / 3 unique RAW / saved Ultra after reopen' in log(tag)
    assert entries[tag]['exit']==int(not good)
for label,facts in load(proof/'loopback.json').items():
    assert facts['winerror']==log(label).count('WinError 10053')
if (here/'manifest.json').exists():
    items=load(here/'manifest.json')['files']
    real={p.relative_to(here).as_posix() for p in here.rglob('*') if p.is_file() and p!=here/'manifest.json'}
    assert set(items)==real and not any('logs' in Path(k).parts for k in real)
    assert {v['log'] for v in entries.values()}.issubset(real)
    for name,item in items.items():
        assert sha(norm(here/name))==item['lf_sha256'],name
print(json.dumps(dict(source_sha256=identity,files=459,changes=changed,logs=len(entries),python_distinct=len(distinct),
    skips_errors_resolved=len(unresolved),js_pass=315,h82_pass=18,h83_pass=15,h84_pass=23,h85_js=8,h85_python=8,
    ast_updates=12,protocol_cases=11,benchmark_pairs=96,timing_rows=186,barriers=6,real_calls=0,result="PASS"),indent=2))
