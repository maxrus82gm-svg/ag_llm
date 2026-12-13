"""WEB_51 originals, isolated and pinned, no code substitutions."""
from pathlib import Path
import hashlib
import json
import subprocess
import shutil
import sys

repo = Path.cwd()
here = Path(__file__).resolve().parent
h79 = here.parent / "ASTRA-WUA-H78-CHECK-RESULT-20261213-001"
fixtures = h79/"evidence/web51"
runner = here.parent/"ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py"
guard = "reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py"
two = Path("reports/ASTRA-WUA-API-PROFILES-UX-20261212-001/evidence/web50/two.cjs.txt")
scratch = Path(sys.argv[1]).resolve()
assert __debug__ and scratch.parent == (repo/"reports/_local").resolve()
mode = sys.argv[2]
assert mode in ("red", "green", "prior")
red = mode == "red"
source = Path(sys.argv[3]).resolve() if red else repo
pin = json.loads(((h79 if red else here)/"sources.json").read_bytes())
folder = "base" if red else "dev"
tree = scratch/folder
scratch.mkdir()
for name, meta in pin["files"].items():
    raw = (source/name).read_bytes()
    assert hashlib.sha256(raw.replace(b"\r\n",b"\n")).hexdigest() == meta["lf_sha256"], name
    (tree/name).parent.mkdir(exist_ok=True, parents=True)
    (tree/name).write_bytes(raw)
names = (("readonly.py","loop.py","ui.cjs","repeat.cjs") if mode == "prior"
         else ("ordering79.py","projection79.py","control79.py","reopen79.cjs"))
refs = json.loads((here/"evidence/fixture_pins.json").read_bytes())


def fixture(src, dst):
    data = src.read_bytes()
    assert hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest() == refs[src.relative_to(repo).as_posix()]
    assert not dst.exists()
    dst.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(src, dst)


for f in names:
    fixture(fixtures/(f+".txt"),scratch/f)


def run(label, *args):
    cmd = [sys.executable, "-B", "-X", "utf8", runner, scratch, label, folder, "direct", *args]
    return subprocess.run(cmd).returncode


def node(label, *args):
    return run(label, "-c", "import subprocess,sys;sys.exit(subprocess.call(%r))" % ["node", *args])


def log(label):
    return (scratch/"logs"/(label+".txt")).read_text("utf8")


def rows(label):
    return [json.loads(l) for l in log(label).splitlines() if l.startswith('{"second"')]


def check(label, expected):
    assert run(label, guard, "script", "../"+label.split("-")[-1]+".py") == int(not expected)
    data = rows(label)
    assert [r["second"] for r in data] == ["denied", "timeout", "answer"]
    assert all(r["posts"] == r["attempts"] == 2 and r["latest_preserved"] == expected for r in data)
    assert "missing first commit" not in log(label)


if mode == "prior":
    assert run("h78-readonly", guard, "script", "../readonly.py") == 0
    checks = json.loads(log("h78-readonly").splitlines()[0])
    assert len(checks["checks"]) == 3 and not checks["errors"] and not checks["skips"]
    assert all(x["transport_unchanged"] and (x["http"],x["outcome"]) == (409,"check_refused") for x in checks["checks"])
    assert run("h78-loop", guard, "script", "../loop.py") == 0
    sequence = [json.loads(l) for l in log("h78-loop").splitlines() if l.startswith('{"mode"')]
    assert [r["outcome"] for r in sequence] == ["CONFIRMED","FAILED","UNKNOWN","CONFIRMED"]
    assert all(r["pass_check"] for r in sequence)
    assert [r["posts"] for r in sequence] == [1,2,3,4] and "working_history_equal=true" in log("h78-loop")
    assert node("h78-ui", "../ui.cjs", "../logs/h78-loop.txt") == 0
    assert log("h78-ui").count("PASS fresh window") == 4
    fixture(repo/two, tree/two)
    assert node("h77","../repeat.cjs") == 0
else:
    for label in (["red"] if red else ["green"+str(i) for i in range(1,6)]):
        check(label+"-ordering79", not red)
    check(mode+"-projection79", not red)
    assert node(mode+"-reopen79", "../reopen79.cjs", "../logs/"+mode+"-projection79.txt") == int(red)
    data = rows(mode+"-reopen79")
    assert len(data) == 3 and all(r["correct"] == (not red) for r in data)
    check(mode+"-control79", True)
for name, meta in pin["files"].items():
    assert hashlib.sha256((tree/name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == meta["lf_sha256"], name
print("WEB_51", mode, "as expected", pin["source_sha256"])
