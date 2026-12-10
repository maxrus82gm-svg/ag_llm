import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from web_alarm.server import WebAlarmApi, ApiError
from web_alarm.external_api_secrets import _crypt

URL = "/ultra/model-cards/external-api"
KEY = "SYNTHETIC-CLOUD-KEY-123456"
class ExternalApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.api = WebAlarmApi(self.root)
    def get(self):
        return self.api.dispatch("GET", URL, None)[1]
    def save(self, **changes):
        data = {"base_revision": self.get()["revision"], "title":"Cloud demo",
                "api_key":KEY,"timeout_seconds":30}
        data.update(changes)
        return self.api.dispatch("POST",URL,data)[1]
    @unittest.skipUnless(os.name=="nt","Windows DPAPI")
    def test_save_restore_rotate_delete(self):
        self.assertIsNone(self.get()["connection"])
        before=self.api.ultra_connections.catalog()["columns"]["api"]["connections"]
        self.assertEqual(len(before),6)
        saved=self.save()
        self.assertTrue(saved["connection"]["credential_present"])
        self.assertFalse(saved["generation_allowed"])
        self.assertNotIn(KEY,json.dumps(saved))
        p=list(self.root.rglob("*.dpapi"))
        self.assertEqual(len(p),1)
        self.assertEqual(_crypt(p[0].read_bytes(),False),KEY.encode())
        for f in self.root.rglob("*"):
            if f.is_file():
                self.assertNotIn(KEY.encode(),f.read_bytes(),str(f))
        self.api=WebAlarmApi(self.root)
        self.assertEqual(self.get()["connection"]["title"],"Cloud demo")
        cards=self.api.model_cards.catalog()
        card=next(c for c in cards["cards"] if c["provider_id"]=="cloudru")
        self.assertFalse(card["registry_enabled"])
        self.assertTrue(card["enabled"])
        self.assertEqual(card["api"]["reason"], "EXTERNAL_NOT_VERIFIED")
        self.assertTrue(self.api.model_cards.is_enabled(card["model_id"]))
        with self.assertRaises(ApiError):
            self.api.dispatch("POST","/ultra/model-cards/"+card["model_id"]+"/enabled",
                              {"base_revision":self.get()["revision"],"enabled":True})
        with self.assertRaises(ApiError):
            self.api.dispatch("POST","/ultra/model-cards/"+card["model_id"]+"/check",{})
        after=self.api.ultra_connections.catalog()["columns"]["api"]["connections"]
        self.assertEqual(len(after),7)
        new=next(c for c in after if c["provider"]=="cloudru")
        self.assertFalse(new["selectable"])
        self.assertEqual(new["status"], "REGISTERED")
        self.assertEqual(after[:6],before)
        self.assertNotIn(KEY,json.dumps(cards))
        self.save(api_key="SECOND-SYNTHETIC-KEY")
        self.assertFalse(p[0].exists())
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),1)
        self.api.dispatch("POST",URL,{"base_revision":self.get()["revision"],"delete":True})
        self.assertIsNone(self.get()["connection"])
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),0)
        self.assertEqual(self.api.ultra_connections.catalog()["columns"]["api"]["connections"],before)
    @unittest.skipUnless(os.name == "nt", "Windows DPAPI")
    def test_metadata_edit_and_disconnect_preserve_the_encrypted_key(self):
        self.save()
        secret = next(self.root.rglob("*.dpapi"))
        before = secret.read_bytes()
        revision = self.get()["revision"]
        response = self.api.dispatch("POST", URL, {"base_revision": revision,
            "title": "New title", "timeout_seconds": 55})[1]
        self.assertEqual(response["connection"]["title"], "New title")
        self.assertEqual(response["connection"]["timeout_seconds"], 55)
        changed = self.api.dispatch("POST", URL, {"base_revision":response["revision"],"enabled":False})[1]
        self.assertFalse(changed["connection"]["enabled"])
        self.assertTrue(changed["connection"]["credential_present"])
        self.assertIs(changed["generation_allowed"], False)
        self.assertEqual(secret.read_bytes(), before)
        self.assertIsNone(self.api.model_cards.external_pin())

    def test_constructor_templates_revision_and_destination(self):
        state = self.get()
        schema = state["constructor"]
        fields = schema["templates"]["cloudru"]["values"]
        self.assertEqual(set(fields), set(schema["fields"]) - {"api_key"})
        def post(**body):
            return self.api.dispatch("POST", URL, body)[1]
        for extra in ({"api_key":KEY}, {"base_url":"https://other.invalid"}, {"timeout_seconds":True},
                      {"provider_model_id":"foreign"}):
            with self.assertRaises(ApiError):
                post(base_revision=0, template={"values":dict(fields, **extra)})
        saved = post(base_revision=0, template={"values":dict(fields,title="Copy")})
        tid = next(k for k in saved["constructor"]["templates"] if k!="cloudru")
        with self.assertRaises(ApiError):
            post(base_revision=0, template={"delete":tid})
        post(base_revision=1, template={"id":tid,"values":dict(fields,title="Edited")})
        self.assertEqual(self.get()["constructor"]["templates"][tid]["values"]["title"],"Edited")
        with self.assertRaises(ApiError):
            post(base_revision=2,template={"delete":"cloudru"})
        with self.assertRaises(ApiError):
            post(base_revision=2,**dict(fields,base_url="https://other.invalid"),api_key=KEY)
        self.assertIsNone(self.get()["connection"])
        if os.name=="nt":
            post(base_revision=2,**fields,api_key=KEY)
            post(base_revision=3,template={"delete":tid})
            self.assertTrue(self.get()["connection"]["credential_present"])

    def test_native_template_cannot_redirect_dpapi_and_secret_is_not_a_title(self):
        state = self.get()["constructor"]
        target = next(t for t in state["targets"].values() if t["auth"] == "server")
        values = dict(title="Native", timeout_seconds=30, base_url=target["base_url"],
                      provider_model_id=target["provider_model_id"])
        self.api.dispatch("POST", URL, dict(base_revision=0, template={"values":values}))
        with self.assertRaises(ApiError):
            self.api.dispatch("POST", URL, dict(base_revision=1, api_key=KEY, **values))
        if os.name == "nt":
            self.save()
            with self.assertRaises(ApiError):
                self.api.dispatch("POST", URL, dict(base_revision=2,template={"values":dict(values,title=KEY)}))
            self.assertNotIn(KEY,json.dumps(self.get()))

    def test_stream_identity_and_reasoning(self):
        import asyncio
        from web_alarm import cloudru_transport as c
        alias="GigaChat-4-708B-A41B:4.0.17.11"
        def run(first,last,reason):
            events=[dict(model=first,choices=[dict(index=0,delta=dict(reasoning=reason))]),
                    dict(model=last,choices=[dict(index=0,delta=dict(content="answer"),finish_reason="stop")],
                         usage=dict(prompt_tokens=12,completion_tokens=83,total_tokens=95))]
            async def parts():
                for event in events:
                    yield ("data: "+json.dumps(event)+"\n\n").encode()
                yield b"data: [DONE]\n\n"
            return asyncio.run(c.stream_response(c.FakeReply(200,"text/event-stream",parts()),4096,lambda:False,KEY))
        result=run(alias,alias,"private")
        self.assertEqual(result["model"],c.WIRE_MODEL)
        self.assertEqual(result["usage"]["total_tokens"],95)
        self.assertNotIn("private",json.dumps(result))
        for bad in (alias+"0",alias.lower(),c.WIRE_MODEL,None,[], "other"):
            with self.assertRaises(c.InvalidStream):
                run(alias,bad,"private")
        with self.assertRaises(c.InvalidStream):
            run(alias,alias,{"tool":"unknown"})

    def test_invalid_and_conflict(self):
        for changes in ({"base_revision":-1},{"timeout_seconds":1},{"api_key":"bad key"},
                        {"title":KEY},{"base_url":"http://evil.invalid"}):
            with self.subTest(changes=list(changes)):
                with self.assertRaises(ApiError):
                    self.save(**changes)
                self.assertIsNone(self.get()["connection"])
    @unittest.skipUnless(os.name=="nt","Windows DPAPI")
    def test_http_requires_origin_and_write_token(self):
        import http.client
        import threading
        from web_alarm.server import create_server
        server=create_server(self.api,host="127.0.0.1",port=0)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(thread.join,5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        port=server.server_address[1]
        def req(method,path,headers=None,body=None):
            conn=http.client.HTTPConnection("127.0.0.1",port,timeout=10)
            try:
                conn.request(method,path,body=json.dumps(body) if body is not None else None,
                             headers={"Content-Type":"application/json",**(headers or {})})
                r=conn.getresponse()
                payload=r.read().decode()
                self.assertNotIn(KEY,payload)
                return r.status,json.loads(payload)
            finally:
                conn.close()
        data={"base_revision":0,"title":"Cloud demo","api_key":KEY,"timeout_seconds":30}
        origin={"Origin":f"http://127.0.0.1:{port}"}
        access=req("GET","/ui/ultra-chat/write-capability")[1]["ultra_chat_write"]
        token={access["header"]:access["token"]}
        for headers in ({},origin,token,{**token,"Origin":"http://evil.invalid"}):
            self.assertEqual(req("POST",URL,headers,data)[0],403)
            self.assertFalse(self.api.model_cards.settings_path.exists())
        self.assertEqual(req("POST",URL,{**origin,**token},data)[0],200)
        self.assertEqual(req("GET",URL)[0],200)
        self.assertFalse(self.get()["generation_allowed"])

    @unittest.skipUnless(os.name=="nt","Windows DPAPI")
    def test_stale_revision_preserves_saved_profile_and_secret(self):
        stale=self.get()["revision"]
        saved=self.save()
        before=self.api.model_cards.settings_path.read_bytes()
        files={p.name:p.read_bytes() for p in self.root.rglob("*.dpapi")}
        with self.assertRaises(ApiError):
            self.save(base_revision=stale,api_key="STALE-SYNTHETIC")
        with self.assertRaises(ApiError):
            self.api.dispatch("POST",URL,{"base_revision":stale,"delete":True})
        self.assertEqual(self.get(),{k:v for k,v in saved.items() if k!="old_credential_cleanup"})
        self.assertEqual(self.api.model_cards.settings_path.read_bytes(),before)
        self.assertEqual({p.name:p.read_bytes() for p in self.root.rglob("*.dpapi")},files)

    @unittest.skipUnless(os.name=="nt","Windows DPAPI")
    def test_failed_rotation_preserves_previous_secret(self):
        from web_alarm.model_cards import ModelCardsStoreError
        self.save()
        before=self.api.model_cards.settings_path.read_bytes()
        files={p.name:p.read_bytes() for p in self.root.rglob("*.dpapi")}
        with patch.object(self.api.model_cards,"_write",side_effect=ModelCardsStoreError("synthetic failure")):
            with self.assertRaises(ApiError):
                self.save(api_key="ROTATION-SYNTHETIC")
        self.assertEqual(self.api.model_cards.settings_path.read_bytes(),before)
        self.assertEqual({p.name:p.read_bytes() for p in self.root.rglob("*.dpapi")},files)
        self.assertTrue(self.get()["connection"]["credential_present"])

    @unittest.skipUnless(os.name=="nt","Windows DPAPI")
    def test_builtin_settings_write_preserves_external_profile(self):
        saved=self.save()
        before=saved["connection"]
        self.api.dispatch("POST","/ultra/model-cards/gigachat_2/settings",
                          {"base_revision":saved["revision"],"description":"Synthetic built-in description"})
        self.assertEqual(self.get()["connection"],before)
        self.assertEqual(self.get()["revision"],saved["revision"]+1)
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),1)
        self.assertEqual(len(self.api.ultra_connections.catalog()["columns"]["api"]["connections"]),7)

    @unittest.skipUnless(os.name=="nt","Windows DPAPI")
    def test_new_secret_has_explicit_current_owner_and_protected_dacl(self):
        import win32api
        import win32con
        import win32security as security
        from web_alarm.colibri_bridge_transport import _windows_private_acl
        self.assertTrue(self.save()["connection"]["credential_present"])
        path = next(self.root.rglob("*.dpapi"))
        token = security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
        try:
            actor = security.ConvertSidToStringSid(security.GetTokenInformation(token, security.TokenUser)[0])
        finally:
            token.Close()
        desc = security.GetNamedSecurityInfo(str(path), security.SE_FILE_OBJECT,
            security.OWNER_SECURITY_INFORMATION | security.DACL_SECURITY_INFORMATION)
        self.assertEqual(security.ConvertSidToStringSid(desc.GetSecurityDescriptorOwner()), actor)
        control, _ = desc.GetSecurityDescriptorControl()
        self.assertTrue(control & 0x1000, "new credential DACL must be protected")
        _windows_private_acl(path.parent)
        _windows_private_acl(path)
        self.assertEqual(_crypt(path.read_bytes(), False), KEY.encode())

    @unittest.skipUnless(os.name=="nt","Windows DPAPI")
    def test_new_secret_acl_refusal_prevents_settings_publication(self):
        from web_alarm import external_api_secrets as secrets
        from web_alarm.colibri_bridge_transport import BridgeFault
        self.save()
        previous = next(self.root.rglob("*.dpapi"))
        before = self.api.model_cards.settings_path.read_bytes()
        original = previous.read_bytes()
        real_acl = secrets._windows_private_acl
        refused = []

        def reject_new_file(path):
            if path.suffix == ".dpapi" and path != previous:
                refused.append(path)
                raise BridgeFault("unsafe_discovery")
            return real_acl(path)

        with patch.object(secrets, "_windows_private_acl", side_effect=reject_new_file):
            with self.assertRaises(ApiError):
                self.save(api_key="ROTATION-SYNTHETIC")
        self.assertEqual(len(refused), 1)
        self.assertFalse(refused[0].exists())
        self.assertEqual(self.api.model_cards.settings_path.read_bytes(), before)
        self.assertEqual(list(self.root.rglob("*.dpapi")), [previous])
        self.assertEqual(previous.read_bytes(), original)
        self.assertTrue(self.get()["connection"]["credential_present"])

    @unittest.skipUnless(os.name=="nt","Windows DPAPI")
    def test_new_secret_collision_never_overwrites_or_deletes_existing_file(self):
        from web_alarm.external_api_secrets import SecretError, protect_secret, write_credential
        self.save()
        path = next(self.root.rglob("*.dpapi"))
        before = path.read_bytes()
        identity = path.stem.removeprefix("external-api-")
        with self.assertRaises(SecretError):
            write_credential(path.parent.parent, identity, protect_secret("COLLISION-SYNTHETIC"))
        self.assertEqual(path.read_bytes(), before)
        self.assertTrue(self.get()["connection"]["credential_present"])

    def test_dpapi_failure_is_closed(self):
        from web_alarm.external_api_secrets import SecretError
        with patch("web_alarm.external_api_secrets.protect_secret",side_effect=SecretError("fail")):
            with self.assertRaises(ApiError):
                self.save()
        self.assertIsNone(self.get()["connection"])
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),0)

