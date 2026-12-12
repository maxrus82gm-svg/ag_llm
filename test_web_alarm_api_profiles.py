"""Regression coverage for the EVM personal API profile and read-only draft catalog."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from model_registry import CLOUDRU_BASE_URL, CLOUDRU_WIRE_ID, CLOUDRU_MODEL_ID
from web_alarm.server import WebAlarmApi, ApiError
from web_alarm.model_cards import ModelCardsStoreError
from test_web_alarm_api_constructor import KEY, WIRE, ROUTE


def draft(pid=None, **extra):
    return dict(provider_id="cloudru", protocol="openai-chat", profile_id=pid,
                base_url=CLOUDRU_BASE_URL, timeout_seconds=30, **extra)


def selection(wire, chat=False, blueprints=False, **meta):
    return dict(provider_model_id=wire, chat=chat, blueprints=blueprints, **meta)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.restart()

    def restart(self):
        self.api = WebAlarmApi(self.root)
        self.cards = self.api.model_cards

    def state(self):
        return self.api.dispatch("GET", ROUTE)[1]

    def post(self, **body):
        return self.api.dispatch("POST", ROUTE, {"base_revision": self.state()["revision"], **body})[1]

    def save(self, pid=None, rows=None, owner="main", **changes):
        info = draft(pid, title="Ёж", diagnostic_limit_chars=1000)
        if pid is None:
            info["api_key"] = KEY
        info.update(changes)
        return self.post(api_profile=owner, connection=info, selections=rows or [])

    def test_eight_masks_legacy_writer_ratings_and_restart(self):
        for i in range(8):
            flags = [bool(i & bit) for bit in (1, 2, 4)]
            args = dict(zip(("overview", "chat", "blueprints"), flags))
            row = selection(WIRE, **args, description="Сильные стороны", ratings=["planner", "context"])
            state = self.save(None if not i else pid,[row],test_message="Привет! 🌎")
            pid = state["saved_profile_id"]
            mid = self.cards._cloud_model_id(pid,WIRE)
            self.restart()
            observed = self.state()["constructor"]["models"][mid]
            self.assertEqual({k:observed[k] for k in args},args)
            self.assertEqual(observed["ratings"],["planner","context"])
            self.assertEqual(self.state()["constructor"]["profiles"][pid]["test_message"],"Привет! 🌎")
            self.assertTrue(self.cards.is_enabled(mid))
            self.assertNotEqual(dict((r["role"], r["state"]) for r in self.cards.card(mid)["roles"])["planner"],"assigned")
        before = self.cards.external_pin(mid)
        self.save(pid,[selection(WIRE,overview=False,ratings=["executor"])])
        self.save(pid,[selection(WIRE,True)])
        other = self.post(new_api_profile="Проект")["saved_api_profile"]
        second = self.save(None,[selection(WIRE,ratings=["verifier"])],owner=other)["saved_profile_id"]
        self.restart()
        entries = self.state()["constructor"]["models"]
        self.assertEqual(entries[self.cards._cloud_model_id(second,WIRE)]["ratings"],["verifier"])
        self.assertFalse(entries[mid]["overview"])
        self.assertEqual(entries[mid]["ratings"],["executor"])
        self.assertEqual(entries[mid]["description"],"Сильные стороны")
        self.assertEqual(before,self.cards.external_pin(mid))

    def test_malformed_preferences_and_secret_in_message_are_atomic(self):
        pid = self.save(rows=[selection(WIRE)])["saved_profile_id"]
        before = self.cards.settings_path.read_bytes()
        for message in ("", "   ", "a"*501, KEY, "Привет\x00"):
            with self.assertRaises(ApiError):
                self.save(pid, test_message=message)
        for args in ({"overview":1},{"ratings":["unknown"]},{"ratings":["chat","chat"]}):
            with self.assertRaises(ApiError):
                self.save(pid,[selection(WIRE,**args)])
        self.assertEqual(before,self.cards.settings_path.read_bytes())
        self.save(pid, test_message="Ю"*500)

    def test_four_destinations_independent_and_no_implicit_removal(self):
        flags = [(False, False), (True, False), (False, True), (True, True)]
        rows = [selection("sample/" + str(i), *v) for i, v in enumerate(flags)]
        saved = self.save(rows=rows)
        self.assertEqual(saved["revision"], 1)
        pid = saved["saved_profile_id"]
        self.restart()
        by_wire = {v["provider_model_id"]: v for v in self.state()["constructor"]["models"].values()
                   if v["profile_id"] == pid}
        self.assertEqual(len(by_wire), 4)
        for i, expected in enumerate(flags):
            value = by_wire["sample/" + str(i)]
            self.assertEqual((value["chat"], value["blueprints"]), expected)
        self.save(pid, [selection("sample/3")])
        self.restart()
        models = [v for v in self.state()["constructor"]["models"].values() if v["profile_id"] == pid]
        self.assertEqual(len(models), 4)
        self.assertTrue(any(v["provider_model_id"] == "sample/3" and not v["chat"] and not v["blueprints"] for v in models))

    def test_legacy_read_is_pure_and_visibility_does_not_change_authority(self):
        self.post(title="Synthetic", timeout_seconds=30, api_key=KEY)
        old = self.cards.settings_path.read_bytes()
        pin = self.cards.external_pin()
        public = self.state()["constructor"]
        self.assertEqual(self.cards.settings_path.read_bytes(), old)
        m = public["models"][CLOUDRU_MODEL_ID]
        self.assertTrue(m["chat"] and m["blueprints"])
        self.assertEqual(public["profiles"][m["profile_id"]]["api_profile"], "main")
        self.save(m["profile_id"], [selection(CLOUDRU_WIRE_ID, False, True, display_name="Моя модель")])
        self.restart()
        self.assertEqual(self.cards.external_pin(), pin)
        m2 = self.state()["constructor"]["models"][CLOUDRU_MODEL_ID]
        self.assertEqual(m2["display_name"], "Моя модель")
        self.assertFalse(m2["chat"])
        self.assertTrue(m2["blueprints"])
        self.assertNotIn(KEY, json.dumps([self.state(), json.loads(self.cards.settings_path.read_bytes())]))

    def test_same_wire_separate_owners_and_connections(self):
        one = self.save(rows=[selection(WIRE, True)])["saved_profile_id"]
        other = self.post(new_api_profile="Личный")["saved_api_profile"]
        two = self.save(owner=other, rows=[selection(WIRE, False, True)])["saved_profile_id"]
        self.assertNotEqual(one, two)
        self.restart()
        directory = self.state()["constructor"]
        self.assertEqual(directory["api_profiles"][other]["title"], "Личный")
        models = {v["profile_id"]:v for v in directory["models"].values() if v["provider_model_id"] == WIRE}
        self.assertEqual(set(models), {one, two})
        self.assertTrue(models[one]["chat"] and not models[two]["chat"])
        prior = self.cards.settings_path.read_bytes()
        for owner,pid in [(other, one), ("main", two), ("missing", one)]:
            with self.assertRaises(ApiError):
                self.save(pid, owner=owner, api_key="OFFLINE-CLOUDRU-ROTATE")
        self.assertEqual(prior, self.cards.settings_path.read_bytes())

    def test_scoped_delete_toggle_and_server_access(self):
        pid = self.save(rows=[selection(WIRE)])["saved_profile_id"]
        other = self.post(new_api_profile="Ещё")["saved_api_profile"]
        before = self.cards.settings_path.read_bytes()
        for change in (dict(delete_profile=pid), dict(edit=dict(profile_id=pid, provider_id="cloudru",
                                                                protocol="openai-chat", profile_enabled=False))):
            with self.assertRaises(ApiError):
                self.post(api_profile=other, **change)
        with self.assertRaises(ApiError):
            self.api.dispatch("POST", ROUTE, {"select_api_profile":"unknown"})
        self.assertEqual(self.cards.settings_path.read_bytes(), before)
        self.post(api_profile="main", delete_profile=pid)
        self.assertNotIn(pid, self.state()["constructor"]["profiles"])

    def test_invalid_batch_rolls_back_even_after_valid_first_row(self):
        for rows in ([selection(WIRE), selection(WIRE)], [selection(WIRE), selection("bad wire")],
                     [selection(WIRE, chat=1)], [selection(WIRE, display_name=KEY)],
                     [selection(WIRE, enabled=True)], [selection(WIRE, blueprints=None)]):
            with self.assertRaises(ApiError):
                self.save(rows=rows)
            self.assertEqual(self.state()["revision"], 0)
            self.assertFalse(list(self.root.rglob("*.dpapi")))
        for change in (dict(base_url="https://invalid.invalid"), dict(timeout_seconds=4),
                       dict(timeout_seconds=121), dict(diagnostic_limit_chars=199),
                       dict(diagnostic_limit_chars=4001), dict(api_key=""), dict(protocol="gigachat-oauth")):
            with self.assertRaises(ApiError):
                self.save(**change)
        self.assertEqual(self.state()["revision"], 0)

    def test_rotation_storage_error_retains_old_key_and_metadata(self):
        pid = self.save(rows=[selection(CLOUDRU_WIRE_ID, True, description="Хранить")])["saved_profile_id"]
        prior = self.cards.settings_path.read_bytes()
        paths = {f.name:f.read_bytes() for f in self.root.rglob("*.dpapi")}
        with patch.object(self.cards, "_write", side_effect=ModelCardsStoreError("failed")):
            with self.assertRaises(ApiError):
                self.save(pid, [selection(WIRE)], api_key="OFFLINE-CLOUDRU-REPLACEMENT")
        self.assertEqual(self.cards.settings_path.read_bytes(), prior)
        self.assertEqual(paths, {f.name:f.read_bytes() for f in self.root.rglob("*.dpapi")})
        self.save(pid, [selection(CLOUDRU_WIRE_ID, False, True)])
        self.assertEqual(self.cards.card(CLOUDRU_MODEL_ID)["description"], "Хранить")

    def test_template_excludes_user_name_key_and_model(self):
        pid = self.save(rows=[selection(WIRE)])["saved_profile_id"]
        data = self.post(provider_template={"provider_id":"cloudru", "protocol":"openai-chat",
                        "base_url":CLOUDRU_BASE_URL, "timeout_seconds":57, "diagnostic_limit_chars":1000})
        values = data["constructor"]["templates"][data["saved_template"]]["values"]
        self.assertEqual(set(values), {"provider_id","protocol","base_url","timeout_seconds","diagnostic_limit_chars"})
        template = data["saved_template"]
        self.post(template_id=template, provider_template={**values, "timeout_seconds":120})
        self.restart()
        self.assertEqual(self.state()["constructor"]["templates"][template]["values"]["timeout_seconds"], 120)
        self.post(template={"delete":template})
        self.assertNotIn(template, self.state()["constructor"]["templates"])
        for value in (KEY, pid, WIRE, "Ёж"):
            self.assertNotIn(value, json.dumps(values, ensure_ascii=False))
        with self.assertRaises(ApiError):
            self.post(provider_template={**values, "api_key":KEY})


class CatalogTests(unittest.TestCase):
    def setUp(self):
        from test_web_alarm_ordinary_application import CloudRuApplicationTests
        self.case = c = CloudRuApplicationTests("test_cloudru_stream_standard_turn_reopen_and_ledger")
        self.addCleanup(c.doCleanups)
        c.setUp()
        self.server, _, self.write, *_ = c.app()
        self.state = c.api.dispatch("GET", ROUTE)[1]
        self.pid = self.state["constructor"]["models"][CLOUDRU_MODEL_ID]["profile_id"]

    def probe(self, info, headers=None, **extra):
        return self.case.http(self.server, "POST", ROUTE,
                              dict({"base_revision": self.state["revision"], "api_profile":"main",
                                    "catalog_draft":info}, **extra), self.write if headers is None else headers)

    def test_unsaved_key_dedup_empty_saved_and_no_generation(self):
        c = self.case
        before = c.api.model_cards.settings_path.read_bytes()
        c.catalog_ids = [WIRE, WIRE, c.key, "not a wire"]
        for info in (draft(api_key=c.key), draft(self.pid)):
            status, result = self.probe(info)
            self.assertEqual(status, 200)
            self.assertEqual(result["models"], [WIRE])
            self.assertFalse(result["generation_confirmed"])
            self.assertNotIn(c.key, json.dumps(result))
        c.catalog_ids = []
        self.assertEqual(self.probe(draft(self.pid))[1]["outcome"], "CATALOG_EMPTY")
        self.assertEqual([x[0] for x in c.calls], ["GET"]*3)
        self.assertEqual(c.api.model_cards.settings_path.read_bytes(), before)

    def test_wrong_destination_owner_token_and_stale_cas_refused(self):
        c = self.case
        self.assertEqual(self.probe(draft(self.pid), {})[0], 403)
        for changes in ({"base_url":"https://invalid.invalid"}, {"protocol":"other"}, {"provider_id":"gigachat"},
                        {"api_key":""}, {"timeout_seconds":0}, {"opaque":"ignore"}):
            self.assertGreaterEqual(self.probe({**draft(self.pid), **changes})[0], 400)
        self.assertGreaterEqual(self.probe(draft(self.pid), api_profile="foreign")[0], 400)
        self.assertEqual(self.probe(draft(self.pid), base_revision=0)[0], 409)
        self.assertEqual(c.calls, [])

    def test_revision_change_inside_get_discards_late_catalog(self):
        c = self.case

        async def edit_on_first_chunk():
            c.chunk_gate = None
            c.api.dispatch("POST", ROUTE, {"base_revision": self.state["revision"], "new_api_profile":"Другой"})

        c.chunk_gate = edit_on_first_chunk
        status, reply = self.probe(draft(self.pid))
        self.assertEqual([x[0] for x in c.calls], ["GET"])
        self.assertEqual(status, 409)
        self.assertNotIn("models", reply)
        self.assertNotIn(c.key, json.dumps(reply))

    def test_native_server_credentials_do_not_enter_draft_transport(self):
        d = self.state["constructor"]["providers"]["gigachat"]
        info = dict(provider_id="gigachat", protocol=d["default_protocol"], base_url=d["base_url"],
                    profile_id=None, timeout_seconds=30)
        self.assertEqual(self.probe(info)[1]["outcome"], "CATALOG_UNSUPPORTED")
        self.assertGreaterEqual(self.probe({**info, "api_key":self.case.key})[0], 400)
        self.assertEqual(self.case.calls, [])

    def test_errors_are_distinct_and_never_echo_draft(self):
        from web_alarm.cloudru_transport import InvalidStream, CloudRuTransport
        c = self.case
        before = c.api.model_cards.settings_path.read_bytes()
        for exception, expected in [(InvalidStream("catalog_http_401"),"CATALOG_DENIED"),
                                    (TimeoutError(c.key),"CATALOG_TIMEOUT"),
                                    (InvalidStream("catalog_http_404"),"CATALOG_UNSUPPORTED"),
                                    (OSError(c.key),"CATALOG_UNAVAILABLE")]:
            with patch.object(CloudRuTransport, "catalog_models", side_effect=exception):
                status,result = self.probe(draft(self.pid, api_key=c.key))
            self.assertEqual((status, result.get("outcome")), (200,expected))
            self.assertNotIn(c.key,json.dumps(result))
        self.assertEqual(c.api.model_cards.settings_path.read_bytes(),before)
