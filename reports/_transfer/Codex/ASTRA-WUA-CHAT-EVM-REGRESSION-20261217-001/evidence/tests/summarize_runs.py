from pathlib import Path
import json,re,hashlib
E=Path(__file__).resolve().parents[1]
R=E.parent
I=R.name
L=Path('reports/_local')/I
assert R==(Path.cwd()/'reports'/I).resolve()
L.mkdir(parents=True,exist_ok=True)
def read(f):return Path(f).read_text('utf-8-sig')
def save(f,s):Path(f).write_bytes(s.encode('utf8'))
def sha(b):return hashlib.sha256(b).hexdigest()
def getj(f):return json.loads(read(f))
def savej(f,x):save(f,json.dumps(x,ensure_ascii=False,indent=2)+'\n')
from collections import Counter,defaultdict
d=getj(E/'checks.json')
groups=defaultdict(list)
types=Counter()
lines=[]
for r in d:
 n=r['label']; disk=r['disk']
 p=E/'runs'/disk
 z=getj(p/(n+'.json'))
 mode=z.get('kind','browser')
 k=z.get('args',[])
 key=(mode,tuple(k)) if k else (mode,re.sub('(?:base|final|review|ship)|Quiet[AB]|T[0-9]{2}$|Reverse|Repeat[0-9]+','',n))
 groups[key].append(r)
 types[mode]+=1
 lines.append(dict(disk=disk,name=n,**{s:r[s]for s in ('total','passed','failures','skipped','errors','seconds','exit')}))
same=[];allsets=[]
for (kind,args),rows in groups.items():
 if kind=='browser':continue
 k=defaultdict(list)
 for r in rows:k[(r['source'],r['disk'])].append(r['label'])
 same.extend(x for x in k.values() if len(x)>1)
 if len(rows)>1:allsets.append([r['label']for r in rows])
longest=sorted(d,key=lambda r:-r['seconds'])[:5]
source=getj(R/'sources.json')['files']
code=[(k,v['bytes']) for k,v in source.items() if not k.startswith('reports/') and k.endswith(('.py','.js','.cjs'))]
files=sorted(code,key=lambda x:-x[1])[:5]
logs=[E/'runs'/r['disk']/(r['label']+'.txt')for r in d]
sums={'TOTAL':len(d),'PASS':sum(r['exit']==0 for r in d),'FAIL':sum(r['exit']!=0 and r['errors']==0 for r in d),'SKIP':sum(r['skipped']for r in d),'ERROR':sum(r['errors']>0 for r in d),'DURATION':round(sum(r['seconds']for r in d),1)}
s=json.dumps(sums,separators=(',',':'))
b=sum(f.stat().st_size for f in logs)
agg=dict(summary=sums,rolling_counts='Runs by exit. ERROR denotes a run with explicit test errors. SKIP counts skipped test methods, not whole runs. DURATION in seconds is cumulative with overlaps.',bytes_txt=b,bytes_summary=len(s.encode()),kinds=dict(types),same_selector_sets=allsets,same_source_and_disk=same,top_duration_s=[[r['label'],r['seconds']]for r in longest],pinned_files=len(source),code_files=len(code),largest_code=files,rows=lines)
savej(E/'efficiency.json',agg)
save(L/'brief.txt',I+'\n'+s+'\nfinal '+getj(R/'sources.json')['source_sha256']+'\n19 files. Unknown window, model persistence, 30 days, stale lists, manual scroll and Run index addressed. Primary C10 E8, E05/E08 stopped before injection. Supplement 10/10. S cleaned. Remaining: verify packet, finish, readback.\n')
print(s)
