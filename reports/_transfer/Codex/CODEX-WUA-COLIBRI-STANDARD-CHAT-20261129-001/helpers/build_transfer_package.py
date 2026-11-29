"""Build one sanitized, non-overwriting GitHub transfer package for H48."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
TASK = "CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001"
HISTORY = "H-CODEX-000048"
SLOT = "Codex"
FINAL = ROOT / "reports" / "_transfer" / SLOT / TASK
STAGING = FINAL.parent / ("." + TASK + ".staging")

EXPECTED_LOGS = {
    "admission.log", "application.log", "cards.log", "connections.log",
    "core_bridge.log", "evm.log", "focused.log", "js.log",
    "launcher_smoke.log", "launcher.log", "producer.log", "root.log",
    "s1.log", "s2.log", "transport.log", "turn_http.log",
    "turn_service.log",
}

RECORDS = (
    "report.md", "tests.md", "evidence.json", "m1_10_checklist.md",
    "design_map.md", "finish_receipt.md", "finish_apply.json",
    "finish_dry_run.json", "task_record.json", "handoff_task.md",
    "manifest.json", "chat_amendment_01.md",
)

HELPERS = {
    ROOT / "_ultra_agent_test" / TASK / "test_m1_10_preflight.py":
        "helpers/test_m1_10_preflight.py",
    ROOT / "_ultra_agent_test" / "CODEX-WUA-WINDOWS-CI-ACL-REPAIR-001" / "offline_runner.py":
        "helpers/offline_runner.py",
    ROOT / "_ultra_agent_test" / "CODEX-WUA-WINDOWS-CI-ACL-REPAIR-001" / "launcher_smoke.py":
        "helpers/launcher_smoke.py",
    Path(__file__).resolve(): "helpers/build_transfer_package.py",
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def sanitize(text: str) -> tuple[str, int]:
    replacements = 0

    def sub(pattern: str, replacement: str, value: str, *, flags: int = 0) -> str:
        nonlocal replacements
        value, count = re.subn(pattern, replacement, value, flags=flags)
        replacements += count
        return value

    text = sub(r"M:\\+GitHub\\+ag_llm", "<WUA_WORKSPACE>", text, flags=re.I)
    text = sub(r"<WUA_WORKSPACE>", "<WUA_WORKSPACE>", text, flags=re.I)
    text = sub(r"M:\\+GitHub\\+local_LLM", "<COLIBRI_WORKSPACE>", text, flags=re.I)
    text = sub(r"<COLIBRI_WORKSPACE>", "<COLIBRI_WORKSPACE>", text, flags=re.I)
    text = sub(r"[A-Z]:\\+Users\\+[^\\/\s\"']+", "<USER_HOME>", text, flags=re.I)
    return text, replacements


def write_sanitized(source: Path, destination: Path, entries: list[dict]) -> None:
    raw = source.read_bytes()
    text = raw.decode("utf-8")
    clean, count = sanitize(text)
    payload = clean.replace("\r\n", "\n").encode("utf-8")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise RuntimeError(f"refusing overwrite: {destination}")
    destination.write_bytes(payload)
    entries.append({
        "path": destination.relative_to(STAGING).as_posix(),
        "bytes": len(payload),
        "sha256": digest(payload),
        "source_path": relative(source),
        "source_bytes": len(raw),
        "source_sha256": digest(raw),
        "sanitized": True,
        "replacement_count": count,
        "newline": "LF",
    })


def write_generated(destination: Path, text: str, entries: list[dict]) -> None:
    payload = text.replace("\r\n", "\n").encode("utf-8")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise RuntimeError(f"refusing overwrite: {destination}")
    destination.write_bytes(payload)
    entries.append({
        "path": destination.relative_to(STAGING).as_posix(),
        "bytes": len(payload),
        "sha256": digest(payload),
        "generated": True,
    })


def secret_scan(root: Path) -> list[str]:
    patterns = {
        "windows_user_path": re.compile(r"[A-Z]:[\\/]+Users[\\/]", re.I),
        "workspace_path": re.compile(r"M:[\\/]+GitHub", re.I),
        "github_token": re.compile(r"(?:ghp_|github_pat_)[A-Za-z0-9_]{12,}"),
        "generic_api_key": re.compile(r"(?:sk-|ya29\.)[A-Za-z0-9._-]{16,}"),
        "aws_key": re.compile(r"AKIA[0-9A-Z]{16}"),
        "bearer_value": re.compile(r"Bearer\s+[A-Za-z0-9._~-]{20,}", re.I),
        "email": re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I),
    }
    problems = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        text = path.read_text(encoding="utf-8")
        for name, pattern in patterns.items():
            if pattern.search(text):
                problems.append(f"{path.relative_to(root).as_posix()}:{name}")
    return problems


def main() -> None:
    if FINAL.exists():
        raise SystemExit(f"REFUSED: unreviewed/final package already exists: {FINAL}")
    if STAGING.exists():
        raise SystemExit(f"REFUSED: staging package already exists: {STAGING}")

    source_logs = ROOT / "reports" / "_local" / TASK
    actual_logs = {p.name for p in source_logs.glob("*.log") if p.is_file()}
    if actual_logs != EXPECTED_LOGS:
        raise SystemExit(f"REFUSED: log inventory mismatch: {sorted(actual_logs ^ EXPECTED_LOGS)}")

    record_root = ROOT / "reports" / TASK
    missing = [name for name in RECORDS if not (record_root / name).is_file()]
    missing += [relative(path) for path in HELPERS if not path.is_file()]
    if missing:
        raise SystemExit(f"REFUSED: missing sources: {missing}")

    entries: list[dict] = []
    STAGING.mkdir(parents=True)

    for name in sorted(EXPECTED_LOGS):
        write_sanitized(source_logs / name, STAGING / "logs" / name, entries)
    for name in RECORDS:
        target = "records/source_manifest.json" if name == "manifest.json" else f"records/{name}"
        write_sanitized(record_root / name, STAGING / target, entries)
    for source, target in HELPERS.items():
        write_sanitized(source, STAGING / target, entries)

    evidence = json.loads((record_root / "evidence.json").read_text(encoding="utf-8"))
    task_record = json.loads((record_root / "task_record.json").read_text(encoding="utf-8"))
    source_versions = {
        "schema": "wua.transfer.source-versions.v1",
        "task_id": TASK,
        "history_id": HISTORY,
        "execution_status": "PARTIAL / WAITING GATE",
        "history_status": task_record["status"],
        "history_review": task_record["review"],
        "declared_baselines": {
            "studio": "9ea44e937698379641fec8444fb4191bfc2530fa",
            "colibri": "cdc98cf9f507198beb14d62f7e97a60a69493017",
            "bridge_protocol": "1.0.0",
        },
        "identity_limit": "Declared Git revisions came from the assignment. Executor used no Git; local source identity is file SHA-256 only.",
        "task_record_sources": task_record["sources"],
        "source_hashes": evidence["source_hashes"],
        "isolated_test": evidence["isolated_test"],
    }
    source_versions_text, _ = sanitize(json.dumps(source_versions, ensure_ascii=False, indent=2) + "\n")
    write_generated(STAGING / "source_versions.json", source_versions_text, entries)

    package_md = f"""# Временный пакет доказательств {HISTORY}

