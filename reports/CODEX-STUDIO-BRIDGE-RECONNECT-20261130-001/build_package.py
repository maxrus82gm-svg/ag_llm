"""Build hashes and the temporary review package for this task only."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil


TASK_ID = "CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001"
REPO = Path(__file__).resolve().parents[2]
REPORT = Path(__file__).resolve().parent
TRANSFER = REPO / "reports" / "_transfer" / "Codex" / TASK_ID
CLIENT = Path(r"M:\GitHub\local_LLM\Client_Ultra_LLM")

STUDIO_SOURCES = (
    "web_alarm/colibri_binding.py",
    "web_alarm/ultra_connections.py",
    "web_alarm/ordinary_provider.py",
    "web_alarm/server.py",
    "web_alarm/ui.py",
    "web_alarm/colibri_bridge_transport.py",
    "test_web_alarm_colibri_bridge_transport.py",
    "test_web_alarm_colibri_standard_wiring.py",
    "test_web_alarm_ultra_connections.py",
    "test_web_alarm_model_cards.py",
    "test_web_alarm_ordinary_application.py",
    "test_web_alarm_agent_chat.py",
    "test_web_alarm_evm_ui.js",
    "Документация/05_Реестр задач.md",
    "Документация/08_Старт.md",
    "Документация/18_Регламент сопровождения документации.md",
    "Документация/34_TACTICAL_CONTEXT.md",
    "Документация/36_Единая архитектура тестирования.md",
    "Документация/36.1_Обязательный регламент тестирования для LLM.md",
    "Документация/36.4_Реестр тестов.md",
    "Документация/40_Оперативная координация направлений.md",
)
CLIENT_SOURCES = ("bridge_runtime.py", "web_client.py")
EXCLUDE_NAMES = {"manifest.json"}
EXCLUDE_PARTS = {"__pycache__"}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def file_entry(path: Path, relative: str, *, source_root: str | None = None) -> dict[str, object]:
    item: dict[str, object] = {
        "path": relative.replace("\\", "/"),
        "bytes": path.stat().st_size,
        "sha256": digest(path),
    }
    if source_root is not None:
        item["source_root"] = source_root
    return item


def report_files() -> list[Path]:
    return sorted(
        path for path in REPORT.rglob("*")
        if path.is_file()
        and path.name not in EXCLUDE_NAMES
        and not any(part in EXCLUDE_PARTS for part in path.relative_to(REPORT).parts)
        and path.suffix != ".pyc"
    )


def write_source_manifest() -> None:
    files: list[dict[str, object]] = []
    for relative in STUDIO_SOURCES:
        path = REPO / relative
        files.append(file_entry(path, relative, source_root="Studio source 05496e32"))
    for relative in CLIENT_SOURCES:
        path = CLIENT / relative
        files.append(file_entry(path, f"Client_Ultra_LLM/{relative}", source_root="Client disk source; loaded bytes not attested"))
    payload = {
        "schema": "codex-source-manifest-v1",
        "task_id": TASK_ID,
        "assignment_source": "05496e32c5f18c80290240f080cddb6363f8cf1d",
        "assignment_card_sha256": "4a369ee1530ea4a8050628e11b3bde92dedadf05997d2c2087ece1123e43aaec",
        "local_plan_sha256": "5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948",
        "algorithm": "SHA-256",
        "files": files,
    }
    (REPORT / "source_manifest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def check_publishable(files: list[Path]) -> None:
    forbidden = (b"-----BEGIN PRIVATE KEY-----", b"ghp_", b"github_pat_", b"sk-proj-")
    for path in files:
        # This source file necessarily contains the literal scanner signatures.
        if path.name == "build_package.py":
            continue
        raw = path.read_bytes()
        if any(marker in raw for marker in forbidden):
            raise RuntimeError(f"possible secret marker in {path.relative_to(REPORT)}")


def copy_and_manifest() -> dict[str, object]:
    files = report_files()
    check_publishable(files)
    TRANSFER.mkdir(parents=True, exist_ok=True)
    for source in files:
        relative = source.relative_to(REPORT)
        target = TRANSFER / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    report_relative = {path.relative_to(REPORT).as_posix() for path in files}
    transfer_relative = {
        path.relative_to(TRANSFER).as_posix()
        for path in TRANSFER.rglob("*")
        if path.is_file() and path.name not in EXCLUDE_NAMES
    }
    unexpected = sorted(transfer_relative - report_relative)
    if unexpected:
        raise RuntimeError(f"unexpected stale transfer files: {unexpected}")
    entries = [
        file_entry(TRANSFER / relative, relative)
        for relative in sorted(report_relative)
    ]
    payload = {
        "schema": "codex-transfer-manifest-v1",
        "task_id": TASK_ID,
        "status": "AUTHOR_PASS_PRODUCT_RECOVERY_FAIL",
        "independent_status": "NOT_VERIFIED",
        "algorithm": "SHA-256",
        "files": entries,
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    (REPORT / "manifest.json").write_text(encoded, encoding="utf-8")
    (TRANSFER / "manifest.json").write_text(encoded, encoding="utf-8")
    return payload


def main() -> int:
    write_source_manifest()
    payload = copy_and_manifest()
    print(f"PACKAGE_OK files={len(payload['files'])} transfer={TRANSFER}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
