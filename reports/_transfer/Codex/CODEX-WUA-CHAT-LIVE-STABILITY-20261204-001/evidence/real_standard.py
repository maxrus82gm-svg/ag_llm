"""Bounded owner-authorized REAL smoke through disposable STANDARD."""
import concurrent.futures
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from uuid import uuid4

import httpx

repo = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(repo))
from web_alarm.colibri_binding import BindingStore
from web_alarm.server import WebAlarmApi
from web_alarm.workspace_registry import default_storage_root


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in {"--owner-approved-standard-chat",
                                                "--owner-approved-metadata-recheck"}:
        return 2
    metadata_only = sys.argv[1] == "--owner-approved-metadata-recheck"
    sandbox = repo / "runtime" / "CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001" / ("REAL " + uuid4().hex)
    workspace = sandbox / "Чаты REAL"
    workspace.mkdir(parents=True)
    appdata = sandbox / "appdata"
    scoped = WebAlarmApi(appdata / "WebAlarmWorkspace", tk_state_path=None)
    binding = BindingStore(default_storage_root()).load()
    if not binding or not binding.auto_connect:
        say("NOT_RUN", "trusted Client binding unavailable")
        return 2
    BindingStore(scoped.storage_root).replace(binding, expected=None)
    ws = scoped.registry.register("Изолированные чаты REAL", workspace).workspace_id
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    headers = {"Origin": origin}
    env = {**os.environ, "LOCALAPPDATA": str(appdata), "APPDATA": str(appdata),
           "TMP": str(sandbox), "TEMP": str(sandbox), "WEB_ALARM_PORT": str(port)}
    with httpx.Client(base_url=origin, trust_env=False, timeout=360) as client:
        proc = subprocess.Popen([sys.executable, "-B", "-X", "utf8", "-m", "web_alarm.launcher",
                                 "--standard", "--no-browser"], cwd=repo, env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        write = None
        try:
            for _ in range(60):
                if proc.poll() is not None:
                    return 2
                try:
                    response = client.get("/ui/instance", headers=headers, timeout=.6)
                    if response.status_code == 200:
                        instance = response.json()
                        if (instance.get("profile") != "standard" or
                                Path(instance.get("storage", "")) != scoped.storage_root or
                                Path(instance.get("code_path", "")) != repo / "web_alarm"):
                            return 2
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(.25)
            else:
                return 2
            say("STANDARD_ISOLATED", "verified")

            def token(path, name):
                doc = client.get(path, headers=headers).json()[name]
                return {**headers, doc["header"]: doc["token"]}

            write = token("/ui/ultra-chat/write-capability", "ultra_chat_write")
            read = token("/ui/ultra-chat/capability", "ultra_chat")

            def post(path, body):
                return client.post(path, headers=write, json=body)

            def get(path):
                return client.get(path, headers=read)

            def result(response):
                value = response.json()
                if response.status_code >= 400:
                    say("REFUSED", response.status_code, value.get("error", {}).get("code"))
                return value

            def create(model, title):
                path = f"/ultra/chat/workspaces/{ws}/chats"
                cid = "chat_" + uuid4().hex
                created = result(post(path, {"chat_id": cid, "initialize_workspace": True}))
                base = path + "/" + cid
                assert created["chat"]["chat_id"] == cid
                renamed = result(post(base + "/title", {"title": title, "expected_title": created["chat"]["title"]}))
                assert renamed["chat"]["title"] == title
                assert result(post(base + "/model", {"model_ref": model}))["model_ref"] == model
                say("CREATE_RENAME_MODEL", "PASS")
                return base

            def run(base, model, text, *, other=None, cancel=False):
                data = {"model_ref": model, "text": text, "idempotency_key": uuid4().hex}
                started = time.monotonic()
                partial = False
                switched = False
                sequence = 0
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    pending = pool.submit(post, base + "/turns", data)
                    while not pending.done() and time.monotonic() - started < 180:
                        response = get(base + "/turns/by-key/" + data["idempotency_key"])
                        current = response.json()
                        if current.get("state") == "ATTEMPTING":
                            sequence = max(sequence, current.get("event_count") or 0)
                            if not partial and (current.get("partial_answer") or current.get("reasoning")):
                                partial = True
                                say("PARTIAL_BEFORE_TERMINAL", len(current.get("reasoning") or ""),
                                    len(current.get("partial_answer") or ""), "seconds", round(time.monotonic()-started, 2))
                                if other:
                                    assert get(other + "/messages").status_code == 200
                                    restored = result(get(base + "/turns/latest"))["turn"]
                                    assert restored["idempotency_key"] == data["idempotency_key"]
                                    assert restored.get("partial_answer") or restored.get("reasoning") or restored.get("answer")
                                    switched = True
                                    say("SWITCH_RETURN_API", restored["state"], "PASS")
                            if cancel and partial:
                                ack = result(post(base + "/turns/" + current["turn_id"] + "/cancel", {}))
                                detail = ack.get("cancel_ack") or {}
                                say("CANCEL_ACK", ack.get("state"), {key: detail.get(key) for key in
                                    ("state", "cancel_accepted", "stop_confirmed")})
                                break
                        time.sleep(.3)
                    response = pending.result()
                final = result(response)
                say("TERMINAL", response.status_code, final.get("state"), final.get("execution_mode"),
                    "diagnostic", final.get("diagnostic_code"), "events", final.get("event_count"),
                    "observed_during", sequence, "partial", partial, "switch", switched,
                    "ttft_ms", final.get("ttft_ms"), "elapsed_ms", final.get("elapsed_ms"),
                    "usage", final.get("usage"))
                history = result(get(base + "/messages"))
                assistants = [m for m in history["messages"] if m["role"] == "assistant"]
                say("REOPEN_HISTORY", history["history_state"], [m.get("metrics") for m in assistants])
                return final.get("state")

            capability = result(client.get("/ui/ultra-chat/capability", headers=headers))["turn_test"]
            say("ISOLATED_GIGACHAT", capability.get("provider_state"), capability.get("provider_reason"))
            ready = [m for m in capability["models"] if m.get("is_local") and m.get("availability") == "AVAILABLE"]
            outcomes = []
            for kind in ("CPU", "CUDA"):
                model = next((m for m in ready if m.get("execution_mode") == kind and
                              "qwen" in m["display_name"].lower()), None)
                if model is None:
                    say("NOT_RUN", kind, "Qwen unavailable")
                    continue
                model_id = model["model_id"]
                say("TARGET", kind, model["display_name"], model.get("manager_name"), model.get("slot_id"))
                base = create(model_id, "REAL " + kind)
                if kind == "CPU" or metadata_only:
                    outcomes.append(run(base, model_id, "Ответь одним словом: привет."))
                else:
                    other = create(model_id, "REAL второй чат")
                    prompt = ("Без вступления напечатай все целые числа от 1 до 500, каждое на новой строке. "
                              "Не пропускай числа, не сокращай запись и не используй многоточие.")
                    outcomes.append(run(base, model_id, prompt, other=other))
                    run(other, model_id, prompt, cancel=True)
            return 0 if outcomes and all(s == "SUCCEEDED" for s in outcomes) else 1
        finally:
            if write and proc.poll() is None:
                try:
                    say("SHUTDOWN", client.post("/ui/shutdown", headers=write,
                                               json={"confirmation": "SHUTDOWN WEB ALARM"}).status_code)
                except httpx.HTTPError:
                    say("SHUTDOWN_HTTP_UNCONFIRMED")
            if proc.poll() is None:
                try:
                    proc.wait(25)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(10)
            say("STANDARD_EXIT", proc.returncode)


def say(*fields):
    print(*fields, flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
