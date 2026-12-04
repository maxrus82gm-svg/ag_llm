"""Hash public task evidence and copy its bounded source snapshot to _transfer."""
import hashlib
import json
from pathlib import Path
import shutil


REPORT = Path(__file__).resolve().parents[1]
REPO = REPORT.parents[1]
TASK = REPORT.name
TRANSFER = REPO / "reports" / "_transfer" / "Codex" / TASK
CHANGED = (
    "web_alarm/ordinary_provider.py", "web_alarm/colibri_bridge_transport.py",
    "web_alarm/cloudru_transport.py", "web_alarm/ordinary_chat_bridge.py", "web_alarm/turn_service.py",
    "web_alarm/server.py", "web_alarm/ui.py", "test_web_alarm_colibri_standard_wiring.py",
    "test_web_alarm_ordinary_application.py", "test_web_alarm_ultra_chat_ui.js", "test_web_alarm_evm_ui.js",
)
DEPENDENCIES = (
    "test_web_alarm_colibri_bridge_transport.py", "test_web_alarm_ordinary_admission.py",
    "test_web_alarm_ultra_chat_turn_service.py", "test_web_alarm_external_api.py",
    "test_web_alarm_launcher.py", "test_web_alarm_ultra_chat_s5.py",
    "web_alarm/colibri_contract_v1/openapi.yaml", "web_alarm/colibri_binding.py",
    "web_alarm/colibri_turn.py", "web_alarm/ultra_connections.py", "web_alarm/ultra_chat.py",
    "web_alarm/model_cards.py", "web_alarm/standard_live.py", "web_alarm/external_api_secrets.py",
    "web_alarm/launcher.py", "web_alarm/launch_test_config.json", "gigachat_runtime.py",
    "ordinary_chat_service.py", "model_registry.py", "context_storage.py", "run_store.py",
    "ultra_budget_ledger.py", "Start_WebAlarm_Standard.cmd", "Start_WebAlarm_Test.cmd",
)


def receipt(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def copy_checked(source, dest, name):
    facts = receipt(source)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)
    if receipt(dest) != facts:
        raise SystemExit(f"Transfer mismatch for {name}")
    return {"path": name, **facts}


def main():
    files = []
    for path in sorted(REPORT.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            name = path.relative_to(REPORT).as_posix()
            files.append(copy_checked(path, TRANSFER / name, name))
    changed = []
    for name in CHANGED:
        transfer_path = (Path("snapshot") / name).as_posix()
        entry = copy_checked(REPO / name, TRANSFER / transfer_path, name)
        changed.append({**entry, "transfer_path": transfer_path})
    manifest = {
        "schema": "codex-transfer-manifest-v1",
        "task_id": TASK,
        "status": "PARTIAL / AUTHOR OFFLINE PASS / LOCAL REAL PASS / CLOUDRU REAL RESPONSE ID BLOCKED",
        "algorithm": "SHA-256",
        "studio_source_pin_from_task": "67c4eb4195b14076dd2121a43f1b9379fb8e7177",
        "task_preparation_pin_from_card": "a3565a369c6baaecfa48eb9f70986ca894f28916",
        "provenance": "Local raw-byte receipts. Exact repository blobs and candidate commit not independently attested.",
        "files": files,
        "changed_files": changed,
        "dependency_files": [{"path": name, **receipt(REPO / name)} for name in DEPENDENCIES],
    }
    data = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (REPORT / "manifest.json").write_bytes(data)
    (TRANSFER / "manifest.json").write_bytes(data)
    print(f"EVIDENCE={len(files)} CHANGED={len(changed)} DEPENDENCIES={len(DEPENDENCIES)}")


if __name__ == "__main__":
    main()
