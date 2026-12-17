"""H85 guard policy. Keep Windows shell path variables only for the fresh browser child."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import sys
import subprocess
import time

repo = Path.cwd()
box = Path(sys.argv[1]).resolve()
layout, label, kind = sys.argv[2:5]
assert __debug__ and box.parent == (repo / 'reports/_local').resolve()
assert label.isalnum() and label.startswith("virtual") and kind in ("edge", "chrome")
assert layout.isalnum() and (box/layout).is_dir()
root = box / layout
here = Path(__file__).resolve().parent
guard = root / "reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py"

manifest = json.loads((box/(layout+".json")).read_bytes())
def verify():
    for path, entry in manifest["files"].items():
        assert hashlib.sha256((root/path).read_bytes()).hexdigest()==entry["bytes_sha256"],path
verify()

if len(sys.argv) == 5:
    (box/label).mkdir()
    (box/"logs").mkdir(exist_ok=True)
    cmd = [sys.executable, "-B", "-X", "utf8", *sys.argv, "child"]
    start = time.monotonic()
    run = subprocess.run(cmd, capture_output=True)
    data = run.stdout + run.stderr
    log = data.decode("utf8", "replace")
    for p, tag in ((box,"<scratch>"), (repo,"<repo>"), (Path.home(),"<home>"), (Path(sys.base_prefix),"<python>")):
        log = log.replace(str(p), tag).replace(p.as_posix(), tag)
    log = log.replace("\r\n","\n")
    receipt = dict(exit=run.returncode, cmd=["<venv-python>", "-B", "-X", "utf8", *sys.argv],
                   label=label, layout=root.name, source_sha256=hashlib.sha256((root/"web_alarm/ui.py").read_bytes()).hexdigest(),
                   raw_sha256=hashlib.sha256(data).hexdigest(), seconds=round(time.monotonic()-start,2))
    verify()
    for ext, text in ((".txt",log),(".json",json.dumps(receipt,indent=2))):
        with (box/"logs"/(label+ext)).open("x", encoding="utf8", newline="\n") as f:
            f.write(text)
    print(label, run.returncode, log[:2300])
    sys.exit(run.returncode)

assert sys.argv[5:] == ["child"]
sys._browser_os_paths = {k:v for k,v in os.environ.items() if k.upper() in
    {"USERPROFILE","PROGRAMDATA","APPDATA","LOCALAPPDATA","ALLUSERSPROFILE","USERNAME","USERDOMAIN","HOMEDRIVE","HOMEPATH","PUBLIC"}}
for k in list(os.environ):
    if k.upper() not in {"PATH","SYSTEMROOT","WINDIR","SYSTEMDRIVE","COMSPEC","PATHEXT","NUMBER_OF_PROCESSORS",
                         "PROCESSOR_ARCHITECTURE","OS","PROGRAMFILES","PROGRAMFILES(X86)","PROGRAMW6432","COMMONPROGRAMFILES",
                         "COMMONPROGRAMFILES(X86)","LANG"}:
        del os.environ[k]
os.environ.update(CODEX_REVIEW_SANDBOX=str(box/label), PYTHONNOUSERSITE="1", PYTHONIOENCODING="utf8", PIP_NO_INDEX="1")
os.chdir(root)
sys.argv = [str(guard),"script",str(here/"browser.py"),kind]
runpy.run_path(str(guard), run_name="__main__")

