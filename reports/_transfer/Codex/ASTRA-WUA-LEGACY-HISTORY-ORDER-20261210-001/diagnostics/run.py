"""Execute in fresh processes. Logs are written to the caller's local-only destination."""
import hashlib,json,os,subprocess,sys,re
from pathlib import Path
w=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
dest.mkdir(parents=True,exist_ok=True)
entry=Path(__file__).resolve().with_name('entry.py')
assert w.is_relative_to(Path('reports/_local').resolve()) and dest.is_relative_to(Path('reports/_local').resolve())
for spec in sys.argv[3:]:
    layout,mode=spec.split('-',1)
    box=w/('b'+layout)
    env={k:v for k,v in os.environ.items() if k.upper() in
         {'SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','PATH','PATHEXT','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','OS'}}
    for k in ('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','USERPROFILE','HOME'):
        p=box/('temp' if k.startswith('T') else k.lower())
        p.mkdir(exist_ok=True,parents=True)
        env[k]=str(p)
    env.update(CODEX_REVIEW_SANDBOX=str(box),PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',
               PYTHONUTF8='1',PYTHONIOENCODING='utf8',PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',
               GIGACHAT_CREDENTIALS='',GIGACHAT_SCOPE='')
    args={'pip':['-m','pip','check'],'env':['-c',
          'import sys,platform,httpx,win32api,win32con,win32security,importlib.metadata as m;print(sys.version,platform.system(),platform.release(),platform.version());print({k:m.version(k) for k in ("httpx","pywin32","pip","jsonschema","mcp")})']}.get(mode,[str(entry),mode])
    log=dest/(spec+'.log')
    assert not log.exists(), log
    r=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=w/layout,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=420)
    (dest/(spec+'.raw')).write_bytes(r.stdout)
    s=r.stdout.decode('utf8','replace').replace('\r\n','\n')
    for path,tag in [(str(w),'<scratch>'),(str(Path.cwd()),'<repo>'),(str(Path(sys.base_prefix)),'<python>'),(str(Path.home()),'<home>')]:
        for slash in ('\\','/','\\\\'):
            s=re.sub(re.escape(path.replace('\\',slash)),tag,s,flags=re.I)
    log.write_text(s+'\nEXIT='+str(r.returncode)+'\n',encoding='utf8',newline='\n')
    print(spec,r.returncode,s[-380:],flush=True)
