"""Verify H80 evidence, command receipts, clean source scope and WEB_51 matrix. No requests."""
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
old = root/"reports/ASTRA-WUA-H78-CHECK-RESULT-20261213-001"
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
assert set(load(pkg/"changes.json")) == {"web_alarm/model_cards.py", "test_web_alarm_api_model_diagnostics.py"}
for f, expected in load(ev/"fixture_pins.json").items():
    assert digest(raw(root/f)) == expected, f
for n in ("control79.py","ordering79.py","projection79.py","reopen79.cjs"):
    k = n+".txt"
    assert raw(ev/"web51"/k)==raw(old/"evidence/web51"/k)
nonzero = {k for k, rec in entries.items() if rec["exit"] != 0}
assert nonzero == {"red-ordering79","red2-ordering79","red3-ordering79","red-projection79","red-reopen79","red-tests"}


def log(label):
    return text(pkg/entries[label]["log"])


def rows(label, prefix):
    return [json.loads(l) for l in log(label).splitlines() if l.startswith('{"'+prefix+'"')]


assert all("missing first commit" in log(n) for n in ("red-ordering79","red2-ordering79"))
assert "FAILED (failures=3)" in log("red-tests")
matrix = load(ev/"matrix.json")
assert len(matrix)==12
for name, data in matrix.items():
    red = name.startswith("red") and name!="red-control79"
    assert entries[name]["source"] == (before if name.startswith("red") else pin)["source_sha256"]
    assert rows(name,"second") == data and [r["second"] for r in data] == ["denied","timeout","answer"]
    for row, kind, color, result, state in zip(data, ("error","unknown","reply"), ("RED_CROSS","UNKNOWN","GREEN"),
                                               ("FAILED","UNKNOWN","CONFIRMED"), ("FAILED","UNKNOWN","SUCCEEDED")):
        if name.endswith("reopen79"):
            assert row["correct"] == (not red)
            if not red:
                assert all(item[2]==color for item in row["shown"])
            continue
        assert row["posts"]==row["attempts"]==2 and row["latest_preserved"] == (not red)
        if not red:
            assert row["after_replay"][0]==kind
            assert row["after_replay"][3]==("Success B" if kind=="reply" else "Success A")
        if name.endswith("control79"):
            continue
        assert row["completed_turns"]==[["A","SUCCEEDED"],["B",state]]
        assert row["after_release"]==row["after_replay"]
        if red:
            assert row["after_release"][:2]==["reply","Success A"]
        else:
            assert row["while_A_paused"][:3]==row["after_release"][:3]
        if name=="green-projection79":
            first, current, repeated = row["snapshots"]
            assert first["last_output"]==current["last_output"] and current==repeated
            assert current["history"]==["CONFIRMED",result]
            assert current["api"]["indicator"]==color
            assert current["last_reply_at"]==current["api"]["last_success_at"]
            assert current["last_diagnostic_reply"]==row["after_release"][3]
            assert (current["last_reply_at"]==current["last_output"]["at"]) == (kind=="reply")
for tag in ("red","green"):
    assert log(tag+"-control79").count("No Origin HTTP 403, no change or transport: 5/5")==3
assert len(rows("late","A"))==6 and all(item["attempts"]==item["posts"]==2 and item["preserved"] for item in rows("late","A"))
restart=json.loads(log("restart"))
assert restart["matches"]==3 and restart["read_only"] and restart["fresh_python"] and restart["server_stopped"]
assert sorted(v["indicator"] for v in restart["reads"])==["GREEN","RED_CROSS","UNKNOWN"]
assert len(log("h77").splitlines())==7 and all(json.loads(l)["pass"] for l in log("h77").splitlines())
ro=json.loads(log("h78-readonly").splitlines()[0])
assert len(ro["checks"])==3 and all(r["http"]==409 and r["transport_unchanged"] for r in ro["checks"])
assert log("h78-ui").count("PASS fresh window")==4 and "working_history_equal=true" in log("h78-loop")
for item in ("replay.json", "replay-verify.json"):
    replay=load(ev/item)
    assert replay["restored"]==459 and replay["result"]=="PASS" and replay["candidate"]==pin["source_sha256"]
runs = load(ev/"runs.json")["python_runs"]
assert sum(runs.values())==392
for label,n in runs.items():
    rec=entries[label]
    assert rec["exit"]==0 and rec["tests"]==n
    assert rec["source"]==pin["source_sha256"] or rec["group"]=="boundary"
    body=text(pkg/rec["log"])
    if label=="s2":
        assert json.loads(body)["gate"]["status"]=="PASS" and json.loads(body)["counts"]["run"]==n
    else:
        assert re.search(r"Ran "+str(n)+r" tests? in",body) and "\nOK\n" in body
    if rec["kind"]=="tests":
        assert "OFFLINE_NETWORK_DENIALS=0" in body
js=text(ev/"logs/ui.txt")
assert "# pass 245" in js and "# fail 0" in js and "# skipped 0" in js
browser=log("edge3")
assert "PASS EDGE OFFLINE windows=2 checks=6 reads=15 reloads=3 confirmations=6" in browser
assert "SYNTHETIC_LAUNCHER_UI" in browser
views=rows("edge3","name")
for name, color in zip(("denied","timeout","answer"),("RED_CROSS","UNKNOWN","GREEN")):
    group=[r for r in views if r["name"]==name]
    assert [r["mode"] for r in group]==["B","late-A","peer","reopen","F5"]
    assert all(r["clean"] and r["indicator"]==color for r in group)
    assert len({(r["current"],r["style"]) for r in group})==1
    assert len({(r["last"],r["previous"]) for r in group[1:]})==1
facts=rows("edge3","events")[0]
assert facts["working_history_equal"] and facts["attempts"]==len(facts["events"])==6
shots=list((ev/"screens").glob("*.png"))
assert len(shots)==10 and all(struct.unpack(">II",p.read_bytes()[16:24])==(1450,1040) for p in shots)
if (pkg/"manifest.json").exists():
    m=load(pkg/"manifest.json")
    actual={p.relative_to(pkg).as_posix() for p in pkg.rglob("*") if p.is_file() and p!=pkg/"manifest.json"}
    assert actual==set(m["files"])
    for f,item in m["files"].items():
        p=pkg/f
        assert digest(p.read_bytes() if p.suffix==".png" else raw(p))==item["lf_sha256"], f
print(json.dumps(dict(result="PASS",sources=len(src),source_sha256=pin["source_sha256"],runs=count,
                      python_executions=sum(runs.values()),node=245,web51_repeats=5,web51_pairs=15,
                      controls=3,other_pairs=6,cold_reads=3,edge_reads=len(views),screens=len(shots))))
