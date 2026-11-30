"""Build the review patch, checked source inventory, and transfer manifest."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

TASK = "CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001"
REPORT = Path(__file__).resolve().parent
PROJECT = REPORT.parents[1]
TRANSFER = PROJECT / "reports" / "_transfer" / "Codex" / TASK
ARENA = PROJECT / "_ultra_agent_test" / "CODEX_EXTERNAL_API_REVIEW_20261130"
ALLOWED = (
    "test_rt002_s2_budget_policy.py",
    "test_web_alarm_evm_ui.js",
    "web_alarm/external_api_secrets.py",
    "web_alarm/model_cards.py",
    "web_alarm/server.py",
    "web_alarm/ui.py",
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_out(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def paths(root):
    return {path.relative_to(root).as_posix(): path for path in root.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"}


def source_manifest_and_patch():
    original = paths(ARENA / "candidate")
    fixed = paths(ARENA / "fixed")
    hashes = []
    changes = []
    for name in sorted(set(original) | set(fixed)):
        file_before = original.get(name)
        file_after = fixed.get(name)
        before = digest(file_before.read_bytes()) if file_before else None
        after = digest(file_after.read_bytes()) if file_after else None
        if before != after:
            if file_before is None and name in {"Start_WebAlarm.bat", "Start_WebAlarm_Standard.cmd",
                                                 "Start_WebAlarm_Test.cmd"}:
                pass  # exact tracked CI fixture restored to staged source copy
            elif name in ALLOWED:
                changes.append(name)
            else:
                raise RuntimeError(f"unexpected file change: {name}")
        hashes.append({"path": name, "before_sha256": before, "reviewed_sha256": after})
    patch = []
    for name in changes:
        result = subprocess.run(["git", "--no-optional-locks", "diff", "--no-index", "--no-ext-diff", "--text",
                                 "--", f"candidate/{name}", f"fixed/{name}"], cwd=ARENA, capture_output=True)
        if result.returncode != 1:
            raise RuntimeError(f"cannot build patch: {name}")
        for line in result.stdout.splitlines(keepends=True):
            if line.startswith((b"diff --git ", b"--- ", b"+++ ")):
                line = line.replace(b"a/candidate/", b"a/").replace(b"b/fixed/", b"b/")
            patch.append(line)
    artifact = REPORT / "codex-review.patch"
    artifact.write_bytes(b"".join(patch))
    subprocess.run(["git", "--no-optional-locks", "apply", "--check", str(artifact)],
                   cwd=ARENA / "candidate", check=True)
    json_out(REPORT / "source_manifest.json", {
        "task_id": TASK,
        "candidate": "33244ba6a2322c8094d7a690777a8c5793b4a1b2 + staged overlay",
        "changed": changes, "patch_sha256": digest(artifact.read_bytes()), "files": hashes,
    })


def transfer():
    source = paths(REPORT)
    source.pop("manifest.json", None)
    TRANSFER.mkdir(parents=True, exist_ok=True)
    extra = set(paths(TRANSFER)) - set(source) - {"manifest.json"}
    if extra:
        raise RuntimeError(f"unexpected previous transfer artifacts: {sorted(extra)}")
    entries = []
    for name, path in sorted(source.items()):
        raw = path.read_bytes()
        target = TRANSFER / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        if digest(target.read_bytes()) != digest(raw):
            raise RuntimeError(f"copy hash mismatch: {name}")
        entries.append({"path": name, "bytes": len(raw), "sha256": digest(raw)})
    json_out(REPORT / "manifest.json", {"schema": "codex-transfer-manifest-v1", "algorithm": "SHA-256",
                                       "task_id": TASK, "files": entries})
    shutil.copyfile(REPORT / "manifest.json", TRANSFER / "manifest.json")
    print(f"MANIFEST_OK files={len(entries)}")


if __name__ == "__main__":
    if "--source" in sys.argv:
        source_manifest_and_patch()
    transfer()
