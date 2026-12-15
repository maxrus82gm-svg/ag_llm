"""Launch the isolated H85-style browser test from the project root."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import sys

here=Path(__file__).resolve().parent
repo=Path.cwd()
task=here.parents[1].name
label,browser=sys.argv[1:]
assert __debug__ and label.isalnum() and label.startswith("limits") and browser in ("edge","chrome")
scratch=(repo/"reports/_local"/task).resolve()
box=scratch/label
box.mkdir()
assert box.parent==scratch and scratch.parent==(repo/"reports/_local").resolve()
root=scratch/"limits"
assert root.is_dir() and root.resolve().parent==scratch
sys._browser_os_paths={k:v for k,v in os.environ.items() if k.upper() in
    {"USERPROFILE","PROGRAMDATA","APPDATA","LOCALAPPDATA","ALLUSERSPROFILE","USERNAME","USERDOMAIN","HOMEDRIVE","HOMEPATH","PUBLIC"}}
for k in list(os.environ):
    if k.upper() not in {"PATH","SYSTEMROOT","WINDIR","SYSTEMDRIVE","COMSPEC","PATHEXT","NUMBER_OF_PROCESSORS",
                         "PROCESSOR_ARCHITECTURE","OS","PROGRAMFILES","PROGRAMFILES(X86)","PROGRAMW6432","COMMONPROGRAMFILES",
                         "COMMONPROGRAMFILES(X86)","LANG"}:
        del os.environ[k]
os.environ.update(CODEX_REVIEW_SANDBOX=str(box), PYTHONNOUSERSITE="1", PYTHONIOENCODING="utf8", PIP_NO_INDEX="1")
os.chdir(root)
guard=root/"reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py"
sys.argv=[str(guard),"script",str(here/"browser.py"),browser]
files=("ordinary_chat_service.py","context_storage.py","web_alarm/ui.py","web_alarm/server.py","web_alarm/ultra_chat.py",
       "web_alarm/ordinary_provider.py","web_alarm/ordinary_chat_bridge.py","web_alarm/cloudru_transport.py",
       "web_alarm/turn_service.py","web_alarm/chat_history_cache.py","web_alarm/chat_recovery_writer.py")
(box/"hashes.json").write_text(json.dumps({f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files},indent=2))
runpy.run_path(str(guard),run_name="__main__")
