"""Reproducibly overlay only the delivery contract onto the verified W61D copy."""
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent
R=HERE.parents[1]
D=R/'_ultra_agent_test'/'W61D'
I=D/'input'
WORK=D/'work'/'colibri'


def replace(txt, old, new):
    if txt.count(old)!=1:
        raise RuntimeError('overlay anchor mismatch: '+old[:100])
    return txt.replace(old,new,1)


def update(path, edits):
    txt=path.read_text(encoding='utf-8-sig')
    for old,new in edits:txt=replace(txt,old,new)
    if path.suffix=='.py':compile(txt,str(path),'exec')
    path.write_text(txt,encoding='utf-8',newline='\n')


def prepare():
    WORK.mkdir(parents=True,exist_ok=True)
    for folder in ('Manager_Ultra_LLM','Client_Ultra_LLM'):
        shutil.copytree(I/folder,WORK/folder,dirs_exist_ok=True)
    M=WORK/'Manager_Ultra_LLM'; C=WORK/'Client_Ultra_LLM'
    shutil.copyfile(HERE/'maintenance.py',M/'maintenance.py')
    shutil.copyfile(HERE/'client_maintenance.py',C/'client_maintenance.py')
    update(M/'manager_release.py', [('"live_manager.py", "chat_runtime.py",','"live_manager.py", "maintenance.py", "chat_runtime.py",')])
    update(M/'live_manager.py',[
        ('import argparse\n','import argparse\nimport os\nfrom maintenance import Gate, GateError\n'),
        ('streams_guard = threading.Lock()','streams_guard = threading.RLock()'),
        ('    def restart_gate(slot_id, instance_id, principal):','''    def idle_all():
        try:
            if occupied_slots(): return False
            current = controller.runtime_config(load_config(config_file))
            for slot in current["slots"]:
                port=slot["api_port"]
                before=_chat_listener(port); health=_local_api_json(port,"/health")
                q=health.get("scheduler") if isinstance(health,dict) else None
                if (not isinstance(q,dict) or health.get("status")!="ok" or
                    any(type(q.get(x)) is not int for x in ("active","queued","capacity")) or
                    q["active"]!=0 or q["queued"]!=0 or q["capacity"]<=0 or _chat_listener(port)!=before):return False
            return bool(current["slots"])
        except Exception:return False

    gate = Gate(os.environ["NEUROPOLIS_MAINTENANCE_ROOT"], config_file, config, idle_all) if os.environ.get("NEUROPOLIS_MAINTENANCE_ROOT") else None

    def maintenance_event():
        with streams_guard:
            if gate:gate.advance()

    def restart_gate(slot_id, instance_id, principal):'''),
        ('        with streams_guard:\n            lock = chat_locks.setdefault(slot_id, threading.Lock())\n        if not lock.acquire(blocking=False):\n            raise ControlError("slot_chat_in_progress", 409)', '''        with streams_guard:
            if gate:
                try:gate.admission()
                except GateError as e:raise ControlError(e.reason,e.status) from None
            lock = chat_locks.setdefault(slot_id, threading.Lock())
            if not lock.acquire(blocking=False):
                raise ControlError("slot_chat_in_progress", 409)'''),
        ('        return lock.release, verify_idle','''        def release_restart():
            with streams_guard:
                lock.release()
                if gate:gate.advance()
        return release_restart, verify_idle'''),
        ('            if self.path.startswith("/v1/control/restart?"):', '''            if self.path == "/v1/maintenance" and gate:
                principal=_authorized_client(current,self.headers.get("Authorization",""))
                if not principal:return self._reply(401,{"error":"unauthorized"})
                with streams_guard:
                    try:gate.advance(); return self._reply(200,gate.public(principal))
                    except GateError as e:return self._reply(e.status,{"error":e.reason})
            if self.path.startswith("/v1/control/restart?"):'''),
        ('            if self.path not in ("/v1/control", "/v1/chat",', '''            if gate and self.path in ("/v1/maintenance/request","/v1/maintenance/cancel","/v1/maintenance/ack"):
                principal=_authorized_client(current,self.headers.get("Authorization",""))
                if not principal:return self._reply(401,{"error":"unauthorized"})
                body=self._json_post(limit=2048)
                if body is None:return
                with streams_guard:
                    try:
                        method={"/v1/maintenance/request":gate.request,"/v1/maintenance/cancel":gate.cancel,"/v1/maintenance/ack":gate.ack}[self.path]
                        response=method(principal,body)
                        return self._reply(202 if self.path.endswith("/request") else 200,response)
                    except GateError as e:return self._reply(e.status,{"error":e.reason})
            if self.path not in ("/v1/control", "/v1/chat",'''),
        ('                    return self._reply(202, controller.handle(principal, body))','''                    with streams_guard:
                        if gate:gate.admission()
                        result=controller.handle(principal, body)
                    return self._reply(202,result)'''),
        ('                except ControlError as error:\n                    return self._reply(error.status, {"error": error.reason})\n                except Exception:\n                    return self._reply(503, {"error": "control_unavailable"})\n            if self.path == "/v1/chat/cancel":','''                except (ControlError,GateError) as error:
                    return self._reply(error.status, {"error": error.reason})
                except Exception:
                    return self._reply(503, {"error": "control_unavailable"})
            if self.path == "/v1/chat/cancel":'''),
        ('                    if self.path.endswith("/stream") and "request_id" in body:', '                    if "request_id" in body:'),
        ('                    with streams_guard:\n                        lock=chat_locks.setdefault(slot_id,threading.Lock())\n                    if not lock.acquire(blocking=False):\n                        raise ChatError("slot_chat_in_progress", 409)\n                    try:', '''                    job=None; issued=False
                    with streams_guard:
                        if gate:gate.admission()
                        lock=chat_locks.setdefault(slot_id,threading.Lock())
                        if not lock.acquire(blocking=False):
                            raise ChatError("slot_chat_in_progress",409)
                    try:'''),
        ('                        if self.path.endswith("/stream"):\n                            stream_key', '''                        with streams_guard:
                            if gate:job=gate.begin(principal,slot_id,request_id)
                            issued=True
                        if self.path.endswith("/stream"):
                            stream_key'''),
        ('                        return self._reply(200, {\n                            "schema": "ultra.manager.chat.v1",', '''                        if gate:
                            with streams_guard:
                                gate.expect_reply(job, hashlib.sha256(response["reply"].encode()).hexdigest())
                        return self._reply(200, {
                            "schema": "ultra.manager.chat.v1",'''),
        ('return self._stream_chat(port, model_id, messages, current, slot_id, cancelled,', 'return self._stream_chat(port, model_id, messages, current, slot_id, cancelled, job=job,'),
        ('policy, timing, engine_limits, execution_mode=None):', 'policy, timing, engine_limits, execution_mode=None, job=None):'),
        ('            def emit(event):', '''            reply_digest = hashlib.sha256()
            def emit(event):
                if gate and event.get("type") == "delta":
                    reply_digest.update(event.get("text", "").encode())
                if gate and event.get("type") == "done":
                    with streams_guard:
                        gate.expect_reply(job, reply_digest.hexdigest())'''),
        ('                    finally:\n                        lock.release()\n                except ChatError as error:', '''                    finally:
                        with streams_guard:
                            lock.release()
                            if gate:
                                try:gate.complete(job,issued)
                                except GateError:_LOG.error("Maintenance completion not durable; switch remains blocked")
                except (ChatError,GateError) as error:'''),
        ('    return Handler\n\n\nclass ShortTimeoutManagerHTTPServer', '    Handler.maintenance_event=staticmethod(maintenance_event)\n    return Handler\n\n\nclass ShortTimeoutManagerHTTPServer'),
        ('    vpn_worker = None\n    if (config.get("vpn_listener")', '''    def maintenance_watch():
        while not stop_watchdog.wait(.25):
            try:handler.maintenance_event()
            except Exception:_LOG.warning("maintenance observation unavailable")
    maintenance_worker=None
    if os.environ.get("NEUROPOLIS_MAINTENANCE_ROOT"):
        maintenance_worker=threading.Thread(target=maintenance_watch,daemon=True);maintenance_worker.start()
    vpn_worker = None
    if (config.get("vpn_listener")'''),
        ('        stop_watchdog.set()\n        if vpn_worker', '        stop_watchdog.set()\n        if maintenance_worker is not None:maintenance_worker.join(timeout=8)\n        if vpn_worker'),
        ('        if type(client.get("control_models", False)) is not bool:', '        if type(client.get("update_programs",False)) is not bool:\n            raise ValueError("Invalid update role")\n        if type(client.get("control_models", False)) is not bool:')])
    update(C/'chat_client.py',[
        ('def send_chat(profile, slot_id, model_id, messages, *, timeout=3630, instance_id=None, options=None):','def send_chat(profile, slot_id, model_id, messages, *, timeout=3630, instance_id=None, options=None, request_id=None):'),
        ('    body={"slot_id":slot_id,"model_id":model_id,"messages":messages}\n    if instance_id is not None:body["instance_id"]=instance_id','    body={"slot_id":slot_id,"model_id":model_id,"messages":messages}\n    if request_id is not None:body["request_id"]=request_id\n    if instance_id is not None:body["instance_id"]=instance_id')])
    update(C/'web_client.py',[
        # The view can go away after the Manager accepted the job. Keep
        # consuming the same upstream iterator until SQLite commit or explicit
        # cancellation. Never retry a model request after a socket failure.
        ('''                self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self._headers(200, "application/x-ndjson; charset=utf-8", None)
                self.close_connection = True
                def emit(event):''','''                self.close_connection = True
                connected = True
                try:
                    self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    self._headers(200, "application/x-ndjson; charset=utf-8", None)
                except OSError:
                    connected = False
                def emit(event):
                    nonlocal connected
                    if not connected:
                        return
                    try:
                        write_event(event)
                    except OSError:
                        connected = False
                def write_event(event):'''),
        ('from live_client import fetch_all, load_profiles','from live_client import fetch_all, load_profiles\nfrom client_maintenance import commit_ack, maintenance_status, maintenance_request'),
        ('                event["metrics"] = metrics','                event["maintenance_ack"] = commit_ack(folder,profile,key[1],request_id,reply)\n                event["metrics"] = metrics'),
        ('response = send_chat(profile, key[1], key[2], messages, instance_id=identity, options=payload.get("options"))','response = send_chat(profile, key[1], key[2], messages, instance_id=identity, options=payload.get("options"), request_id=request_id)'),
        ('        claimed = False\n        return {"reply": response["reply"]','        ack = commit_ack(folder,profile,key[1],request_id,response["reply"]) if request_id else None\n        claimed = False\n        return {"maintenance_ack":ack,"reply": response["reply"]'),
        ('            if path == "/api/config":','''            if path == "/api/maintenance":
                try:
                    profiles=load_profiles(folder/"managers.json")
                    return self._send_json(200,{"managers":[maintenance_status(folder,p) for p in profiles]})
                except (OSError,ValueError,KeyError):return self._send_json(200,{"managers":[]})
            if path == "/api/config":'''),
        ('            if self.path not in ("/api/global-prompt",','            if self.path not in ("/api/maintenance", "/api/global-prompt",'),
        ('                if self.path == "/api/global-prompt":','''                if self.path == "/api/maintenance":
                    profile=selected_profile(folder,data.get("manager_id"))
                    return self._send_json(200,maintenance_request(profile,data))
                if self.path == "/api/global-prompt":''')])
    # Small independent panel, uses existing CSRF/session and server-configured Manager profiles.
    html=C/'web_assets'/'index.html'; js=C/'web_assets'/'client.js'
    update(html,[('</body>','<section id="delivery-maintenance" aria-label="Обновления Менеджеров"><h2>Обновления Менеджеров</h2><button id="maintenance-refresh" type="button">Проверить обновления</button><div id="maintenance-nodes" aria-live="polite"></div></section>\n</body>')])
    with js.open('a',encoding='utf-8') as f:f.write('\n'+(HERE/'maintenance-ui.js').read_text(encoding='utf-8'))
    print('Colibri overlay prepared',WORK,flush=True)
    return WORK


if __name__=='__main__':prepare()
