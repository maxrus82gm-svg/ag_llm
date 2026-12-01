"""Copy the addressed author package and record raw-byte SHA256 identities."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


TASK = "CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001"
BASE = "38d952f6e99bade7540bec6ddd1777926fb1a9aa"
HERE = Path(__file__).resolve().parent
REPORT = HERE.parent
REPO = REPORT.parents[1]
TRANSFER = REPO / "reports" / "_transfer" / "Codex" / TASK
SOURCES = (
    "web_alarm/ultra_connections.py",
    "web_alarm/model_cards.py",
    "web_alarm/ordinary_provider.py",
    "web_alarm/ui.py",
    "test_web_alarm_ordinary_application.py",
    "test_web_alarm_external_api.py",
    "test_web_alarm_evm_ui.js",
    "Документация/36.4_Реестр тестов.md",
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(path, label):
    return {"path": label, "bytes": path.stat().st_size, "sha256": sha(path)}


def git(*args):
    return subprocess.check_output(("git", *args), cwd=REPO, text=True).strip()


def main():
    if git("rev-parse", "HEAD") != BASE:
        raise SystemExit("source baseline changed")
    TRANSFER.mkdir(parents=True, exist_ok=True)
    files = []
    for path in sorted(REPORT.rglob("*")):
        if not path.is_file() or path.name == "manifest.json":
            continue
        relative = path.relative_to(REPORT)
        destination = TRANSFER / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        item = record(path, relative.as_posix())
        if sha(destination) != item["sha256"]:
            raise SystemExit("transfer mismatch: " + item["path"])
        files.append(item)
    sources = []
    for name in SOURCES:
        path = REPO / name
        destination = TRANSFER / "snapshot" / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        item = record(path, name)
        item["base_git_blob"] = git("rev-parse", f"{BASE}:{name}")
        item["candidate_git_blob"] = git("hash-object", name)
        item["transfer_path"] = (Path("snapshot") / name).as_posix()
        if sha(destination) != item["sha256"]:
            raise SystemExit("transfer mismatch: " + name)
        sources.append(item)
    manifest = {
        "schema": "codex-transfer-manifest-v1",
        "task_id": TASK,
        "status": "IMPLEMENTED / AUTHOR OFFLINE PASS / REVIEW PENDING / LIVE HOLD",
        "algorithm": "SHA-256",
        "base_commit": BASE,
        "provenance": "Local author evidence; no independent acceptance or LIVE run",
        "files": files,
        "source_files": sources,
    }
    payload = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    (REPORT / "manifest.json").write_bytes(payload)
    (TRANSFER / "manifest.json").write_bytes(payload)
    print(f"FILES={len(files)} SOURCES={len(sources)} TRANSFER={TRANSFER}")


if __name__ == "__main__":
    main()
