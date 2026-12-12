"""Verify evidence without a provider, a browser or Git. Pass replay.py's scratch directory."""
from pathlib import Path
import ast, hashlib, json, sys

pkg = Path(__file__).resolve().parent
sandbox = Path(sys.argv[1]).resolve()
assert __debug__ and sandbox.parent == (Path.cwd() / "reports/_local").resolve()
old, new = sandbox / "restored", sandbox / "final"
ev = pkg / "evidence"
def read(f):
    return json.loads(f.read_bytes())

def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

name = "rt002_multimodel_reconciliation.json"
before, after = [read(p/name) for p in (old,new)]
changes = read(ev/"pins.json")
assert len(changes) == len({(f,s) for f,s,_,_ in changes}) == 17
for f,s,a,b in changes:
    assert a != b
    if s == "policy_gate":
        assert before["policy_gates"][f] == a
        file = new / (f.replace(".", "/")+".py")
        tree = ast.parse(file.read_text("utf8"))
        assert hashlib.sha256(ast.dump(tree,include_attributes=False).encode()).hexdigest()==b
        before["policy_gates"][f] = b
    elif s == "references":
        assert before["references"][f] == a
        before["references"][f] = b
    else:
        assert before["pins"][f].get(s) == a
        before["pins"][f][s] = b
assert after["review_note"].startswith(before["review_note"])
before["review_note"] = after["review_note"]
assert before == after
src = read(pkg/"sources.json")
for n,v in src["files"].items():
    assert sha(new/n) == v["bytes_sha256"], n
logs = read(ev/"runs.json")
for n,row in logs.items():
    assert sha(pkg/row["log"]) == row["public_sha256"], n
def log(n):
    return (pkg/logs[n]["log"]).read_text("utf8")
for problem in ("H77-SYNC","H77-KEY"):
    assert any(problem in s and s.startswith("not ok ") for s in log("red").splitlines())
    for test in ["green","ui3"]+["repeat"+str(n) for n in range(1,6)]:
        assert logs[test]["exit"] == 0
        assert any(problem in s and s.startswith("ok ") for s in log(test).splitlines())
assert (ev/"red-tests.js.txt").read_text("utf8") in (new/"test_web_alarm_evm_ui.js").read_text("utf8")
coverage = read(ev/"coverage.json")
for group in coverage["groups"]:
    if group not in ("ordinary","http"):
        assert logs[group]["exit"] == 0
    else:
        for method in coverage["methods"][group]["verified_by_junction_rerun"]:
            proof = coverage["rerun"][method]
            assert logs[proof]["exit"] == 0 and "("+method+") ... ok" in log(proof)
assert len(coverage["rerun"]) == 6 and sum(coverage["groups"].values()) == coverage["total"] == 807
for k,v in read(ev/"measurements.json").items():
    assert v["result"]=="OK" and v["layout"]["overflow"]==0 and (ev/"screens"/(k+".png")).is_file()
actual = read(ev/"real/result.json")
assert actual["post_count"]==1 and actual["http_status"]==200 and actual["original_unchanged"]
assert actual["preview"]["confirmed_profile_and_model"] and actual["outcome"]=="CONFIRMED"
assert actual["exact_wire"] and actual["ledger"]=="KNOWN_TERMINAL"
assert actual["request"]["model"]==actual["wire"]=="GigaChat/GigaChat-4-708B-A41"
assert actual["request"]["messages"]==[dict(role="user",content=actual["preview"]["message"])]
wire = json.dumps(actual["request"],ensure_ascii=False,separators=(",",":")).encode()
assert hashlib.sha256(wire).hexdigest()==actual["body_sha256"]
assert sha(pkg/"play_ws.cjs")==read(ev/"real/control.json")["driver_sha256"]
assert actual["body_sha256"]==read(ev/"dry-transport.json")["body_sha256"]
for p,h in read(ev/"real/control.json")["production_dependencies"].items():
    assert sha(new/p)==h
print(json.dumps(dict(result="PASS",pins=len(changes),logs=len(logs),cases=coverage["total"],
                      source=src["source_sha256"],one_real_post=True)))
