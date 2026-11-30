import http.client,json,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
from web_alarm.server import WebAlarmApi,create_server,ApiError
from web_alarm.model_cards import ModelCardsStoreError
URL="/ultra/model-cards/external-api"
KEY="WEB40-INDEPENDENT-SYNTHETIC-KEY-678"
class IndependentReview(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.api=WebAlarmApi(self.root)
    def data(self,**kw):
        return {"base_revision":0,"title":"Review synthetic","api_key":KEY,"timeout_seconds":30,**kw}
    def test_route_authority_and_alternate_paths(self):
        with create_server(self.api,port=0) as s:
            thread=threading.Thread(target=s.serve_forever,daemon=True);thread.start()
            port=s.server_port
            origin={"Origin":f"http://127.0.0.1:{port}"}
            def req(method,path,headers=None,body=None):
                c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
                try:
                    c.request(method,path,body=json.dumps(body) if isinstance(body,dict) else body,headers={"Content-Type":"application/json",**(headers or {})})
                    r=c.getresponse();b=r.read()
                    self.assertNotIn(KEY.encode(),b)
                    return r.status,b
                finally:c.close()
            try:
                access=json.loads(req("GET","/ui/ultra-chat/write-capability")[1])["ultra_chat_write"]
                auth={**origin,access["header"]:access["token"]}
                for route in (URL,URL+"/","/ultra//model-cards/external-api","/ultra/model-cards//external-api/"):
                    for headers in ({},origin,{**auth,"Origin":"http://example.invalid"}):
                        self.assertEqual(req("POST",route,headers,self.data())[0],403,(route,headers.keys()))
                        self.assertFalse(self.api.model_cards.settings_path.exists())
                self.assertEqual(req("POST",URL+"/",auth,'{"base_revision":0,"base_revision":0}')[0],400)
                self.assertEqual(req("POST",URL+"/",auth," "*32769)[0],413)
                self.assertEqual(req("POST",URL+"/",auth,self.data())[0],200)
                self.assertEqual(req("POST",URL,auth,self.data())[0],409)
                self.assertEqual(req("GET",URL)[0],200)
                self.assertNotIn(KEY.encode(),self.api.model_cards.settings_path.read_bytes())
            finally:s.shutdown();thread.join(5)
    def test_secret_and_denial(self):
        saved=self.api.dispatch("POST",URL,self.data())[1]
        self.assertTrue(saved["connection"]["credential_present"])
        self.assertFalse(saved["generation_allowed"])
        p=next(self.root.rglob("*.dpapi"))
        self.assertNotIn(KEY.encode(),p.read_bytes())
        original=p.read_bytes()
        with patch.object(self.api.model_cards,"_write",side_effect=ModelCardsStoreError("synthetic")):
            with self.assertRaises(ApiError):
                self.api.dispatch("POST",URL,self.data(base_revision=1,api_key="OTHER-SYNTHETIC"))
        self.assertEqual(p.read_bytes(),original)
        p.write_bytes(b"synthetic-corrupted-blob")
        current=self.api.dispatch("GET",URL,None)[1]
        self.assertFalse(current["connection"]["credential_present"])
        self.assertEqual(current["connection"]["state"],"CREDENTIAL_REQUIRES_REVIEW")
        model=next(c for c in self.api.model_cards.catalog()["cards"] if c["provider_id"]=="cloudru")
        self.assertFalse(model["enabled"])
        for action,body in (("check",{}),("enabled",{"base_revision":1,"enabled":True})):
            with self.assertRaises(ApiError):
                self.api.dispatch("POST",f"/ultra/model-cards/{model['model_id']}/{action}",body)
        self.assertEqual(len(self.api.ultra_connections.catalog()["columns"]["api"]["connections"]),7)
    def test_s2_exact_pins_and_red(self):
        import test_rt002_s2_budget_policy as s
        import hashlib,ast
        sources,packages=s.policy_isolation_sources()
        for name in ("web_alarm.ordinary_provider","web_alarm.turn_service","web_alarm.ultra_chat"):
            self.assertEqual(hashlib.sha256(ast.dump(ast.parse(sources[name]),include_attributes=False).encode()).hexdigest(),s.OFFLINE_ADMISSION_GATES[name])
        self.assertEqual(s.policy_import_audit(sources,packages=packages,required_entrypoints=s.POLICY_ENTRYPOINTS)["issues"],[])
        changed=dict(sources)
        changed["web_alarm.ordinary_provider"]+="\nimport ultra_budget_policy\n"
        self.assertTrue(s.policy_import_audit(changed,packages=packages,required_entrypoints=s.POLICY_ENTRYPOINTS)["issues"])
if __name__=="__main__":
    unittest.main(argv=[__file__],verbosity=2)
