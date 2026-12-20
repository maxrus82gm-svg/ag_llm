"""Synthetic-only probes through the actual Ordinary endpoints and bounded transports."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

import httpx
from model_registry import CLOUDRU_WIRE_ID, cloudru_model_id
from test_web_alarm_api_profiles import draft, selection
from test_web_alarm_api_constructor import ROUTE
from web_alarm.ordinary_provider import DIAGNOSTICS
from web_alarm.standard_live import prepare_personal_chat
from ultra_budget_ledger import BudgetLedger

TEXT = "  Контроль 🌿\nТолько это сообщение.  "
SECOND = "GigaChat/GigaChat-4-37B-A3"


def confirmation(cards, mid, message=TEXT):
    card = cards.card(mid)
    return dict(api_profile="main", message=message, request_id=uuid4().hex,
                revision=cards.external_api()["revision"],
                **{k:card[k] for k in ("model_id","profile_id","provider_id","provider_model_id","settings_version")})


def reply(wire, text="OFFLINE answer"):
    events = [
        {"model":wire, "choices":[{"index":0, "delta":{"content":text}, "finish_reason":"stop"}]},
        {"choices":[], "usage":{"prompt_tokens":7, "completion_tokens":5, "total_tokens":12}}]
    sse = "".join("data: "+json.dumps(e)+"\n\n" for e in events)+"data: [DONE]\n\n"
    return httpx.Response(200, headers={"Content-Type":"text/event-stream"}, content=sse.encode())


class ModelDiagnostics(unittest.TestCase):
    def setUp(self):
        from test_web_alarm_ordinary_application import CloudRuApplicationTests
        self.case = c = CloudRuApplicationTests("test_cloudru_stream_standard_turn_reopen_and_ledger")
        self.addCleanup(c.doCleanups)
        c.setUp()
        self.server, self.read, self.write, self.base, _, _ = c.app(factory=False)
        self.server.web_alarm_launch = SimpleNamespace(standard=True)
        self.server.web_alarm_instance = {"profile":"standard"}
        self.cards = c.api.model_cards
        self.personal, self.root, self.wid = prepare_personal_chat(c.api)
        self.observed = []
        self.mode = "answer"
        transport = patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport",
                          side_effect=lambda **opts:httpx.MockTransport(self.exchange))
        self.addCleanup(transport.stop)
        transport.start()

    def register(self, title="One"):
        key = "SYNTHETIC-"+title
        row = dict(base_revision=self.cards.external_api()["revision"], api_profile="main",
                   connection=draft(None, title=title, diagnostic_limit_chars=1000, api_key=key, test_message=TEXT),
                   selections=[selection(w, True) for w in (SECOND, CLOUDRU_WIRE_ID, "text/embedding-v1")])
        status, saved = self.case.http(self.server, "POST", ROUTE, row, self.write)
        self.assertEqual(status, 200)
        return saved["saved_profile_id"]

    def exchange(self, req):
        self.assertEqual((req.method, str(req.url)), ("POST","https://foundation-models.api.cloud.ru/v1/chat/completions"))
        data = json.loads(req.content)
        self.observed.append((data, req.headers["authorization"], req.content))
        if self.mode == "timeout":
            raise httpx.ReadTimeout("synthetic")
        if self.mode == "denied":
            return httpx.Response(401, text="PRIVATE-PROVIDER-BODY")
        return reply(data["model"] if self.mode == "answer" else CLOUDRU_WIRE_ID,
                     getattr(self, "reply_text", "OFFLINE answer"))

    def send(self, mid, preview, auth=None):
        return self.case.http(self.server, "POST", "/ultra/model-cards/"+mid+"/check",
                              {"preview":preview}, self.write if auth is None else auth)

    def test_exact_context_identity_ledger_replay_and_zero_working_history(self):
        service = self.server.web_alarm_ultra_chat
        before = service.chats(self.personal.workspace_id)["chats"]
        for title in ("One", "Two"):
            pid = self.register(title)
            for wire in (SECOND, CLOUDRU_WIRE_ID):
                mid = cloudru_model_id(pid,wire)
                p = confirmation(self.cards, mid)
                count = len(self.observed)
                self.assertEqual(self.send(mid,p,auth={})[0],403)
                status, result = self.send(mid,p)
                self.assertEqual((status,result.get("outcome"),result.get("text")), (200,"CONFIRMED","OFFLINE answer"),result)
                self.assertEqual(self.send(mid,p)[1],result)
                self.assertEqual(len(self.observed),count+1)
                data, auth, raw = self.observed[-1]
                self.assertTrue(auth == "Bearer SYNTHETIC-"+title)
                self.assertEqual(data["model"],wire)
                self.assertEqual(data["messages"],[{"role":"user","content":p["message"]}])
                self.assertEqual(set(data)-{"model","messages","stream","stream_options","max_tokens","temperature"},set())
                from web_alarm.turn_service import identities
                attempt = identities(self.wid, DIAGNOSTICS, p["request_id"])["attempt_id"]
                _, envelope = BudgetLedger(self.root,self.wid).reservation(attempt)
                self.assertEqual(envelope["wire_utf8"].encode(),raw)
                self.assertEqual(self.cards.card(mid)["api"]["reason"],"CONFIRMED")
                print("MOCK TRANSPORT ONLY",title,json.dumps(data,ensure_ascii=False),"exact_wire=True")
        self.assertEqual(service.chats(self.personal.workspace_id)["chats"],before)
        self.assertEqual(self.case.http(self.server,"GET",self.base+"/messages",headers=self.read)[1]["messages"],[])
        reserved="/ultra/chat/workspaces/"+self.personal.workspace_id+"/chats/"+DIAGNOSTICS
        self.assertEqual(self.case.http(self.server,"GET",reserved+"/messages",headers=self.read)[0],404)

    def test_stale_foreign_and_nontext_denied_without_io(self):
        a,b = self.register(),self.register("Two")
        mid = cloudru_model_id(a,SECOND)
        p = confirmation(self.cards,mid)
        for override in (dict(profile_id=b),dict(message="Other"),dict(settings_version="other"),
                         dict(model_id=cloudru_model_id(b,SECOND)),dict(api_profile="other"),dict(provider_id="gigachat"),
                         dict(provider_model_id=CLOUDRU_WIRE_ID),dict(tools=[]),dict(revision=True)):
            self.assertIn(self.send(mid,{**p,**override})[0],(400,409))
        other = cloudru_model_id(a,"text/embedding-v1")
        self.assertGreaterEqual(self.send(other,confirmation(self.cards,other))[0],400)
        self.cards.save_external_api(dict(base_revision=p["revision"],api_profile="main",
            connection=draft(a,title="One",diagnostic_limit_chars=1000,test_message="Other"),selections=[]))
        self.assertEqual(self.send(mid,p)[0],409)
        self.assertEqual(self.observed,[])

    def test_unknown_wrong_wire_and_denial_do_not_repeat_or_erase_prior_success(self):
        pid = self.register()
        mid = cloudru_model_id(pid,SECOND)
        self.assertEqual(self.send(mid,confirmation(self.cards,mid))[1]["outcome"],"CONFIRMED")
        for i, self.mode in enumerate(("wrong","denied","timeout"),2):
            r = self.send(mid,confirmation(self.cards,mid))[1]
            self.assertIn(r.get("outcome"),("FAILED","UNKNOWN"),r)
            self.assertEqual(len(self.observed),i)
            card = self.cards.card(mid)
            self.assertNotEqual(card["api"]["reason"],"CONFIRMED")
            self.assertEqual(card["last_diagnostic_reply"],"OFFLINE answer")
            self.assertIsNotNone(card["api"]["last_success_at"])
            print("MOCK TRANSPORT ONLY",self.mode,r["outcome"],r["text"])

    def test_catalog_beyond_old_row_cap_and_last_model_is_selectable_without_preflight(self):
        pid = self.register()
        wires = ["Cloud/Chat-%04d" % i for i in range(2051)]
        actions = []
        def catalog(request):
            actions.append((request.method, str(request.url)))
            return httpx.Response(200, json={"data":[{"id":w} for w in wires]})
        revision = self.cards.external_api()["revision"]
        with patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport",
                   side_effect=lambda **opts:httpx.MockTransport(catalog)):
            status, state = self.case.http(self.server, "POST", ROUTE,
                dict(base_revision=revision, api_profile="main", catalog_draft=draft(pid)), self.write)
        self.assertEqual(actions,[("GET","https://foundation-models.api.cloud.ru/v1/models")])
        self.assertEqual(status,200)
        self.assertEqual(state["models"],wires)
        self.assertIs(state["generation_confirmed"],False)
        self.assertEqual(self.cards.external_api()["revision"],revision)
        self.assertEqual(self.observed,[])
        last = wires[-1]
        mid = cloudru_model_id(pid,last)
        self.assertIsNone(self.cards.external_pin(mid))
        status, _ = self.case.http(self.server,"POST", ROUTE, dict(base_revision=revision,api_profile="main",
            connection=draft(pid,title="One",diagnostic_limit_chars=1000,test_message=TEXT),
            selections=[selection(last,True,True,overview=True)]), self.write)
        self.assertEqual(status,200)
        self.assertEqual(self.observed,[])
        self.assertEqual(self.send(mid,confirmation(self.cards,mid))[1]["outcome"],"CONFIRMED")
        self.assertEqual([r[0]["model"] for r in self.observed],[last])
        print("MOCK TRANSPORT ONLY 2051 rows, one GET, zero implicit generation, explicit last ID",last)

    def test_empty_secondary_probe_needs_preview_and_has_no_side_effects(self):
        mid = cloudru_model_id(self.register(), SECOND)
        before = self.cards._checks()
        status, body = self.case.http(self.server, "POST", "/ultra/model-cards/"+mid+"/check", {}, self.write)
        self.assertEqual((status, body["outcome"], body["network_calls"]), (200, "LIVE_CHECK_NOT_AUTHORIZED", 0))
        self.assertEqual(body["card"]["model_id"], mid)
        self.assertEqual(self.cards._checks(), before)
        self.assertEqual(self.observed, [])

    def test_diagnostic_result_is_current_across_reopen_chat_and_replay(self):
        mid = cloudru_model_id(self.register("Trial"), SECOND)
        ledger = BudgetLedger(self.root, self.wid)
        previous, stamp = "", None
        probes = []
        for i, (self.mode, outcome, kind, fragment) in enumerate((
                ("denied", "FAILED", "error", "401"),
                ("answer", "CONFIRMED", "reply", "Answer A"),
                ("denied", "FAILED", "error", "401"),
                ("timeout", "UNKNOWN", "unknown", "неизвестен"),
                ("answer", "CONFIRMED", "reply", "Answer B")), 1):
            self.reply_text = fragment
            preview = confirmation(self.cards, mid)
            status, result = self.send(mid, preview)
            self.assertEqual((status, result["outcome"]), (200, outcome))
            probes.append(preview)
            self.assertEqual(len(self.observed), i)
            status, catalog = self.case.http(self.server, "GET", "/ultra/model-cards", headers=self.read)
            self.assertEqual(status, 200)
            card = next(c for c in catalog["cards"] if c["model_id"] == mid)
            out = card["last_output"]
            self.assertIsNotNone(out)
            self.assertEqual(out["kind"], kind)
            self.assertIn(fragment, out["text"])
            self.assertEqual(out["at"], card["api"]["last_diagnostic_at"])
            if kind == "reply":
                previous, stamp = fragment, out["at"]
            else:
                self.assertNotIn("Answer", out["text"])
            self.assertEqual((card["last_diagnostic_reply"], card["last_reply_at"]), (previous, stamp))
            raw = self.cards.checks_path.read_bytes()
            for secret in ("PRIVATE-PROVIDER-BODY", "SYNTHETIC-Trial"):
                self.assertNotIn(secret, json.dumps([result, card]))
                self.assertNotIn(secret.encode(), raw)
            record = json.loads(raw)["checks"][card["connection_id"]]
            self.assertEqual(record["last_output"], out)
            self.assertEqual(record["history"][-1]["source"], "diagnostic")
            budget = ledger.recover()
            self.assertEqual(len(budget.attempts), i)
            # Even an old successful Turn replayed after a timeout cannot republish its reply.
            for old in (probes[-1], probes[1] if i > 2 else probes[0]):
                self.assertEqual(self.send(mid, old)[0], 200)
            self.assertEqual(len(self.observed), i)
            self.assertEqual(self.cards.checks_path.read_bytes(), raw)
            self.assertEqual(ledger.recover(), budget)
        self.reply_text = "Ordinary chat only"
        self.assertEqual(self.case.http(self.server, "POST", self.base+"/model", {"model_ref":mid}, self.write)[0], 200)
        body = {**self.case.body(), "model_ref":mid}
        self.assertEqual(self.case.http(self.server, "POST", self.base+"/turns", body, self.write)[1]["state"], "SUCCEEDED")
        self.assertEqual(self.cards.card(mid)["api"]["last_success_source"], "chat")
        self.assertEqual(len(self.observed), 6)
        for method, extra in ((self.cards.record_chat_failure, {"code":"provider_http_401"}),
                              (self.cards.record_chat_unknown, {})):
            self.assertTrue(method(mid, card["settings_version"], turn_id=uuid4().hex, **extra))
            fresh = self.cards.card(mid)
            self.assertEqual(fresh["last_output"], out)
            self.assertEqual((fresh["last_diagnostic_reply"], fresh["last_reply_at"]), (previous, stamp))

    def test_h78_stale_reply_projection_without_rewriting_history(self):
        mid = cloudru_model_id(self.register(), SECOND)
        version = self.cards.card(mid)["settings_version"]
        self.cards.record_chat_success(mid, version, diagnostic=True, turn_id=uuid4().hex, reply="Previous")
        first = self.cards.card(mid)
        for method, extra, kind in ((self.cards.record_chat_failure, {"code":"provider_http_401"}, "error"),
                                    (self.cards.record_chat_unknown, {}, "unknown")):
            method(mid, version, turn_id=uuid4().hex, diagnostic=True, **extra)
            data = json.loads(self.cards.checks_path.read_bytes())
            rec = data["checks"][first["connection_id"]]
            rec["last_output"] = first["last_output"]
            rec["history"][-1]["source"] = "chat"  # exact H78 legacy shape
            self.cards._write(self.cards.checks_path, data)
            before = self.cards.checks_path.read_bytes()
            fresh = self.cards.card(mid)
            self.assertEqual(fresh["last_output"]["kind"], kind)
            self.assertEqual(fresh["last_output"]["at"], rec["last_diagnostic_at"])
            self.assertEqual(fresh["last_diagnostic_reply"], "Previous")
            self.assertEqual(fresh["last_reply_at"], first["last_reply_at"])
            self.assertEqual(self.cards.checks_path.read_bytes(), before)

    def test_completed_diagnostic_publishes_late_without_replacing_newer_result(self):
        from concurrent.futures import ThreadPoolExecutor
        from datetime import datetime, timezone
        from threading import Event
        import run_store
        from web_alarm.server import WebAlarmApi
        from web_alarm.turn_service import TurnService, identities

        service = self.server.web_alarm_ultra_chat
        chats = service.chats(self.personal.workspace_id)["chats"]
        ledger = BudgetLedger(self.root, self.wid)
        submit = TurnService.submit

        def read():
            status, catalog = self.case.http(self.server, "GET", "/ultra/model-cards", headers=self.read)
            self.assertEqual(status, 200)
            card = next(c for c in catalog["cards"] if c["model_id"] == mid)
            raw = json.loads(self.cards.checks_path.read_bytes())["checks"][card["connection_id"]]
            self.assertEqual(raw["last_output"], card["last_output"])
            return card, raw

        def gate(instance, root, wid, chat_id, body):
            turn = submit(instance, root, wid, chat_id, body)
            if chat_id == DIAGNOSTICS and body["idempotency_key"] == a["request_id"]:
                completed.set()
                if not release.wait(40):
                    raise AssertionError("B did not finish while A was paused after submit")
            return turn

        cases = (("denied", "FAILED", "error", "RED_CROSS"),
                 ("timeout", "UNKNOWN", "unknown", "UNKNOWN"),
                 ("answer", "CONFIRMED", "reply", "GREEN"))
        for index, (mode, outcome, kind, indicator) in enumerate(cases, 1):
            with self.subTest(second=mode):
                mid = cloudru_model_id(self.register("Trial"+str(index)), SECOND)
                a, b = confirmation(self.cards, mid), confirmation(self.cards, mid)
                completed, release = Event(), Event()
                self.mode, self.reply_text = "answer", "Success A"
                with patch.object(TurnService, "submit", gate), ThreadPoolExecutor(1) as pool:
                    older = pool.submit(self.case.http, self.server, "POST", "/ultra/model-cards/"+mid+"/check",
                                        {"preview": a}, self.write, timeout=60)
                    try:
                        self.assertTrue(completed.wait(30))
                        self.mode, self.reply_text = mode, "Success B"
                        status, result = self.send(mid, b)
                        self.assertEqual((status, result["outcome"]), (200, outcome))
                        interim, _ = read()
                        self.assertEqual((interim["last_output"]["kind"], interim["api"]["indicator"]), (kind, indicator))
                    finally:
                        release.set()
                    status, result = older.result(30)
                    self.assertEqual((status, result["outcome"]), (200, "CONFIRMED"))
                final, raw = read()
                self.assertEqual(final["last_output"], interim["last_output"])
                self.assertEqual(final["api"]["indicator"], indicator)
                turns = [identities(self.wid, DIAGNOSTICS, p["request_id"])["turn_id"] for p in (a, b)]
                stamps = [datetime.fromtimestamp(run_store.load_stream_records(self.root, t, "SERVER")[-1]["timestamp"],
                                                  timezone.utc).isoformat() for t in turns]
                self.assertEqual([x["turn_id"] for x in raw["history"]], turns)
                self.assertEqual([x["at"] for x in raw["history"]], stamps)
                self.assertEqual([x["outcome"] for x in raw["history"]], ["CONFIRMED", outcome])
                self.assertEqual(raw["last_diagnostic_at"], stamps[1])
                self.assertEqual(final["last_output"]["at"], stamps[1])
                expected = ("Success B", stamps[1]) if kind == "reply" else ("Success A", stamps[0])
                self.assertEqual((final["last_diagnostic_reply"], final["last_reply_at"]), expected)
                self.assertEqual(final["api"]["last_success_at"], expected[1])
                self.assertEqual(len(set(raw["seen_chat_turn_ids"])), 2)
                fresh = WebAlarmApi(self.case.root/"registry").model_cards.card(mid)
                for key in ("last_output", "last_reply_at", "last_diagnostic_reply"):
                    self.assertEqual(fresh[key], final[key])
                self.assertEqual(fresh["api"]["indicator"], indicator)
                snapshot = self.cards.checks_path.read_bytes()
                budget = ledger.recover()
                for old in (a, b):
                    self.assertEqual(self.send(mid, old)[0], 200)
                self.assertEqual(self.cards.checks_path.read_bytes(), snapshot)
                self.assertEqual(ledger.recover(), budget)
                self.assertEqual((len(budget.attempts), len(self.observed)), (index*2, index*2))
        self.assertEqual(service.chats(self.personal.workspace_id)["chats"], chats)

    def test_parallel_diagnostics_follow_completion_not_request_order(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        from web_alarm.turn_service import identities
        mid = cloudru_model_id(self.register(), SECOND)
        a, b = confirmation(self.cards, mid), confirmation(self.cards, mid)
        entered, release = Event(), Event()

        def transport(req):
            data = json.loads(req.content)
            self.assertEqual(data["model"], SECOND)
            self.observed.append(data)
            if len(self.observed) == 1:
                entered.set()
                if not release.wait(40):
                    raise AssertionError("second check blocked")
                return reply(SECOND, "Completed last")
            return reply(SECOND, "Completed first")

        with patch("web_alarm.cloudru_transport.httpx.AsyncHTTPTransport",
                   side_effect=lambda **opts: httpx.MockTransport(transport)), ThreadPoolExecutor(1) as pool:
            earlier = pool.submit(self.case.http, self.server, "POST", "/ultra/model-cards/"+mid+"/check",
                                  {"preview": a}, self.write, timeout=60)
            try:
                self.assertTrue(entered.wait(30))
                self.assertEqual(self.send(mid, b)[1]["text"], "Completed first")
                self.assertEqual(self.cards.card(mid)["last_output"]["text"], "Completed first")
            finally:
                release.set()
            self.assertEqual(earlier.result(30)[1]["text"], "Completed last")
        final = self.cards.card(mid)
        self.assertEqual(final["last_output"]["text"], "Completed last")
        rec = self.cards._checks()["checks"][final["connection_id"]]
        self.assertEqual([x["turn_id"] for x in rec["history"]],
                         [identities(self.wid, DIAGNOSTICS, p["request_id"])["turn_id"] for p in (b, a)])
        self.assertEqual(len(self.observed), 2)
        self.assertEqual(len(BudgetLedger(self.root, self.wid).recover().attempts), 2)

    def test_completion_position_survives_equal_and_decreasing_server_clocks(self):
        import time
        from datetime import datetime, timezone
        from web_alarm.turn_service import identities

        mid = cloudru_model_id(self.register(), SECOND)
        checks = [confirmation(self.cards, mid) for _ in range(3)]
        now = time.time()
        # Defer the two writes in memory. All three Turns run through the
        # actual router, mock transport and ledger before publication.
        updates = []
        with patch.object(self.cards, "_record", side_effect=lambda *args: updates.append(args)), \
                patch("web_alarm.turn_service.time", wraps=time) as clock:
            for probe, self.mode, seconds in zip(checks, ("answer", "denied", "timeout"), (now, now, now - 1)):
                clock.time.return_value = seconds
                self.assertEqual(self.send(mid, probe)[0], 200)
        self.assertEqual(len(updates), 3)
        for args in reversed(updates):
            self.assertTrue(self.cards._record(*args))
        card = self.cards.card(mid)
        record = self.cards._checks()["checks"][card["connection_id"]]
        self.assertEqual([x["turn_id"] for x in record["history"]],
                         [identities(self.wid, DIAGNOSTICS, p["request_id"])["turn_id"] for p in checks])
        self.assertEqual(record["last_success_at"], record["last_failure_at"])
        self.assertEqual(record["last_diagnostic_at"], datetime.fromtimestamp(now - 1, timezone.utc).isoformat())
        self.assertEqual((card["last_output"]["kind"], card["api"]["indicator"]), ("unknown", "UNKNOWN"))
        self.assertEqual(card["last_diagnostic_reply"], "OFFLINE answer")
        self.assertEqual(len(self.observed), 3)

    def test_completion_cannot_cross_profile_or_settings_change_before_write(self):
        from web_alarm.turn_service import identities

        pid, other = self.register(), self.register("Two")
        mid, second = cloudru_model_id(pid, SECOND), cloudru_model_id(other, SECOND)
        a = confirmation(self.cards, mid)
        updates = []
        with patch.object(self.cards, "_record", side_effect=lambda *args: updates.append(args)):
            self.assertEqual(self.send(mid, a)[1]["outcome"], "CONFIRMED")
        self.assertEqual(len(updates), 1)
        turn = identities(self.wid, DIAGNOSTICS, a["request_id"])["turn_id"]
        self.assertFalse(self.cards.record_chat_success(second, self.cards.card(second)["settings_version"],
                                                        turn_id=turn, diagnostic=True, reply="Other profile"))
        self.assertFalse(self.cards.record_chat_unknown(mid, a["settings_version"], turn_id=turn, diagnostic=True))
        self.assertFalse(self.cards._checks()["checks"])
        self.assertEqual(self.send(second, confirmation(self.cards, second))[1]["outcome"], "CONFIRMED")
        self.cards.save_external_api(dict(base_revision=a["revision"], api_profile="main",
            connection=dict(draft(pid, title="One", diagnostic_limit_chars=1000, test_message=TEXT),
                            timeout_seconds=45), selections=[]))
        self.assertNotEqual(a["settings_version"], self.cards.card(mid)["settings_version"])
        self.mode = "denied"
        self.assertEqual(self.send(mid, confirmation(self.cards, mid))[1]["outcome"], "FAILED")
        snapshot = self.cards.checks_path.read_bytes()
        self.assertFalse(self.cards._record(*updates[0]))
        self.assertEqual(self.cards.checks_path.read_bytes(), snapshot)
        self.assertEqual(self.cards.card(mid)["api"]["indicator"], "RED_CROSS")
        self.assertEqual(self.cards.card(second)["api"]["indicator"], "GREEN")
        self.assertEqual(len(self.observed), 3)

    def test_registered_secondary_ordinary_chat_and_recovery(self):
        pid = self.register()
        mid = cloudru_model_id(pid, SECOND)
        self.assertEqual(self.case.http(self.server,"POST",self.base+"/model",{"model_ref":mid},self.write)[0],200)
        body = {**self.case.body(), "model_ref":mid}
        for _ in range(2):
            status, row = self.case.http(self.server,"POST",self.base+"/turns",body,self.write)
            self.assertEqual((status,row.get("state")),(200,"SUCCEEDED"),row)
        self.assertEqual(len(self.observed),1)
        self.assertEqual(self.observed[0][0]["model"],SECOND)
        self.assertEqual(self.cards.card(mid)["api"]["last_success_source"],"chat")

class NativeDiagnostics(unittest.TestCase):
    def setUp(self):
        import tempfile
        from web_alarm.server import WebAlarmApi
        from web_alarm.ordinary_provider import OrdinaryApplicationChatService, OrdinaryProviderFactory
        import gigachat_transport as oauth
        import gigachat_runtime as rt
        from model_registry import get_model_spec
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.api = WebAlarmApi(Path(tmp.name)/"web")
        self.rec, self.root, self.wid = prepare_personal_chat(self.api)
        self.cards = self.api.model_cards
        self.service = OrdinaryApplicationChatService(self.api.registry, OrdinaryProviderFactory(), api=self.api)
        self.service._registered_standard = lambda:True
        self.checker = self.cards.checker
        self.mid = "gigachat_2"
        self.wire = get_model_spec(self.mid).provider_model_id
        self.catalog = [self.wire, get_model_spec("gigachat_2_pro").provider_model_id]
        self.posts = []
        self.failure = False
        def mock(req):
            import time
            if str(req.url) == oauth.OAUTH_URL:
                return httpx.Response(200,json={"access_token":"SYNTHETIC-TOKEN","expires_at":int((time.time()+1700)*1000)})
            if str(req.url) == rt.MODELS_URL:
                return httpx.Response(403 if self.failure else 200,json={"data":[{"id":s} for s in self.catalog]})
            self.assertEqual(str(req.url),oauth.CHAT_URL)
            self.posts.append(req.content)
            from web_alarm.standard_live import OBSERVED_MODEL
            return httpx.Response(200,json={"model":OBSERVED_MODEL,"choices":[{"message":{"role":"assistant",
                "content":"Synthetic answer"},"finish_reason":"stop"}],
                "usage":{"prompt_tokens":7,"completion_tokens":5,"total_tokens":12}})
        for p in (patch.dict(os.environ,{"GIGACHAT_CREDENTIALS":"SYNTHETIC","GIGACHAT_SCOPE":"GIGACHAT_API_PERS"}),
                  patch("gigachat_runtime.httpx.AsyncHTTPTransport",side_effect=lambda **opts:httpx.MockTransport(mock))):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.close)
        self.connection = dict(profile_id="gigachat-default",provider_id="gigachat",protocol="gigachat-oauth",
            timeout_seconds=30,base_url=self.cards.external_api()["constructor"]["providers"]["gigachat"]["base_url"])
        self.api.dispatch("POST",ROUTE,dict(base_revision=0,api_profile="main",connection=dict(self.connection,
            title="Server",test_message=TEXT,diagnostic_limit_chars=1000),selections=[]))

    def close(self):
        s=self.service._factory._session
        if s:
            s.close()
            self.service._factory._session=None

    def send(self,p):
        return self.api.dispatch("POST","/ultra/model-cards/"+self.mid+"/check",{"preview":p})[1]

    def grant(self):
        self.service.start_live({"confirmation":"GIGACHAT 6"})
        return self.service._connection_state()[3]

    def test_web56_consent_is_bound_to_authority_not_answer_age(self):
        import hashlib
        from dataclasses import asdict,replace
        from web_alarm import standard_live as live
        from ordinary_chat_service import PreSendDenied
        from web_alarm.ultra_chat import UltraChatError
        from model_registry import get_model_spec
        from gigachat_runtime import MODELS_URL
        from gigachat_transport import CHAT_URL, OAUTH_URL
        import context_storage as core
        import platform
        current = live.standard_approval()
        policy = asdict(replace(current,max_request_bytes=4096))
        for c in policy['contracts']:
            c.pop('use_catalog_window')
        for k in ('grant_id','expires_at','user_go','independent_review'):
            del policy[k]
        policy['provider_models'] = [get_model_spec(c.model_id).provider_model_id for c in current.contracts]
        policy['endpoints'] = [OAUTH_URL,MODELS_URL,CHAT_URL]
        policy['host_installation'] = [platform.node(),str(Path.home())]
        old = live.save_standard_consent(self.root,self.wid,current,credential=live.standard_credentials())
        old['policy'] = hashlib.sha256(core._json_bytes(policy)).hexdigest()
        path = self.root.joinpath(*live._CONSENT)
        path.write_bytes(core._json_bytes(old))
        self.assertEqual(self.service._connection_state()[:2],('BLOCKED','consent_policy_changed'))
        with self.assertRaisesRegex(PreSendDenied,'consent_policy_changed'):
            self.service._open_standard_session()
        with patch('context_storage.os.fsync',side_effect=OSError('disk')):
            with self.assertRaises(UltraChatError):
                self.service.start_live({'confirmation':'GIGACHAT 6'})
        self.assertEqual(json.loads(path.read_bytes()),old)
        self.grant()
        self.close()
        consent=live.read_standard_consent(self.root,self.wid,live.standard_approval())
        self.assertNotEqual(consent['salt'],old['salt'])
        self.assertEqual(self.service._connection_state()[0],'RESTORE_REQUIRED')
        with patch.dict(os.environ,{'GIGACHAT_CREDENTIALS':'SYNTHETIC-changed'}):
            self.assertEqual(self.service._connection_state()[:2],('BLOCKED','consent_credentials_changed'))
        with patch('platform.node',return_value='another-machine'):
            self.assertEqual(self.service._connection_state()[:2],('BLOCKED','consent_policy_changed'))
        live.save_standard_consent(self.root,self.wid)
        self.assertEqual(self.service._connection_state()[0],'INACTIVE')
        self.assertFalse(self.posts)


    def test_native_catalog_never_grants_then_restore_preserves_salt_and_exact_context(self):
        def read():
            return self.api.dispatch("POST",ROUTE,dict(base_revision=1,api_profile="main",catalog_draft=self.connection))[1]
        self.assertEqual(set(read()["models"]),set(self.catalog))
        self.assertFalse(self.checker.authorized)
        self.assertEqual(self.posts,[])
        before = self.grant()
        self.assertTrue(read()["session_catalog"])
        self.assertEqual(self.posts,[])
        self.close()
        self.assertEqual(self.service._connection_state()[0],"RESTORE_REQUIRED")
        p = confirmation(self.cards,self.mid)
        with patch("web_alarm.standard_live.save_standard_consent",side_effect=AssertionError("regrant")):
            answer=self.send(p)
            self.assertEqual(answer["outcome"],"CONFIRMED",answer)
            self.assertEqual(self.service._connection_state()[3],before)
            self.assertEqual(self.service._connection_state()[0],"ACTIVE")
            self.assertEqual(self.send(confirmation(self.cards,self.mid))["outcome"],"CONFIRMED")
            active = self.cards.card(self.mid)
            self.assertEqual(active["api"]["indicator"], "GREEN")
            history = self.cards._checks()["checks"][active["connection_id"]]["history"]
            self.assertEqual([row["outcome"] for row in history], ["CONFIRMED", "CONFIRMED"])
            self.assertEqual(active["last_output"]["at"], history[-1]["at"])
            self.close()
            self.assertEqual(self.grant(),before)
        self.assertEqual(len(self.posts),2)
        for payload in self.posts:
            data=json.loads(payload)
            self.assertEqual(data["messages"],[{"role":"user","content":p["message"]}])
            self.assertNotIn("tools",data)
            self.assertEqual(data["model"],self.wire)
        print("MOCK TRANSPORT ONLY native ACTIVE/RESTORE_REQUIRED stable_salt=True",self.posts[0].decode())

    def test_blocked_revoked_disabled_or_missing_target_no_generation(self):
        from web_alarm.server import ApiError
        with self.assertRaises(ApiError):
            self.send(confirmation(self.cards,self.mid))
        self.grant()
        rev = self.cards.external_api()["revision"]
        self.cards.set_enabled(self.mid,dict(base_revision=rev,enabled=False))
        with self.assertRaises(ApiError):
            self.send(confirmation(self.cards,self.mid))
        self.cards.set_enabled(self.mid,dict(base_revision=rev+1,enabled=True))
        self.close()
        with patch.dict(os.environ,{"GIGACHAT_CREDENTIALS":"SYNTHETIC-CHANGED"}):
            self.assertEqual(self.service._connection_state()[0],"BLOCKED")
            with self.assertRaises(ApiError):
                self.send(confirmation(self.cards,self.mid))
        self.failure=True
        with self.assertRaises(ApiError):
            self.send(confirmation(self.cards,self.mid))
        self.failure=False
        self.catalog.remove(self.wire)
        with self.assertRaises(ApiError):
            self.send(confirmation(self.cards,self.mid))
        self.service.stop_live({})
        self.assertEqual(self.service._connection_state()[0],"INACTIVE")
        with self.assertRaises(ApiError):
            self.send(confirmation(self.cards,self.mid))
        self.assertFalse(self.posts)
