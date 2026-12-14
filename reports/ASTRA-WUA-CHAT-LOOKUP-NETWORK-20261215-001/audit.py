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
old = load(here.parent/'ASTRA-WUA-CHAT-HISTORY-LOOKUP-20261214-001/sources.json')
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
assert {n for n,r in entries.items() if r['exit']}==set(
    'edgeRedNetwork1 edgeGreenC1 edgeGreenC2 redA redTen redRisk redFinal redReplay devRisk'.split())
assert 'tests=18 ok=True violations=0' in log('s1')
s2=json.loads(log('s2'))
assert s2['gate']['status']=='PASS' and not s2['isolation_violations'] and not s2['problems']
a=load(proof/'ast.json')
assert not any(a['intersections'].values()) and not any(g['hits'] for g in a['inline_and_merged'].values())
assert set(a['actual_delta'])==changed and a['candidate']==identity
assert all(pin['files'][f]['bytes_sha256']==v for f,v in a['unchanged'].items())
compile_check=load(proof/'compile.json')
assert compile_check['exit']==0 and compile_check['sha256']==pin['files']['web_alarm/ui.py']['bytes_sha256']
assert all(entries[n]['source_sha256']==identity for n in ('ui','candidate','early-guard','edgeGreenRecovery1'))
for n in ('redFinal','redReplay'):
    assert entries[n]['files']['web_alarm/ui.py']==old['files']['web_alarm/ui.py']['bytes_sha256']
    assert entries[n]['files']['test_web_alarm_ultra_chat_ui.js']==pin['files']['test_web_alarm_ultra_chat_ui.js']['bytes_sha256']
distinct=set()
passed=set()
unresolved={}
for label,info in runs['python_runs'].items():
    content=log(label) if label!='s2' else (proof/'runs/s2-tests.txt').read_text('utf8')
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
assert len(unresolved)==3 and set(res['cases'])==set(unresolved)
for key,failure in unresolved.items():
    record=res['cases'][key]
    assert record['resolved'] and record['status']==failure and (key+') ... ok') in log(record['retry'])
assert len(distinct)==344 and passed==distinct
matrix=load(proof/'matrix.json')
assert len(matrix)==23 and sum(m['h83']=='FAIL' for m in matrix)==14
for name in ('redFinal','redReplay','candidate','ui'):
    results={title:'PASS' if status=='ok' else 'FAIL' for status,title in re.findall(r'^(ok|not ok) \d+ - (H84 .+)$',log(name),re.M)}
    assert len(results)==23
    red=name.startswith('red')
    assert all(results[m['name']]==(m['h83'] if red else 'PASS') for m in matrix)
    rows=re.findall(r'^# H84 (A[1-4]) (.+)$',log(name),re.M)
    assert [n for n,_ in rows]==['A1','A2','A3','A4']
    for case,value in rows:
        fact=json.loads(value)
        for tag in ('initial','manual','refresh'):
            cell=fact[tag]
            loaded=not red or tag=='refresh' or case=='A4'
            assert cell['old']==(50 if loaded else 0)
            assert cell['older']==cell['order']==loaded
            assert cell['title']==('Первый диалог' if loaded else 'Загружаем историю…')
            assert cell['pending'] and cell['draft'] and cell['locked'] and cell['posts']==[1,0]
            assert cell['copies']==(0 if red and tag=='initial' and case in ('A2','A3') else 1)
assert all(('# '+k+' '+str(n)+'\n') in log('ui') for k,n in dict(tests=307,fail=0,skipped=0,cancelled=0,todo=0).items())
assert '# pass 307\n' in log('ui') and '# pass 56\n' in log('candidate')
for prefix,count in [('H82',18),('H83',15),('H84',23)]:
    assert len(re.findall(r'^ok \d+ - '+prefix+' ',log('ui'),re.M))==count
