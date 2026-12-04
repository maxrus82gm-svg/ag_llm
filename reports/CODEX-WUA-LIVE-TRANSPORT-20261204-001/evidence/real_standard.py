"""Owner-authorized bounded REAL smoke. Prints only status and accounting facts."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from uuid import uuid4

import httpx
from concurrent.futures import ThreadPoolExecutor

repo = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(repo))
import json
from model_registry import CLOUDRU_MODEL_ID
from web_alarm.colibri_binding import BindingStore
from web_alarm.server import WebAlarmApi
from web_alarm.workspace_registry import default_storage_root


def main():
    modes = {"--owner-approved-real-smoke":"real", "--owner-approved-catalog-and-cancel":"real-final",
             "--owner-approved-final-recheck":"real-recheck", "--owner-approved-cloud-diagnostic":"real-cloud-diagnostic"}
    if len(sys.argv) != 2 or sys.argv[1] not in modes:
        raise SystemExit("Explicit REAL smoke switch required")
    stage = modes[sys.argv[1]]
    sandbox = (repo / "runtime" / "CODEX-WUA-LIVE-TRANSPORT-20261204-001" / stage).resolve()
    if sandbox.parent != (repo / "runtime" / "CODEX-WUA-LIVE-TRANSPORT-20261204-001").resolve():
        raise SystemExit("Unexpected REAL sandbox")
    sandbox.mkdir()
    real_root = default_storage_root()
    real = WebAlarmApi(real_root, tk_state_path=None)
    binding = BindingStore(real_root).load()
    profile = real.model_cards.external_api()["connection"]
    pin = real.model_cards.external_pin()
    key = real.model_cards.external_fixture_key(pin)
    appdata = sandbox / "appdata"
    temporary = sandbox / "temp"
    temporary.mkdir()
    scoped = WebAlarmApi(appdata / "WebAlarmWorkspace", tk_state_path=None)
    if binding and binding.auto_connect:
        BindingStore(scoped.storage_root).replace(binding, expected=None)
    if profile and pin and key:
        scoped.model_cards.save_external_api({"base_revision": 0, "title": "REAL smoke",
            "api_key": key, "timeout_seconds": profile["timeout_seconds"]})
    del key
    workspace = sandbox / "workspace"
    workspace.mkdir()
    ws = scoped.registry.register("REAL smoke workspace", workspace).workspace_id
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = {**os.environ, "LOCALAPPDATA": str(appdata), "APPDATA": str(appdata),
           "TMP": str(temporary), "TEMP": str(temporary), "WEB_ALARM_PORT": str(port)}
    origin = f"http://127.0.0.1:{port}"
    headers = {"Origin": origin}
    owned = False
    write = None

    def say(*fields):
        print(*fields, flush=True)

    with open(os.devnull, "wb") as silent, httpx.Client(base_url=origin, trust_env=False, timeout=360) as client:
        proc = subprocess.Popen([sys.executable, "-B", "-X", "utf8", "-m", "web_alarm.launcher",
                                 "--standard", "--no-browser"], cwd=repo, env=env,
                                stdout=silent, stderr=silent)
        try:
            for _ in range(60):
                if proc.poll() is not None:
                    say("STANDARD_FAILED", proc.returncode)
                    return 2
                try:
                    response = client.get("/ui/instance", headers=headers, timeout=0.6)
                    if response.status_code == 200:
                        instance = response.json()
                        if (proc.poll() is not None or instance.get("profile") != "standard"
                                or Path(instance.get("storage","")) != scoped.storage_root
                                or Path(instance.get("code_path","")) != repo / "web_alarm"):
                            say("STANDARD_SCOPE_MISMATCH")
                            return 2
                        owned = True
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.25)
            if not owned:
                say("STANDARD_START_TIMEOUT")
                return 2
            say("STANDARD_ISOLATED", "confirmed")
            def cap(path, name):
                doc = client.get(path, headers=headers).json()[name]
                return {**headers, doc["header"]: doc["token"]}
            write = cap("/ui/ultra-chat/write-capability", "ultra_chat_write")
            read = cap("/ui/ultra-chat/capability", "ultra_chat")

            def post(path, body):
                return client.post(path, headers=write, json=body)

            def chat(model, messages, *, cancel=False):
                cid = "chat_" + uuid4().hex
                chats = f"/ultra/chat/workspaces/{ws}/chats"
                base = chats + "/" + cid
                for response in (post(chats, {"chat_id": cid, "initialize_workspace": True}),
                                 post(base + "/model", {"model_ref": model})):
                    if response.status_code not in (200, 201):
                        say("CHAT_PREFLIGHT", response.status_code, response.json().get("error", {}).get("code"))
                        return
                for index, content in enumerate(messages, 1):
                    body = {"model_ref": model, "text": content, "idempotency_key": uuid4().hex}
                    def send():
                        return post(base+"/turns", body)
                    if cancel:
                        with ThreadPoolExecutor(max_workers=1) as pool:
                            pending = pool.submit(send)
                            for _ in range(25):
                                if pending.done():
                                    say("REAL_CANCEL", "NOT_RUN_COMPLETED_FIRST")
                                    break
                                known = client.get(base+"/turns/by-key/"+body["idempotency_key"], headers=read)
                                turn = known.json()
                                if turn.get("state") == "ATTEMPTING":
                                    reply = post(base+"/turns/"+turn["turn_id"]+"/cancel", {})
                                    say("REAL_CANCEL", reply.status_code, reply.json().get("state"),
                                        reply.json().get("remote_cancellation"))
                                    break
                                time.sleep(0.25)
                            response = pending.result()
                    else:
                        response = send()
                    result = response.json()
                    state = result.get("state")
                    say("TURN", index, response.status_code, state,
                        result.get("execution_mode"), result.get("diagnostic_code") or result.get("error",{}).get("code"),
                        "ttft_ms", result.get("ttft_ms"), "usage", json.dumps(result.get("usage")))
                    if state != "SUCCEEDED":
                        return
                page = client.get(base + "/messages", headers=read)
                entries = page.json().get("messages", [])
                say("HISTORY", page.status_code, "assistant_messages",
                    sum(item.get("role")=="assistant" for item in entries))

            capability = client.get("/ui/ultra-chat/capability", headers=headers).json()["turn_test"]
            ready = [m for m in capability["models"] if m.get("is_local") and m.get("availability") == "AVAILABLE"]
            if stage == "real-cloud-diagnostic":
                say("LOCAL_NOT_RUN", "CLOUD_ONLY")
            elif ready:
                picked = next((m for m in ready if "qwen" in m["display_name"].lower()), ready[0])
                say("REAL_LOCAL", "selected_ready", picked.get("execution_mode"))
                if stage == "real":
                    chat(picked["model_id"], ["Ответьте одним словом: привет.", "Ответьте одним словом: спасибо."])
                else:
                    chat(picked["model_id"], ["Назовите по порядку числа от одного до десяти."], cancel=True)
            else:
                doc = client.get("/ui/colibri", headers=headers).json()
                say("LOCAL_NOT_RUN", doc.get("state"), doc.get("reason"))
            cloud = [m for m in capability["models"] if m["model_id"] == CLOUDRU_MODEL_ID
                     and m["availability"] == "AVAILABLE"]
            if cloud:
                check = post(f"/ultra/model-cards/{CLOUDRU_MODEL_ID}/check", {})
                result = check.json()
                error = result.get("error",{})
                say("REAL_CLOUDRU_CATALOG", check.status_code, result.get("outcome"), error.get("code"),
                    error.get("message") if error.get("code") == "check_refused" else None)
                if check.status_code == 200 and result.get("outcome") == "CATALOG_VERIFIED":
                    chat(CLOUDRU_MODEL_ID, ["Ответьте одним словом: привет."])
            else:
                say("CLOUDRU_NOT_RUN", "PROFILE_UNAVAILABLE")
            say("NATIVE_GIGACHAT_4_NOT_RUN", "NO_SEPARATE_REGISTERED_MODEL")
        finally:
            if owned and write and proc.poll() is None:
                try:
                    say("SHUTDOWN", post("/ui/shutdown", {"confirmation":"SHUTDOWN WEB ALARM"}).status_code)
                except httpx.HTTPError:
                    say("SHUTDOWN_HTTP_UNCONFIRMED")
            if proc.poll() is None:
                try:
                    proc.wait(25)
                except subprocess.TimeoutExpired:
                    proc.terminate()  # only this disposable Studio process
                    proc.wait(10)
            say("STANDARD_EXIT", proc.returncode)
            saved = scoped.model_cards.external_api()
            if saved["connection"] is not None:
                scoped.model_cards.save_external_api({"base_revision": saved["revision"], "delete": True})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
