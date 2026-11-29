"""Copy task evidence to its temporary transfer slot and hash both packages."""

import hashlib
import json
from pathlib import Path
import shutil


TASK = "CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003"
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REPORT = ROOT / "reports" / TASK
LOCAL = ROOT / "reports" / "_local" / TASK
TRANSFER = ROOT / "reports" / "_transfer" / "Codex" / TASK


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy(source, target):
    if not source.is_file():
        raise FileNotFoundError(source.name)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def seal(root):
    rows = []
    for path in sorted(root.rglob("*"), key=lambda item: item.as_posix()):
        if path.is_file() and path.name != "manifest.json":
            rows.append({"path": path.relative_to(root).as_posix(),
                         "bytes": path.stat().st_size, "sha256": digest(path)})
    (root / "manifest.json").write_text(json.dumps({
        "schema": "codex-transfer-manifest-v1", "task_id": TASK,
        "algorithm": "SHA-256", "files": rows,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return len(rows)


REPORT.mkdir(parents=True, exist_ok=True)
TRANSFER.mkdir(parents=True, exist_ok=True)
for name in ("report.md", "commands.md", "registry_delta.json"):
    copy(REPORT / name, TRANSFER / name)
for name in ("affected.log", "negative_control.log"):
    copy(LOCAL / name, REPORT / "evidence" / name)
    copy(LOCAL / name, TRANSFER / "logs" / name)
for name in ("offline_runner.py", "negative_control.py", "package_evidence.py"):
    copy(HERE / name, TRANSFER / "diagnostics" / name)
for name in ("handoff_task.md", "task_record.json", "finish_receipt.md"):
    if (REPORT / name).exists():
        copy(REPORT / name, TRANSFER / "finish" / name)
print(json.dumps({"report_files": seal(REPORT), "transfer_files": seal(TRANSFER)},
                 separators=(",", ":")))
