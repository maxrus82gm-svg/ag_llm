"""Run the task's bounded OFFLINE regression and preserve verbatim logs."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import time


TASK_ID = "CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001"
REPO = Path(__file__).resolve().parents[2]
REPORT = Path(__file__).resolve().parent
EVIDENCE = REPORT / "evidence"
RUNTIME = REPO / "_ultra_agent_test" / TASK_ID / "runtime"
SITE = REPORT / "offline_sitecustomize"

PYTHON_SELECTORS = (
    "test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests",
    "test_web_alarm_colibri_standard_wiring.StandardWiringTests",
    "test_web_alarm_ultra_connections",
    "test_web_alarm_model_cards",
    "test_web_alarm_ordinary_application",
    "test_web_alarm_agent_chat.AgentChatTests",
)


def clean_environment() -> dict[str, str]:
    env = dict(os.environ)
    for key in tuple(env):
        upper = key.upper()
        if upper.startswith("GIGACHAT_") or upper in {
            "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY"
        }:
            env.pop(key, None)
    runtime = str(RUNTIME)
    env.update(
        {
            "TEMP": runtime,
            "TMP": runtime,
            "TMPDIR": runtime,
            "APPDATA": runtime,
            "LOCALAPPDATA": runtime,
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONPATH": os.pathsep.join((str(SITE), str(REPO))),
        }
    )
    return env


def run_case(name: str, command: list[str], env: dict[str, str]) -> dict[str, object]:
    started = time.monotonic()
    completed = subprocess.run(
        command,
        cwd=REPO,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    duration = round(time.monotonic() - started, 3)
    log_path = EVIDENCE / f"{name}.log"
    log_path.write_text(completed.stdout, encoding="utf-8", newline="\n")
    return {
        "name": name,
        "command": command,
        "exit_code": completed.returncode,
        "duration_seconds": duration,
        "log": str(log_path.relative_to(REPO)).replace("\\", "/"),
    }


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    env = clean_environment()
    python_cmd = [
        sys.executable, "-B", "-X", "utf8", "-m", "unittest", "-v",
        *PYTHON_SELECTORS,
    ]
    node_cmd = ["node", "--test", "test_web_alarm_evm_ui.js"]
    results = [
        run_case("offline_python_selected", python_cmd, env),
        run_case("offline_node_evm_ui", node_cmd, env),
    ]
    payload = {
        "task_id": TASK_ID,
        "mode": "OFFLINE",
        "network_guard": "non-loopback denied for Python process tree",
        "runtime_root": str(RUNTIME.relative_to(REPO)).replace("\\", "/"),
        "results": results,
        "all_passed": all(item["exit_code"] == 0 for item in results),
    }
    (EVIDENCE / "selected_test_results.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for item in results:
        print(
            f"{item['name']}: exit={item['exit_code']} "
            f"duration={item['duration_seconds']}s log={item['log']}"
        )
    return 0 if payload["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
