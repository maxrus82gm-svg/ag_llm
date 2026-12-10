"""Classify actual runner exits, including failures and deliberate negative trials."""
from pathlib import Path
import re,json,hashlib
ev=Path(__file__).resolve().parents[1]/'evidence'
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
tests=[]
for row in load(ev/'runs.json'):
    g,n,rc=row['group'],row['label'],row['exit']
    path=ev/g/(n+'.txt')
    log=path.read_text(encoding='utf8')
    config=load(path.with_suffix('.json'))
    assert config['exit']==rc and config['label']==n
    result=dict(group=g,label=n,exit=rc,log=g+'/'+path.name,command=g+'/'+n+'.json',
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    count=re.findall(r'^Ran (\d+) tests? in ',log,re.M)
    if count:
        summary=re.findall(r'^(?:OK|FAILED)(?: \((.*)\))?\s*$',log,re.M)
        assert summary,(g,n)
        extra=dict(re.findall(r'(\w+)=(\d+)',summary[-1]))
        fails,errors,skips=(int(extra.get(k,'0')) for k in ['failures','errors','skipped'])
        result.update(run=int(count[-1]),passed=int(count[-1])-fails-errors-skips,fail=fails,error=errors,skip=skips)
        result['exceptions']=re.findall(r'^(?:FAIL|ERROR): .+|^test_.* \.\.\. skipped .+',log,re.M)
    elif n in ('s2','base-s2'):
        q=json.JSONDecoder().raw_decode(log)[0]['counts']
        result.update(run=q['run'],passed=q['run']-q['failures']-q['errors']-q['skipped'],
                      fail=q['failures'],error=q['errors'],skip=q['skipped'])
    elif n.startswith('js'):
        q=dict(re.findall(r'^# (\w+) (\d+)$',log,re.M))
        result.update(run=int(q['tests']),passed=int(q['pass']),fail=int(q['fail']),error=0,skip=int(q['skipped']))
        assert q['cancelled']==q['todo']=='0'
    if 'run' in result:
        assert bool(rc)==bool(result['fail']+result['error']),(g,n,result)
    status='PASS' if not rc else 'FAIL'
    if result.get('error'):status='ERROR'
    if n in ('policy','context-limit'):status='OBSERVED'  # audit issues in the log, exit is the observer's
    if n.startswith('ordinary-'):status='MEASURED' # includes refusals, see timings
    if n.startswith('neg-'):
        m=load(ev/g/(n+'.mutation.json'))
        assert rc==1 and m['reason'] in log and m['before']==m['restored']!=m['mutant']
        status='EXPECTED RED'
    if n in ('red','red-full') or (g=='before-ssd' and n.startswith('stall-')):
        assert rc==1
        status='EXPECTED RED'
    result.update(status=status,stage='development' if g=='development' else
                  'original + new tests' if n=='red-full' else 'mutant' if n.startswith('neg-') else
                  'baseline' if g.startswith('before') else 'candidate')
    tests.append(result)
save(ev/'matrix.json',dict(note='Overlapping profiles. Never add counts across rows. Counts include skipped cases in run. See timings.json for workload states.',runs=tests,
    not_run=['REAL, providers, client/Manager, production data','Git, GitHub, hosted CI and independent acceptance',
             'private S1 and S2 provenance datasets, full repository discovery','power loss, POSIX, privileged Windows symlink creation',
             'operator GUI and production STANDARD startup, OS cold-cache flush']))
print([(r['label'],r.get('passed'),r['status']) for r in tests if r['stage']=='candidate' and r.get('run')])
