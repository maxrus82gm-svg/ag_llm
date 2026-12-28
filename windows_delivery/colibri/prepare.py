"""Reproducibly overlay only the delivery contract onto the verified W61D copy."""
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent
R=HERE.parents[1]
D=R/'_ultra_agent_test'/'W61D'
I=D/'input'
WORK=D/'work'/'w62gui'/'standalone'/'colibri'


def replace(txt, old, new):
    if txt.count(old)!=1:
        raise RuntimeError('overlay anchor mismatch: '+old[:100])
    return txt.replace(old,new,1)


def update(path, edits):
    txt=path.read_text(encoding='utf-8-sig')
    for old,new in edits:txt=replace(txt,old,new)
    if path.suffix=='.py':compile(txt,str(path),'exec')
    path.write_text(txt,encoding='utf-8',newline='\n')


def prepare(work=WORK):
    WORK=Path(work).resolve()
    if not WORK.is_relative_to((D/"work"/"w62gui").resolve()):raise ValueError("unsafe work directory")
    WORK.mkdir(parents=True,exist_ok=True)
    for folder in ('Manager_Ultra_LLM','Client_Ultra_LLM'):
        shutil.copytree(I/folder,WORK/folder,dirs_exist_ok=True)
    M=WORK/'Manager_Ultra_LLM'; C=WORK/'Client_Ultra_LLM'
    shutil.copyfile(HERE/'maintenance.py',M/'maintenance.py')
    shutil.copyfile(HERE/'client_maintenance.py',C/'client_maintenance.py')
    shutil.copyfile(HERE/'client_private.py',C/'client_private.py')
    shutil.copyfile(M/'windows_process.py',C/'windows_process.py')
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
    # Store the receipt in the same transaction as the saved answer. An
    # unavailable file outbox must not erase the only request -> digest link.
    update(C/'chat_store.py', [
        ('''            db.execute("UPDATE chat_requests SET state='complete' WHERE request_id=?", (request_id,))''',
         '''            db.execute("UPDATE chat_requests SET state='complete' WHERE request_id=?", (request_id,))
            db.execute("""CREATE TABLE IF NOT EXISTS maintenance_receipts (
                request_id TEXT PRIMARY KEY, manager_id TEXT NOT NULL,
                slot_id TEXT NOT NULL, reply_sha256 TEXT NOT NULL)""")
            db.execute("INSERT INTO maintenance_receipts VALUES(?,?,?,?)",
                       (request_id, manager_id, slot_id, hashlib.sha256(reply.encode()).hexdigest()))''')])
    update(C/'web_client.py',[
        ('''            self._headers(status, "application/json; charset=utf-8", len(raw))
            self.wfile.write(raw)''',
         '''            try:
                self._headers(status, "application/json; charset=utf-8", len(raw))
                self.wfile.write(raw)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                # The browser can close after SQLite commit. A second HTTP
                # response would misreport the disconnect as storage failure.
                self.close_connection = True'''),
        ("            installer = HERE / \"Prepare-ClientPrivate.ps1\"\n            result = _run_windows_powershell(\n                [\"-ExecutionPolicy\", \"Bypass\", \"-File\", str(installer), \"-TargetDirectory\", str(folder)], timeout=25)\n            if result.returncode:\n                raise PermissionError(\"Unable to create protected Client directory\")", "            from client_private import create_private_directory\n            create_private_directory(folder)"),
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
    # The protected native setup/observer remains canonical. The installed GUI
    # delegates lifetime and maintenance to the stable delivery supervisor.
    desk=M/'Desktop'; runtime=desk/'core'
    shutil.copyfile(HERE/'desktop_delivery.py',runtime/'desktop_delivery.py')
    update(desk/'bundle_core.py',[("'desktop_host.py')", "'desktop_host.py', 'desktop_delivery.py')")])
    update(runtime/'desktop_host.py',[("if __name__ == '__main__':\n", "if __name__ == '__main__':\n    import desktop_delivery\n    desktop_delivery.bind(sys.modules[__name__])\n")])
    update(runtime/'desktop_setup.py',[
        ("    if (type(fields) is not dict or set(fields) != set(FIELDS + OPTIONS)", """    if isinstance(fields,dict):
        fields=dict(fields)
        client_chat=fields.pop('client_chat',False);client_update=fields.pop('client_update',False)
        if type(client_chat) is not bool or type(client_update) is not bool:raise Rejected('invalid_fields')
    if (type(fields) is not dict or set(fields) != set(FIELDS + OPTIONS)"""),
        ("    desired = {k: fields[k] for k in FIELDS}", """    if os.environ.get('NEUROPOLIS_GUI_DELIVERY') and host != '127.0.0.1':
        raise Rejected('isolated_profile_required')
    desired = {k: fields[k] for k in FIELDS}
    if os.environ.get('NEUROPOLIS_GUI_DELIVERY') and old and desired['manager_id']!=old['manager_id']:
        raise Rejected('manager_id_immutable')
    if desired['listen_port']==0:
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            sock.bind((host,0));desired['listen_port']=sock.getsockname()[1]"""),
        ("    for grant in grants:\n        grant['snapshot_only'] = True", """    for grant in grants:
        grant['snapshot_only'] = True
        if os.environ.get('NEUROPOLIS_GUI_DELIVERY') and grant['client_id']!=VIEWER:
            grant['snapshot_only']=not client_chat
            grant['update_programs']=client_update
        if os.environ.get('NEUROPOLIS_GUI_DELIVERY') and grant['client_id']==VIEWER:
            # The locally protected observer can explicitly approve/cancel only
            # maintenance. Preserve a previously revoked role.
            previous_viewer=next((x for x in (old or {}).get('clients',[]) if x['client_id']==VIEWER),None)
            grant['update_programs']=previous_viewer.get('update_programs',False) if previous_viewer else True""")])
    update(runtime/'desktop_setup.py',[(
        "    candidate = merge(cfg, pending) if pending else cfg",
        """    if pending and os.environ.get('NEUROPOLIS_GUI_DELIVERY'):
        pending=copy.deepcopy(pending)
        current_viewer=next((x for x in cfg['clients'] if x['client_id']==VIEWER),None)
        for grant in pending['clients']:
            if grant['client_id']==VIEWER:
                grant['update_programs']=bool(current_viewer and current_viewer.get('update_programs') is True)
    candidate = merge(cfg, pending) if pending else cfg""")])
    update(M/'live_manager.py',[(
        'self.command != "GET" or self.path not in ("/v1/snapshot","/v1/snapshot/hardware")):',
        '''(self.command != "GET" or self.path not in ("/v1/snapshot","/v1/snapshot/hardware")) and
                    not (gate and principal.get("update_programs") is True and
                         self.client_address[0]=="127.0.0.1" and self.path in
                         ("/v1/maintenance","/v1/maintenance/request","/v1/maintenance/cancel"))):''')])
    update(desk/'core-worker.cjs', [('"fields","certificate","proof","error","transportError"', '"fields","certificate","proof","error","transportError","delivery"'),
        ('"start","stop","restart"].includes(input.op)', '"start","stop","restart","update-check","update-approve","update-cancel"].includes(input.op)')])
    update(desk/'ui'/'index.html', [
        ('Добавить отдельный доступ Client к снимку состояния','Добавить Клиента и выбрать его права'),
        ('Доступ только к снимку выбранных слотов, без чата и управления.', 'По умолчанию доступен только снимок выбранных слотов. Чаты и обновления разрешаются отдельно.'),('id="listen_port" type="number" value="8443" min="1024"','id="listen_port" type="number" value="8443" min="0"'),
        ('Порт HTTPS · 1024–65535','Порт HTTPS · 0 (авто) или 1024–65535'),
        ('<div class="field-grid"><label class="field">Новый ID Client', '<label class="field"><input type="checkbox" id="client_chat"> Разрешить новому Client чаты</label><label class="field"><input type="checkbox" id="client_update"> Разрешить новому Client обновления</label><div class="field-grid"><label class="field">Новый ID Client'),
        ('<p id="core-feedback" role="status" class="muted"></p>', '<p id="core-feedback" role="status" class="muted"></p>\n'+(HERE/'delivery-panel.html').read_text(encoding='utf-8'))])
    update(desk/'ui'/'manager.js', [('  function drawCore(){', '  function drawCore(){\n    window.renderDelivery?.(preview?null:core?.delivery);'),('    fields.listen_port=Number(value("listen_port"));', '    fields.client_chat=$("client_chat").checked;fields.client_update=$("client_update").checked;\n    fields.listen_port=Number(value("listen_port"));'),('    $("renew").checked=false;', '    $("renew").checked=false;$("client_chat").checked=false;$("client_update").checked=false;')])
    with (desk/'ui'/'manager.js').open('a',encoding='utf-8') as f:f.write('\n'+(HERE/'delivery-panel.js').read_text(encoding='utf-8'))
    print('Colibri overlay prepared',WORK,flush=True)
    return WORK


if __name__=='__main__':prepare()
