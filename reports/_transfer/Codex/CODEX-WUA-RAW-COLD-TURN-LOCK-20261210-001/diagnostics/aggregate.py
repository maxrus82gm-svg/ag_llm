"""Rebuild paired descriptive statistics from published per-run observations (milliseconds)."""
from pathlib import Path
from statistics import median
from math import ceil
from collections import defaultdict, Counter
import json,re

ev=Path(__file__).resolve().parents[1]/'evidence'
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,value): p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def stats(series):
    a=sorted(series)
    return dict(n=len(a),p50=round(median(a),4),p95=round(a[ceil(.95*len(a))-1],4),max=round(a[-1],4))
rows=defaultdict(list)
for run in load(ev/'runs.json'):
    m=re.fullmatch(r'(ssd|hdd|paired|ordinary|title|detail)-(\d+)(?:-\d+)?',run['label'])
    if not m:continue
    group,disk=run['group'].split('-')
    series='main' if m[1] in ('ssd','hdd') else m[1]
    source=run['group']+'/'+run['label']+'.txt'
    data=[json.loads(s) for s in (ev/source).read_text(encoding='utf8').splitlines() if s.startswith('{')]
    assert run['exit']==0 and len(data)==(1 if series=='ordinary' and int(m[2])>256 else 4)
    for r in data:
        assert r['n']==int(m[2])
        if series!='ordinary':
            assert r['state']=='SUCCEEDED'
            if r['phase']=='cold':
                assert r['peer_trigger']==[['raw-read',int(group=='before')]]
                if group=='after':
                    assert r['peer']['state']=='committed' and not r['calls'].get('prefetch_locked')
        rows[(series,disk,r['n'],r['phase'],group,r['state'])].append((source,r))
out=[]
for (series,disk,n,phase,version,state),items in sorted(rows.items()):
    metrics=defaultdict(list)
    peers=Counter()
    for _,r in items:
        for k,v in dict(bytes=r['bytes'],total=r['total'],hold_max=max(r['hold_ms']),hold_sum=sum(r['hold_ms']),
                        wait_sum=sum(r['wait_ms']),wait_max=max(r['wait_ms']),sections=len(r['hold_ms'])).items():
            metrics[k].append(v)
        for group in ('ms','calls'):
            for k in set().union(*(s[group] for _,s in items)):
                metrics[group+'.'+k].append(r[group].get(k,0))
        peer=r['peer']
        if peer:
            peers[peer['state']]+=1
            metrics['peer'].append(peer['ms'])
            for lock in peer.get('locks',[]):
                for key,val in lock.items():metrics['peer.'+key].append(val)
    out.append(dict(series=series,disk=disk,n=n,phase=phase,version=version,state=state,samples=len(items),
                    peers=dict(peers),busy=peers['busy'],sources=sorted(set(s for s,_ in items)),
                    metrics={k:stats(metrics[k]) for k in sorted(metrics)}))
save(ev/'timings.json',out)
print(len(out),'groups,',sum(x['samples'] for x in out),'observations')
