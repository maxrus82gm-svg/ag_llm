"""Guarded synthetic UI driver. Run from repo root. Temporary Edge profile, no default browser data."""
from pathlib import Path
import sys
import os
import runpy
import hashlib
import json
import subprocess
import time

here = Path(__file__).resolve().parent
repo = Path.cwd()
box = Path(sys.argv[1]).resolve()
label = sys.argv[2]
assert __debug__ and box.parent == (repo / 'reports/_local').resolve()
assert label.isalnum() and label.startswith("edge")
base = label.startswith("edgeRed")
root = box/("base" if base else "dev")
ref = here.parent/"ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001" if base else here
pin = json.loads((ref/"sources.json" if (ref/"sources.json").exists() else box/"dev-pin.json").read_bytes())
guard = root/"reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py"


def verify():
    for name, info in pin["files"].items():
        data = (root/name).read_bytes()
        assert hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest() == info["lf_sha256"], name


verify()
if len(sys.argv) == 3:
    target = box / label
    target.mkdir()
    (box/"logs").mkdir(exist_ok=True)
    cmd = [sys.executable, "-B", "-X", "utf8", __file__, str(box), label, "child"]
    start = time.monotonic()
    run = subprocess.run(cmd, capture_output=True)
    data = run.stdout + run.stderr
    log = data.decode("utf8", "replace")
    for p, tag in ((box,"<scratch>"), (repo,"<repo>"), (Path.home(),"<home>"), (Path(sys.base_prefix),"<python>")):
        log = log.replace(str(p), tag).replace(p.as_posix(), tag)
    log = log.replace("\r\n","\n")
    receipt = dict(exit=run.returncode, cmd=["<venv-python>", "-B", "-X", "utf8",
                    str(here.relative_to(repo)/"run_edge.py"), str(box.relative_to(repo)), label],
                   label=label, layout=root.name, source_sha256=pin["source_sha256"], before_and_after=len(pin["files"]),
                   raw_sha256=hashlib.sha256(data).hexdigest(), seconds=round(time.monotonic()-start,2))
    verify()
    for ext, text in ((".txt",log),(".json",json.dumps(receipt,indent=2))):
        with (box/"logs"/(label+ext)).open("x", encoding="utf8", newline="\n") as f:
            f.write(text)
    print(label, run.returncode, log[-850:])
    sys.exit(run.returncode)

assert sys.argv[3:] == ["child"]
# As in the H78 synthetic harness, only the Edge process needs Windows shell paths.
sys._browser_os_paths = {k:v for k,v in os.environ.items() if k.upper() in
    {"USERPROFILE","PROGRAMDATA","APPDATA","LOCALAPPDATA","ALLUSERSPROFILE","USERNAME","USERDOMAIN","HOMEDRIVE","HOMEPATH","PUBLIC"}}
for k in list(os.environ):
    if k.upper() not in {"PATH","SYSTEMROOT","WINDIR","SYSTEMDRIVE","COMSPEC","PATHEXT","NUMBER_OF_PROCESSORS",
                         "PROCESSOR_ARCHITECTURE","OS","PROGRAMFILES","PROGRAMFILES(X86)","PROGRAMW6432","COMMONPROGRAMFILES",
                         "COMMONPROGRAMFILES(X86)","LANG"}:
        del os.environ[k]
os.environ.update(CODEX_REVIEW_SANDBOX=str(box/label), PYTHONNOUSERSITE="1", PYTHONIOENCODING="utf8", PIP_NO_INDEX="1")
os.chdir(root)
sys.argv = [str(guard),"script",str(here/("measure.py" if "Bench" in label else "switch.py" if "Switch" in label else "browser.py")), str(box/(label+"-shots"))]
runpy.run_path(str(guard), run_name="__main__")
