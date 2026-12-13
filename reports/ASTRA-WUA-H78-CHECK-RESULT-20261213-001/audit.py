"""Verify H79 evidence, command receipts, clean source scope and WEB_51 matrix. No requests."""
from pathlib import Path
import ast
import hashlib
import json
import re
import sys
import struct
import subprocess

pkg = Path(__file__).resolve().parent
ev = pkg/"evidence"
root = Path.cwd()
old = root/"reports/ASTRA-WUA-EVM-PROFILE-TREE-CHECK-20261213-001"
load = lambda f: json.loads(f.read_bytes())
digest = lambda b: hashlib.sha256(b).hexdigest()
raw = lambda p: p.read_bytes().replace(b"\r\n",b"\n")
text = lambda p: raw(p).decode("utf8")
assert __debug__ and sys.version_info[:2] == (3,12)
before = load(old/"sources.json")
pin = load(pkg/"sources.json")
entries = load(ev/"runs.json")["entries"]
count = 0

def verify(m):
    files = m["files"]
    assert m["source_sha256"] == digest(json.dumps({f:v["bytes_sha256"] for f,v in files.items()},
                                          sort_keys=True, separators=(",",":")).encode())
    return files

base = verify(before)
src = verify(pin)
assert len(src)==459 and set(src)==set(base)
assert set(load(pkg/"changes.json"))=={f for f in base if base[f]["lf_sha256"]!=src[f]["lf_sha256"]}
for f,item in src.items():
    data = raw(root/f)
    assert digest(data)==item["lf_sha256"], f
    assert hashlib.sha1(b"blob %d\0"%len(data)+data).hexdigest()==item["blob_lf"], f
for p in pkg.glob("*.py"):
    compile(text(p),str(p),"exec")
subprocess.run(["node","--check",str(pkg/"edge.cjs")],check=True)
tree = ast.parse(text(root/"web_alarm/model_cards.py"))
node = next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=="run_check")
assert digest(ast.dump(node, include_attributes=False).encode()) == load(root/"rt002_multimodel_reconciliation.json")["pins"]["model_cards.py"]["ModelCards.run_check"]
for label,rec in entries.items():
    data=raw(pkg/rec["log"])
    assert digest(data)==rec["sha256"],label
    assert not re.search(rb"(?i)C:\\Users\\|M:\\GitHub\\|SYNTHETIC-Trial|PRIVATE-PROVIDER-BODY|Bearer [a-z0-9]",data), label
    count+=1
for n in ("readonly.py","loop.py","ui.cjs","repeat.cjs"):
    k = n+".txt"
    assert raw(ev/"web51"/k)==raw(old/"evidence/web51"/k)
for i,case in enumerate(load(ev/"matrix.json")):
    red = i==0
    tag = "red" if red else "green"+str(i)
    assert case["tag"] == tag
    log = lambda k:text(pkg/entries[tag+"-"+k]["log"])
    assert case["http"] == json.loads(log("readonly").splitlines()[0])
    assert len(case["http"]["checks"])==3 and all(c["transport_unchanged"] and c["http"]==(200 if red else 409)
                    for c in case["http"]["checks"])
    rows=[json.loads(l) for l in log("loop").splitlines() if l.startswith('{"mode"')]
    assert rows==case["sequence"] and "working_history_equal=true" in log("loop")
    assert [r["posts"] for r in rows]==[1,2,3,4]
    assert [r["last_output"]["kind"] for r in rows]==(["reply"]*4 if red else ["reply","error","unknown","reply"])
    assert len({r["prior_at"] for r in rows[:3]})==1
    assert log("ui").count("FAIL fresh window")==2*red and log("ui").count("PASS fresh window")==4-2*red
    assert case["exits"]==[entries[tag+"-"+k]["exit"] for k in ("readonly","loop","ui")]==[int(red)]*3
assert i==5
assert {k for k,v in entries.items() if v["exit"]}==set(
    "red-new red-js red-loop red-readonly red-ui early-s1 early-s2 early-negative early-safety early-external edge ordinary-http".split())
runs = load(ev/"runs.json")["python_runs"]
assert sum(runs.values())==459
for label,n in runs.items():
    rec=entries[label]
    assert rec["exit"]==0 and rec["tests"]==n
    assert rec["source"]==pin["source_sha256"] or rec["group"]=="boundary"
    log=text(pkg/rec["log"])
    if label=="s2":
        assert json.loads(log)["gate"]["status"]=="PASS" and json.loads(log)["counts"]["run"]==n
    else:
        assert re.search(r"Ran "+str(n)+r" tests? in",log) and "\nOK\n" in log
    if rec["kind"]=="tests":
        assert "OFFLINE_NETWORK_DENIALS=0" in log
js=text(ev/"logs/ui.txt")
assert "# pass 245" in js and "# fail 0" in js and "# skipped 0" in js
browser=text(ev/"logs/edge2.txt")
assert "PASS EDGE OFFLINE windows=2 checks=5 reads=20 reloads=5 confirmations=5" in browser
rows = [json.loads(l) for l in browser.splitlines() if l.startswith('{"name"')]
for name in ("first","answer-a","denied","timeout","answer-b"):
    group=[r for r in rows if r["name"]==name]
    assert [r["mode"] for r in group]==["sender","peer","reopen","F5"]
    assert all(r["clean"] for r in group) and len({(r["current"],r["previous"],r["style"]) for r in group})==1
facts=json.loads(next(l for l in browser.splitlines() if l.startswith('{"events"')))
assert facts["working_history_equal"] and facts["attempts"]==len(facts["events"])==5
shots=list((ev/"screens").glob("*.png"))
assert len(shots)==8 and all(struct.unpack(">II",p.read_bytes()[16:24])==(1450,1040) for p in shots)
if (pkg/"manifest.json").exists():
    m=load(pkg/"manifest.json")
    actual={p.relative_to(pkg).as_posix() for p in pkg.rglob("*") if p.is_file() and p!=pkg/"manifest.json"}
    assert actual==set(m["files"])
    for f,item in m["files"].items():
        p=pkg/f
        assert digest(p.read_bytes() if p.suffix==".png" else raw(p))==item["lf_sha256"], f
print(json.dumps(dict(result="PASS",sources=len(src),source_sha256=pin["source_sha256"],runs=count,
                      python_executions=sum(runs.values()),node=245,web51_repeats=i,edge_reads=len(rows),screens=len(shots))))
