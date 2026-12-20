"""H35: actual STANDARD application entrypoint, isolated H33 HTTP boundary only."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import httpx
import context_storage as core
import gigachat_transport as legacy
import ordinary_gigachat_transport as transport
import ordinary_chat_service as chat
import run_store as runs
import ultra_budget_policy as policy
from ultra_budget_ledger import BudgetLedger
from web_alarm.server import WebAlarmApi, create_server
from web_alarm.ordinary_provider import (OrdinaryApplicationChatService, OrdinaryProviderFactory,
                                       MODEL_ID, RELEASE_HOLDS)
from web_alarm.ultra_chat import OrdinaryCoreChatService, UltraChatError
import test_web_alarm_ultra_chat_s5 as s5
# Resolve the synthetic protocol fixture at collection, before any per-test OAuth mocks.
import test_web_alarm_gigachat_multimodel as protocol


@unittest.skipUnless(os.name == "nt", "Windows DPAPI profile")
class CloudRuApplicationTests(s5.Fixture):
    serve = s5.HttpAndTkTests.serve
    http = s5.HttpAndTkTests.http
    tokens = s5.HttpAndTkTests.tokens

    def setUp(self):
        super().setUp()
        from web_alarm.cloudru_transport import BASE_URL, MODEL_ID, WIRE_MODEL, CloudRuFixture, FakeReply
        self.api = WebAlarmApi(self.root / "registry")
        self.service = OrdinaryCoreChatService(self.api.registry, self.root)
        self.key = "OFFLINE-CLOUDRU-protocol-517"
        self.model = MODEL_ID
        self.calls = []
        self.truncate = False
        self.foreign_model = False
        self.redirect = False
        self.catalog_ids = [WIRE_MODEL]
        self.chunk_gate = None

        async def chunks(data):
            for index in range(0, len(data), 7):
                if self.chunk_gate is not None:
                    await self.chunk_gate()
                yield data[index:index + 7]

        async def exchange(request):
            self.assertTrue(request.headers["Authorization"] == "Bearer " + self.key)
            self.calls.append((request.method, request.url, request.body))
            if request.method == "GET":
                self.assertEqual(request.url, BASE_URL + "/models")
                return FakeReply(200, "application/json", chunks(json.dumps(
                    {"data": [{"id": name} for name in self.catalog_ids]}).encode()))
            self.assertEqual(request.url, BASE_URL + "/chat/completions")
            if self.redirect:
                return FakeReply(302, "text/event-stream", chunks(b""))
            events = [
                {"model": "unapproved" if self.foreign_model else WIRE_MODEL,
                 "choices": [{"index": 0, "delta": {"role": "assistant", "content": "При"}, "finish_reason": None}]},
                {"choices": [{"index": 0, "delta": {"content": "вет"}, "finish_reason": "stop"}]},
                {"choices": [], "usage": {"prompt_tokens": 7, "completion_tokens": 5, "total_tokens": 12}},
            ]
            wire = b"".join(("data: " + json.dumps(event, ensure_ascii=False) + "\r\n\r\n").encode() for event in events)
            return FakeReply(200, "text/event-stream", chunks(wire + (b"" if self.truncate else b"data: [DONE]\r\n\r\n")))

        fixture = transport.OfflineHTTPFixture(body=b"{}")
        self.factory = OrdinaryProviderFactory.offline_application(self.api.registry, self.root, fixture,
                            cloudru_fixture=CloudRuFixture(self.key, exchange))
        self.api.model_cards.save_external_api(dict(base_revision=0, title="Synthetic external connection",
                                                    api_key=self.key, timeout_seconds=5))

    def app(self, *, factory=True):
        _, workspace = self.service.create_workspace({"title": "Synthetic"})
        ws = workspace["wa_workspace_id"]
        server = self.serve(**({"ordinary_factory": self.factory} if factory else {}))
        _, read, write = self.tokens(server)
        chat_id = "chat_" + uuid4().hex
        self.assertEqual(self.http(server, "POST", f"/ultra/chat/workspaces/{ws}/chats",
                                  {"chat_id": chat_id, "initialize_workspace": True}, write)[0], 201)
        return server, read, write, f"/ultra/chat/workspaces/{ws}/chats/{chat_id}", ws, chat_id

    def check_model(self, server, write):
        return self.http(server, "POST", f"/ultra/model-cards/{self.model}/check", {}, write)

    def select(self, server, write, base):
        self.assertEqual(self.check_model(server, write)[1]["outcome"], "CATALOG_VERIFIED")
        self.assertEqual(self.http(server, "POST", base + "/model", {"model_ref": self.model}, write)[0], 200)

    def body(self):
        return {"idempotency_key": uuid4().hex, "model_ref": self.model, "text": "Synthetic user message"}

    def test_superseded_catalog_does_not_borrow_newer_success(self):
        import threading
        from concurrent.futures import ThreadPoolExecutor
        server, *_ = self.app()
        check = server.web_alarm_cloudru_catalog_check
        started, release = threading.Event(), threading.Event()

        async def catalog(transport, timeout):
            if not started.is_set():
                started.set()
                if not release.wait(10):
                    raise AssertionError("second check did not run")
                return False
            return True

        with patch("web_alarm.cloudru_transport.CloudRuTransport.catalog", catalog), ThreadPoolExecutor(1) as pool:
            older = pool.submit(check)
            try:
                self.assertTrue(started.wait(10))
                self.assertEqual(check()["outcome"], "CATALOG_VERIFIED")
            finally:
                release.set()
            self.assertEqual(older.result()["outcome"], "MODEL_UNAVAILABLE")

    def test_standard_uses_configured_cloudru_through_shared_turn(self):
        from web_alarm.cloudru_transport import BASE_URL, WIRE_MODEL
        server, read, write, base, ws, _ = self.app(factory=False)
        server.web_alarm_launch=SimpleNamespace(standard=True)
        server.web_alarm_instance={"profile":"standard"}
        key = "synthetic-standard-key-517"
        revision = self.api.model_cards.external_api()["revision"]
        self.api.model_cards.save_external_api(dict(base_revision=revision, title="Synthetic STANDARD",
                                                    api_key=key, timeout_seconds=5))
        calls = []

        def exchange(request):
            self.assertEqual(request.headers["Authorization"], "Bearer " + key)
            self.assertEqual(str(request.url), BASE_URL + ("/models" if request.method == "GET" else "/chat/completions"))
            calls.append(request.method)
            if request.method == "GET":
                return httpx.Response(200, json={"data":[{"id":WIRE_MODEL},
                    *({"id":f"synthetic-{index}", "description":"x"*400} for index in range(300))]})
            req = json.loads(request.content)
            self.assertEqual((req["model"], req["stream"]), (WIRE_MODEL, True))
            events = (
                {"model":"GigaChat-4-708B-A41B:4.0.17.11", "choices":[{"index":0,"delta":{"reasoning":"private"}}]},
                {"model":"GigaChat-4-708B-A41B:4.0.17.11", "choices":[{"index":0,"delta":{"content":"Synthetic answer",
                    "role":None,"tool_calls":None},"finish_reason":"stop"}]},
                {"choices":[], "usage":{"prompt_tokens":7,"completion_tokens":5,"total_tokens":12}},
            )
            data = "".join("data: "+json.dumps(e)+"\n\n" for e in events) + "data: [DONE]\n\n"
            return httpx.Response(200, headers={"Content-Type":"text/event-stream"}, text=data)

        with patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport", return_value=httpx.MockTransport(exchange)) as tls:
            ids = [m["model_id"] for m in self.http(server,"GET","/ui/ultra-chat/capability")[1]["turn_test"]["models"]]
            self.assertEqual(ids.count(self.model), 1)
            self.assertEqual(calls, [])
            check = self.check_model(server,write)
            self.assertEqual((check[0],check[1].get("outcome")),(200,"CATALOG_VERIFIED"))
            self.assertEqual(self.http(server,"POST",base+"/model",{"model_ref":self.model},write)[0],200)
            body = self.body()
            status, result = self.http(server,"POST",base+"/turns",body,write)
            self.assertEqual((status,result.get("state"),result.get("execution_mode")),(200,"SUCCEEDED","CLOUDRU_REAL"),result)
            self.assertEqual(result["usage"]["total_tokens"],12)
            self.assertEqual(self.http(server,"POST",base+"/turns",body,write)[1]["turn_id"],result["turn_id"])
            server.web_alarm_launch=SimpleNamespace(standard=False)
            status, refused = self.http(server,"POST",base+"/turns",self.body(),write)
            self.assertEqual((status,refused["error"]["code"]),(403,"cloudru_hold"))
            self.assertEqual(calls, ["GET","POST"])
            self.assertTrue(all(call.kwargs == {"verify":True,"retries":0,"trust_env":False} for call in tls.call_args_list))
        self.assertIn("Synthetic answer",[m["text"] for m in self.http(server,"GET",base+"/messages",headers=read)[1]["messages"]])

    def test_external_and_local_catalogs_keep_independent_choices(self):
        server, read, write, base, _, _ = self.app()
        service = server.web_alarm_ultra_chat
        self.assertEqual(self.check_model(server, write)[1]["outcome"], "CATALOG_VERIFIED")
        local_id = "tgt_" + "a" * 64
        target = {
            "target_id": local_id, "display_name": "Local fixture", "model_id": "local-model",
            "instance_id": "b" * 32, "manager_name": "Manager", "slot_id": "slot1",
            "status": "READY", "allowed_operations": ["chat"], "execution_mode": "CPU",
            "capabilities": {}, "limits": {},
        }
        service._colibri_standard = True
        service._colibri_transport = object()
        with patch.object(service, "_standard_catalog", return_value={"targets": [target]}) as catalog:
            models = service.capability()["models"]
            self.assertEqual([m["model_id"] for m in models].count(self.model), 1)
            self.assertEqual([m["model_id"] for m in models].count(local_id), 1)
            degraded = {**target, "status": "UNAVAILABLE", "allowed_operations": []}
            catalog.return_value = {"targets": [degraded]}
            self.assertIn(self.model, {m["model_id"] for m in service.capability()["models"]})
            catalog.return_value = None
            self.assertIn(self.model, {m["model_id"] for m in service.capability()["models"]})
            catalog.return_value = {"targets": [target]}
            with patch.object(self.api.model_cards, "external_fixture_key", return_value=None):
                models = service.capability()["models"]
                self.assertIn(local_id, {m["model_id"] for m in models})
                self.assertEqual(next(m for m in models if m["model_id"] == self.model)["availability"], "NOT_APPROVED")
            revision = self.api.model_cards.external_api()["revision"]
            self.api.model_cards.save_external_api({"base_revision": revision, "enabled": False})
            models = service.capability()["models"]
            self.assertNotIn(self.model, {m["model_id"] for m in models})
            self.assertIn(local_id, {m["model_id"] for m in models})
            revision = self.api.model_cards.external_api()["revision"]
            self.api.model_cards.save_external_api({"base_revision": revision, "enabled": True})
            models = service.capability()["models"]
            self.assertEqual([m["model_id"] for m in models].count(self.model), 1)
            self.assertEqual(next(m for m in models if m["model_id"] == self.model)["availability"], "NOT_APPROVED")

    def test_web56_selection_disk_failure_and_enrollment_are_distinct(self):
        from ultra_budget_ledger import LedgerDenied
        server, read, write, base, ws, cid = self.app(factory=False)
        service = server.web_alarm_ultra_chat
        pro, maximum = 'gigachat_2_pro', 'gigachat_2_max'
        def select(mid):
            return self.http(server, 'POST', base+'/model', {'model_ref':mid}, write)
        def selected(instance):
            return instance.chat_model(ws,cid)['model_ref']
        self.assertEqual(select(pro)[0],200)
        with patch('context_storage.os.fsync',side_effect=OSError('synthetic')):
            self.assertEqual(select(maximum)[0],503)
        self.assertEqual(selected(service),pro)
        with patch.object(BudgetLedger,'_load',side_effect=LedgerDenied('synthetic')):
            status,saved = select(maximum)
            self.assertEqual(status,200)
            self.assertTrue(saved['persisted'] and saved['enabled'])
            self.assertFalse(saved['enrolled'])
            self.assertEqual(self.http(server,'GET',base+'/model',headers=read)[1]['model_ref'],maximum)
        self.assertEqual(selected(self.serve().web_alarm_ultra_chat),maximum)
        stale = {'idempotency_key':uuid4().hex,'model_ref':pro,'text':'draft'}
        status,reply = self.http(server,'POST',base+'/turns',stale,write)
        self.assertEqual((status,reply['error']['code']),(409,'ordinary_model_selection_changed'))
        self.assertFalse(self.calls)


    def test_selection_replaces_once_without_unlinking_the_consumed_temp(self):
        import context_storage as core
        from web_alarm.ultra_chat import UltraChatError
        server, _, _, _, ws, cid = self.app(factory=False)
        chat = server.web_alarm_ultra_chat
        chat.chat_model(ws,cid,{'model_ref':'gigachat_2_pro'})
        remove = core.os.unlink
        attempts = []
        def observe(path, *args, **kwargs):
            if '.metadata.json.' in str(path):
                attempts.append(path)
            return remove(path,*args,**kwargs)
        with patch.object(core.os,'unlink',observe):
            result = chat.chat_model(ws,cid,{'model_ref':'gigachat_2_max'})
            self.assertTrue(result['persisted'])
            self.assertEqual(attempts,[])
            with patch.object(core,'_replace_with_retry',side_effect=OSError('synthetic')):
                with self.assertRaises(UltraChatError) as caught:
                    chat.chat_model(ws,cid,{'model_ref':'gigachat_2_pro'})
            self.assertEqual(caught.exception.status,503)
            self.assertEqual(len(attempts),1)
            self.assertFalse(os.path.exists(attempts[0]))
            self.assertEqual(chat.chat_model(ws,cid)['model_ref'],'gigachat_2_max')

    def test_web56_same_provider_uses_one_durable_commit(self):
        server, _, write, base, ws, cid = self.app(factory=False)
        service = server.web_alarm_ultra_chat
        select = lambda model: service.chat_model(ws,cid,{'model_ref':model})
        select('gigachat_2_pro')
        entered, release = threading.Event(), threading.Event()
        flush = os.fsync
        events = []
        def delayed(fd):
            events.append('write')
            entered.set()
            self.assertTrue(release.wait(10))
            flush(fd)
            events.append('synced')
        with patch('context_storage.os.fsync',delayed), ThreadPoolExecutor(1) as pool:
            future = pool.submit(select,'gigachat_2_max')
            try:
                self.assertTrue(entered.wait(10))
                self.assertFalse(future.done())
                self.assertEqual(events,['write'])
            finally:
                release.set()
            self.assertTrue(future.result()['persisted'])
            select('gigachat_2_max')
            self.assertEqual(events,['write','synced'])
        self.assertEqual(self.serve().web_alarm_ultra_chat.chat_model(ws,cid)['model_ref'],'gigachat_2_max')


    def test_model_selection_revalidates_once_without_client_refresh_and_reads_back(self):
        server, read, write, base, ws, cid = self.app(factory=False)
        server.web_alarm_launch = SimpleNamespace(standard=True)
        server.web_alarm_instance = {'profile': 'standard'}
        self.api.model_cards.save_external_api(dict(base_revision=self.api.model_cards.external_api()['revision'],
            title='Synthetic external connection', api_key='SYNTHETIC-only-90', timeout_seconds=30))
        service = server.web_alarm_ultra_chat
        self.assertEqual(self.http(server, 'POST', base + '/model', {'model_ref': MODEL_ID}, write)[0], 200)
        root, wid = service._writable_workspace(core, ws)
        from ultra_budget_ledger import BudgetLedger
        original_index = BudgetLedger(root, wid).recover()
        with patch.object(service, '_ensure_standard_transport', wraps=service._ensure_standard_transport) as client:
            with patch.object(service, '_cloudru_ready', wraps=service._cloudru_ready) as ready:
                status, saved = self.http(server, 'POST', base + '/model', {'model_ref': self.model}, write)
                self.assertEqual(status, 200, saved)
                self.assertTrue(saved['enrolled'] and saved['persisted'] and saved['enabled'])
                self.assertEqual(saved['model_ref'], self.model)
                ready.assert_called_once_with(self.model)
            current = self.http(server, 'GET', base + '/model', headers=read)[1]
            self.assertEqual(current, saved)
            client.assert_not_called()
        self.assertEqual(BudgetLedger(root, wid).recover(), original_index)
        self.assertEqual(core.load_chat_messages(root, cid), [])
        self.assertEqual(self.calls, [])

    def test_disabled_external_model_keeps_history_and_refuses_new_send(self):
        server, read, write, base, _, _ = self.app()
        self.select(server, write, base)
        saved = self.http(server, "GET", base + "/model", headers=read)[1]
        before = len(self.calls)
        revision = self.api.model_cards.external_api()["revision"]
        self.api.model_cards.save_external_api({"base_revision": revision, "enabled": False})
        current = self.http(server, "GET", base + "/model", headers=read)[1]
        self.assertEqual(current["model_ref"], saved["model_ref"])
        self.assertFalse(current["enabled"])
        self.assertEqual(self.http(server, "POST", base + "/model", {"model_ref": self.model}, write)[0], 400)
        self.assertEqual(self.http(server, "POST", base + "/turns", self.body(), write)[0], 403)
        self.assertEqual(len(self.calls), before)

    def test_disabled_external_model_is_not_offered_to_new_chat(self):
        server, _, _, _, _, _ = self.app()
        revision = self.api.model_cards.external_api()["revision"]
        self.api.model_cards.save_external_api({"base_revision": revision, "enabled": False})
        models = server.web_alarm_ultra_chat.capability()["models"]
        self.assertNotIn(self.model, {m["model_id"] for m in models})
        card = self.api.model_cards.card(self.model)
        self.assertFalse(card["enabled"])

    def test_extra_cloud_binding_never_inherits_primary_turn_authority(self):
        server, _, write, base, _, _ = self.app()
        state = self.api.model_cards.external_api()
        pid = state["constructor"]["models"][self.model]["profile_id"]
        edit = {"provider_id": "cloudru", "profile_id": pid, "protocol": "openai-chat",
                "provider_model_id": "fixture/extra", "display_name": "Вторая"}
        saved = self.api.model_cards.save_external_api({"base_revision": state["revision"], "edit": edit})
        extra = saved["saved_model_id"]
        self.select(server, write, base)
        cap, _, _ = self.tokens(server)
        available = {m["model_id"]: m["availability"] for m in cap["models"]}
        self.assertEqual((available[self.model], available[extra]), ("AVAILABLE", "NOT_APPROVED"))
        for route, payload in (("/model", {}), ("/turns", self.body())):
            status, refusal = self.http(server, "POST", base + route, {**payload, "model_ref": extra}, write)
            self.assertEqual((status, refusal["error"]["code"]), (400, "ordinary_model_not_allowed"))
        self.assertEqual([method for method, _, _ in self.calls], ["GET"])

    def test_constructor_catalog_is_read_only_scoped_and_filtered(self):
        from model_registry import CLOUDRU_WIRE_ID
        server, _, write, base, _, _ = self.app()
        url = "/ultra/model-cards/external-api"
        read = self.api.model_cards.external_api()
        pid = read["constructor"]["models"][self.model]["profile_id"]
        body = {"base_revision": read["revision"], "catalog_profile": pid}
        self.catalog_ids = [CLOUDRU_WIRE_ID, "fixture/another", "fixture/another", self.key, "bad?token"]
        self.assertEqual(self.http(server, "POST", url, body, {})[0], 403)
        status, refused = self.http(server, "POST", url, {**body,"catalog_profile": "missing"}, write)
        self.assertEqual((status, refused["error"]["code"]), (409,"check_refused"))
        self.assertFalse(self.calls)
        status, catalog = self.http(server, "POST", url, body, write)
        self.assertEqual(status, 200, catalog)
        self.assertEqual(catalog["models"], [CLOUDRU_WIRE_ID,"fixture/another"])
        self.assertIs(catalog["generation_confirmed"], False)
        self.assertEqual(self.http(server, "POST", base+"/turns", self.body(), write)[0], 403)
        self.assertEqual([(m, u.split("/")[-1]) for m,u,_ in self.calls], [("GET","models")])
        self.assertEqual(read, self.api.model_cards.external_api())

    def test_constructor_label_snapshots_old_raw_wire_replay_and_new_turn(self):
        from model_registry import CLOUDRU_WIRE_ID
        server, read, write, base, ws, _ = self.app()
        self.select(server, write, base)
        url = "/ultra/model-cards/external-api"
        data = self.api.model_cards.external_api()
        pid = data["constructor"]["models"][self.model]["profile_id"]
        def rename(label):
            body = {"edit": {"provider_id":"cloudru", "protocol":"openai-chat", "profile_id":pid,
                             "model_id":self.model, "display_name":label},
                    "base_revision":self.api.model_cards.external_api()["revision"]}
            self.assertEqual(self.http(server,"POST",url,body,write)[0],200)
        rename("Первое имя")
        first = self.body()
        status, turn = self.http(server,"POST",base+"/turns",first,write)
        self.assertEqual((status,turn.get("state")),(200,"SUCCEEDED"),turn)
        raw_root = Path(self.api.registry.get(ws).workspace_root)
        raw_files = {f:f.read_bytes() for f in raw_root.rglob("*.json") if "Первое имя".encode() in f.read_bytes()}
        self.assertTrue(raw_files)
        rename("Второе имя")
        self.assertTrue(all(f.read_bytes()==b for f,b in raw_files.items()))
        caps, _, _ = self.tokens(server)
        self.assertEqual(next(m["display_name"] for m in caps["models"] if m["model_id"]==self.model),"Второе имя")
        self.assertEqual(self.http(server,"POST",base+"/turns",first,write)[1]["turn_id"],turn["turn_id"])
        self.assertEqual(self.http(server,"POST",base+"/turns",self.body(),write)[1]["state"],"SUCCEEDED")
        page = self.http(server,"GET",base+"/messages",headers=read)[1]
        self.assertEqual([m["model"] for m in page["messages"] if m["role"]=="assistant"],["Первое имя","Второе имя"])
        self.assertEqual([json.loads(b)["model"] for m,_,b in self.calls if m=="POST"],[CLOUDRU_WIRE_ID]*2)
        self.assertEqual(page["usage_summary"]["known"]["total_tokens"],24)

    def test_cloudru_progress_during_gap_single_turn_replay_and_raw(self):
        from web_alarm.cloudru_transport import CloudRuFixture, FakeReply, WIRE_MODEL
        server, read, write, base, ws, cid = self.app()
        self.select(server, write, base)
        gap, resume = threading.Event(), threading.Event()
        posts = []
        first, last = "Начало 🌱", " конца"
        body = self.body()

        async def chunks():
            for content, stop in ((first, None), (last, "stop")):
                delta = dict(content=content, reasoning_content="private", reasoning="hidden")
                obj = dict(model=WIRE_MODEL, choices=[dict(index=0, delta=delta, finish_reason=stop)])
                data = ("data: " + json.dumps(obj, ensure_ascii=False) + "\r\n\r\n").encode()
                if not stop:
                    split = data.index("🌱".encode()) + 1
                    yield data[:split]
                    yield data[split:]
                    gap.set()
                    if not await asyncio.to_thread(resume.wait, 6):
                        raise TimeoutError
                else:
                    yield data
            yield (b'data: {"choices":[],"usage":{"prompt_tokens":5,"completion_tokens":7,'
                   b'"total_tokens":12}}\n\ndata: [DONE]\n\n')

        async def exchange(request):
            posts.append(request.method)
            return FakeReply(200, "text/event-stream", chunks())

        self.factory._cloudru_fixture = CloudRuFixture(self.key, exchange)
        url = base + "/turns/by-key/" + body["idempotency_key"]
        with ThreadPoolExecutor(1) as pool:
            flight = pool.submit(self.http, server, "POST", base + "/turns", body, write)
            try:
                self.assertTrue(gap.wait(6))
                self.assertEqual(self.http(server, "GET", url)[0], 403)
                for _ in range(2):
                    status, partial = self.http(server, "GET", url, headers=read)
                    self.assertEqual((status, partial.get("state")), (200, "ATTEMPTING"))
                    self.assertEqual(partial.get("partial_answer"), first)
                    self.assertIsNone(partial["answer"])
                    self.assertIsNone(partial["usage"])
                    self.assertNotRegex(str(partial), "hidden|private|reasoning")
                self.assertFalse(flight.done())
                root = Path(self.api.registry.get(ws).workspace_root)
                raw = core.read_chat_history_bounded(root, cid)["messages"]
                self.assertEqual([msg["text"] for msg in raw], [body["text"]])
            finally:
                resume.set()
            status, end = flight.result()
        self.assertEqual((status, end["state"], end["answer"]), (200, "SUCCEEDED", first + last))
        self.assertEqual(end["turn_id"], partial["turn_id"])
        self.assertNotIn("partial_answer", end)
        self.assertNotIn("partial_answer", self.http(server, "GET", url, headers=read)[1])
        self.assertEqual(self.http(server, "POST", base + "/turns", body, write)[1]["turn_id"], end["turn_id"])
        page = self.http(server, "GET", base + "/messages", headers=read)[1]
        self.assertEqual([msg["text"] for msg in page["messages"]], [body["text"], first + last])
        self.assertEqual(page["usage_summary"]["known"]["total_tokens"], 12)
        self.assertEqual(posts, ["POST"])

    def test_cloudru_progress_private_split_echo_and_unverified_identity(self):
        from web_alarm.cloudru_transport import FakeReply, InvalidStream, TruncatedStream, WIRE_MODEL, stream_response

        def chunk(text, model=WIRE_MODEL, stop=None):
            data = dict(choices=[dict(index=0, delta=dict(content=text, reasoning="private"), finish_reason=stop)])
            if model:
                data["model"] = model
            return ("data: " + json.dumps(data) + "\n\n").encode()

        async def read(parts, seen):
            async def chunks():
                for part in parts:
                    yield part
            reply = FakeReply(200, "text/event-stream", chunks())
            return await stream_response(reply, 65536, lambda: False, self.key, progress=seen.append)

        cases = [
            ([chunk("unverified", None), chunk("bad", "foreign")], InvalidStream, ""),
            ([chunk("abc", stop="length")], InvalidStream, ""),
            ([chunk("\ud800")], InvalidStream, ""),
            ([chunk("ok"), b"data: {bad}\n\n"], InvalidStream, "ok"),
            ([chunk("ok"), chunk("bad", "foreign")], InvalidStream, "ok"),
            ([chunk("ok")], TruncatedStream, "ok"),
        ]
        for split in range(1, len(self.key)):
            cases.append(([chunk("safe " + self.key[:split]), chunk(self.key[split:])], InvalidStream, "safe "))
        cases.append(([chunk("safe ")] + [chunk(c) for c in self.key], InvalidStream, "safe "))
        for index, (parts, error, visible) in enumerate(cases):
            with self.subTest(case=index):
                seen = []
                with self.assertRaises(error):
                    asyncio.run(read(parts, seen))
                self.assertEqual("".join(seen), visible)
        seen = []
        final = asyncio.run(read([chunk("🙂", None), chunk("okOFF"), chunk("!", stop="stop"),
                                  b"data: [DONE]\n\n"], seen))
        self.assertEqual(seen, ["🙂ok", "OFF!"])
        self.assertEqual(final["choices"][0]["message"]["content"], "🙂okOFF!")

    def test_cloudru_failed_and_uncertain_progress_cannot_become_a_reply(self):
        from web_alarm.cloudru_transport import CloudRuFixture, FakeReply, WIRE_MODEL
        original = self.factory._cloudru_fixture
        for failure, expected in ((401, "FAILED"), (429, "FAILED"), ("timeout", "UNKNOWN"),
                                  ("cut", "UNKNOWN"), ("invalid", "FAILED"), ("cancel", "UNKNOWN")):
            with self.subTest(failure=failure):
                self.factory._cloudru_fixture = original
                server, read, write, base, ws, cid = self.app()
                self.select(server, write, base)
                request = self.body()
                by_key = base + "/turns/by-key/" + request["idempotency_key"]
                posts, paused, release = [], threading.Event(), threading.Event()

                async def chunks():
                    obj = dict(model=WIRE_MODEL, choices=[dict(index=0, delta=dict(content="unfinished"))])
                    yield ("data: " + json.dumps(obj) + "\n\n").encode()
                    if failure == "timeout":
                        raise TimeoutError
                    if failure == "cancel":
                        paused.set()
                        await asyncio.to_thread(release.wait, 6)
                    if failure in ("invalid", "cancel"):
                        yield b"data: {bad}\n\n"

                async def exchange(req):
                    posts.append(req.method)
                    return FakeReply(failure if type(failure) is int else 200, "text/event-stream", chunks())

                self.factory._cloudru_fixture = CloudRuFixture(self.key, exchange)
                with ThreadPoolExecutor(1) as pool:
                    flight = pool.submit(self.http, server, "POST", base + "/turns", request, write)
                    if failure == "cancel":
                        try:
                            self.assertTrue(paused.wait(6))
                            active = self.http(server, "GET", by_key, headers=read)[1]
                            self.assertEqual(active["partial_answer"], "unfinished")
                            path = base + "/turns/" + active["turn_id"] + "/cancel"
                            status, cancelled = self.http(server, "POST", path, {}, write)
                            self.assertEqual((status, cancelled["state"]), (200, "UNKNOWN"))
                            self.assertNotIn("partial_answer", cancelled)
                        finally:
                            release.set()
                    status, result = flight.result()
                self.assertEqual((status, result.get("state")), (200, expected))
                if type(failure) is int:
                    self.assertEqual(result["diagnostic_code"], "provider_http_" + str(failure))
                for view in (result, self.http(server, "GET", by_key, headers=read)[1],
                             self.http(server, "POST", base + "/turns", request, write)[1]):
                    self.assertEqual(view["state"], expected)
                    self.assertIsNone(view["answer"])
                    self.assertNotIn("partial_answer", view)
                self.assertEqual(posts, ["POST"])
                root = Path(self.api.registry.get(ws).workspace_root)
                self.assertEqual([r["role"] for r in core.read_chat_history_bounded(root, cid)["messages"]], ["user"])

    def test_cloudru_stream_standard_turn_reopen_and_ledger(self):
        server, read, write, base, ws, chat_id = self.app()
        self.assertEqual(self.check_model(server, {})[0], 403)
        self.assertEqual(self.http(server, "POST", base + "/turns", self.body(), write)[0], 403)
        self.select(server, write, base)
        caps, _, _ = self.tokens(server)
        entries = [model for model in caps["models"] if model["model_id"] == self.model]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["availability"], "AVAILABLE")
        body = self.body()
        status, result = self.http(server, "POST", base + "/turns", body, write)
        self.assertEqual((status, result.get("state"), result.get("answer")), (200, "SUCCEEDED", "Привет"), result)
        self.assertEqual(result["execution_mode"], "CLOUDRU_OFFLINE")
        self.assertEqual(result["usage"]["total_tokens"], 12)
        sent = json.loads(self.calls[1][2])
        self.assertIs(sent["stream"], True)
        self.assertEqual(sent["stream_options"], {"include_usage": True})
        self.assertEqual([method for method, _, _ in self.calls], ["GET", "POST"])
        root = Path(self.api.registry.get(ws).workspace_root)
        wid = core.read_workspace_identity_bounded(root)["workspace_id"]
        receipt, envelope = BudgetLedger(root, wid).reservation(result["attempt_id"])
        self.assertEqual(receipt.record.state, policy.KNOWN_TERMINAL)
        self.assertEqual(envelope["wire_utf8"].encode(), self.calls[1][2])
        self.assertEqual(len(runs.load_workspace_run_index(root)["runs"]), 1)
        # Reopen through normal STANDARD without a Cloud.ru execution fixture.
        reopened = self.serve()
        _, other_read, other_write = self.tokens(reopened)
        status, page = self.http(reopened, "GET", base + "/messages", headers=other_read)
        self.assertEqual(status, 200)
        self.assertEqual([item["text"] for item in page["messages"]], [body["text"], "Привет"])
        self.assertEqual(page["usage_summary"]["known"]["total_tokens"], 12)
        self.assertEqual(self.http(reopened, "POST", base + "/turns", body, other_write)[1]["turn_id"], result["turn_id"])
        self.assertEqual(len(self.calls), 2)
        self.assertTrue(all(self.key.encode() not in path.read_bytes() for path in self.root.rglob("*") if path.is_file()))

    def test_cloudru_truncated_stream_stays_unknown_without_resend(self):
        server, read, write, base, _, _ = self.app()
        self.select(server, write, base)
        self.truncate = True
        body = self.body()
        status, result = self.http(server, "POST", base + "/turns", body, write)
        self.assertEqual((status, result.get("state")), (200, "UNKNOWN"))
        self.assertIsNone(result["answer"])
        self.assertEqual(self.http(server, "POST", base + "/turns", body, write)[1]["state"], "UNKNOWN")
        self.assertEqual(len(self.calls), 2)

    def test_cloudru_no_catalog_or_authority_never_dispatches(self):
        server, read, write, base, _, _ = self.app()
        self.catalog_ids = ["unknown-model"]
        self.assertEqual(self.check_model(server, write)[1]["outcome"], "MODEL_UNAVAILABLE")
        self.assertEqual(self.http(server, "POST", base + "/model", {"model_ref": self.model}, write)[0], 400)
        normal, _, normal_write, normal_base, _, _ = self.app(factory=False)
        self.assertNotEqual(self.check_model(normal, normal_write)[0], 200)
        self.assertEqual(self.http(normal, "POST", normal_base + "/turns", self.body(), normal_write)[0], 403)
        self.assertEqual([method for method, _, _ in self.calls], ["GET"])

    def test_cloudru_redirect_and_foreign_model_fail_closed(self):
        for flag in ("redirect", "foreign_model"):
            with self.subTest(flag=flag):
                server, _, write, base, _, _ = self.app()
                self.select(server, write, base)
                setattr(self, flag, True)
                try:
                    before = len(self.calls)
                    status, outcome = self.http(server, "POST", base + "/turns", self.body(), write)
                    self.assertEqual((status, outcome.get("state")), (200, "FAILED"))
                    self.assertIsNone(outcome["answer"])
                    self.assertEqual(len(self.calls), before + 1)
                finally:
                    setattr(self, flag, False)

    def test_cloudru_cancel_while_streaming_discards_answer(self):
        server, read, write, base, _, _ = self.app()
        self.select(server, write, base)
        reached, release = threading.Event(), threading.Event()

        async def hold():
            reached.set()
            await asyncio.to_thread(release.wait, 8)

        self.chunk_gate = hold
        body = self.body()
        with ThreadPoolExecutor(1) as pool:
            pending = pool.submit(self.http, server, "POST", base + "/turns", body, write)
            try:
                self.assertTrue(reached.wait(5))
                status, state = self.http(server, "GET", base + "/turns/by-key/" + body["idempotency_key"],
                                          headers=read)
                self.assertEqual((status, state["state"]), (200, "ATTEMPTING"))
                status, cancelled = self.http(server, "POST", base + "/turns/" + state["turn_id"] + "/cancel", {}, write)
                self.assertEqual((status, cancelled["state"]), (200, "UNKNOWN"))
            finally:
                release.set()
            status, result = pending.result(8)
        self.assertEqual((status, result["state"]), (200, "UNKNOWN"))
        self.assertIsNone(result["answer"])
        self.assertEqual([item["role"] for item in self.http(server, "GET", base + "/messages", headers=read)[1]["messages"]],
                         ["user"])


class OrdinaryTerminalBindingTests(s5.Fixture):
    def test_changed_binding_after_sent_keeps_liability_and_reopens_unknown(self):
        fixture = transport.OfflineHTTPFixture(body=b'{}')
        self.service = OrdinaryCoreChatService(self.registry, self.root, http_fixture=fixture)
        ws, cid = self.create_chat('Terminal binding')
        root = Path(self.registry.get(ws).workspace_root)
        wid = core.read_workspace_identity_bounded(root)['workspace_id']
        ledger = BudgetLedger(root, wid)
        body = self.body('original request')
        token = transport.OfflineHTTPFixture.token
        sent = []

        async def change_transport(client):
            value = await token(client)
            sent.append(ledger.recover().attempts[0])
            self.service._owners[(wid, cid)][1]._offline_adapter._transport = object()
            return value

        with patch.object(transport.OfflineHTTPFixture, 'token', change_transport):
            with self.assertRaises(UltraChatError) as refusal:
                self.service.submit_turn(ws, cid, body)
        self.assertEqual((refusal.exception.status, refusal.exception.code), (409, 'ordinary_binding_changed'))
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0].state, policy.SENT)
        self.assertGreater(sent[0].liability_tokens, 0)
        reopened = OrdinaryCoreChatService(self.registry, self.root, http_fixture=fixture)
        self.assertEqual(reopened.submit_turn(ws, cid, body)['state'], 'UNKNOWN')
        self.assertEqual(ledger.recover().attempts, tuple(sent))
        self.assertEqual([row['role'] for row in core.load_chat_messages(root, cid)], ['user'])
        self.assertEqual(fixture.requests, [])
        self.assertEqual(fixture.token_calls, 1)


class ApplicationTests(s5.Fixture):
    serve = s5.HttpAndTkTests.serve
    http = s5.HttpAndTkTests.http
    tokens = s5.HttpAndTkTests.tokens

    def setUp(self):
        super().setUp()
        self.api = WebAlarmApi(self.root / 'registry')
        self.service = OrdinaryCoreChatService(self.api.registry, self.root)
        self.fixture = transport.OfflineHTTPFixture(body=json.dumps({
            'choices':[{'message':{'role':'assistant','content':'H35 synthetic answer'}}],
            'usage':{'prompt_tokens':7,'completion_tokens':5,'total_tokens':12}}).encode())
        self.factory = OrdinaryProviderFactory.offline_application(self.api.registry, self.root, self.fixture)
        oauth = patch.object(legacy, 'get_access_token', side_effect=AssertionError('REAL OAuth forbidden'))
        self.oauth = oauth.start(); self.addCleanup(oauth.stop)
        self.addCleanup(self.oauth.assert_not_called)

    def application(self, **kwargs):
        _,workspace=self.service.create_workspace({'title':'H35 isolated normal application'})
        ws,cid=workspace['wa_workspace_id'],'chat_'+uuid4().hex
        server = self.serve(ordinary_factory=self.factory, **kwargs)
        cap,read,write = self.tokens(server)
        self.assertEqual(self.http(server,'POST',f'/ultra/chat/workspaces/{ws}/chats',
            {'chat_id':cid,'initialize_workspace':True},write)[0],201)
        base = f'/ultra/chat/workspaces/{ws}/chats/{cid}'
        root = Path(self.api.registry.get(ws).workspace_root)
        wid = core.read_workspace_identity_bounded(root)['workspace_id']
        return ws,cid,server,cap,read,write,base,root,wid

    def test_limit_previous_answer_before_attempt_and_settings(self):
        ws,cid,server,_,read,write,base,root,wid = self.application()
        answer = 'я' * 1022 + '🌱x'
        self.assertEqual(len(answer.encode()),2049)
        self.fixture.body=json.dumps({'choices':[{'message':{'role':'assistant','content':answer}}]},
                                     ensure_ascii=False).encode()
        status,turn=self.http(server,'POST',base+'/turns',self.body('one'),write)
        self.assertEqual((status,turn.get('state')),(200,'SUCCEEDED'))
        self.assertEqual(self.http(server,'GET',base+'/settings?limits=1')[0],403)
        self.assertEqual(self.http(server,'POST',base+'/settings?limits=1',{},write)[0],400)
        caps=self.http(server,'GET',base+'/settings?limits=1',headers=read)[1]['limits']
        self.assertNotIn(answer,str(caps))
        self.assertEqual((caps['http_bytes'],caps['question_bytes'],caps['request']['max_request_bytes']),
                         (4096,2048,8192))
        self.assertEqual((caps['usage']['assistant'],caps['usage']['messages'],caps['usage']['files']),(2049,4,2))
        self.assertEqual(caps['history']['max_message_files'],2000)
        self.assertEqual(caps['context']['max_message_files'],256)
        self.assertEqual(caps['history']['max_history_bytes'],64*1024*1024)
        self.assertEqual(caps['context']['max_history_bytes'],8*1024*1024)
        status,refused=self.http(server,'POST',base+'/turns',self.body('?'),write)
        self.assertEqual((status,refused['error']['code'],refused['error']['details']['reason']),
                         (400,'limit_assistant','2049/2048'))
        self.assertEqual((len(self.fixture.requests),len(BudgetLedger(root,wid).recover().attempts)),(1,1))
        self.assertEqual(len(core.load_chat_messages(root,cid)),2)

    def test_limit_question_system_and_outer_http(self):
        _,cid,server,_,read,write,base,root,wid=self.application()
        for size in (2047,2048,2049):
            body=self.body('x'*size)
            status,reply=self.http(server,'POST',base+'/turns',body,write)
            if size>2048:
                self.assertEqual((status,reply['error']['code']),(400,'limit_question'))
            else:
                self.assertEqual((status,reply.get('state')),(200,'SUCCEEDED'))
        system=root/core.ULTRA_DIRNAME/core.PROJECT_CONTEXT_NAME
        system.write_bytes(b's'*2049)
        status,reply=self.http(server,'POST',base+'/turns',self.body('?'),write)
        self.assertEqual((status,reply['error']['code']),(400,'limit_system'))
        system.write_bytes(b's'*2048)
        self.assertEqual(self.http(server,'GET',base+'/settings?limits=1',headers=read)[1]['limits']['usage']['system'],2048)
        # Isolate the browser HTTP cap from JSON, message and context limits.
        for n in (4095,4096,4097):
            body = {'compression_threshold_tokens':1,'answer_tokens':1,'padding':''}
            body['padding']=' '* (n-len(json.dumps(body).encode()))
            self.assertEqual(len(json.dumps(body).encode()),n)
            status,reply=self.http(server,'POST',base+'/settings',body,write)
            self.assertEqual((status,reply['error']['code']),
                             (413,'request_too_large') if n>4096 else (400,'invalid_chat_settings'))
        self.assertEqual((len(self.fixture.requests),len(BudgetLedger(root,wid).recover().attempts)),(2,2))

    def test_limit_message_count_and_serialization(self):
        from web_alarm.ordinary_chat_bridge import ORDINARY_LIMITS
        from web_alarm import cloudru_transport as cloud
        from dataclasses import replace
        pair=[{'role':'user','content':'код'}, {'role':'assistant','content':'🌱'}]
        system=[{'role':'system','content':'S'}]
        def direct(context,text,limits):
            return chat.prepare_request(context=context,user_text=text,context_ref='ref',limits=limits,model_id=MODEL_ID)
        for count in (15,16):
            context=system+pair*count
            if count==15:
                self.assertEqual(len(direct(context,'?',ORDINARY_LIMITS).messages),32)
            else:
                with self.assertRaises(chat.LimitExceeded) as rejected:
                    direct(context,'?',ORDINARY_LIMITS)
                self.assertEqual((rejected.exception.kind,rejected.exception.used),('messages',34))
        for size in (2047,2048,2049):
            text='🌱'*511+'x'*(size-2044)
            self.assertEqual(len(text.encode()),size)
            if size>2048:
                with self.assertRaises(chat.LimitExceeded) as error:
                    direct([],text,ORDINARY_LIMITS)
                self.assertEqual(error.exception.kind,'question')
            else:
                self.assertEqual(direct([],text,ORDINARY_LIMITS).messages[-1].content,text)
        for ceiling in (1024,4096,8192):
            limits=replace(ORDINARY_LIMITS,max_request_bytes=ceiling)
            for via_cloud in (True,False):
                def prepare(text):
                    return cloud.prepare([],text,'ref',limits) if via_cloud else direct([],text,limits)
                def size(result):
                    return len(policy.serialize_request_body(cloud.payload(result) if via_cloud else result.payload))
                overhead=size(prepare('a'))-1
                for n in (ceiling-1,ceiling,ceiling+1):
                    # A control byte is escaped as six bytes of JSON.
                    q,r=divmod(n-overhead,6)
                    text='\x01'*q+'x'*r
                    if n<=ceiling:
                        self.assertEqual(size(prepare(text)),n)
                    else:
                        with self.assertRaises(chat.LimitExceeded) as cause:
                            prepare(text)
                        self.assertEqual((cause.exception.kind,cause.exception.used),('request',n))

    def test_limit_metadata_preserves_readable_chat(self):
        _,cid,server,_,read,write,base,root,wid=self.application()
        path=root/core.ULTRA_DIRNAME/'chats'/cid/'metadata.json'
        m={**json.loads(path.read_bytes()),'fixture_padding':''}
        m['fixture_padding']='x'*(core.DEFAULT_READ_LIMITS.max_chat_metadata_bytes-len(core._json_bytes(m)))
        before=core._json_bytes(m)
        path.write_bytes(before)
        self.assertEqual(self.http(server,'GET',base+'/settings',headers=read)[0],200)
        for route,body in (('/settings',dict(compression_threshold_tokens=123,answer_tokens=5)),
                           ('/model',dict(model_ref='gigachat_ultra')),('/turns',self.body('?'))):
            status,reply=self.http(server,'POST',base+route,body,write)
            self.assertEqual((status,reply['error']['code']),(400,'limit_metadata'))
            self.assertEqual(path.read_bytes(),before)
        self.assertEqual(len(self.fixture.requests),0)
        self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),0)

    def test_limit_context_files_do_not_block_browsing(self):
        ws,cid,server,_,read,write,base,root,wid=self.application()
        # Feed the exact same synthetic Workspace to STANDARD's archive reader.
        # The HTTP fixture's Stage 5 verifier has a separate 1 MiB RAW limit.
        viewer=self.serve()
        _,viewer_read,_=self.tokens(viewer)
        directory=root/core.ULTRA_DIRNAME/'chats'/cid/'messages'
        unit=1024**2
        def raw(seq,size):
            mid='msg_'+str(seq).zfill(32)
            row=dict(workspace_id=wid,chat_id=cid,schema_version=1,message_id=mid,raw_seq=seq,
                     created_at='2026-01-01T00:00:00Z',role='user',original_text='?')
            wire=json.dumps(row).encode()
            self.assertLessEqual(len(wire),size)
            (directory/(mid+'.json')).write_bytes(wire.ljust(size))
        def usage():
            return self.http(server,'GET',base+'/settings?limits=1',headers=read,timeout=45)[1]['limits']['usage']
        def check(reason,total):
            self.assertEqual(usage().get('issue'),reason)
            status,reply=self.http(server,'POST',base+'/turns',self.body('?'),write,timeout=45)
            self.assertEqual((status,reply['error']['code']),(400,reason))
            status,page=self.http(viewer,'GET',base+'/messages?limit=1',headers=viewer_read,timeout=45)
            self.assertEqual((status,page.get('history_state'),page.get('total_messages')),(200,'complete',total))
        raw(1,unit-1)
        self.assertEqual(usage()['bytes'],unit-1)
        raw(1,unit+1)
        check('limit_context_file',1)
        for i in range(1,9):
            raw(i,unit)
        self.assertEqual(usage()['bytes'],8*unit)
        raw(8,unit-512+1)
        raw(9,512)
        check('limit_context_total',9)
        for i in range(1,257):
            raw(i,512)
        self.assertEqual(usage()['files'],256)
        raw(257,512)
        check('limit_context_files',257)
        self.assertEqual(len(self.fixture.requests),0)
        self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),0)

    def test_standard_exact_wire_terminal_history_usage_model_and_reopen(self):
        ws,cid,server,cap,read,write,base,root,wid = self.application()
        self.assertIsNone(server.web_alarm_offline_chat)
        self.assertIs(type(server.web_alarm_ultra_chat), OrdinaryApplicationChatService)
        self.assertNotIn('data-stage5-offline="true"', self.http(server,'GET','/')[1])
        self.assertEqual(self.http(server,'GET','/status')[0],200)
        self.assertEqual(cap['mode'],'ORDINARY'); self.assertFalse(cap['real_available'])
        self.assertEqual(cap['release_holds'],list(RELEASE_HOLDS))
        self.assertEqual(self.http(server,'POST','/ultra/chat/workspaces',{'title':'forbidden'},write)[0],405)
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':MODEL_ID},write)[0],200)
        self.assertTrue(self.http(server,'GET',base+'/model',headers=read)[1]['persisted'])
        body = self.body('Hello 🌍')
        seen=[]; original=httpx.MockTransport.handle_async_request
        async def observe(mock, request):
            ledger=BudgetLedger(root,wid); saved=ledger.recover().attempts[-1]
            self.assertEqual(saved.state,policy.SENT)
            _,env=ledger.reservation(saved.attempt_id)
            self.assertEqual(env['wire_utf8'].encode(),request.content)
            self.assertEqual(json.loads(request.content)['model'],'GigaChat-2-Pro')
            seen.append(hashlib.sha256(request.content).hexdigest())
            return await original(mock,request)
        with patch.object(httpx.MockTransport,'handle_async_request',observe):
            status,result=self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual((status,result['state'],result['mode']),(200,'SUCCEEDED','ORDINARY'))
        self.assertEqual(result['execution_mode'],'OFFLINE_APPLICATION')
        self.assertEqual(self.fixture.token_calls,1); self.assertEqual(len(seen),1)
        page=self.http(server,'GET',base+'/messages?limit=50',headers=read)[1]
        self.assertEqual([m['text'] for m in page['messages']],['Hello 🌍','H35 synthetic answer'])
        self.assertEqual(page['usage_summary']['known']['total_tokens'],12)
        self.assertTrue(page['usage_summary']['synthetic'])
        self.assertEqual(BudgetLedger(root,wid).recover().attempts[-1].state,policy.KNOWN_TERMINAL)
        # New server/service instance: durable Turn, model, RAW and usage, no resend.
        second=self.serve(ordinary_factory=self.factory)
        _,r2,w2=self.tokens(second)
        self.assertEqual(self.http(second,'POST',base+'/turns',body,w2)[1],result)
        self.assertEqual(self.http(second,'GET',base+'/model',headers=r2)[1]['model_ref'],MODEL_ID)
        self.assertEqual(self.http(second,'GET',base+'/turns/latest',headers=r2)[1]['turn'],result)
        self.assertEqual(self.fixture.token_calls,1)
        if os.environ.get('H35_TRACE'):
            Path(os.environ['H35_TRACE']).write_text(json.dumps(dict(entrypoint='web_alarm.server.create_server',
                normal_dom=True,mode=cap['mode'],physical_synthetic_posts=len(seen),wire_sha256=seen,
                terminal='KNOWN_TERMINAL',history_messages=2,usage_total=12,reopen_no_resend=True)),encoding='utf-8')

    def test_evm_disable_blocks_new_send_but_keeps_chat_history_and_accepted_replay(self):
        ws,cid,server,cap,read,write,base,root,wid = self.application()
        model = self.body('first offline answer')
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':MODEL_ID},write)[0],200)
        first_status,first = self.http(server,'POST',base+'/turns',model,write)
        self.assertEqual((first_status,first['state']),(200,'SUCCEEDED'))
        api = server.web_alarm_api
        rev = api.model_cards.catalog()['settings']['revision']
        api.dispatch('POST', '/ultra/model-cards/'+MODEL_ID+'/enabled',
                     {'base_revision':rev,'enabled':False})
        self.assertFalse(self.http(server,'GET',base+'/model',headers=read)[1]['enabled'])
        self.assertNotIn(MODEL_ID,{m['model_id'] for m in self.http(server,'GET','/ui/ultra-chat/capability')[1]['turn_test']['models']})
        denied = self.body('must not send')
        self.assertEqual(self.http(server,'POST',base+'/turns',denied,write)[0],403)
        self.assertEqual(self.fixture.token_calls,1)
        self.assertEqual(self.http(server,'POST',base+'/turns',model,write)[1]['turn_id'],first['turn_id'])
        self.assertEqual(self.fixture.token_calls,1)
        page = self.http(server,'GET',base+'/messages?limit=50',headers=read)[1]
        self.assertEqual([m['text'] for m in page['messages']],['first offline answer','H35 synthetic answer'])
        for spec in api.model_cards.catalog()['cards']:
            if spec['enabled']:
                api.model_cards.set_enabled(spec['model_id'],
                    {'base_revision':api.model_cards.catalog()['settings']['revision'],'enabled':False})
        reopened = self.serve(ordinary_factory=self.factory)
        _,read2,write2 = self.tokens(reopened)
        self.assertEqual(reopened.web_alarm_api.model_cards.catalog()['cards'][0]['enabled'],False)
        self.assertEqual(self.http(reopened,'GET','/ui/ultra-chat/capability')[1]['turn_test']['models'],[])
        self.assertEqual(self.http(reopened,'GET',base+'/messages?limit=50',headers=read2)[1]['messages'],page['messages'])
        reopened.web_alarm_api.model_cards.set_enabled('gigachat_2',
            {'base_revision':reopened.web_alarm_api.model_cards.catalog()['settings']['revision'],'enabled':True})
        self.assertEqual(self.http(reopened,'POST',base+'/model',{'model_ref':'gigachat_2'},write2)[0],200)
        self.assertEqual(self.http(reopened,'POST',base+'/turns',self.body('continue','gigachat_2'),write2)[0],200)
        self.assertEqual(self.fixture.token_calls,2)

    def test_all_models_off_refuses_provider_start_before_oauth(self):
        for spec in self.api.model_cards.catalog()['cards']:
            self.api.model_cards.set_enabled(spec['model_id'],
                {'base_revision':self.api.model_cards.catalog()['settings']['revision'],'enabled':False})
        service = OrdinaryApplicationChatService(self.api.registry, OrdinaryProviderFactory(), api=self.api)
        with self.assertRaises(UltraChatError) as caught:
            service.start_live({'confirmation':'GIGACHAT 6'})
        self.assertEqual(caught.exception.code,'no_enabled_models')
        self.oauth.assert_not_called()

    def test_standard_personal_chat_without_live_is_local_and_durable(self):
        server = self.serve()
        cap, read, write = self.tokens(server)
        root = self.api.registry.storage_root / 'personal_chats'
        self.assertFalse(root.exists())
        self.assertFalse(cap['available'])
        self.assertIsNone(cap['personal_workspace_id'])
        self.assertEqual(self.http(server, 'POST', '/ultra/chat/personal', {})[0], 403)
        self.assertFalse(root.exists())
        self.assertEqual(self.http(server, 'POST', '/ultra/chat/personal', {'real': True}, write)[0], 400)
        self.assertFalse(root.exists())
        status, created = self.http(server, 'POST', '/ultra/chat/personal', {}, write)
        self.assertEqual(status, 201)
        self.assertTrue(created['created'])
        ws = created['wa_workspace_id']
        self.assertEqual(self.http(server, 'GET', '/ui/ultra-chat/capability')[1]['turn_test']['personal_workspace_id'], ws)
        self.assertEqual(self.http(server, 'POST', '/ultra/chat/personal', {}, write),
                         (200, {'wa_workspace_id': ws, 'created': False}))
        chats = self.http(server, 'GET', '/ultra/chat/workspaces/' + ws + '/chats', headers=read)[1]
        self.assertEqual(len(chats['chats']), 1)
        cid = chats['chats'][0]['chat_id']
        self.assertEqual(self.http(server, 'POST', f'/ultra/chat/workspaces/{ws}/chats/{cid}/turns',
                         self.body('never send'), write)[0], 403)
        self.oauth.assert_not_called()
        reopened = self.serve()
        _, second_read, _ = self.tokens(reopened)
        other = self.http(reopened, 'GET', '/ultra/chat/workspaces/' + ws + '/chats', headers=second_read)[1]
        self.assertEqual(other['chats'], chats['chats'])
        self.assertEqual(len(core.list_chats_bounded(root)['chats']), 1)

    def test_standard_legacy_history_without_test_turn_is_readable_and_unchanged(self):
        # Reproduce old Tk/Ultra RAW with no TEST_OFFLINE Turn, producer or
        # optional audit enrollment. Before the fix STANDARD returned HTTP 503.
        ws, cid = self.create_chat('legacy read only')
        root = Path(self.api.registry.get(ws).workspace_root)
        core.append_raw_message(root, cid, 'user', 'Старый вопрос')
        core.append_raw_message(root, cid, 'assistant', 'Старый ответ')
        core.append_raw_message(root, cid, 'assistant', 'RUN STATUS: FAILED\nLegacy failure')
        files = list((root / '.ultra' / 'chats' / cid / 'messages').glob('*.json'))
        raw_before = {p.name: p.read_bytes() for p in files}
        server = self.serve()
        cap, read, write = self.tokens(server)
        self.assertFalse(cap['real_available'])
        base = f'/ultra/chat/workspaces/{ws}/chats/{cid}'
        status, page = self.http(server, 'GET', base + '/messages?limit=50', headers=read)
        self.assertEqual(status, 200)
        self.assertEqual(page['history_state'], 'complete')
        self.assertEqual([m['text'] for m in page['messages']],
                         ['Старый вопрос', 'Старый ответ', 'RUN STATUS: FAILED\nLegacy failure'])
        self.assertEqual([m['outcome'] for m in page['messages']], ['request', 'legacy', 'failed'])
        self.assertFalse(page['usage_summary']['available'])
        self.assertFalse(page['usage_summary']['synthetic'])
        self.assertEqual({p.name: p.read_bytes() for p in files}, raw_before)
        # A second process reads the same RAW without a migration or provider call.
        second = self.serve()
        _, read2, _ = self.tokens(second)
        self.assertEqual(self.http(second, 'GET', base + '/messages?limit=50', headers=read2),
                         (200, page))
        self.assertEqual(self.http(second, 'POST', base + '/turns',
                                  self.body('no REAL'), write)[0], 403)
        # Stage 5 itself must still reject unverified old RAW as TEST evidence.
        strict = self.serve(offline_chat=s5.OfflineUltraChatService(self.api.registry, self.root))
        _, test_read, _ = self.tokens(strict)
        rejected, detail = self.http(strict, 'GET', base + '/messages?limit=50', headers=test_read)
        self.assertEqual(rejected, 503)
        self.assertEqual(detail['error']['code'], 'offline_history_invalid')
        self.oauth.assert_not_called()

    def test_freeze_checks_new_history_after_preparation_and_before_dispatch(self):
        ws,cid,server,_,_,write,base,root,wid=self.application()
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':MODEL_ID},write)[0],200)
        prepare=core._prefetch_raw_positions
        inserted=[]
        def change(*args):
            self.assertFalse(core._held_writer_locks())
            result=prepare(*args)
            if not inserted:
                with patch.object(core,'_prefetch_raw_positions',prepare):
                    inserted.append(core.append_raw_message(root,cid,'assistant','unverified'))
            return result
        body=dict(text='must not send',idempotency_key=uuid4().hex,model_ref=MODEL_ID)
        with patch.object(core,'_prefetch_raw_positions',change), patch.object(httpx.MockTransport,'handle_async_request') as wire:
            status,_=self.http(server,'POST',base+'/turns',body,write)
            self.assertIn(status,(400,503))
            wire.assert_not_called()
        self.assertEqual(len(inserted),1)
        self.assertEqual(self.fixture.token_calls,0)
        self.assertEqual([m['role'] for m in core.load_chat_messages(root,cid)],['assistant'])

    def test_numbered_turns_keep_http_and_next_wire_in_publication_order(self):
        from web_alarm.turn_service import identities
        ws, cid, server, _, read, write, base, root, wid = self.application()
        self.assertEqual(self.http(server, 'POST', base+'/model', {'model_ref': MODEL_ID}, write)[0], 200)
        # Choose genuine Turn keys whose user IDs would put Q2 before Q1 on a tie.
        keys = sorted((format(i, '032x') for i in range(3)),
                      key=lambda key: identities(wid, cid, key)['user_message_id'], reverse=True)
        calls = []
        original = httpx.MockTransport.handle_async_request
        async def observe(mock, request):
            calls.append(json.loads(request.content)['messages'])
            return await original(mock, request)
        expected = []
        with patch.object(httpx.MockTransport, 'handle_async_request', observe), \
             patch.object(core, '_utc_now_iso', return_value='2026-01-01T00:00:00+00:00'):
            for i, key in enumerate(keys, 1):
                body = dict(text='Q'+str(i), idempotency_key=key, model_ref=MODEL_ID)
                status, result = self.http(server, 'POST', base+'/turns', body, write)
                self.assertEqual((status, result.get('state')), (200, 'SUCCEEDED'))
                expected.extend([result['user_message_id'], result['assistant_message_id']])
                again = self.http(server, 'POST', base+'/turns', body, write)
                self.assertEqual((again[0], again[1]['turn_id']), (200, result['turn_id']))
        self.assertEqual(len(calls), 3, 'a replay must not dispatch')
        self.assertEqual([m['content'] for m in calls[-1] if m['role']=='user'], ['Q1','Q2','Q3'])
        self.assertEqual([m['role'] for m in calls[-1] if m['role']!='system'],
                         ['user','assistant','user','assistant','user'])
        reopened = self.serve()
        _, second_read, _ = self.tokens(reopened)
        status, page = self.http(reopened, 'GET', base+'/messages?limit=50', headers=second_read)
        self.assertEqual(status, 200)
        self.assertEqual([m['message_id'] for m in page['messages']], expected)
        self.assertEqual(len(core.load_chat_messages(root, cid)), 6)
        card = json.loads((root/'.ultra/chats'/cid/'metadata.json').read_bytes())
        self.assertEqual((card['raw_seq_reserved'], card['ordinary_chat_model']), (6, MODEL_ID))

    def test_standard_handwritten_legacy_prefix_and_test_refusal(self):
        ws, cid = self.create_chat('old files')
        root = Path(self.api.registry.get(ws).workspace_root)
        wid = core.read_workspace_identity_bounded(root)['workspace_id']
        folder = root/'.ultra/chats'/cid/'messages'
        old = {}
        for n, role, text in [(2,'assistant','RUN STATUS: FAILED\nold'), (1,'user','old question')]:
            mid = 'msg_'+str(n)*32
            path = folder/(mid+'.json')
            old[path] = json.dumps(dict(workspace_id=wid, chat_id=cid, message_id=mid, role=role,
                                        original_text=text, created_at='2999-01-01T00:00:00+00:00')).encode()
            path.write_bytes(old[path])
        core.append_raw_message(root, cid, 'user', 'new')
        url = f'/ultra/chat/workspaces/{ws}/chats/{cid}/messages?limit=50'
        server = self.serve()
        _, read, _ = self.tokens(server)
        status, page = self.http(server, 'GET', url, headers=read)
        self.assertEqual((status, page['history_state']), (200, 'complete'))
        self.assertEqual([m['text'] for m in page['messages']], ['old question','RUN STATUS: FAILED\nold','new'])
        self.assertEqual([m['outcome'] for m in page['messages']], ['request','failed','request'])
        strict = self.serve(offline_chat=s5.OfflineUltraChatService(self.api.registry, self.root))
        _, read, _ = self.tokens(strict)
        status, detail = self.http(strict, 'GET', url, headers=read)
        self.assertEqual((status, detail['error']['code']), (503, 'offline_history_invalid'))
        self.assertEqual({path:path.read_bytes() for path in old}, old)

    def test_standard_partial_legacy_history_keeps_good_raw_visible(self):
        ws, cid = self.create_chat('legacy partial')
        root = Path(self.api.registry.get(ws).workspace_root)
        core.append_raw_message(root, cid, 'user', 'Сохранившееся сообщение')
        broken = root / '.ultra' / 'chats' / cid / 'messages' / ('msg_' + 'f' * 32 + '.json')
        broken.write_text('{corrupted', encoding='utf-8')
        server = self.serve()
        _, read, _ = self.tokens(server)
        status, page = self.http(server, 'GET',
                                 f'/ultra/chat/workspaces/{ws}/chats/{cid}/messages?limit=50',
                                 headers=read)
        self.assertEqual(status, 200)
        self.assertEqual(page['history_state'], 'partial')
        self.assertEqual([m['text'] for m in page['messages']], ['Сохранившееся сообщение'])
        self.assertTrue(page['excluded'])
        self.assertEqual(broken.read_text(encoding='utf-8'), '{corrupted')
        self.oauth.assert_not_called()

    def test_default_standard_hold_before_turn_raw_token_or_network(self):
        ws,cid = self.create_chat('HOLD')
        server=self.serve();cap,read,write=self.tokens(server)
        base=f'/ultra/chat/workspaces/{ws}/chats/{cid}'
        root=Path(self.api.registry.get(ws).workspace_root)
        before={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
        for extra in ({},{'real':True},{'scope':'GIGACHAT_API_PERS'}, {'authority':{}}, {'endpoint':legacy.CHAT_URL}):
            with self.subTest(extra=extra):
                status,result=self.http(server,'POST',base+'/turns',{**self.body('hold'),**extra},write)
                self.assertIn(status,(400,403))
        after={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
        self.assertEqual(before,after); self.assertEqual(self.fixture.token_calls,0)
        self.assertFalse(cap['available']); self.assertEqual(cap['real_factory'],'BLOCKED')
        self.assertIsNone(cap['context_tokens']);self.assertIsNone(cap['output_tokens'])
        status, page = self.http(server,'GET',base+'/messages',headers=read)
        self.assertEqual(status,200)
        self.assertEqual(page['messages'], [])
        self.assertFalse(page['usage_summary']['available'])
        self.assertEqual(page['usage_summary']['attempts'], 0)
        self.assertFalse(page['usage_summary']['synthetic'])
        self.assertEqual(self.fixture.requests, [])

    def test_model_settings_and_workspace_isolation(self):
        ws,cid,server,_,read,write,base,root,wid=self.application()
        ws2,cid2=self.create_chat('neighbour')
        base2=f'/ultra/chat/workspaces/{ws2}/chats/{cid2}'
        # Multimodel MVP: STANDARD preferences now cover all registry entries.
        self.assertEqual(self.http(server,'POST',base+'/model',{'model_ref':'gigachat_ultra'},write)[0],200)
        self.assertEqual(self.http(server,'GET',base+'/model',headers=read)[1]['model_ref'],'gigachat_ultra')
        for bad in ('unregistered','local-test:v1','GigaChat-2-Pro'):
            self.assertEqual(self.http(server,'POST',base+'/turns',self.body('no',bad),write)[0],400)
        self.assertEqual(self.fixture.token_calls,0)
        settings={'compression_threshold_tokens':3000,'answer_tokens':20000}
        self.assertEqual(self.http(server,'POST',base+'/settings',settings,write)[0],200)
        saved=self.http(server,'GET',base+'/settings',headers=read)[1]
        self.assertFalse(saved['applied_to_provider']);self.assertEqual(saved['settings'],settings)
        self.assertNotEqual(self.http(server,'GET',base2+'/settings',headers=read)[1]['settings'],settings)
        self.assertEqual(self.http(server,'POST',base+'/turns',self.body('one'),write)[0],200)
        self.assertEqual(self.http(server,'GET',base2+'/messages',headers=read)[1]['messages'],[])
        self.assertEqual(len(BudgetLedger(root,wid).recover().attempts),1)

    def test_timeout_unknown_reopen_retains_liability_without_resend(self):
        _,_,server,_,read,write,base,root,wid=self.application()
        self.fixture.error='timeout';body=self.body('timeout')
        result=self.http(server,'POST',base+'/turns',body,write)[1]
        self.assertEqual(result['state'],'UNKNOWN')
        before=BudgetLedger(root,wid).recover().attempts[-1]
        second=self.serve(ordinary_factory=self.factory);_,r2,w2=self.tokens(second)
        self.assertEqual(self.http(second,'GET',base+'/turns/latest',headers=r2)[1]['turn']['state'],'UNKNOWN')
        self.assertEqual(self.http(second,'POST',base+'/turns',body,w2)[1]['state'],'UNKNOWN')
        self.assertEqual(self.fixture.token_calls,1);self.assertEqual(len(self.fixture.requests),1)
        self.assertEqual(BudgetLedger(root,wid).recover().attempts[-1],before)
        usage=self.http(second,'GET',base+'/messages',headers=r2)[1]['usage_summary']
        self.assertTrue(usage['available'])
        self.assertEqual(usage['attempts'], 1)
        self.assertFalse(usage['complete'])
        self.assertEqual(usage['missing']['total_tokens'],1)

    def test_http_auth_rate_server_and_bad_json_are_not_retried(self):
        for status in (401,403,429,500,200):
            with self.subTest(status=status):
                _,_,server,_,_,write,base,_,_=self.application()
                self.fixture.status=status;self.fixture.body=b'not json'
                old=len(self.fixture.requests);body=self.body('failure')
                reply=self.http(server,'POST',base+'/turns',body,write)[1]
                self.assertIn(reply['state'],('FAILED','UNKNOWN'))
                self.http(server,'POST',base+'/turns',body,write)
                self.assertEqual(len(self.fixture.requests),old+1)

    def test_synthetic_oauth_boundary_failure_is_not_real_and_not_retried(self):
        _,_,server,_,_,write,base,_,_=self.application()
        self.fixture.token_error=True;body=self.body('token boundary')
        result=self.http(server,'POST',base+'/turns',body,write)[1]
        self.assertIn(result['state'],('FAILED','UNKNOWN'))
        self.http(server,'POST',base+'/turns',body,write)
        self.assertEqual(self.fixture.token_calls,1);self.assertEqual(self.fixture.requests,[])

    def test_factory_scope_and_forged_real_authority_denied(self):
        for value in (True,{},object(),lambda:None):
            with self.assertRaises(ValueError):create_server(self.api,port=0,ordinary_factory=value)
        with self.assertRaises(ValueError):
            OrdinaryProviderFactory.offline_application(self.api.registry,Path.cwd(),self.fixture)
        for value in (None,{},True,object()):
            with self.assertRaises(chat.PreSendDenied):transport.GigaChatTransport(value)
        with self.assertRaises(chat.PreSendDenied):OrdinaryProviderFactory().require_real()
        self.assertEqual(self.fixture.token_calls,0)

    def test_application_cancel_during_http_keeps_unknown_and_no_retry(self):
        _,_,server,_,read,write,base,root,wid=self.application()
        entered,release=threading.Event(),threading.Event()
        original=httpx.MockTransport.handle_async_request
        async def hold(mock, request):
            entered.set()
            if not release.wait(6):raise TimeoutError('synthetic barrier')
            return await original(mock,request)
        body=self.body('cancel')
        with patch.object(httpx.MockTransport,'handle_async_request',hold), ThreadPoolExecutor() as pool:
            future=pool.submit(self.http,server,'POST',base+'/turns',body,write)
            try:
                self.assertTrue(entered.wait(5))
                turn=self.http(server,'GET',base+'/turns/latest',headers=read)[1]['turn']
                self.assertEqual(turn['state'],'ATTEMPTING')
                status,_=self.http(server,'POST',base+'/turns/'+turn['turn_id']+'/cancel',{},write)
                self.assertEqual(status,200)
            finally:release.set()
            result=future.result()[1]
        self.assertEqual(result['state'],'UNKNOWN')
        self.assertEqual(self.http(server,'POST',base+'/turns',body,write)[1]['state'],'UNKNOWN')
        self.assertEqual(self.fixture.token_calls,1)
        self.assertLessEqual(len(self.fixture.requests),1)
        self.assertNotEqual(BudgetLedger(root,wid).recover().attempts[-1].state,policy.KNOWN_TERMINAL)

    def test_application_terminal_failure_does_not_publish_or_resend(self):
        _,_,server,_,read,write,base,root,wid=self.application()
        body=self.body('terminal storage failure')
        with patch.object(BudgetLedger,'terminal',side_effect=OSError('synthetic disk')):
            self.assertEqual(self.http(server,'POST',base+'/turns',body,write)[0],503)
        page=self.http(server,'GET',base+'/messages',headers=read)[1]
        self.assertEqual([m['role'] for m in page['messages']],['user'])
        self.assertEqual(self.http(server,'POST',base+'/turns',body,write)[1]['state'],'UNKNOWN')
        self.assertEqual(len(self.fixture.requests),1)
        self.assertEqual(BudgetLedger(root,wid).recover().attempts[-1].state,policy.SENT)


class PublicationRecoveryTests(unittest.TestCase):
    def test_ordinary_stored_result_recovery_prepares_without_new_transport(self):
        from web_alarm.ultra_chat import UltraChatError
        fixture=protocol.ProtocolTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.discover()
        body=fixture.body('recover','gigachat_2_pro')
        publish=core._publish_new_file
        lost=[]
        def interrupt(anchor,parts,data):
            if parts[-2]=='messages' and json.loads(data)['role']=='assistant':
                lost.append(json.loads(data)['raw_seq'])
                raise OSError('synthetic publication failure')
            return publish(anchor,parts,data)
        with patch.object(core,'_publish_new_file',interrupt), self.assertRaises(UltraChatError):
            fixture.send(body=body)
        self.assertEqual((lost,len(fixture.posts())),([2],1))
        phases=[]
        prepare=core._prefetch_raw_positions
        def observe(*args):
            phases.append(bool(core._held_writer_locks()))
            return prepare(*args)
        with patch.object(core,'_prefetch_raw_positions',observe):
            result=fixture.app.submit_turn(fixture.ws,fixture.cid,body)
            self.assertEqual(result['state'],'SUCCEEDED')
            self.assertEqual(fixture.app.submit_turn(fixture.ws,fixture.cid,body),result)
        self.assertEqual((phases,len(fixture.posts())),([False],1))
        self.assertEqual([m['raw_seq'] for m in core.load_chat_messages(fixture.workspace,fixture.cid)],[1,3])


class PublicationAuthorityTests(unittest.TestCase):
    '''Contract for an enrolled secondary Workspace and a real, synthetic provider session.'''

    def setUp(self):
        self.fixture = protocol.ProtocolTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        ws, self.cid, self.root, self.wid = self.fixture._older_registered_workspace()
        selection = self.fixture.app.chat_model(ws, self.cid, {'model_ref': MODEL_ID})
        self.assertTrue(selection['enrolled'])
        self.turns = self.fixture.app._fixture_turns(self.root, context_ref='stage5:' + self.cid)
        self.scope = self.turns._provider_workspace
        self.assertIsNotNone(self.scope)
        self.scope.check()
        self.tid = 'turn_' + '1' * 64
        self.chat_dir = self.root / '.ultra/chats' / self.cid

    def observe_admission(self):
        # The body only observes entry. No submit, RAW, transport or budget action is requested.
        try:
            with self.turns._publication_session(self.root, self.wid, self.cid, self.tid, accepting=True):
                return 'entered'
        except (chat.PreSendDenied, UltraChatError) as refusal:
            return refusal.code

    def assert_no_activity(self):
        self.assertEqual(self.fixture.calls, [])
        self.assertEqual(BudgetLedger(self.root, self.wid).recover().attempts, ())
        self.assertIsNone(runs.load_run_summary(self.root, self.tid, self.cid))
        self.assertEqual(list((self.chat_dir / 'messages').glob('*.json')), [])

    def close_scope(self):
        self.fixture.session.close()
        with self.assertRaises(chat.PreSendDenied) as refused:
            self.scope.check()
        self.assertEqual(refused.exception.code, 'provider_session_inactive')

    def test_scope_closed_during_preparation_refuses_entry(self):
        prepare = core._prefetch_raw_positions
        phases = []

        def observe(*args):
            result = prepare(*args)
            phases.append(bool(core._held_writer_locks()))
            self.close_scope()
            return result

        with patch.object(core, '_prefetch_raw_positions', observe):
            outcome = self.observe_admission()
        self.assertEqual(phases, [False])
        self.assert_no_activity()
        self.assertIn(outcome, ('provider_session_inactive', 'turn_storage_unavailable'))

    def observe_after_wait(self, during_wait):
        prepared = threading.Event()
        holding = threading.Event()
        contended = threading.Event()
        acquired = threading.Event()
        prepare = core._prefetch_raw_positions
        lock_byte = core._try_lock_byte
        owner = threading.get_ident()

        def after_read(*args):
            result = prepare(*args)
            prepared.set()
            self.assertTrue(holding.wait(20), 'holder did not acquire the target writer')
            return result

        def observe_lock(handle):
            got = lock_byte(handle)
            if (threading.get_ident() != owner and holding.is_set()
                    and Path(handle.name) == self.root / '.ultra/locks/writer.lock'):
                if not got:
                    contended.set()
                elif contended.is_set():
                    acquired.set()
            return got

        with patch.object(core, '_prefetch_raw_positions', after_read), \
                patch.object(core, '_try_lock_byte', observe_lock), ThreadPoolExecutor(1) as pool:
            future = pool.submit(self.observe_admission)
            try:
                self.assertTrue(prepared.wait(20), 'preparation was not reached')
                with core._existing_workspace_writer(self.root, self.wid):
                    holding.set()
                    self.assertTrue(contended.wait(5), 'no actual byte-lock contention')
                    during_wait()
            finally:
                holding.set()
            outcome = future.result(timeout=20)
        self.assertTrue(acquired.is_set(), 'writer did not acquire the target after waiting')
        self.assert_no_activity()
        return outcome

    def test_scope_closed_while_waiting_for_final_writer_refuses_entry(self):
        self.assertEqual(self.observe_after_wait(self.scope.check), 'entered')
        outcome = self.observe_after_wait(self.close_scope)
        self.assertIn(outcome, ('provider_session_inactive', 'turn_storage_unavailable'),
                      'closed scope reached the publication body after a contended acquisition')

    def test_personal_workspace_rechecks_its_own_provider_session(self):
        fixture = self.fixture
        personal = fixture.app._fixture_turns(fixture.workspace, context_ref='stage5:' + fixture.cid)
        self.assertIsNone(personal._provider_workspace)
        prepare = core._prefetch_raw_positions

        def close_after_read(*args):
            result = prepare(*args)
            self.assertFalse(core._held_writer_locks())
            fixture.session.close()
            return result

        with patch.object(core, '_prefetch_raw_positions', close_after_read):
            with self.assertRaises(chat.PreSendDenied) as refused:
                with personal._session(fixture.workspace, fixture.wid, fixture.cid, publish=True):
                    self.fail('publication admitted after closing the personal session')
        self.assertEqual(refused.exception.code, 'provider_session_inactive')
        self.assertEqual(fixture.calls, [])
        self.assertEqual(BudgetLedger(fixture.workspace, fixture.wid).recover().attempts, ())

    def test_wait_for_authority_lock_leaves_target_workspace_available(self):
        prepared = threading.Event()
        holding = threading.Event()
        contended = threading.Event()
        prepare = core._prefetch_raw_positions
        try_lock = core._try_lock_byte
        owner_lock = Path(self.fixture.workspace) / '.ultra/locks/writer.lock'

        def after_read(*args):
            result = prepare(*args)
            self.assertFalse(core._held_writer_locks())
            prepared.set()
            self.assertTrue(holding.wait(10))
            return result

        def observe_lock(handle):
            acquired = try_lock(handle)
            if not acquired and holding.is_set() and Path(handle.name) == owner_lock:
                contended.set()
            return acquired

        with patch.object(core, '_prefetch_raw_positions', after_read), \
                patch.object(core, '_try_lock_byte', observe_lock), ThreadPoolExecutor(1) as pool:
            future = pool.submit(self.observe_admission)
            try:
                self.assertTrue(prepared.wait(10))
                with core._existing_workspace_writer(self.fixture.workspace, self.fixture.wid):
                    holding.set()
                    self.assertTrue(contended.wait(5), 'the publisher did not try the authority lock')
                    # The other thread waits for this personal writer. Its target stays available.
                    with core._existing_workspace_writer(self.root, self.wid) as writer:
                        self.assertEqual(writer.workspace_id, self.wid)
            finally:
                holding.set()
            self.assertEqual(future.result(timeout=10), 'entered')
        self.assert_no_activity()

    def test_revocation_between_preparation_attempts_stops_before_next_raw_scan(self):
        from contextlib import contextmanager
        seed = core.append_raw_message(self.root, self.cid, 'user', 'seed')
        folder = Path(seed['path']).parent
        prepare = core._prefetch_raw_positions
        scan = core._scan_raw_positions
        writer = core._existing_workspace_writer
        prepared = []
        stopped_scans = []
        revoked = False

        def change_directory_once(*args):
            result = prepare(*args)
            prepared.append(True)
            if len(prepared) == 1:
                stamp = folder.stat()
                os.utime(folder, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 2_000_000_000))
            return result

        @contextmanager
        def close_after_first_attempt(root, *args, **kwargs):
            nonlocal revoked
            with writer(root, *args, **kwargs) as owned:
                yield owned
            if Path(root) == self.root and prepared and not revoked:
                self.close_scope()
                revoked = True

        def observe_scan(owned, parts, *, prefetch=False):
            if revoked and prefetch:
                # Stop at the scan boundary before reading any retired scope's payload.
                stopped_scans.append(True)
                return None
            return scan(owned, parts, prefetch=prefetch)

        with patch.object(core, '_prefetch_raw_positions', change_directory_once), \
                patch.object(core, '_existing_workspace_writer', close_after_first_attempt), \
                patch.object(core, '_scan_raw_positions', observe_scan):
            outcome = self.observe_admission()
        self.assertTrue(revoked)
        self.assertIn(outcome, ('provider_session_inactive', 'turn_storage_unavailable'))
        self.assertEqual(len(core.load_chat_messages(self.root, self.cid)), 1)
        self.assertEqual(self.fixture.calls, [])
        self.assertEqual(BudgetLedger(self.root, self.wid).recover().attempts, ())
        self.assertFalse(stopped_scans, 'second preliminary RAW scan reached after scope revocation')


    def test_authorized_cold_io_and_publication_hold_session_guard(self):
        from contextlib import contextmanager

        seed = Path(core.append_raw_message(self.root, self.cid, 'user', 'fixture')['path'])
        session = self.fixture.session
        access, read, scandir = session.turn_access, core._read_file_bounded, os.scandir
        depth = 0
        cold = {'directory': 0, 'payload': 0}

        @contextmanager
        def observe_access():
            nonlocal depth
            with access() as admitted:
                depth += 1
                try:
                    yield admitted
                finally:
                    depth -= 1

        def observe_directory(path):
            if isinstance(path, (str, os.PathLike)) and Path(path) == seed.parent and not core._held_writer_locks():
                self.assertGreater(depth, 0)
                cold['directory'] += 1
            return scandir(path)

        def peer_writer():
            authority = (self.fixture.workspace, self.fixture.wid)
            with core._existing_workspace_writer(self.root, self.wid, authority_workspace=authority) as writer:
                return writer.workspace_id

        def observe_read(anchor, parts, limit):
            if anchor.path(parts) == seed and not core._held_writer_locks():
                self.assertGreater(depth, 0)
                if not cold['payload']:
                    self.assertEqual(pool.submit(peer_writer).result(timeout=10), self.wid)
                cold['payload'] += 1
            return read(anchor, parts, limit)

        with ThreadPoolExecutor(1) as pool, patch.object(session, 'turn_access', observe_access), \
                patch.object(os, 'scandir', observe_directory), patch.object(core, '_read_file_bounded', observe_read):
            with self.turns._publication_session(self.root, self.wid, self.cid, self.tid, accepting=True):
                self.assertTrue(core._held_writer_locks())
                self.assertGreater(depth, 0)
        self.assertEqual(depth, 0)
        self.assertGreater(cold['directory'], 0)
        self.assertGreater(cold['payload'], 0)
        self.assertEqual(self.fixture.calls, [])

    def test_turn_access_close_waits_for_active_guard_and_releases_on_error(self):
        session = self.fixture.session
        gate = session._turn_lock
        contended = threading.Event()

        class ObservedGate:
            def __enter__(self):
                if not gate.acquire(blocking=False):
                    contended.set()
                    gate.acquire()
                return self

            def __exit__(self, *exc):
                gate.release()

        with ThreadPoolExecutor(1) as pool, patch.object(session, '_turn_lock', ObservedGate()):
            with self.assertRaisesRegex(RuntimeError, 'fixture unwind'):
                with session.turn_access(), session.turn_access():
                    close = pool.submit(session.close)
                    self.assertTrue(contended.wait(10), 'close did not encounter the active session guard')
                    self.assertFalse(close.done())
                    raise RuntimeError('fixture unwind')
            close.result(timeout=10)
        with self.assertRaises(chat.PreSendDenied) as refused:
            with session.turn_access():
                self.fail('closed session admitted a Turn')
        self.assertEqual(refused.exception.code, 'provider_session_inactive')
        self.assert_no_activity()


class PublicationTurnRaceTests(unittest.TestCase):
    def setUp(self):
        self.fixture = protocol.ProtocolTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.fixture.discover()
        self.fixture.app.chat_model(self.fixture.ws, self.fixture.cid, {'model_ref': MODEL_ID})

    def paused_preparation(self, *, after_response):
        from contextlib import contextmanager
        prepare = core._prefetch_raw_positions
        reached, release = threading.Event(), threading.Event()
        observer = threading.get_ident()

        def pause(*args):
            result = prepare(*args)
            if (threading.get_ident() != observer and not reached.is_set()
                    and bool(self.fixture.posts()) == after_response):
                self.assertFalse(core._held_writer_locks())
                reached.set()
                if not release.wait(25):
                    raise AssertionError('publication observer was not released')
            return result

        @contextmanager
        def paused():
            with patch.object(core, '_prefetch_raw_positions', pause):
                try:
                    yield reached
                finally:
                    release.set()

        return paused()

    def test_competing_body_during_preparation_keeps_winners_wire_and_single_reservation(self):
        from web_alarm.turn_service import identities
        case = self.fixture
        other = OrdinaryApplicationChatService(case.registry, case.factory)
        first = case.body('first request', MODEL_ID)
        winner = {**first, 'text': 'winning request'}
        core.save_project_context(case.workspace, 'initial context')
        with ThreadPoolExecutor(1) as pool:
            with self.paused_preparation(after_response=False) as reached:
                future = pool.submit(case.app.submit_turn, case.ws, case.cid, first)
                self.assertTrue(reached.wait(15), 'first acceptance did not start preparing')
                core.save_project_context(case.workspace, 'context at acceptance')
                result = other.submit_turn(case.ws, case.cid, winner)
                self.assertEqual(result['state'], 'SUCCEEDED')
                core.save_project_context(case.workspace, 'later context')
            with self.assertRaises(UltraChatError) as conflict:
                future.result(timeout=15)
        self.assertEqual(conflict.exception.code, 'idempotency_conflict')
        replay = case.app.submit_turn(case.ws, case.cid, winner)
        self.assertEqual((replay['turn_id'], replay['state']), (result['turn_id'], 'SUCCEEDED'))
        self.assertEqual(len(case.posts()), 1)
        wire = case.posts()[0][2]
        messages = json.loads(wire)['messages']
        self.assertEqual([msg['content'] for msg in messages], ['context at acceptance', 'winning request'])
        ledger = BudgetLedger(case.workspace, case.wid)
        self.assertEqual(len(ledger.recover().attempts), 1)
        attempt = identities(case.wid, case.cid, first['idempotency_key'])['attempt_id']
        receipt, binding = ledger.reservation(attempt)
        self.assertEqual(receipt.record.state, policy.KNOWN_TERMINAL)
        self.assertEqual(binding['wire_utf8'].encode(), wire)
        raws = core.load_chat_messages(case.workspace, case.cid)
        self.assertEqual([r['raw_seq'] for r in raws], [1, 2])
        self.assertEqual(raws[0]['original_text'], winner['text'])

    def test_cancel_during_terminal_preparation_preserves_sent_binding_and_discards_late_answer(self):
        from web_alarm.turn_service import identities
        case = self.fixture
        body = case.body('synthetic request', MODEL_ID)
        ids = identities(case.wid, case.cid, body['idempotency_key'])
        ledger = BudgetLedger(case.workspace, case.wid)
        with ThreadPoolExecutor(1) as pool:
            with self.paused_preparation(after_response=True) as reached:
                future = pool.submit(case.app.submit_turn, case.ws, case.cid, body)
                self.assertTrue(reached.wait(15), 'terminal publication did not start preparing')
                sent, before = ledger.reservation(ids['attempt_id'])
                self.assertEqual(sent.record.state, policy.SENT)
                core.save_project_context(case.workspace, 'edited after response')
                cancelled = case.app._turn_request('cancel', case.ws, case.cid, ids['turn_id'], {})
                self.assertTrue(cancelled['cancel_requested'])
            self.assertEqual(future.result(timeout=15)['state'], 'UNKNOWN')
        replay = case.app.submit_turn(case.ws, case.cid, body)
        self.assertEqual((replay['state'], replay['cancel_requested']), ('UNKNOWN', True))
        self.assertEqual(len(case.posts()), 1)
        self.assertEqual(len(ledger.recover().attempts), 1)
        receipt, after = ledger.reservation(ids['attempt_id'])
        self.assertEqual(receipt.record.state, policy.KNOWN_TERMINAL)
        self.assertEqual(after, before)
        self.assertEqual(after['wire_utf8'].encode(), case.posts()[0][2])
        self.assertEqual([r['role'] for r in core.load_chat_messages(case.workspace, case.cid)], ['user'])
        events = [r['event'] for r in runs.load_stream_records(case.workspace, ids['run_id'], 'SERVER')]
        self.assertEqual(events.count('turn_result_discarded'), 1)


class FirstTextStreamTests(unittest.TestCase):
    """H85. Use the same session, admission, RAW store and MockTransport as the protocol suite."""

    def setUp(self):
        self.p = protocol.ProtocolTests('test_one_provider_session_serves_personal_and_existing_registered_workspace')
        self.p.setUp()
        self.addCleanup(self.p.doCleanups)
        self.wires = []
        self.reply = None
        original = self.p.transport.handle_async_request

        async def route(req):
            if str(req.url) != legacy.CHAT_URL:
                return await original(req)
            self.wires.append(req.content)
            ledger = BudgetLedger(self.p.workspace, self.p.wid)
            attempt = ledger.recover().attempts[-1]
            self.assertEqual(attempt.state, policy.SENT)
            self.assertEqual(ledger.reservation(attempt.attempt_id)[1]['wire_utf8'].encode(), req.content)
            return self.reply(json.loads(req.content)['model'])
        mock = patch.object(self.p.transport, 'handle_async_request', route)
        mock.start()
        self.addCleanup(mock.stop)
        self.p.discover()

    @staticmethod
    def stream(model, *, mode='ok', held=None):
        def event(**kw):
            return ('data: '+json.dumps(kw, ensure_ascii=False)+'\r\n\r\n').encode()
        def delta(text, *, who=model, stop=None):
            return event(model=who, choices=[dict(index=0, delta={'content':text}, finish_reason=stop)])
        usage = dict(prompt_tokens=7, completion_tokens=5, total_tokens=12, precached_prompt_tokens=3,
                     completion_tokens_details={'reasoning_tokens':2})
        class Body(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b': comment\n\n'
                yield event(model=model, choices=[dict(index=0,delta=dict(role='assistant',content='',reasoning_content='private'))])
                if mode=='empty_break':
                    return
                if mode=='secret':
                    yield delta('SYNTHETIC-')+delta('TOKEN')
                    return
                first = delta('Начало 🌱',who='GigaChat-2-Max' if mode=='foreign' else model)
                for byte in first:
                    yield bytes([byte])
                if held:
                    held[0].set()
                    if not await asyncio.to_thread(held[1].wait, 12):
                        raise TimeoutError
                if mode=='lost':
                    raise httpx.ReadError('offline')
                if mode=='bad':
                    yield b'data: {broken}\n\n'
                if mode=='bad_utf8':
                    yield b'data: \xff\n\n'
                if mode=='ambiguous':
                    yield event(model=model,choices=[{'index':0,'delta':{'tool_calls':[]}}])
                if mode=='changed':
                    yield delta('no',who=model+':1.0')
                if mode=='oversize':
                    yield b'a'*524289
                yield delta(' конец',stop='length' if mode=='length' else 'stop')
                yield event(model=model, choices=[], usage=usage)
                if mode=='duplicate':
                    yield event(model=model, choices=[], usage=usage)
                if mode!='missing_done':
                    yield b'data: [DONE]\n\n'
        return httpx.Response(200,headers={'content-type':'text/event-stream; charset=utf-8'},stream=Body())

    def test_direct_first_content_precedes_terminal_and_binds_exact_stream_wire(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        p = self.p
        for model in ('gigachat_2_pro','gigachat_ultra'):
            with self.subTest(model=model):
                body = p.body('prompt',model)
                entered,release = threading.Event(),threading.Event()
                self.reply = lambda family: self.stream(family+':1.0',held=(entered,release))
                with ThreadPoolExecutor(1) as pool:
                    call = pool.submit(p.send, model, body=body)
                    try:
                        self.assertTrue(entered.wait(12))
                        poll = p.app._turn_request('lookup',p.ws,p.cid,body['idempotency_key'])
                        self.assertEqual(poll['state'],'ATTEMPTING')
                        self.assertIs(json.loads(self.wires[-1])['stream'],True)
                        self.assertEqual(poll.get('partial_answer'),'Начало 🌱')
                        self.assertIsNone(poll['answer'])
                        self.assertNotIn('private',str(poll))
                        self.assertFalse(call.done())
                        self.assertEqual(core.load_chat_messages(p.workspace,p.cid)[-1]['role'],'user')
                    finally:
                        release.set()
                    result = call.result(20)
                self.assertEqual(result['state'],'SUCCEEDED')
                self.assertEqual(result['answer'],'Начало 🌱 конец')
                self.assertEqual(result['response_model'],json.loads(self.wires[-1])['model']+':1.0')
                self.assertEqual(result['usage']['reasoning_tokens'],2)
                self.assertEqual(result['usage']['precached_prompt_tokens'],3)
                self.assertNotIn('partial_answer',result)
                self.assertEqual(p.send(model,body=body)['turn_id'],result['turn_id'])
        self.assertEqual(len(self.wires),2)
        self.assertEqual(len(core.load_chat_messages(p.workspace,p.cid)),4)

    def test_direct_stream_failures_never_complete_or_resend(self):
        for i,mode in enumerate(('empty_break','lost','missing_done','bad','bad_utf8','foreign','changed',
                                  'ambiguous','length','oversize','duplicate','secret'),1):
            with self.subTest(mode=mode):
                self.reply = lambda family: self.stream(family,mode=mode)
                body = self.p.body('probe '+str(i),'gigachat_2_pro')
                result = self.p.send(body=body)
                self.assertEqual(result['state'],'UNKNOWN' if mode in ('empty_break','lost','missing_done') else 'FAILED')
                self.assertIsNone(result.get('answer'))
                self.assertNotIn('partial_answer',result)
                self.assertNotIn('SYNTHETIC-TOKEN',str(result))
                self.assertEqual(self.p.send(body=body)['state'],result['state'])
                self.assertEqual(len(self.wires),i)
        self.assertTrue(all(m['role']=='user' for m in core.load_chat_messages(self.p.workspace,self.p.cid)))

    def test_limit_session_and_503_are_scoped_to_turn(self):
        p=self.p
        p.app.chat_model(p.ws,p.cid,{'model_ref':'gigachat_2_pro'})
        cap=p.app.chat_preferences(p.ws,p.cid,measure=True)['limits']
        self.assertEqual(cap['request']['max_request_bytes'],p.session.approval.max_request_bytes)
        self.assertEqual(cap['window'],p.session.contract('gigachat_2_pro').context_tokens)
        self.assertEqual(self.wires,[])
        self.reply=lambda name:httpx.Response(503,text='not for browser')
        body=p.body('limited','gigachat_2_pro')
        result=p.send(body=body)
        self.assertEqual((result['state'],result.get('diagnostic_code')),('FAILED','provider_http_503'))
        self.assertEqual(p.send(body=body)['turn_id'],result['turn_id'])
        page=p.app.messages(p.ws,p.cid,None,50)
        self.assertEqual(page['messages'][0]['diagnostic_code'],'provider_http_503')
        self.assertNotIn('not for browser',str(page))
        self.assertEqual(len(self.wires),1)

    def test_direct_non_json_429_is_bound_to_user_and_survives_reopen(self):
        p=self.p
        self.reply=lambda name:httpx.Response(429,text='private status')
        body=p.body('limited','gigachat_2_pro')
        limited=p.send(body=body)
        self.assertEqual((limited['state'],limited.get('diagnostic_code')),('FAILED','provider_http_429'))
        self.assertEqual(p.send(body=body)['turn_id'],limited['turn_id'])
        p.app.chat_model(p.ws,p.cid,{'model_ref':'gigachat_ultra'})
        self.reply=lambda family:self.stream(family)
        answer=p.send('gigachat_ultra',text='next')
        self.assertEqual(answer['state'],'SUCCEEDED')
        reopened=OrdinaryApplicationChatService(p.registry,p.factory)
        self.assertEqual(reopened.chat_model(p.ws,p.cid)['model_ref'],'gigachat_ultra')
        data=reopened.messages(p.ws,p.cid,None,50)
        self.assertEqual(len(data['messages']),3)
        self.assertEqual([x.get('diagnostic_code') for x in data['messages']],['provider_http_429',None,None])
        self.assertNotIn('private status',str(data))
        self.assertEqual(len(self.wires),2)
        self.assertEqual(data['usage_summary']['attempts'],2)

    def test_stream_cancel_replay(self):
        import threading
        from concurrent.futures import ThreadPoolExecutor
        p=self.p
        body=p.body('cancel','gigachat_2_pro')
        start,release=threading.Event(),threading.Event()
        self.reply=lambda name:self.stream(name,held=(start,release))
        with ThreadPoolExecutor(1) as pool:
            call=pool.submit(p.send,body=body)
            try:
                self.assertTrue(start.wait(12))
                active=p.app._turn_request('lookup',p.ws,p.cid,body['idempotency_key'])
                self.assertEqual(active.get('partial_answer'),'Начало 🌱')
                cancel=p.app._turn_request('cancel',p.ws,p.cid,active['turn_id'],{})
                self.assertNotIn('partial_answer',cancel)
            finally:
                release.set()
            result=call.result(20)
        self.assertNotEqual(result['state'],'SUCCEEDED')
        self.assertEqual(p.send(body=body)['turn_id'],result['turn_id'])
        self.assertEqual([r['role'] for r in core.load_chat_messages(p.workspace,p.cid)],['user'])
        self.assertEqual(len(self.wires),1)

    def test_existing_ready_snapshot_is_not_converted_to_stream(self):
        # A previous live session may have persisted the legacy JSON wire before execution.
        from web_alarm.turn_service import TurnService
        from web_alarm.ordinary_chat_bridge import OrdinaryCoreAdapter
        old_factory=OrdinaryCoreAdapter.for_provider.__func__
        p=self.p
        body=p.body('legacy','gigachat_2_pro')
        def legacy_factory(cls,*a,**kw):
            instance=old_factory(cls,*a,**kw)
            instance._stream=False
            return instance
        with patch.object(OrdinaryCoreAdapter,'for_provider',classmethod(legacy_factory)), \
             patch.object(TurnService,'_execute',side_effect=RuntimeError('offline crash')):
            with self.assertRaises(RuntimeError):
                p.send(body=body)
        self.assertFalse(self.wires)
        self.reply=lambda name:httpx.Response(200,json=dict(model=name,choices=[
            dict(message=dict(role='assistant',content='legacy result'),finish_reason='stop')]))
        done=p.send(body=body)
        self.assertEqual((done['state'],done['answer']),('SUCCEEDED','legacy result'))
        self.assertIs(json.loads(self.wires[0])['stream'],False)
        self.assertEqual(p.send(body=body)['turn_id'],done['turn_id'])
        self.assertEqual(len(self.wires),1)

    def test_tampered_wire_cannot_reserve_or_dispatch(self):
        from web_alarm.ordinary_chat_bridge import OrdinaryCoreAdapter
        original=OrdinaryCoreAdapter.wire
        def tamper(adapter,prepared):
            value=json.loads(original(adapter,prepared))
            value['stream']=False
            return policy.serialize_request_body(value)
        with patch.object(OrdinaryCoreAdapter,'wire',tamper):
            refused=self.p.send(text='guard')
        self.assertEqual(refused['state'],'FAILED')
        self.assertFalse(self.wires)
        self.assertFalse(BudgetLedger(self.p.workspace,self.p.wid).recover().attempts)


@unittest.skipUnless(os.name == "nt", "Windows DPAPI profile")
class CloudFirstTextTests(unittest.TestCase):
    def setUp(self):
        c=self.c=CloudRuApplicationTests("test_cloudru_stream_standard_turn_reopen_and_ledger")
        c.setUp()
        self.addCleanup(c.doCleanups)
        self.seen=[]
        c.key='SYNTHETIC-standard-H85'
        c.api.model_cards.save_external_api(dict(base_revision=c.api.model_cards.external_api()['revision'],
            title='Synthetic profile',api_key=c.key,timeout_seconds=30))
        self.server,self.read,self.write,self.base,self.ws,self.cid=c.app(factory=False)
        self.server.web_alarm_launch=SimpleNamespace(standard=True)
        self.server.web_alarm_instance={"profile":"standard"}
        self.service=self.server.web_alarm_ultra_chat

    def request(self,verb,route,data=None):
        return self.c.http(self.server,verb,self.base+route,data,self.read if verb=='GET' else self.write,timeout=25)

    def test_limit_cloud_switch_updates_effective_profile_without_probe(self):
        async def unavailable(req):
            self.seen.append(req.method)
            return httpx.Response(503,text='private error')
        with patch('web_alarm.cloudru_transport.httpx.AsyncHTTPTransport',side_effect=lambda **kw:httpx.MockTransport(unavailable)):
            from web_alarm.chat_context_limits import transport_bytes
            maximum = transport_bytes()
            self.assertGreater(maximum,1_000_000)
            for model in ('gigachat_2_pro','gigachat_ultra',self.c.model):
                self.assertEqual(self.request('POST','/model',dict(model_ref=model))[0],200)
                settings=self.request('GET','/settings?limits=1')[1]
                limits=settings['limits']
                self.assertEqual((limits['model'],limits['request']['max_request_bytes']),(model,maximum))
                self.assertNotIn(self.c.key,str(settings))
                self.assertEqual(self.seen,[])
            self.assertEqual((limits['request']['max_output_tokens'],limits['request']['timeout_seconds']),(10000,30))
            self.assertIsNone(limits['projection']['model_window'])
            result=self.request('POST','/turns',self.c.body())[1]
            self.assertEqual((result['state'],result['diagnostic_code']),('FAILED','provider_http_503'))
            self.assertNotIn('private error',str(result))
            self.assertEqual(self.seen,['POST'])

    def test_cloud_no_paid_probe_429_switch_and_refresh(self):
        c=self.c
        async def limited(req):
            self.seen.append(req.method)
            return httpx.Response(429,text='private')
        with patch('web_alarm.cloudru_transport.httpx.AsyncHTTPTransport',side_effect=lambda **kw:httpx.MockTransport(limited)):
            self.assertEqual(self.request('POST','/model',dict(model_ref=c.model))[0],200)
            self.assertFalse(self.seen)
            body=c.body()
            status,result=self.request('POST','/turns',body)
            self.assertEqual((status,result.get('state'),result.get('diagnostic_code')),(200,'FAILED','provider_http_429'))
            self.assertEqual(self.request('POST','/model',dict(model_ref='gigachat_ultra'))[0],200)
            self.assertEqual(self.request('GET','/model')[1]['model_ref'],'gigachat_ultra')
            self.assertEqual(self.request('POST','/turns',body)[1]['turn_id'],result['turn_id'])
            self.assertEqual(self.seen,['POST'])
            pages=[self.request('GET','/messages')[1] for _ in range(2)]
            for data in pages:
                self.assertEqual(len(data['messages']),1)
                item=data['messages'][0]
                self.assertEqual(item['message_id'],result['user_message_id'])
                self.assertEqual(item.get('diagnostic_code'),'provider_http_429')
                self.assertNotIn('private',str(data))
            with patch.object(self.service,'_project_message_usage',side_effect=ValueError('missing')):
                status,data=self.request('GET','/messages')
                self.assertEqual((status,data['messages'][0]['text']),(200,body['text']))
                self.assertNotIn('diagnostic_code',data['messages'][0])
            self.assertEqual(self.seen,['POST'])

    def test_independent_incremental_readers_preserve_full_read_and_usage(self):
        from web_alarm.cloudru_transport import WIRE_MODEL
        start,release=threading.Event(),threading.Event()
        c=self.c
        class Blocks(httpx.AsyncByteStream):
            async def __aiter__(self):
                def piece(text,stop=None):
                    return ('data: '+json.dumps(dict(model=WIRE_MODEL,choices=[dict(index=0,
                        delta=dict(content=text),finish_reason=stop)]))+'\n\n').encode()
                yield piece('🙂')+piece(' second')
                start.set()
                if not await asyncio.to_thread(release.wait,12):
                    raise TimeoutError
                yield piece(' done','stop')+b'data: {"choices":[],"usage":{"prompt_tokens":7,"completion_tokens":5,"total_tokens":12}}\n\ndata: [DONE]\n\n'
        async def exchange(req):
            self.seen.append(req.method)
            return httpx.Response(200,headers={'content-type':'text/event-stream'},stream=Blocks())
        with patch('web_alarm.cloudru_transport.httpx.AsyncHTTPTransport',side_effect=lambda **kw:httpx.MockTransport(exchange)):
            self.assertEqual(self.request('POST','/model',dict(model_ref=c.model))[0],200)
            body=c.body()
            path='/turns/by-key/'+body['idempotency_key']
            with ThreadPoolExecutor(1) as pool:
                call=pool.submit(self.request,'POST','/turns',body)
                try:
                    self.assertTrue(start.wait(12))
                    self.assertEqual(self.request('GET',path+'?progress=-1')[0],400)
                    self.assertEqual(self.c.http(self.server,'GET',self.base+path+'?progress=1')[0],403)
                    for cursor,value in [('', '🙂 second'),('?progress=1',' second'),('?progress=2',''),
                                         ('?progress=999','🙂 second'),('','🙂 second')]:
                        status,data=self.request('GET',path+cursor)
                        self.assertEqual((status,data.get('partial_answer'),data.get('progress_cursor')),(200,value,2))
                    self.assertEqual(self.request('POST','/model',dict(model_ref='gigachat_ultra'))[0],200)
                    self.assertEqual(self.request('GET',path)[1]['references']['model_ref'],c.model)
                finally:
                    release.set()
                status,result=call.result(20)
            self.assertEqual((status,result['answer'],result['usage']['total_tokens']),(200,'🙂 second done',12))
            self.assertEqual(self.request('GET',path+'?progress=2')[1]['answer'],result['answer'])
            self.assertNotIn('progress_cursor',self.request('GET',path)[1])
            self.assertEqual(self.request('GET','/model')[1]['model_ref'],'gigachat_ultra')
            self.assertEqual(self.seen,['POST'])
