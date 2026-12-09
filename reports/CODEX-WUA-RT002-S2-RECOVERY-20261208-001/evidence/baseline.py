import ast, pathlib, json, hashlib, subprocess, os, sys, re, difflib
s=pathlib.Path(__file__).resolve().parent; src=s/'src'
history=json.loads((s/'pin_history.json').read_text(encoding='utf-8'))
def symbols(tree):
    out={}
    def visit(node, prefix=''):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, (ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                k=prefix+n.name
                if isinstance(n,ast.ClassDef):
                    visit(n,k+'.')
                else:
                    out[k]=n
            else:
                visit(n,prefix)
    visit(tree)
    return out
def digest(n): return hashlib.sha256(ast.dump(n,include_attributes=False).encode()).hexdigest()
changes={}
for name,item in history.items():
    p=name.replace('.','/')+'.py'; old=s/'historical'/p; new=src/p
    if not old.exists():continue
    a=old.read_text(encoding='utf-8'); b=new.read_text(encoding='utf-8')
    x,y=symbols(ast.parse(a)),symbols(ast.parse(b))
    changed={k:('NEW' if k not in x else 'REMOVED' if k not in y else 'CHANGED') for k in sorted(x.keys()|y.keys()) if k not in x or k not in y or digest(x[k])!=digest(y[k])}
    changes[name]=changed
    (s/(name+'.diff')).write_text(''.join(difflib.unified_diff(a.splitlines(keepends=True),b.splitlines(keepends=True),fromfile='historical',tofile='current')),encoding='utf-8')
print(json.dumps(changes,indent=2),flush=True)
env=os.environ.copy()
for k in list(env):
    if re.search('TOKEN|SECRET|CREDENTIAL|API_KEY|PASSWORD|PROXY|GIGACHAT|CLOUDRU',k,re.I): env.pop(k)
for k in ('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','HOME','USERPROFILE'):
    q=s/'env'/k; q.mkdir(parents=True,exist_ok=True); env[k]=str(q)
env['PYTHONDONTWRITEBYTECODE']='1'; env['PYTHONIOENCODING']='utf-8';env.pop('PYTHONPATH',None)
def run(name,args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=src,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
    (s/(name+'.log')).write_bytes(p.stdout)
    lines=p.stdout.decode('utf-8',errors='replace').splitlines()
    print(name,'exit',p.returncode,flush=True)
    print('\n'.join(x[:400] for x in lines if re.search(r'(^Ran |^FAIL:|^ERROR:|^FAILED|^OK|isolation_violations|^  "gate"|^  "counts")',x))[-3000:],flush=True)
run('deps',['-m','pip','check'])
run('deps-imports',['-c','import sys, importlib.metadata as m; import httpx, win32api,win32con,win32security; from mcp.server import Server; print(sys.version); print({x:m.version(x) for x in ("httpx","mcp","jsonschema","pywin32")})'])
run('s2-red',['test_rt002_s2_budget_policy.py'])
run('gates-red',['-m','unittest','-v','test_wua_666_gates'])
