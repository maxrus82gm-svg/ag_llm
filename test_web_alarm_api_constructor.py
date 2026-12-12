"""Public constructor contract. All stores and keys belong to a temporary fixture."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from model_registry import CLOUDRU_MODEL_ID, CLOUDRU_WIRE_ID
from web_alarm.server import WebAlarmApi, ApiError

ROUTE = "/ultra/model-cards/external-api"
KEY = "OFFLINE-CLOUDRU-CONSTRUCTOR-TEST-KEY"
WIRE = "fixture/second-model"


class ConstructorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.restart()

    def restart(self):
        self.api = WebAlarmApi(self.root)
        self.cards = self.api.model_cards

    def get(self):
        return self.api.dispatch("GET", ROUTE, None)[1]

    def post(self, **body):
        return self.api.dispatch("POST", ROUTE, {"base_revision": self.get()["revision"], **body})[1]

    def edit(self, provider="cloudru", **fields):
        proto = "openai-chat" if provider == "cloudru" else "gigachat-oauth"
        return self.post(edit={"provider_id": provider, "protocol": proto, **fields})

    def cloud(self, **overrides):
        return self.edit(**dict({"profile_id": None, "title": "Cloud A", "timeout_seconds": 30,
                                "api_key": KEY, "provider_model_id": CLOUDRU_WIRE_ID}, **overrides))

    def test_definitions_and_protocols(self):
        defs = self.get()["constructor"]["providers"]
        self.assertEqual(defs["gigachat"]["default_protocol"], "gigachat-oauth")
        self.assertEqual(defs["cloudru"]["protocols"]["openai-chat"]["auth"], "dpapi")
        self.assertNotIn("api_key", defs["gigachat"]["protocols"]["gigachat-oauth"]["fields"])
        with self.assertRaises(ApiError):
            self.post(edit=dict(provider_id="gigachat",protocol="openai-chat",api_key=KEY))
        self.assertEqual(self.get()["revision"], 0)

    def test_cloud_name_is_a_default_not_a_wire_id_or_a_forced_alias(self):
        profile = self.cloud()["saved_profile_id"]
        self.edit(profile_id=profile, provider_model_id=WIRE)
        self.restart()
        models = self.get()["constructor"]["models"]
        self.assertEqual(models[CLOUDRU_MODEL_ID]["display_name"], "GigaChat 4")
        self.assertEqual(self.cards.card(CLOUDRU_MODEL_ID)["display_name"], "GigaChat 4")
        other = next(m for m in models.values() if m["provider_model_id"] == WIRE)
        self.assertEqual(other["display_name"], WIRE)
        pin = self.cards.external_pin()
        self.edit(profile_id=profile, model_id=CLOUDRU_MODEL_ID, display_name="Мой Ultra")
        self.restart()
        spec = self.api.ultra_connections.registry_snapshot()[0].MODEL_REGISTRY[CLOUDRU_MODEL_ID]
        self.assertEqual((spec.display_name, spec.provider_model_id), ("Мой Ultra", CLOUDRU_WIRE_ID))
        self.assertEqual(self.cards.external_pin(), pin)

    def test_independent_profiles_one_key_many_models_and_no_disclosure(self):
        first = self.cloud()["constructor"]
        profile = first["models"][CLOUDRU_MODEL_ID]["profile_id"]
        saved = self.edit(profile_id=profile,provider_model_id=WIRE,display_name="Моя вторая")["constructor"]
        second = next(k for k,m in saved["models"].items() if m["provider_model_id"] == WIRE)
        self.assertEqual(saved["models"][second]["profile_id"], profile)
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),1)
        self.cloud(title="Cloud B",api_key=KEY+"-B")
        reopened = self.get()["constructor"]
        self.assertEqual(len({m["profile_id"] for m in reopened["models"].values() if m["provider_id"]=="cloudru"}),2)
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),2)
        self.assertEqual(self.cards.card(second)["display_name"], "Моя вторая")
        for value in (self.get(),self.cards.catalog(),json.loads(self.cards.settings_path.read_text(encoding="utf-8"))):
            self.assertNotIn(KEY,json.dumps(value))
        self.assertNotIn("credential_id",json.dumps(self.get()))

    def test_native_alias_restart_and_server_owned_oauth(self):
        m = "gigachat_2_max"
        original = self.cards.card(m)
        self.edit("gigachat",profile_id=original["profile_id"],model_id=m,display_name="Свой Max")
        self.restart()
        card = self.cards.card(m)
        for k in ("model_id","provider_model_id","connection_id","profile_id","settings_version"):
            self.assertEqual(original[k],card[k],k)
        self.assertEqual(card["display_name"],"Свой Max")
        with self.assertRaises(ApiError):
            self.edit("gigachat",profile_id=card["profile_id"],model_id=m,api_key=KEY)
        self.assertFalse(list(self.root.rglob("*.dpapi")))

    def test_legacy_read_migrate_replay_stale_write_and_secret(self):
        from web_alarm.external_api_secrets import protect_secret, write_credential
        from web_alarm.model_cards import SETTINGS_SCHEMA
        identity = "ab"*16
        file=write_credential(self.cards.settings_path.parent,identity,protect_secret(KEY))
        self.cards._write(self.cards.settings_path,{"schema":SETTINGS_SCHEMA,"version":1,"revision":7,
            "external_api":dict(title="Legacy",timeout_seconds=33,enabled=True,credential_id=identity),
            "keep_fixture":{"keep":True}})
        old = self.cards.settings_path.read_bytes()
        pin = self.cards.external_pin()
        public = self.get()["constructor"]["models"][CLOUDRU_MODEL_ID]
        self.assertEqual(old,self.cards.settings_path.read_bytes())
        payload=dict(model_id=CLOUDRU_MODEL_ID,profile_id=public["profile_id"],display_name="Переименована")
        self.edit(**payload)
        self.assertEqual(self.cards.external_pin(),pin)
        durable=json.loads(self.cards.settings_path.read_text(encoding="utf-8"))
        self.assertNotIn("external_api",durable)
        self.assertEqual(durable["keep_fixture"],{"keep":True})
        self.assertEqual(durable["profiles"][public["profile_id"]]["credential_id"],identity)
        self.edit(**payload)
        self.restart()
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),1)
        self.assertEqual(self.cards.external_fixture_key(pin),KEY)
        self.assertTrue(file.is_file())
        with self.assertRaises(ApiError):
            self.api.dispatch("POST",ROUTE,{"base_revision":7,"edit":{}})
        self.assertEqual(self.cards.card(CLOUDRU_MODEL_ID)["display_name"],"Переименована")

    def test_refused_edits_are_atomic(self):
        result=self.cloud()
        profile=result["constructor"]["models"][CLOUDRU_MODEL_ID]["profile_id"]
        before=self.cards.settings_path.read_bytes()
        for bad in (dict(display_name=KEY),dict(provider_model_id="bad?key=1"),
                    dict(base_url="https://invalid.example"),dict(profile_id="unknown"),
                    dict(model_id="gigachat_2_max",display_name="wrong")):
            with self.subTest(bad=list(bad)), self.assertRaises(ApiError):
                self.edit(**dict({"profile_id":profile},**bad))
            self.assertEqual(self.cards.settings_path.read_bytes(),before)
        with patch.object(self.cards,"_write",side_effect=__import__("web_alarm.model_cards",fromlist=["ModelCardsStoreError"]).ModelCardsStoreError("fixture")):
            with self.assertRaises(ApiError):
                self.edit(profile_id=profile,api_key=KEY+"-rotate")
        self.assertEqual(self.cards.settings_path.read_bytes(),before)
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),1)

    def test_all_native_models_share_oauth_profiles_preserve_ids_and_names(self):
        new = self.edit("gigachat",profile_id=None,title="Другая группа",timeout_seconds=24)
        pid=new["saved_profile_id"]
        entries=self.get()["constructor"]["models"]
        self.assertEqual(len([v for v in entries.values() if v["provider_id"]=="gigachat"]),6)
        for mid,v in entries.items():
            label="Личная "+mid
            self.edit("gigachat",profile_id=pid,model_id=mid,display_name=label)
            self.assertEqual(self.cards.card(mid)["settings_version"],self.cards.execution_snapshot(mid)["settings_version"])
        self.restart()
        cols=self.api.ultra_connections.catalog()["columns"]["api"]["connections"]
        for item in cols:
            mid=item["model_id"]
            self.assertEqual((item["display_name"],self.cards.card(mid)["profile_id"],self.cards.card(mid)["provider_model_id"]),
                             ("Личная "+mid,pid,entries[mid]["provider_model_id"]))
        self.assertFalse(list(self.root.rglob("*.dpapi")))

    def test_concurrent_cas_retains_winner_and_one_key(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        rendezvous=Barrier(2)
        def save(i):
            api=WebAlarmApi(self.root)
            rendezvous.wait(timeout=10)
            try:
                status,_=api.dispatch("POST",ROUTE,{"base_revision":0,"edit":{"provider_id":"cloudru",
                    "protocol":"openai-chat","profile_id":None,"title":"Fixture "+str(i),"timeout_seconds":30,
                    "api_key":KEY+str(i),"provider_model_id":CLOUDRU_WIRE_ID}})
                return status
            except ApiError as exc:
                return exc.status
        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(save,(1,2)),[200,409])
        self.assertEqual(self.get()["revision"],1)
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),1)

    def test_other_profile_changes_and_model_toggle_fence_old_pin(self):
        first=self.cloud();pid=first["saved_profile_id"]
        pin=self.cards.external_pin()
        second=self.cloud(title="Другой",api_key=KEY+"-second")
        self.assertEqual(pin,self.cards.external_pin())
        self.edit(profile_id=pid,model_id=CLOUDRU_MODEL_ID,enabled=False)
        self.assertIsNone(self.cards.external_fixture_key(pin))
        self.edit(profile_id=pid,model_id=CLOUDRU_MODEL_ID,enabled=True)
        self.assertNotEqual(self.cards.external_pin(),pin)
        self.assertIsNone(self.cards.external_fixture_key(pin))
        self.post(delete_profile=second["saved_profile_id"])
        self.assertEqual(self.cards.external_fixture_key(self.cards.external_pin()),KEY)
        self.assertEqual(len(list(self.root.rglob("*.dpapi"))),1)

    def test_templates_for_saved_manual_wires_outlive_profile_without_grant(self):
        profile=self.cloud()["saved_profile_id"]
        self.edit(profile_id=profile,provider_model_id=WIRE)
        base=self.get()["constructor"]["templates"]["cloudru"]["values"]
        saved=self.post(template={"values":dict(base,provider_model_id=WIRE,title="Каталог")})
        tid=next(k for k in saved["constructor"]["templates"] if k!="cloudru")
        self.post(delete_profile=profile)
        result=self.get()
        self.assertEqual(result["constructor"]["templates"][tid]["values"]["provider_model_id"],WIRE)
        self.assertFalse(any(m["provider_id"]=="cloudru" for m in result["constructor"]["models"].values()))
        self.assertIsNone(self.cards.external_pin())
