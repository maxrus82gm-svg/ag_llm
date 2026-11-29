"""Seal the offline STANDARD wiring evidence in permanent and transfer packages."""

import hashlib
import json
from pathlib import Path
import shutil


TASK = "CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004"
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REPORT = ROOT / "reports" / TASK
LOCAL = ROOT / "reports" / "_local" / TASK
TRANSFER = ROOT / "reports" / "_transfer" / "Codex" / TASK
SOURCE_FILES = (
    "web_alarm/colibri_bridge_transport.py",
    "web_alarm/colibri_turn.py",
    "web_alarm/turn_service.py",
    "web_alarm/ordinary_provider.py",
    "web_alarm/ultra_chat.py",
    "web_alarm/ui.py",
    "test_web_alarm_colibri_standard_wiring.py",
    "test_web_alarm_ultra_chat_ui.js",
    "web_alarm/colibri_contract_v1/openapi.yaml",
    "web_alarm/colibri_binding.py",
    "web_alarm/model_cards.py",
    "web_alarm/server.py",
    "web_alarm/launcher.py",
    "web_alarm/standard_live.py",
    "model_registry.py",
    "run_store.py",
    "context_storage.py",
)
LOGS = ("affected.log", "new_tests.log", "ui.log", "negative_control.log", "reopen.log", "busy.log")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_once(source, target):
    if not source.is_file():
        raise FileNotFoundError(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if sha(source) != sha(target):
            raise ValueError(f"existing unchecked evidence differs: {target}")
        return
    shutil.copyfile(source, target)


def write_once(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != content:
        raise ValueError(f"existing unchecked evidence differs: {path}")
    if not path.exists():
        path.write_bytes(content)


def seal(folder):
    rows = []
    for path in sorted(folder.rglob("*"), key=lambda item: item.as_posix()):
        if path.is_file() and path.name != "manifest.json":
            rows.append({"path": path.relative_to(folder).as_posix(),
                         "bytes": path.stat().st_size, "sha256": sha(path)})
    data = {"schema": "codex-transfer-manifest-v1", "task_id": TASK,
            "status": "PARTIAL", "algorithm": "SHA-256", "files": rows}
    (folder / "manifest.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return len(rows)


source_rows = []
for name in SOURCE_FILES:
    path = ROOT / name
    if not path.is_file():
        raise FileNotFoundError(path)
    source_rows.append({"path": name, "bytes": path.stat().st_size, "sha256": sha(path)})
source_manifest = {"schema": "codex-source-manifest-v1", "task_id": TASK,
                   "assignment_source": "#705 35feece47e87b884d38462ed28e1e0a21b82269d",
                   "assignment_source_verified_with_git": False,
                   "algorithm": "SHA-256", "files": source_rows}
write_once(REPORT / "source_manifest.json",
           (json.dumps(source_manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

for name in ("report.md", "commands.md", "registry_delta.json", "source_manifest.json"):
    copy_once(REPORT / name, TRANSFER / name)
for name in LOGS:
    copy_once(LOCAL / name, REPORT / "evidence" / name)
    copy_once(LOCAL / name, TRANSFER / "logs" / name)
for name in ("offline_runner.py", "negative_control.py", "package_evidence.py"):
    copy_once(HERE / name, TRANSFER / "diagnostics" / name)
for name in ("test_web_alarm_colibri_standard_wiring.py", "test_web_alarm_ultra_chat_ui.js"):
    copy_once(ROOT / name, TRANSFER / "tests" / name)
for name in ("handoff_task.md", "task_record.json", "finish_receipt.md"):
    if (REPORT / name).is_file():
        copy_once(REPORT / name, TRANSFER / "finish" / name)

print(json.dumps({"report_files": seal(REPORT), "transfer_files": seal(TRANSFER)},
                 separators=(",", ":")))