edge=load(proof/'edge.json')
assert set(edge)==set('edgeRedNetwork1 edgeGreenNetwork1 edgeGreenLookup1 edgeGreenRetryC1 edgeGreenRetryC2'.split())
for label,info in edge.items():
    raw=load(proof/'dom'/(label+'.json'))
    server=json.loads(next(l[7:] for l in log(label).splitlines() if l.startswith('SERVER ')))
    red=label.startswith('edgeRed')
    assert entries[label]['source_sha256']==info['source']==(old['source_sha256'] if red else identity)
    assert 'IDENTITY OK:' in log(label) and 'POST=1 mock=1 ledger=1 old=224 new=2 unique=226' in log(label)
    assert server['saves']==['ACCEPTING','READY','ATTEMPTING','SUCCEEDED'] and server['peer']['during_gap']
    assert server['ids']==raw['ids']==raw['final'][-2:] and server['request']==raw['request']
    assert raw['post_count']==1 and len(set(raw['initial']))==50
    assert raw['visible']==info['visible'] and set(raw['ids']).isdisjoint(raw['initial'])
    network='Network' in label
    if 'Lookup' in label or network:
        assert raw['at']['posts']==1 and raw['at']['elapsed']<10000<=server['ms']['dispatch']
        peer=raw['peer']
        assert peer['posts']==0 and peer['lookups'][1]==[404,'turn_not_found']
        if network:
            c=raw['cdp']
            assert c['method']=='GET' and c['reason']=='ConnectionClosed' and c['failed']==1 and c['newDocument']
            assert c['requests']==1+c['continued'] and raw['navigation']['from']<raw['navigation']['to']<=c['at']
            assert peer['failure']['historyCount']==1 and peer['failure']['name']=='TypeError'
            assert peer['lookups'][0]==[None,'TypeError'] and raw['draft']==dict(cleared=True,saved=True)
        else:
            assert peer['injected']==1 and peer['lookups'][0]==[503,'turn_storage_unavailable']
        page=peer['history'][0]
        assert page['status']==200 and page['ids']==raw['initial'] and page['older'] and page['title']==raw['title']
        assert raw['visible']!=red and entries[label]['exit']==int(red)
        assert ('AssertionError: WEB_53 ConnectionClosed' in log(label))==red
        for tag in ['after_reload','after_status','after_refresh']+([] if red else ['after_older']):
            item=raw['after'][tag]
            ok=not red or tag=='after_refresh'
            size=100 if tag=='after_older' else 50 if ok else 0
            assert item['oldVisible']==len(set(item['ids']))==len(item['ids'])==size
            assert item['correct']==item['older']==item['realTitle']==item['first50Match']==item['inViewport']==ok
            assert item['title']==(page['title'] if ok else 'Загружаем историю…')
            assert item['draft'] and item['locked'] and item['pending'] and not item['accepted'] and item['localPosts']==0
            assert item['copies']==1 and item['rows']==size+1
            if ok:
                assert not item['error'] and item['ids'][-50:]==page['ids']
            else:
                assert item['error']
            if network and ok:
                assert 'GigaChat 4' in item['model'] and item['top']>=0 and item['height']>=item['viewport']>0
                if size==100:
                    assert abs(item['shift'])<=1 and item['allTextsMatch']
            if size==100:
                assert item['ids'][:50]==next(s['ids'] for s in peer['history'] if s['before'])
            assert (proof/'screens'/label/(tag+'.png')).is_file()
        assert len(raw['terminal'])==2
        for i,win in enumerate(raw['terminal']):
            assert win['copies']==win['answer']==1 and win['cleared'] and win['posts']==1-i
            assert win['draft']==('draft after connection' if i and network else '')
            if network:
                assert win['fresh']
            assert win['ids'][-2:]==raw['ids'] and len(win['ids'])==len(set(win['ids']))
    else:
        assert server['ms']['dispatch']>=5000 and raw['olderFirst']==label.endswith('C1')
        assert len(set(raw['older']))==100 and raw['initial']==raw['older'][50:] and len(set(raw['final']))==50
        assert set(raw['ids']).isdisjoint(raw['older']) and raw['check']==[1,1,False,False]
        assert raw['before']['rows']==51 and raw['before']['user'] and raw['before']['status']
        after=raw['after']
        assert not after['accepted'] and after['draft'] and after['readOnly'] and after['atEnd'] and after['posts']==1
        assert after['elapsed']<5000 and raw['ms']['first']<raw['ms']['full']
        assert after['rows']==101 and after['id'] and after['user'] and after['status'] and after['copies']==1
        assert raw['visible'] and raw['sameContent'] and abs(raw['shift'])<=1 and entries[label]['exit']==0
rc='edgeGreenRecovery1'
for text in ['PASS peer F5 before acceptance','PASS double Enter','PASS live status','PASS 1 POST / 1 mock call / 1 ledger attempt / 2 new RAW']:
    assert text in log(rc)
assert log(rc).count('history responses')==2
assert 'failed at complete page' in log('edgeGreenC1') and 'TimeoutError: timed out' in log('edgeGreenC2')
timing=load(proof/'loopback.json')
for label,marks in timing.items():
    assert marks['traceback_mentions']==log(label).count('WinError 10053')
    assert entries[label]['exit']==marks['exit']
    if label in ('edgeRedNetwork1','edgeGreenNetwork1'):
        assert len(marks['reload_ms'])==1 and marks['reload_ms'][0]<marks['close_ms'][0]
        assert not marks['traceback_mentions']
assert timing['edgeGreenC1']['observations'][0]['winerror']==10053
seq=load(proof/'sequence-resolution.json')
assert seq['unique_contiguous']==dict(codex=83,chatgpt=36,claude=10) and seq['match_index_and_file']
assert seq['versions'][seq['resolved_from']]==seq['unique_contiguous']
assert load(proof/'history-check.json')['validate_exit']==2
if (here/'manifest.json').exists():
    items=load(here/'manifest.json')['files']
    real={p.relative_to(here).as_posix() for p in here.rglob('*') if p.is_file() and p!=here/'manifest.json'}
    assert set(items)==real and not any('logs' in Path(k).parts for k in real)
    assert {v['log'] for v in entries.values()}.issubset(real)
    for name,item in items.items():
        assert sha(norm(here/name))==item['lf_sha256'],name
print(json.dumps(dict(source_sha256=identity,files=459,changes=sorted(changed),logs=len(entries),python_distinct=len(distinct),
    early_resolved=3,js_pass=307,h82_pass=18,h83_pass=15,h84_pass=23,red_on_h83=14,browser="F5 ConnectionClosed 0 -> 50, earlier 100, HTTP 503 50, C1+C2 101",
    recovery="PASS / C1 and C2 initial failures retained separately",legacy_history="OPEN / separate validate failure",real_calls=0,result="PASS"),indent=2))