**TASK ID:** `{TASK}`  
**Исполнитель:** Codex 007  
**Статус выполнения:** PARTIAL / WAITING GATE  
**Статус истории:** SUBMITTED / REVIEW PENDING, NOT VERIFIED  
**Назначение:** временная передача владельцем через GitHub для независимой проверки координатором WEB38.

## Выполнено

Завершён разрешённый offline-этап A: source review, синтетический M1-10 preflight, определение безопасного producer occupancy source, evidence checklist, design map и OFFLINE-регрессия. Production/Colibri/рабочие данные не изменялись; реальные HTTP/LLM/cloud и Git/GitHub исполнителем не вызывались.

## Проверки

- focused M1-10: 8 PASS, 11 subtests;
- selected Colibri producer tests: 5 PASS, 33 deselected;
- обязательные Python root tests: 169 PASS, 275 subtests;
- JavaScript: 134 PASS;
- S1 FULL: 69 PASS, gate PASS;
- S2 FULL: 73 PASS, gate PASS;
- isolated launcher: STANDARD PASS, TEST PASS, provider calls 0.

Фактические санитизированные логи находятся в `logs/`; команды и пояснения — `records/tests.md`; применённые временные tests/runners — `helpers/`.

## Проблемы и ограничения

- Bridge v1 `/health` и `/models` не доказывают `active=0`/`queued=0`.
- Producer occupancy доступен через существующий Client-authenticated Manager `GET /v1/snapshot`; это snapshot, не lease.
- Реальные HOME identity/ACL/read-grant/occupancy проверки и M1-11 не выполнялись без отдельного OWNER GO и принятия M1-10.
- Один агрегированный console session вернул вывод с задержкой; итоговый лог завершился 169 PASS, а каждый root test file повторён отдельно с PASS.

