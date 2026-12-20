from pathlib import Path
import hashlib,sys,os,re,json,shutil
E=Path(__file__).resolve().parents[1]
I=E.parent.name
R=E.parent
assert __debug__ and R.resolve()==(Path.cwd()/'reports'/I).resolve()
L=Path('reports/_local')/I
def read(f):return Path(f).read_text('utf-8-sig')
def save(f,s):Path(f).write_bytes(s.encode('utf8'))
def sha(b):return hashlib.sha256(b).hexdigest()
def getj(f):return json.loads(read(f))
def savej(f,x):save(f,json.dumps(x,ensure_ascii=False,indent=2)+'\n')

def cleaned(t):
 for path,tag in [(str(Path('S:/_ultra_agent_test')/I),'<SSD>'),(str(L.resolve()),'<HDD>'),(str(Path.cwd()),'<repo>'),(str(Path.home()),'<home>'),(str(Path(sys.base_prefix)),'<python>')]:
  for s in [path.replace('\\','\\\\'),path,path.replace('\\','/')]:
   t=re.sub(re.escape(s),lambda _:tag,t,flags=re.I)
 t=re.sub(r'(?i)C:(?:[/\\]+)Users(?:[/\\]+)[^/\\\s"\']+',r'<home>',t)
 t=re.sub(r"(?i)(?:[A-Z]:[\\/]+GitHub[\\/]+ag_llm)",'<repo>',t)
 t=re.sub(r'ws://127\.0\.0\.1:\d+/devtools/browser/[a-zA-Z0-9-]+','<temporary-browser>',t)
 return t
def collect(root,kind):
 dest=E/'runs'/kind
 dest.mkdir(parents=True,exist_ok=True)
 layout={}
 for pin in root.glob('*.json'):
  data=getj(pin)
  if type(data)==dict and 'source_sha256' in data:layout[pin.stem]=data
 savej(E/('versions-'+kind+'.json'),{k:q['source_sha256']for k,q in layout.items()})
 def copy(f,filename):
  if not f.exists():return
  data=f.read_bytes() if f.suffix=='.png' else cleaned(read(f)).encode()
  if filename.endswith('.json'):json.loads(data)
  target=dest/filename
  if target.exists():assert target.read_bytes()==data,filename
  else:target.write_bytes(data)
  assert sha(target.read_bytes())==sha(data)
 rows=[]
 for q in sorted((root/'logs').glob('*.json')):
  r=getj(q);v=r['layout'];name=q.stem
  log=q.with_suffix('.txt');assert log.exists()
  if 'source_sha256' in r:
   assert r['source_sha256'] in (layout[v]['source_sha256'],layout[v]['files']['web_alarm/ui.py']['bytes_sha256']), name
  for fname,h in r.get('files',{}).items():assert layout[v]['files'][fname]['bytes_sha256']==h,(name,fname)
  copy(q,q.name);copy(log,log.name)
  for loc,tag in ((root/(name+'-shots'),''),(root/name/'result',''),(root/name/'pre','pre-'),(root/name/'post','post-')):
   if not loc.is_dir():continue
   copy(loc/'dom.json',name+'.'+tag+'dom.json')
   if (v in ('done','final','release','base') or 'Pilot' in name or r['exit']) and ('Network' not in name or name.endswith(('T01','T10')) or r['exit']):
    for img in loc.glob('*.png'):copy(img,name+'-'+tag+img.name)
  rows.append(dict(label=name,version=v,source=layout[v]['source_sha256'],seconds=r['seconds'],exit=r['exit'],sha256=sha((dest/log.name).read_bytes())))
 savej(E/('runs-'+kind+'.json'),rows)
 print(kind,len(rows),'runs',sum(x['exit']==0 for x in rows),'success',len(list(dest.glob('*'))),'files')

if sys.argv[1:]==['M']:
    collect(L,'M')
elif sys.argv[1:]==['S']:
    ss=Path('S:/_ultra_agent_test')/I
    assert ss.resolve()==ss and read(ss/'owner.txt')==I+' H91'
    assert getj(ss/'done.json')==getj(R/'sources.json') and getj(ss/'base.json')==getj(L/'base.json')
    collect(ss,'S')
else:
    raise SystemExit('specify M or S')
