import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

repo = Path(__file__).resolve().parents[2]
task = Path(__file__).resolve().parent.name
report = repo / "reports" / task
transfer = repo / "reports" / "_transfer" / "Codex" / task
sources = ["web_alarm/chat_sidebar.py", "test_web_alarm_chat_sidebar.py", "Документация/36.4_Реестр тестов.md"]
dependencies = [
    "web_alarm/ultra_chat.py", "web_alarm/standard_live.py", "web_alarm/workspace_registry.py",
    "web_alarm/ordinary_provider.py", "web_alarm/server.py", "web_alarm/ui.py",
    "web_alarm/store_lock.py", "web_alarm/storage_policy.py", "web_alarm/models.py",
    "web_alarm/launcher.py", "web_alarm/ordinary_chat_bridge.py",
    "context_storage.py", "run_store.py", "ultra_budget_ledger.py", "ultra_budget_policy.py",
    "test_web_alarm_workspace_registry.py", "test_web_alarm_ultra_chat_s5.py",
    "test_web_alarm_ultra_chat_storage.py", "test_web_alarm_ultra_chat_ui.js", "test_web_alarm_launcher.py",
    "Start_WebAlarm_Standard.cmd", "Start_WebAlarm_Test.cmd", "tools/task_slot_rotate.py",
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    data = path.read_bytes()
    lf = data.replace(b"\r\n", b"\n")
    return {"size_bytes": len(data), "sha256": sha(data), "sha256_lf": sha(lf),
            "computed_blob_sha1_lf": hashlib.sha1(f"blob {len(lf)}\0".encode() + lf).hexdigest()}


def main():
    history_id = sys.argv[1] if len(sys.argv) > 1 else None
    files = [*report.glob("*.md"), *report.joinpath("evidence").glob("*")]
    if history_id:
        files.append(report / "task_record.json")
    originals = Path(__file__).resolve().parent / "original-evidence"
    originals.mkdir(exist_ok=True)
    evidence_provenance = {}
    for source in sorted(files):
        relative = source.relative_to(report)
        destination = transfer / relative
        destination.parent.mkdir(exist_ok=True, parents=True)
        if source.suffix == ".log":
            content = source.read_text(encoding="utf-8-sig")
            sanitized = re.sub(r"(?i)C:\\+Users\\+REX", "%USERPROFILE%", content).encode("utf-8")
            original = originals / source.name
            if sanitized != source.read_bytes():
                if not original.exists():
                    shutil.copy2(source, original)
                source.write_bytes(sanitized)
            if original.exists():
                evidence_provenance[relative.as_posix()] = digest(original)
        shutil.copy2(source, destination)
    for name in sources:
        destination = transfer / "snapshot" / name
        destination.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(repo / name, destination)
    included = {p.relative_to(transfer).as_posix(): digest(p) for p in sorted(transfer.rglob("*"))
                if p.is_file() and p.name not in {"manifest.json", "manifest.sha256"}}
    manifest = {
        "task_id": task, "author": "Codex 007", "status": "PARTIAL", "date": "2026-12-04",
        "history_id": history_id, "verifier": "WEB_45 PENDING",
        "basis_from_assignment": {
            "H64_source_sha": "56a00d4cdafb2a68408008d2dcb7f428575ac769",
            "WEB_45_test_commit": "a63daa99e8e2dbfb38223f0dfd2f872cbf85be16",
            "WEB_45_report_commit": "600fe1dea599c98c423be86bab9e988da077eca8",
            "WEB_45_ci": "47395384027",
            "local_git_head": "UNKNOWN",
            "block_registry_sha256": sha((repo / "Документация" / "Блокировка.md").read_bytes()),
        },
        "environment": {"os": "Windows", "python": "3.12.10", "node": "22.20.0",
                        "httpx": "0.28.1", "offline_guard": "loopback-only Python socket audit hook"},
        "runs": {
            "H64_RED": {"failed": 3, "exit": 1, "log": "evidence/red-h64-export.log"},
            "storage": {"passed": 16, "exit": 0, "log": "evidence/storage-final.log"},
            "writer_launcher": {"passed": 5, "exit": 0, "log": "evidence/app-regression.log"},
            "targeted_ui": {"passed": 4, "exit": 0, "log": "evidence/ui-targeted.log"},
            "WEB_45_original_selectors": "NOT RUN / local material unavailable",
            "candidate_independent_CI": "NOT RUN",
            "real_inference": "NOT RUN",
        },
        "source_fingerprints": {path: digest(repo / path) for path in sources},
        "dependency_fingerprints": {path: digest(repo / path) for path in dependencies},
        "evidence_originals": evidence_provenance,
        "files": included,
    }
    data = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
    for directory in (report, transfer):
        (directory / "manifest.json").write_bytes(data)
        (directory / "manifest.sha256").write_text(f"{sha(data)}  manifest.json\n", encoding="ascii")
    assert all(digest(transfer / name) == expected for name, expected in included.items())
    print(f"Manifest SHA256 {sha(data)}, {len(included)} verified files")


if __name__ == "__main__":
    main()
