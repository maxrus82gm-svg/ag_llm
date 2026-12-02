"""Package addressed task files with raw-byte SHA256; no Git operations."""
import hashlib
import json
from pathlib import Path
import shutil


TASK = "CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001"
REPORT = Path(__file__).resolve().parent.parent
REPO = REPORT.parents[1]
TRANSFER = REPO / "reports" / "_transfer" / "Codex" / TASK
SOURCES = (
    "web_alarm/colibri_binding.py",
    "web_alarm/colibri_bridge_transport.py",
    "web_alarm/ultra_connections.py",
    "web_alarm/ordinary_provider.py",
    "web_alarm/server.py",
    "web_alarm/ui.py",
    "test_web_alarm_colibri_bridge_transport.py",
    "test_web_alarm_colibri_standard_wiring.py",
    "test_web_alarm_evm_ui.js",
    "Документация/36.4_Реестр тестов.md",
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def item(path, name):
    return {"path": name, "bytes": path.stat().st_size, "sha256": sha(path)}


def main():
    TRANSFER.mkdir(parents=True, exist_ok=True)
    files = []
    for path in sorted(REPORT.rglob("*")):
        if not path.is_file() or path.name == "manifest.json":
            continue
        relative = path.relative_to(REPORT)
        destination = TRANSFER / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        entry = item(path, relative.as_posix())
        if sha(destination) != entry["sha256"]:
            raise SystemExit("transfer mismatch: " + entry["path"])
        files.append(entry)
    sources = []
    for name in SOURCES:
        path = REPO / name
        destination = TRANSFER / "snapshot" / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        entry = item(path, name)
        entry["transfer_path"] = (Path("snapshot") / name).as_posix()
        if sha(destination) != entry["sha256"]:
            raise SystemExit("transfer mismatch: " + name)
        sources.append(entry)
    manifest = {
        "schema": "codex-transfer-manifest-v1",
        "task_id": TASK,
        "status": "IMPLEMENTED / AUTHOR OFFLINE PASS / REVIEW PENDING / LIVE HOLD",
        "algorithm": "SHA-256",
        "assigned_base": "Studio #728 3e2976f2b8e7a08f2b4d5f02203cb45784daba8d",
        "provenance": "Local raw bytes only; no Git blob, independent acceptance or LIVE claim",
        "files": files,
        "source_files": sources,
    }
    payload = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    (REPORT / "manifest.json").write_bytes(payload)
    (TRANSFER / "manifest.json").write_bytes(payload)
    print(f"FILES={len(files)} SOURCES={len(sources)} TRANSFER={TRANSFER}")


if __name__ == "__main__":
    main()