@unittest.skipUnless(os.name == "nt", "Windows DPAPI")
class CloudRuAuthorityTests(unittest.TestCase):
    def setUp(self):
        from test_web_alarm_ordinary_application import CloudRuApplicationTests

        # Reuse the normal HTTP server, isolated Workspaces, and Cloud.ru fixture.
        self.case = CloudRuApplicationTests("test_cloudru_stream_standard_turn_reopen_and_ledger")
        self.addCleanup(self.case.doCleanups)
        self.case.setUp()

    def ledger(self, workspace):
        from context_storage import read_workspace_identity_bounded
        from ultra_budget_ledger import BudgetLedger

        root = Path(self.case.api.registry.get(workspace).workspace_root)
        return BudgetLedger(root, read_workspace_identity_bounded(root)["workspace_id"])

    def test_catalog_probe_does_not_authorize_a_turn(self):
        case = self.case
        server, read, write, base, workspace, _ = case.app()
        body = case.body()
        self.assertEqual(case.check_model(server, {})[0], 403)
        self.assertEqual(case.calls, [])
        status, checked = case.check_model(server, write)
        self.assertEqual((status, checked["outcome"], checked["synthetic"]), (200, "CATALOG_VERIFIED", True))
        self.assertEqual([call[0] for call in case.calls], ["GET"])

        for headers in (read, {"Origin": write["Origin"]}, {**write, "Origin": "http://example.invalid"}):
            status, _ = case.http(server, "POST", base + "/turns", body, headers)
            self.assertEqual(status, 403)
        status, denied = case.http(server, "POST", base + "/turns", body, write)
        self.assertEqual((status, denied["error"]["code"]), (409, "ordinary_model_selection_changed"))
        self.assertEqual([call[0] for call in case.calls], ["GET"])
        self.assertIsNone(case.http(server, "GET", base + "/turns/latest", headers=read)[1]["turn"])
        self.assertEqual(case.http(server, "GET", base + "/messages", headers=read)[1]["messages"], [])
        self.assertFalse(self.ledger(workspace).recover().attempts)

    def test_registered_standard_sends_selected_cloudru_without_catalog_preflight(self):
        from types import SimpleNamespace
        import httpx
        import ultra_budget_policy as policy
        from web_alarm.cloudru_transport import BASE_URL, WIRE_MODEL
        from web_alarm.turn_service import identities

        case = self.case
        server, read, write, base, workspace, chat_id = case.app(factory=False)
        server.web_alarm_launch = SimpleNamespace(standard=True)
        server.web_alarm_instance = {"profile": "standard"}
        key = "SYNTHETIC-KEY-STANDARD-NO-PROBE"
        body = case.body()
        ledger = self.ledger(workspace)
        attempt_id = identities(ledger.workspace_id, chat_id, body["idempotency_key"])["attempt_id"]
        calls = []

        def exchange(request):
            calls.append((request.method, str(request.url)))
            self.assertEqual((request.method, str(request.url)), ("POST", BASE_URL + "/chat/completions"))
            self.assertTrue(request.headers["Authorization"] == "Bearer " + key)
            receipt, envelope = ledger.reservation(attempt_id)
            self.assertEqual(receipt.record.state, policy.SENT)
            self.assertEqual(envelope["wire_utf8"].encode(), request.content)
            payload = json.loads(request.content)
            self.assertEqual((payload["model"], payload["stream"]), (WIRE_MODEL, True))
            events = (
                {"model": WIRE_MODEL, "choices": [{"index": 0, "delta": {"content": "Synthetic answer"},
                                                   "finish_reason": "stop"}]},
                {"choices": [], "usage": {"prompt_tokens": 7, "completion_tokens": 5, "total_tokens": 12}},
            )
            sse = "".join("data: " + json.dumps(event) + "\n\n" for event in events) + "data: [DONE]\n\n"
            return httpx.Response(200, headers={"Content-Type": "text/event-stream"}, content=sse.encode())

        with patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport",
                   return_value=httpx.MockTransport(exchange)) as factory:
            revision = case.api.model_cards.external_api()["revision"]
            status, saved = case.http(server, "POST", URL, {
                "base_revision": revision, "title": "Synthetic STANDARD", "api_key": key,
                "timeout_seconds": 5,
            }, write)
            self.assertEqual(status, 200)
            self.assertIs(saved["generation_allowed"], False)
            cap, _, _ = case.tokens(server)
            model = next(row for row in cap["models"] if row["model_id"] == case.model)
            self.assertEqual(model["availability"], "AVAILABLE")
            self.assertEqual(case.http(server, "POST", base + "/model", {"model_ref": case.model}, write)[0], 200)
            factory.assert_not_called()

            status, turn = case.http(server, "POST", base + "/turns", body, write)
            self.assertEqual((status, turn.get("state"), turn.get("answer")), (200, "SUCCEEDED", "Synthetic answer"))
            self.assertEqual(turn["execution_mode"], "CLOUDRU_REAL")
            self.assertEqual(turn["usage"]["total_tokens"], 12)
            self.assertEqual(case.http(server, "POST", base + "/turns", body, write)[1]["turn_id"], turn["turn_id"])
            factory.assert_called_once_with(verify=True, retries=0, trust_env=False)
        self.assertEqual(calls, [("POST", BASE_URL + "/chat/completions")])
        self.assertEqual(ledger.reservation(attempt_id)[0].record.state, policy.KNOWN_TERMINAL)
        page = case.http(server, "GET", base + "/messages", headers=read)[1]
        self.assertEqual([row["text"] for row in page["messages"]], [body["text"], "Synthetic answer"])

    def test_credential_revocation_after_sent_record_prevents_dispatch(self):
        import ultra_budget_policy as policy
        from ultra_budget_ledger import BudgetLedger

        case = self.case
        server, read, write, base, workspace, _ = case.app()
        case.select(server, write, base)
        body = case.body()
        original = BudgetLedger.mark_sent
        revoked = []

        def mark_then_revoke(ledger, attempt_id):
            receipt = original(ledger, attempt_id)
            cards = case.api.model_cards
            current = cards.external_api()
            saved = cards.save_external_api({
                "base_revision": current["revision"], "title": current["connection"]["title"],
                "timeout_seconds": current["connection"]["timeout_seconds"],
                "api_key": "OFFLINE-CLOUDRU-ROTATED-SYNTHETIC-KEY",
            })
            revoked.append(saved["connection"]["enabled"])
            return receipt

        with patch.object(BudgetLedger, "mark_sent", mark_then_revoke):
            status, turn = case.http(server, "POST", base + "/turns", body, write)
        self.assertEqual(revoked, [True])
        self.assertEqual((status, turn.get("state"), turn.get("answer")), (200, "UNKNOWN", None))
        self.assertEqual(turn["diagnostic_code"], "admission_commit_uncertain")
        receipt, _ = self.ledger(workspace).reservation(turn["attempt_id"])
        self.assertEqual(receipt.record.state, policy.UNKNOWN_TERMINAL)
        self.assertGreater(receipt.record.liability_tokens, 0)
        self.assertEqual(case.http(server, "POST", base + "/turns", body, write)[1]["state"], "UNKNOWN")
        page = case.http(server, "GET", base + "/messages", headers=read)[1]
        self.assertEqual([row["text"] for row in page["messages"]], [body["text"]])
        self.assertEqual([call[0] for call in case.calls], ["GET"])

    def test_cloudru_budget_denial_stops_before_provider_post(self):
        from ultra_budget_ledger import BudgetLedger, LedgerDenied
        from web_alarm import ordinary_chat_bridge

        case = self.case
        server, read, write, base, workspace, _ = case.app()
        case.select(server, write, base)
        bounded = ordinary_chat_bridge.offline_policy()
        bounded["ordinary"]["max_scope_liability_tokens"] = 1
        real_reserve = BudgetLedger.reserve
        denials = []

        def observe_reserve(ledger, *args):
            try:
                return real_reserve(ledger, *args)
            except LedgerDenied as exc:
                denials.append(str(exc))
                raise

        with patch.object(ordinary_chat_bridge, "offline_policy", return_value=bounded), \
                patch.object(BudgetLedger, "reserve", observe_reserve):
            status, turn = case.http(server, "POST", base + "/turns", case.body(), write)
        self.assertEqual((status, turn.get("state"), turn.get("answer")), (200, "FAILED", None))
        self.assertEqual(denials, ["POLICY_DENY:RUN_LIABILITY_EXCEEDED"])
        self.assertFalse(self.ledger(workspace).recover().attempts)
        self.assertEqual([call[0] for call in case.calls], ["GET"])
        page = case.http(server, "GET", base + "/messages", headers=read)[1]
        self.assertEqual(page["usage_summary"]["attempts"], 0)


if __name__=="__main__":
    unittest.main()
