"""Assemble permanent and temporary evidence packages with SHA-256 manifests."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil


TASK_ID = "CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002"
ROOT = Path(__file__).resolve().parents[2]
TASK_DIR = Path(__file__).resolve().parent
REPORT = ROOT / "reports" / TASK_ID
LOCAL = ROOT / "reports" / "_local" / TASK_ID
TRANSFER = ROOT / "reports" / "_transfer" / "Codex" / TASK_ID


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def copy(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(source.name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def manifest(root: Path, destination: Path) -> None:
    rows = []
    for path in sorted(root.rglob("*"), key=lambda item: item.as_posix()):
        if path.is_file() and path != destination:
            rows.append({
                "path": path.relative_to(root).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
            })
    destination.write_text(json.dumps({
        "schema": "codex.transfer.manifest.v1",
        "task_id": TASK_ID,
        "algorithm": "SHA-256",
        "files": rows,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    report_files = ("report.md", "tests.md", "commands.md", "evidence.json")
    completion_files = (
        "handoff_task.md",
        "task_record.json",
        "finish_receipt.md",
        "finish_readback.json",
    )
    logs = (
        "home_probe_offline-check.json",
        "home_probe_before.json",
        "home_probe_after.json",
        "pytest_focused.xml",
        "pytest_evm_unified.xml",
        "node_evm_junit.xml",
    )
    scripts = ("home_readonly_probe.py", "offline_runner.py", "package_evidence.py")

    (REPORT / "evidence").mkdir(parents=True, exist_ok=True)
    TRANSFER.mkdir(parents=True, exist_ok=True)
    for name in report_files:
        copy(REPORT / name, TRANSFER / name)
    for name in completion_files:
        copy(REPORT / name, TRANSFER / "finish" / name)
    for name in logs:
        copy(LOCAL / name, REPORT / "evidence" / name)
        copy(LOCAL / name, TRANSFER / "logs" / name)
    for name in scripts:
        copy(TASK_DIR / name, TRANSFER / "diagnostics" / name)

    manifest(REPORT, REPORT / "manifest.json")
    manifest(TRANSFER, TRANSFER / "manifest.json")
    print(json.dumps({
        "task_id": TASK_ID,
        "report_manifest_files": len(json.loads((REPORT / "manifest.json").read_text(encoding="utf-8"))["files"]),
        "transfer_manifest_files": len(json.loads((TRANSFER / "manifest.json").read_text(encoding="utf-8"))["files"]),
        "status": "PACKAGED",
    }, separators=(",", ":")))


if __name__ == "__main__":
    main()
