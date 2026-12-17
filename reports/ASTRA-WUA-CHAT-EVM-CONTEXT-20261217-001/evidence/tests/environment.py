from pathlib import Path
import hashlib, json, os, platform, subprocess, sys
import importlib.metadata as meta
import httpx,win32api,win32con,win32security
import shutil
root = Path(__file__).resolve().parents[2]
assert Path.cwd().resolve() == root.parents[1] and root.name=='ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001'
def get(*args):
    run=subprocess.run(args,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PIP_NO_INDEX':'1','PIP_DISABLE_PIP_VERSION_CHECK':'1'},timeout=90,encoding='utf-8')
    assert run.returncode==0,(args[1:],run.returncode)
    return dict(exit=run.returncode,output=run.stdout.strip())
def info(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
print(json.dumps(dict(os=platform.win32_ver(),arch=platform.machine(),python=sys.version,python_hash=info(sys.executable),
    modules={p:meta.version(p) for p in ['pywin32','httpx','anyio','certifi']},
    command='python -B -m pip check',pip=get(sys.executable,'-B','-m','pip','check'),
    node=get(shutil.which('node'),'--version'),node_hash=info(shutil.which('node')),
    browser={n:(root/'evidence'/'runs/M'/('edgesealedBenchSwitch'+n+'Check.txt')).read_text('utf8').splitlines()[0].split()[-1] for n in ('Chrome','Edge')},
    guards={p:info(p) for p in ('reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py','reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py','test_rt002_s2_budget_policy.py')},
    smoke_imports=['httpx','win32api','win32con','win32security']),indent=2))
