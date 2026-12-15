from pathlib import Path
src=Path(__file__).parent/'repeat'
out=src.parent/'quiet'
out.mkdir(exist_ok=True)
for name in ['run_edge.py','measure.py','measure.cjs']:
    s=(src/name).read_text('utf8')
    if name=='measure.cjs':
        s=s.replace("const x=await dom('return probe');","""const x=await dom('return probe');
  // Sample only the dedicated browser tree AFTER visible completion. CDP supplies its own process list.
  const active=sessionId;
  sessionId=undefined;
  const {processInfo}=await call('SystemInfo.getProcessInfo');
  sessionId=active;
  const pids=processInfo.map(p=>p.id).filter(n=>Number.isSafeInteger(n)&&n>0);
  if(!pids.includes(child.pid))throw Error('wrong browser owner');
  const rss=require('node:child_process').execFileSync('powershell.exe',['-NoProfile','-NonInteractive','-Command',
    '(Get-Process -Id '+pids.join(',')+' -ErrorAction SilentlyContinue | Measure-Object -Property WorkingSet64 -Sum).Sum'],
    {windowsHide:true,encoding:'utf8'});
  x.treeRSS=Number(rss.trim());x.processCount=pids.length;
  if(!Number.isFinite(x.treeRSS)||x.treeRSS<=0)throw Error('no browser memory sample');""")
    (out/name).write_text(s,'utf8',newline='\n')

