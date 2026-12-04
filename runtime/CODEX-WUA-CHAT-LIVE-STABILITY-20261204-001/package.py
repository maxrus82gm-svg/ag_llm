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
originals = Path(__file__).resolve().parent / "original-evidence"
names = [
    "web_alarm/ui.py", "web_alarm/chat_sidebar.py", "web_alarm/standard_live.py",
    "web_alarm/ordinary_provider.py", "web_alarm/ultra_chat.py", "web_alarm/turn_service.py",
    "web_alarm/colibri_bridge_transport.py", "web_alarm/colibri_turn.py",
    "test_web_alarm_ultra_chat_ui.js", "test_web_alarm_chat_sidebar.py",
    "test_web_alarm_colibri_standard_wiring.py", "test_web_alarm_ultra_chat_s5.py",
    "test_web_alarm_persistent_connection.py",
]
dependencies = [
    "context_storage.py", "run_store.py", "web_alarm/server.py", "web_alarm/launcher.py",
    "web_alarm/model_cards.py", "web_alarm/workspace_registry.py", "web_alarm/storage_policy.py",
    "web_alarm/ordinary_chat_bridge.py", "web_alarm/colibri_binding.py",
    "web_alarm/colibri_contract_v1/openapi.yaml",
    "web_alarm/colibri_contract_v1/stream-events.schema.json",
    "gigachat_admission.py", "gigachat_runtime.py", "gigachat_transport.py",
    "model_registry.py", "ultra_budget_ledger.py", "test_web_alarm_colibri_bridge_transport.py",
    "test_web_alarm_ultra_chat_storage.py", "test_web_alarm_ultra_chat_turn_service.py",
    "test_web_alarm_ultra_chat_turn_http.py", "test_web_alarm_evm_ui.js",
    "test_web_alarm_ultra_chat_s5_recovery.py", "test_web_alarm_workspace_registry.py",
    "test_web_alarm_gigachat_live_control.py", "test_web_alarm_gigachat_transport.py",
    "test_web_alarm_gigachat_multimodel.py", "test_web_alarm_standard_live.py",
    "test_gigachat_admission.py", "test_web_alarm_launcher.py",
    "reports/CODEX-WUA-CHAT-S5-OFFLINE-FULL-CHAT-001/guard/sitecustomize.py",
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(file):
    data = file.read_bytes()
    lf = data.replace(b"\r\n", b"\n")
    return {"size_bytes": len(data), "sha256": sha(data), "sha256_lf": sha(lf),
            "computed_blob_sha1_lf": hashlib.sha1(f"blob {len(lf)}\0".encode() + lf).hexdigest()}


def sanitized(file):
    text = file.read_text(encoding="utf-8-sig")
    text = re.sub(r"(?i)C:\\+Users\\+REX", "%USERPROFILE%", text)
    if file.name == "real-standard.log":
        text = re.sub(r"'(?:request_id|target_id|instance_id)': '[^']+', ", "", text)
    return text.encode("utf-8")


def main():
    history_id = sys.argv[1] if len(sys.argv) > 1 else None
    attestation = []
    originals.mkdir(exist_ok=True)
    shipped = [p for p in report.glob("*.md")]
    shipped += [p for p in report.joinpath("evidence").iterdir()
                if p.suffix in {".json", ".log", ".py", ".js"}]
    if history_id:
        shipped.append(report / "task_record.json")
    for source in sorted(shipped):
        relative = source.relative_to(report)
        destination = transfer / relative
        destination.parent.mkdir(exist_ok=True, parents=True)
        if source.suffix == ".log":
            content = sanitized(source)
            if content != source.read_bytes():
                original = originals / source.name
                if not original.exists():
                    shutil.copy2(source, original)
                source.write_bytes(content)
            original = originals / source.name
            if original.exists():
                attestation.append({"path": relative.as_posix(), "original_sha256": sha(original.read_bytes())})
        shutil.copy2(source, destination)
    for relative in names:
        destination = transfer / "snapshot" / relative
        destination.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(repo / relative, destination)
    files = {path.relative_to(transfer).as_posix(): fingerprint(path)
             for path in sorted(transfer.rglob("*")) if path.is_file() and
             path.name not in {"manifest.json", "manifest.sha256"}}
    manifest = {
        "task_id": task, "author": "Codex 007", "status": "PARTIAL", "date": "2026-12-04",
        "history_id": history_id, "verifier": "PENDING",
        "basis_from_task_card": {
            "local_head": "UNKNOWN", "git_permissions": "no Git reads or writes",
            "studio_main": "871c3fe5dc0487c4fe8c6cd836233e2a060334aa",
            "coordination_gpt_748": "f21b2b1ee2d30350ca7d1d7733f6dda52c22f99a",
            "block_registry_blob": "e1e605030e52d30ea808e48356fa2f074d6a2d6f",
            "block_registry_path": "Документация/Блокировка.md",
            "block_registry_sha256": sha((repo / "Документация/Блокировка.md").read_bytes()),
        },
        "environment": {"os": "Windows", "python": "3.12.10", "node": "22.20.0",
                        "pytest": "9.1.1", "httpx": "0.28.1", "httpcore": "1.0.9", "jsonschema": "4.26.0",
                        "offline_guard": "loopback-only Python socket audit hook",
                        "independent_ci": "NOT RUN"},
        "source_fingerprints": {name: fingerprint(repo / name) for name in names},
        "dependency_fingerprints": {name: fingerprint(repo / name) for name in dependencies},
        "evidence_originals": attestation,
        "files": files,
        "real": {"cpu": "PASS", "cuda": "PASS", "cuda_events": 1896,
                 "browser_saved_history_scroll_and_reload": "PASS",
                 "cancellation_remote_terminal": "UNKNOWN",
                 "original_cancel_initiator": "UNKNOWN",
                 "native_gigachat_inference": "NOT RUN"},
    }
    data = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
    (report / "manifest.json").write_bytes(data)
    (transfer / "manifest.json").write_bytes(data)
    for folder in (report, transfer):
        (folder / "manifest.sha256").write_text(f"{sha(data)}  manifest.json\n", encoding="ascii")
    for relative, hashes in files.items():
        assert fingerprint(transfer / relative) == hashes
        local = report / relative
        if local.is_file():
            assert fingerprint(local) == hashes
    print(f"Manifest SHA256 {sha(data)}, {len(files)} verified files")


if __name__ == "__main__":
    main()
