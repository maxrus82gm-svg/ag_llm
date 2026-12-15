"""Use the H85 isolated runner and a fresh Chromium profile. Only synthetic history."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from web_alarm.ui import INDEX_HTML

box = Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
assert Path.cwd().parent == box.parent and sys.argv[1] in ("edge", "chrome")
html = box / "index.html"
with html.open("x", encoding="utf-8", newline="\n") as out:
    out.write(INDEX_HTML)
print("html_sha256", hashlib.sha256(html.read_bytes()).hexdigest(), flush=True)
test = subprocess.run(["node", Path(__file__).with_suffix(".cjs"), str(box), sys.argv[1]],
                      timeout=140, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW,
                      env={**os.environ, **getattr(sys, "_browser_os_paths", {})})
print(test.stdout.decode("utf8", "replace"), flush=True)
if test.returncode:
    print(test.stderr.decode("utf8", "replace")[:1300], flush=True)
assert not test.returncode, f"Browser probe failed ({test.returncode})"
