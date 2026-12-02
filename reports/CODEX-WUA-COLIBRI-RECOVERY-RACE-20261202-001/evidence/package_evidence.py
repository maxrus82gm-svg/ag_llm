"""Package bounded, non-secret task evidence with raw-byte SHA256; no Git."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import textwrap


TASK = "CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001"
REPORT = Path(__file__).resolve().parent.parent
REPO = REPORT.parents[1]
TRANSFER = REPO / "reports" / "_transfer" / "Codex" / TASK
CHANGED = (
    "web_alarm/colibri_binding.py",
    "test_web_alarm_colibri_bridge_transport.py",
    "Документация/36.4_Реестр тестов.md",
)
DEPENDENCIES = (
    "web_alarm/colibri_bridge_transport.py",
    "web_alarm/ultra_connections.py",
    "web_alarm/ordinary_provider.py",
    "web_alarm/store_lock.py",
    "web_alarm/launcher.py",
    "test_web_alarm_colibri_standard_wiring.py",
    "test_web_alarm_launcher.py",
    "test_web_alarm_evm_ui.js",
    "test_web_alarm_ultra_chat_ui.js",
    "Start_WebAlarm_Standard.cmd",
    "Start_WebAlarm_Test.cmd",
    "web_alarm/launch_test_config.json",
)
REFERENCES = (
    "reports/CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001/review_web43.md",
    ".github/workflows/gpt-web43-h59-independent.yml",
    "reports/_transfer/Codex/CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001/snapshot/web_alarm/colibri_binding.py",
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def item(path, name):
    return {"path": name, "bytes": path.stat().st_size, "sha256": sha(path)}


def copy_checked(path, destination, name):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, destination)
    entry = item(path, name)
    if item(destination, name) != entry:
        raise SystemExit("transfer mismatch: " + name)
    return entry


def main():
    workflow = (REPO / REFERENCES[1]).read_text(encoding="utf-8")
    match = re.search(r"(?ms)^          @'\n(.*?)^          '@ \| Set-Content -Encoding utf8 _web43_h59_probe.py", workflow)
    if not match or (REPORT / "evidence" / "web43_original_probe.py").read_text(encoding="utf-8") != textwrap.dedent(match.group(1)):
        raise SystemExit("WEB43 original probe differs from the local pinned workflow text")
    TRANSFER.mkdir(parents=True, exist_ok=True)
    files = []
    for path in sorted(REPORT.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            relative = path.relative_to(REPORT).as_posix()
            files.append(copy_checked(path, TRANSFER / relative, relative))
    groups = {}
    for group, names in (("changed_files", CHANGED), ("dependency_files", DEPENDENCIES),
                         ("reference_files", REFERENCES)):
        entries = []
        for name in names:
            path = REPO / name
            destination = TRANSFER / "snapshot" / name
            entry = copy_checked(path, destination, name)
            entry["transfer_path"] = (Path("snapshot") / name).as_posix()
            entries.append(entry)
        groups[group] = entries
    manifest = {
        "schema": "codex-transfer-manifest-v1",
        "task_id": TASK,
        "status": "IMPLEMENTED / AUTHOR OFFLINE PASS / REVIEW PENDING / LIVE HOLD",
        "algorithm": "SHA-256",
        "assigned_base": "Studio main abda2e1b6c20b7e4a33507a503b079c808bbc040 (task card/WEB43, local Git not read)",
        "provenance": "Local raw bytes only; not Git blob or independent acceptance",
        "files": files,
        **groups,
    }
    payload = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    (REPORT / "manifest.json").write_bytes(payload)
    (TRANSFER / "manifest.json").write_bytes(payload)
    print(f"FILES={len(files)} CHANGED={len(CHANGED)} DEPENDENCIES={len(DEPENDENCIES)} REFERENCES={len(REFERENCES)}")


if __name__ == "__main__":
    main()
