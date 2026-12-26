"""Deterministic role payloads from the verified copy and Studio read-only source."""
import ast
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding,utils
from delivery import sha


def copy_tree(source,target,ignore=None):
    shutil.copytree(source,target,dirs_exist_ok=True,ignore=ignore or shutil.ignore_patterns('__pycache__','*.pyc','.git'))


def studio_copy(R,root):
    runtime=root/'runtime';app=root/'app';runtime.mkdir(parents=True,exist_ok=True);app.mkdir(exist_ok=True)
    base=Path(sys.base_prefix)
    for name in ('python.exe','pythonw.exe','python3.dll','python312.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt'):
        shutil.copyfile(base/name,runtime/name)
    copy_tree(base/'Lib',runtime/'Lib',shutil.ignore_patterns('site-packages','test','tests','__pycache__','*.pyc','ensurepip','idlelib','turtledemo'))
    copy_tree(base/'DLLs',runtime/'DLLs')
    # Only import closure of offline Studio, not dev tools or repo profiles.
    deps=R/'.venv'/'Lib'/'site-packages';site=runtime/'site-packages';site.mkdir(exist_ok=True)
    names=('httpx','httpcore','h11','anyio','idna','certifi','sniffio','typing_extensions','jsonschema','jsonschema_specifications','referencing','rpds','attrs','attr','win32','win32com','win32comext','pywin32_system32','pythonwin','cryptography','cffi','_cffi_backend','pycparser','dotenv','packaging')
    for p in deps.iterdir():
        if any(p.name==n or p.name.startswith(n+'-') or p.name.startswith(n+'.') for n in names):
            if p.is_dir():copy_tree(p,site/p.name)
            elif p.is_file():shutil.copyfile(p,site/p.name)
    (runtime/'python312._pth').write_text('Lib\nDLLs\nsite-packages\nsite-packages/win32\nsite-packages/win32/lib\nsite-packages/pywin32_system32\n../app\n',encoding='ascii')
    copy_tree(R/'web_alarm',app/'web_alarm')
    # Recursively collect top-level application imports, never copy test or
    # operational scripts not referenced by the application.
    pending=list((R/'web_alarm').glob('*.py'));seen=set()
    while pending:
        p=pending.pop()
        for n in ast.walk(ast.parse(p.read_text(encoding='utf-8-sig'))):
            if isinstance(n,ast.Import):mods=[a.name.split('.')[0] for a in n.names]
            elif isinstance(n,ast.ImportFrom) and n.level==0:mods=[(n.module or '').split('.')[0]]
            else:continue
            for name in mods:
                src=R/(name+'.py')
                if name not in seen and src.is_file():
                    seen.add(name);shutil.copyfile(src,app/src.name);pending.append(src)
    guard=Path('reports/CODEX-WUA-CHAT-ORDINARY-CORE-BRIDGE-001/guard/sitecustomize.py')
    (app/guard).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/guard,app/guard)
    # Fixed portable TEST profile, not the working launch config.
    (app/'web_alarm'/'delivery_test_config.json').write_text(json.dumps({'schema_version':1,'active':'ordinary-core-offline','test_profiles':{'ordinary-core-offline':{'title':'Neuropolis Studio OFFLINE','kind':'python_script','script':'web_alarm/ordinary_test_fixture.py','args':[]}}}),encoding='utf-8')
    (root/'Open.cmd').write_text('@echo off\nsetlocal\ncd /d "%~dp0app"\nset "TEMP=%~dp0..\\Data\\Temp"\nset "TMP=%TEMP%"\nif not exist "%TEMP%" mkdir "%TEMP%"\n"%~dp0runtime\\python.exe" -B -u -X utf8 -m web_alarm.launcher --config "%~dp0app\\web_alarm\\delivery_test_config.json" --require-test\n',encoding='ascii')


def client_copy(D,root):
    app=root/'app';app.mkdir(parents=True,exist_ok=True);runtime=root/'runtime';runtime.mkdir(exist_ok=True)
    base=D/'work'/'portable'/'resources'/'python'
    for p in base.iterdir():
        if p.is_file():shutil.copyfile(p,runtime/p.name)
    (runtime/'python313._pth').write_text('python313.zip\n.\n../app\n',encoding='ascii')
    src=D/'work'/'colibri'/'Client_Ultra_LLM'
    for p in src.iterdir():
        if p.is_file() and (p.suffix=='.py' and not p.name.startswith('test_') and p.name!='offline_stream_host.py' or p.name=='Prepare-ClientPrivate.ps1'):
            shutil.copyfile(p,app/p.name)
    copy_tree(src/'web_assets',app/'web_assets')
    (root/'Open.cmd').write_text('@echo off\nsetlocal\ncd /d "%~dp0app"\n"%~dp0runtime\\python.exe" -I -B web_client.py --config-dir "%~dp0..\\Data\\Profile"\n',encoding='ascii')


def build_roles(R,D,RUN,key):
    result={}
    for role,version in [('Client','225-test'),('Studio','1233-offline-test')]:
        root=D/'work'/'roles'/role;root.mkdir(parents=True,exist_ok=True)
        if role=='Client':client_copy(D,root)
        else:studio_copy(R,root)
        folder=RUN/'role-packages'/role;folder.mkdir(parents=True,exist_ok=True)
        contents={};package=folder/'package.zip'
        with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for p in sorted(root.rglob('*')):
                if p.is_file():
                    name=p.relative_to(root).as_posix();z.write(p,name);contents[name]={'size':p.stat().st_size,'sha256':sha(p)}
        m={'role':role,'version':version,'architecture':'win-x64','size':package.stat().st_size,'sha256':sha(package),'files':contents}
        raw=json.dumps(m,sort_keys=True,separators=(',',':')).encode();(folder/'manifest.json').write_bytes(raw)
        (folder/'manifest.sig').write_bytes(key.sign(raw,padding.PKCS1v15(),hashes.SHA256()))
        (folder/'package.sig').write_bytes(key.sign(bytes.fromhex(m['sha256']),padding.PKCS1v15(),utils.Prehashed(hashes.SHA256())))
        print('ROLE',role,len(contents),m['sha256'],m['size'],flush=True);result[role]=folder
    return result