## Санитизация

Копии нормализованы в LF. Локальные workspace/home пути заменены на `<WUA_WORKSPACE>`, `<COLIBRI_WORKSPACE>` и `<USER_HOME>`. Manifest хранит SHA-256 и размер каждого локального оригинала и опубликованной копии. Секреты/credentials отсутствуют; provider variables в тестах очищались.

## Рекомендации и NEXT

1. Проверить полноту manifest и повторить разрешённые OFFLINE-тесты.
2. Получить точный OWNER GO и выполнить `records/m1_10_checklist.md` без расширения scope.
3. Только после явного `M1-10 ACCEPTED` назначить новую M1-11 TASK; первый LIVE request требует отдельного GO.
4. После завершения независимой проверки сохранить постоянный verdict/evidence и удалить **только** `reports/_transfer/{SLOT}/{TASK}/` из актуального дерева в том же итоговом коммите.

Этот каталог — транспорт, не постоянный архив. Постоянные H48 report/history и регрессионные тесты остаются в штатных местах проекта.
"""
    write_generated(STAGING / "package.md", package_md, entries)

    entries.sort(key=lambda item: item["path"])
    manifest = {
        "schema": "wua.transfer.manifest.v1",
        "task_id": TASK,
        "history_id": HISTORY,
        "slot": SLOT,
        "created_at": datetime.now(timezone(timedelta(hours=5))).isoformat(timespec="seconds"),
        "status": "READY_FOR_OWNER_PUBLICATION",
        "temporary": True,
        "overwrite_forbidden_until_reviewed": True,
        "cleanup_required_after_coordinator_review": True,
        "manifest_self_hash_excluded": True,
        "source_log_count": len(EXPECTED_LOGS),
        "files": entries,
    }
    (STAGING / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    problems = secret_scan(STAGING)
    if problems:
        raise SystemExit("REFUSED: transfer secret/path scan: " + ", ".join(problems))

    check = json.loads((STAGING / "manifest.json").read_text(encoding="utf-8"))
    for item in check["files"]:
        payload = (STAGING / item["path"]).read_bytes()
        if len(payload) != item["bytes"] or digest(payload) != item["sha256"]:
            raise SystemExit(f"REFUSED: manifest mismatch: {item['path']}")

    for name in ("evidence.json", "finish_apply.json", "finish_dry_run.json", "task_record.json"):
        json.loads((STAGING / "records" / name).read_text(encoding="utf-8"))
    json.loads((STAGING / "source_versions.json").read_text(encoding="utf-8"))

    FINAL.parent.mkdir(parents=True, exist_ok=True)
    STAGING.rename(FINAL)
    print(json.dumps({
        "result": "TRANSFER_PACKAGE_READY",
        "path": relative(FINAL),
        "task_id": TASK,
        "history_id": HISTORY,
        "files": len(entries) + 1,
        "logs": len(EXPECTED_LOGS),
        "bytes_without_manifest": sum(item["bytes"] for item in entries),
        "manifest_sha256": digest((FINAL / "manifest.json").read_bytes()),
        "secret_scan": "PASS",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
