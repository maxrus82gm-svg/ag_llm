"""Prove source preservation, produce a unified patch without Git, and package evidence."""
from difflib import unified_diff
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
from zipfile import ZipFile

TASK = "CODEX-WUA-D7-READONLY-RECOVERY-20261130-001"
REPORT = Path(__file__).resolve().parent
PROJECT = REPORT.parents[1]
TRANSFER = PROJECT / "reports" / "_transfer" / "Codex" / TASK
ARENA = PROJECT / "_ultra_agent_test" / "CODEX_D7_RECOVERY_20261130"
INPUT = PROJECT / "_ultra_agent_test" / "CODEX_D7_INPUT_20261130"
ALLOWED = {
    "web_alarm/ordinary_provider.py", "web_alarm/turn_service.py", "web_alarm/ultra_chat.py",
    "test_rt002_s2_budget_policy.py",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_out(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def files(root):
    return {p.relative_to(root).as_posix(): p for p in root.rglob("*")
            if p.is_file() and not {"__pycache__", ".pytest_cache"}.intersection(p.parts)
            and p.suffix != ".pyc"}


def file_hashes(root):
    return {name: digest(path.read_bytes()) for name, path in files(root).items()}


def verified_archive(spec):
    n = spec["file"].split(".")[0]
    raw = (INPUT / spec["file"]).read_bytes()
    if len(raw) != spec["bytes"] or digest(raw) != spec["sha256"]:
        raise RuntimeError(f"archive #{n} changed")
    with ZipFile(INPUT / spec["file"]) as archive:
        inputs = {entry.filename: digest(archive.read(entry)) for entry in archive.infolist() if not entry.is_dir()}
    baseline = file_hashes(ARENA / ("baseline_" + n))
    if baseline != inputs:
        raise RuntimeError(f"extracted baseline #{n} diverged")
    return baseline


def replay(old, patch):
    """Independent hunk replay and context validation on the exact base."""
    cursor = 0
    output = []
    delta = patch[2:]
    for line in delta:
        if line.startswith("@@ "):
            match = re.match(r"@@ -(\d+)(?:,(\d+))? ", line)
            if not match:
                raise RuntimeError("invalid hunk header")
            start = int(match[1]) - (match[2] != "0")
            if start < cursor:
                raise RuntimeError("overlapping hunks")
            output.extend(old[cursor:start])
            cursor = start
        elif line[0] in " -":
            if cursor >= len(old) or old[cursor] != line[1:]:
                raise RuntimeError("patch context mismatch")
            if line[0] == " ":
                output.append(old[cursor])
            cursor += 1
        elif line[0] == "+":
            output.append(line[1:])
        else:
            raise RuntimeError("unrecognized patch line")
    return "".join(output + old[cursor:]).encode("utf-8")


def source_receipt():
    specs = json.loads((REPORT / "evidence/input.json").read_text(encoding="utf-8"))
    old, base = [verified_archive(spec) for spec in specs]
    candidate = file_hashes(ARENA / "candidate")
    if set(candidate) != set(base):
        raise RuntimeError(f"candidate path drift: {sorted(set(candidate) ^ set(base))}")
    modified = [name for name in sorted(base) if base[name] != candidate[name]]
    if set(modified) != ALLOWED:
        raise RuntimeError(f"write scope mismatch: {modified}")
    if base["test_web_alarm_ultra_chat.py"] != old["test_web_alarm_ultra_chat.py"]:
        raise RuntimeError("baseline D7 file mismatch")
    parts = []
    for name in modified:
        old_bytes = (ARENA / "baseline_714" / name).read_bytes()
        new_bytes = (ARENA / "candidate" / name).read_bytes()
        old_lines = old_bytes.decode("utf-8").splitlines(keepends=True)
        new_lines = new_bytes.decode("utf-8").splitlines(keepends=True)
        patch = list(unified_diff(old_lines, new_lines, "a/" + name, "b/" + name))
        if any(not line.endswith("\n") for line in patch) or replay(old_lines, patch) != new_bytes:
            raise RuntimeError(f"patch replay failure: {name}")
        parts += [f"diff --git a/{name} b/{name}\n", *patch]
    encoded = "".join(parts).encode("utf-8")
    (REPORT / "d7-readonly.patch").write_bytes(encoded)
    json_out(REPORT / "source_manifest.json", {
        "task_id": TASK, "inputs": specs, "snapshot_readback": "VERIFIED",
        "patch_sha256": digest(encoded), "patch_replay": "BYTE_EXACT",
        "changed_relative_to_714": modified,
        "changed_713_to_714": [name for name in sorted(old.keys() | base.keys()) if old.get(name) != base.get(name)],
        "files": [{"path": name, "sha256_713": old.get(name), "sha256_714": base.get(name),
                   "sha256_candidate": candidate.get(name)} for name in sorted(old.keys() | base.keys())],
    })
    print(f"INPUT_OK patch_replay=BYTE_EXACT changed={len(modified)}")


def package():
    sources = files(REPORT)
    sources.pop("manifest.json", None)
    TRANSFER.mkdir(parents=True, exist_ok=True)
    if set(files(TRANSFER)) - sources.keys() - {"manifest.json"}:
        raise RuntimeError("unexpected prior files in transfer task")
    entries = []
    signature = re.compile(rb"(?:ghp_[a-zA-Z0-9]{25,}|github_pat_[a-zA-Z0-9_]{25,}|Bearer [a-zA-Z0-9._-]{64,})")
    for name, path in sorted(sources.items()):
        raw = path.read_bytes()
        if signature.search(raw):
            raise RuntimeError(f"possible secret in {name}")
        target = TRANSFER / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        if target.read_bytes() != raw:
            raise RuntimeError(f"transfer readback mismatch in {name}")
        entries.append({"path": name, "bytes": len(raw), "sha256": digest(raw)})
    json_out(REPORT / "manifest.json", {"schema": "codex-transfer-manifest-v1", "task_id": TASK,
                                       "algorithm": "SHA-256", "files": entries})
    shutil.copyfile(REPORT / "manifest.json", TRANSFER / "manifest.json")
    print(f"TRANSFER_OK entries={len(entries)}")


if __name__ == "__main__":
    if "--source" in sys.argv:
        source_receipt()
    package()
