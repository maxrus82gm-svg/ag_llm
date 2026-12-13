"""Replay WEB_51 offline from an isolated baseline or candidate source tree."""
from pathlib import Path
import hashlib
import json
import subprocess
import shutil
import sys

repo = Path.cwd()
here = Path(__file__).resolve().parent
h78 = here.parent / "ASTRA-WUA-EVM-PROFILE-TREE-CHECK-20261213-001"
fixtures = h78/"evidence/web51"
runner = here.parent/"ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py"
guard = "reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py"
two = Path("reports/ASTRA-WUA-API-PROFILES-UX-20261212-001/evidence/web50/two.cjs.txt")
scratch = Path(sys.argv[1]).resolve()
assert __debug__ and scratch.parent == (repo/"reports/_local").resolve()
scratch.mkdir()
red = len(sys.argv) > 2
source = Path(sys.argv[2]).resolve() if red else repo
pin = json.loads(((h78 if red else here)/"sources.json").read_bytes())
folder = "base" if red else "dev"
tree = scratch/folder
for f, meta in pin["files"].items():
    raw = (source/f).read_bytes()
    assert hashlib.sha256(raw.replace(b"\r\n",b"\n")).hexdigest() == meta["lf_sha256"], f
    (tree/f).parent.mkdir(exist_ok=True, parents=True)
    (tree/f).write_bytes(raw)
for f in ("readonly.py","loop.py","ui.cjs","repeat.cjs"):
    shutil.copyfile(fixtures/(f+".txt"),scratch/f)


def run(label, *args):
    cmd = [sys.executable, "-B", "-X", "utf8", runner, scratch, label, folder, "direct", *args]
    return subprocess.run(cmd).returncode


def node(label, *args):
    return run(label, "-c", "import subprocess,sys;sys.exit(subprocess.call(%r))" % ["node", *args])


for tag in (["red"] if red else ["green"+str(i) for i in range(1,6)]):
    statuses = [run(tag+"-"+n, guard, "script", "../"+n+".py") for n in ("readonly","loop")]
    statuses.append(node(tag+"-ui", "../ui.cjs", "../logs/"+tag+"-loop.txt"))
    assert statuses == [int(red)]*3, statuses
    def log(suffix):
        return (scratch/"logs"/(tag+"-"+suffix+".txt")).read_text("utf8")
    checks = json.loads(log("readonly").splitlines()[0])
    assert len(checks["checks"]) == 3 and not checks["errors"] and not checks["skips"]
    expected = (200, "LIVE_CHECK_NOT_AUTHORIZED") if red else (409,"check_refused")
    assert all(x["transport_unchanged"] and (x["http"],x["outcome"]) == expected for x in checks["checks"])
    rows = [json.loads(l) for l in log("loop").splitlines() if l.startswith('{"mode"')]
    assert [r["outcome"] for r in rows] == ["CONFIRMED","FAILED","UNKNOWN","CONFIRMED"]
    assert [r["pass_check"] for r in rows] == [True,not red,not red,True]
    assert [r["posts"] for r in rows] == [1,2,3,4] and "working_history_equal=true" in log("loop")
    assert log("ui").count("FAIL fresh window") == (2 if red else 0)
    assert log("ui").count("PASS fresh window") == (2 if red else 4)
if not red:
    (tree/two).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(two,tree/two)
    assert node("h77","../repeat.cjs") == 0
print("WEB_51 expected RED reproduced" if red else "WEB_51 GREEN x5", pin["source_sha256"])
