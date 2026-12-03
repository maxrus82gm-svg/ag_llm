"""Package task evidence with local raw-byte SHA256; no Git operations."""
import hashlib
import json
from pathlib import Path
import shutil
import textwrap


TASK = "CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001"
REPORT = Path(__file__).resolve().parent.parent
REPO = REPORT.parents[1]
TRANSFER = REPO / "reports" / "_transfer" / "Codex" / TASK
CHANGED = ("web_alarm/colibri_binding.py", "test_web_alarm_colibri_bridge_transport.py")
DEPENDENCIES = (
    "web_alarm/colibri_bridge_transport.py",
    "web_alarm/ultra_connections.py",
    "web_alarm/store_lock.py",
    "test_web_alarm_colibri_standard_wiring.py",
    "test_web_alarm_launcher.py",
    "Start_WebAlarm_Standard.cmd",
    "Start_WebAlarm_Test.cmd",
    "web_alarm/launch_test_config.json",
)
REFERENCES = (".github/workflows/gpt-web43-h60-independent.yml",)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_checked(path, destination, name):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, destination)
    entry = {"path": name, "bytes": path.stat().st_size, "sha256": sha(path)}
    if destination.stat().st_size != entry["bytes"] or sha(destination) != entry["sha256"]:
        raise SystemExit("transfer mismatch: " + name)
    return entry


def main():
    workflow = (REPO / REFERENCES[0]).read_text(encoding="utf-8")
    try:
        body = workflow.rsplit("          @'\n", 1)[1].split(
            "\n          '@ | Set-Content -Encoding utf8 _web43_h60_probe.py", 1)[0]
    except IndexError:
        raise SystemExit("H60 workflow oracle missing") from None
    extracted = (REPORT / "evidence" / "web43_h60_original_probe.py").read_text(encoding="utf-8")
    if extracted != textwrap.dedent(body):
        raise SystemExit("extracted H60 oracle differs from local workflow")
    TRANSFER.mkdir(parents=True, exist_ok=True)
    files = []
    for path in sorted(REPORT.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            name = path.relative_to(REPORT).as_posix()
            files.append(copy_checked(path, TRANSFER / name, name))
    groups = {}
    for group, names in (("changed_files", CHANGED), ("dependency_files", DEPENDENCIES),
                         ("reference_files", REFERENCES)):
        entries = []
        for name in names:
            entry = copy_checked(REPO / name, TRANSFER / "snapshot" / name, name)
            entry["transfer_path"] = (Path("snapshot") / name).as_posix()
            entries.append(entry)
        groups[group] = entries
    manifest = {
        "schema": "codex-transfer-manifest-v1",
        "task_id": TASK,
        "status": "IMPLEMENTED / AUTHOR OFFLINE PASS / REVIEW PENDING / LIVE HOLD",
        "algorithm": "SHA-256",
        "assigned_base": "H60 021254e9ac190ff6eae87790df969876241a5be7 (task card, local Git not read)",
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
