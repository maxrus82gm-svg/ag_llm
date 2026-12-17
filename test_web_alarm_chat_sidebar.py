"""Compact sidebar: actual local HTTP, no provider or production storage."""
import json
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
import context_storage as core
from web_alarm.ultra_chat import OrdinaryCoreChatService
from web_alarm.server import WebAlarmApi
from web_alarm.ordinary_provider import OrdinaryProviderFactory
from web_alarm.standard_live import prepare_personal_chat
import test_web_alarm_ultra_chat_s5 as s5

BASE = "/ultra/chat/sidebar"

def fresh(prefix):
    return prefix + "_" + uuid4().hex

class CompactSidebarTests(s5.Fixture):
    serve = s5.HttpAndTkTests.serve
    http = s5.HttpAndTkTests.http
    tokens = s5.HttpAndTkTests.tokens

    def setUp(self):
        super().setUp()
        self.api = WebAlarmApi(self.root / "registry")
        self.service = OrdinaryCoreChatService(self.api.registry, self.root)

    def compact_flow(self, offline):
        server = self.serve(offline_chat=self.service) if offline else self.serve()
        cap, read, write = self.tokens(server)
        self.assertTrue(cap["compact_sidebar"])
        self.assertIsNone(cap["personal_workspace_id"])
        post = lambda endpoint, body: self.http(server, "POST", BASE + endpoint, body, write)
        get = lambda: self.http(server, "GET", BASE, headers=read)[1]
        self.assertEqual(get()["workspaces"], [])
        cid = fresh("chat")
        self.assertEqual(self.http(server,"POST",BASE+"/personal", {"chat_id":cid})[0],403)
        self.assertEqual(get()["workspaces"], [])
        status, personal = post("/personal", {"chat_id":cid})
        self.assertIn(status, (200,201))
        self.assertEqual(personal["chat"]["title"], "Новый чат")
        pid = personal["wa_workspace_id"]
        self.assertEqual(get()["personal_workspace_id"],pid)
        self.assertEqual(len(get()["workspaces"][0]["chats"]),1)
        self.assertIn(post("/personal", {"chat_id":cid})[0], (200,201))
        self.assertEqual(len(get()["workspaces"][0]["chats"]),1)
        ws = fresh("ws")
        self.assertEqual(post("/workspace", {"workspace_id":ws})[0],201)
        snapshot = next(w for w in get()["workspaces"] if w["wa_workspace_id"] == ws)
        self.assertIsNone(snapshot["folder"])
        self.assertEqual(snapshot["chats"],[])
        root = Path(self.api.registry.get(ws).workspace_root)
        self.assertTrue(root.is_dir())
        chat = fresh("chat")
        self.assertEqual(post("/chat", {"workspace_id":ws,"chat_id":chat})[0],201)
        wid = core.read_workspace_identity_bounded(root)["workspace_id"]
        text = "Один два 3 четыре пять"
        core.commit_raw_message(root,chat,fresh("msg"),"user",text,expected_workspace_id=wid)
        self.assertEqual(core.list_chats_bounded(root)["chats"][0]["title"], "Один два 3 четыре")
        core.commit_raw_message(root,chat,fresh("msg"),"user","Не меняй название",expected_workspace_id=wid)
        self.assertEqual(core.list_chats_bounded(root)["chats"][0]["title"], "Один два 3 четыре")
        self.assertEqual(post("/chat", {"workspace_id":ws,"chat_id":chat})[0],200)
        chat2 = fresh("chat")
        self.assertEqual(post("/chat", {"workspace_id":ws,"chat_id":chat2})[0],201)
        core.rename_chat(root,chat2,"Новый чат",expected_workspace_id=wid)
        core.commit_raw_message(root,chat2,fresh("msg"),"user","Manual must remain",expected_workspace_id=wid)
        self.assertEqual(next(c for c in core.list_chats_bounded(root)["chats"] if c["chat_id"]==chat2)["title"],"Новый чат")
        folder = self.root / "selected-project"
        folder.mkdir()
        sentinel = folder / "keep.txt"
        sentinel.write_text("do not change")
        expected = None if offline else str(folder)
        self.assertEqual(post("/folder", {"workspace_id":ws,"folder":expected})[0],200)
        self.assertEqual(Path(self.api.registry.get(ws).workspace_root),root)
        self.assertEqual(sentinel.read_text(),"do not change")
        self.assertEqual(list(folder.iterdir()),[sentinel])
        raw = core.read_chat_history_bounded(root,chat)
        self.assertEqual(post("/archive", {"workspace_id":ws,"chat_id":chat})[0],200)
        self.assertEqual(core.read_chat_history_bounded(root,chat),raw)
        self.assertNotIn(chat,[c["chat_id"] for w in get()["workspaces"] for c in w["chats"]])
        self.assertEqual(post("/archive", {"workspace_id":ws})[0],200)
        self.assertNotIn(ws,[w["wa_workspace_id"] for w in get()["workspaces"]])
        self.assertTrue(root.is_dir())
        self.assertEqual(core.read_chat_history_bounded(root,chat),raw)
        self.assertEqual(post("/archive", {"workspace_id":pid})[0],409)
        second = self.serve(offline_chat=self.service) if offline else self.serve()
        _,r2,_ = self.tokens(second)
        self.assertNotIn(ws,[w["wa_workspace_id"] for w in self.http(second,"GET",BASE,headers=r2)[1]["workspaces"]])
        self.assertTrue(sentinel.exists())

    def test_personal_workspace_links_preserve_identity_and_grant_no_rights(self):
        server = self.serve()
        _, read, write = self.tokens(server)
        def post(path, **body):
            return self.http(server,"POST",BASE+path,body,write)
        cid = fresh("chat")
        status, owner = post("/personal",chat_id=cid)
        self.assertIn(status,(200,201))
        pid = owner["wa_workspace_id"]
        a,b = fresh("ws"),fresh("ws")
        paths = {}
        for ws,report in ((a,"original"),(b,"target")):
            self.assertEqual(post("/workspace",workspace_id=ws)[0],201)
            paths[ws] = Path(self.api.registry.get(ws).workspace_root)/"report.txt"
            paths[ws].write_text(report,encoding="utf-8")
        def link(ws,attach=True):
            return post("/link",workspace_id=pid,chat_id=cid,project_id=ws,attach=attach)
        def links():
            listing = self.http(server,"GET",BASE,headers=read)[1]["workspaces"]
            rows = [c for w in listing if w["wa_workspace_id"]==pid for c in w["chats"]]
            self.assertEqual([x["chat_id"] for x in rows],[cid])
            return set(rows[0].get("linked_workspaces",[]))
        for ws in (a,b,a):
            self.assertEqual(link(ws)[0],200)
        self.assertEqual(links(),{a,b})
        self.assertEqual(link(pid)[0],409)
        self.assertEqual(link("../escape")[0],400)
        self.assertEqual(post("/link",workspace_id=pid,chat_id=cid,project_id=a,attach=True,write=True)[0],400)
        self.assertEqual(self.http(server,"POST",BASE+"/link",
            dict(workspace_id=pid,chat_id=cid,project_id=a,attach=False),read)[0],403)
        # Test-only authority. The sidebar carries no grant and never calls this mock.
        grants=set()
        def mock(ws,operation,value=None):
            if ws not in links() or (ws,operation) not in grants:
                raise PermissionError
            if operation=="read":
                return paths[ws].read_text(encoding="utf-8")
            paths[ws].write_text(value,encoding="utf-8")
        with self.assertRaises(PermissionError):mock(a,"read")
        grants.update([(a,"read"),(b,"write")])
        mock(b,"write",mock(a,"read")+" copied")
        self.assertEqual(paths[a].read_text(encoding="utf-8"),"original")
        self.assertEqual(paths[b].read_text(encoding="utf-8"),"original copied")
        with self.assertRaises(PermissionError):mock(a,"write","no")
        grants.remove((b,"write"))
        with self.assertRaises(PermissionError):mock(b,"write","revoked")
        self.assertEqual(link(a,False)[0],200)
        self.assertEqual(links(),{b})
        with self.assertRaises(PermissionError):mock(a,"read")

    def test_test_offline(self):
        self.compact_flow(True)

    def test_standard_hold(self):
        self.compact_flow(False)

    def test_chat_storage_setting_reopens_and_keeps_old_history_and_authority(self):
        server = self.serve()
        _, read, write = self.tokens(server)
        path = BASE + "/storage"
        self.assertEqual(self.http(server, "GET", path, headers=read),
                         (200, {"folder": str(self.api.registry.storage_root)}))
        old_chat = fresh("chat")
        status, old = self.http(server, "POST", BASE + "/personal", {"chat_id": old_chat}, write)
        self.assertIn(status, (200, 201))
        old_ws = old["wa_workspace_id"]
        old_root = Path(self.api.registry.get(old_ws).workspace_root)
        selected = self.root / "Мои новые чаты"
        selected.mkdir()
        self.assertEqual(self.http(server, "POST", path, {"folder": str(selected)}, read)[0], 403)
        self.assertEqual(self.http(server, "POST", path, {"folder": str(selected)}, write),
                         (200, {"folder": str(selected)}))
        second = self.serve()
        _, r2, w2 = self.tokens(second)
        self.assertEqual(self.http(second, "GET", path, headers=r2),
                         (200, {"folder": str(selected)}))
        new_chat = fresh("chat")
        status, created = self.http(second, "POST", BASE + "/personal", {"chat_id": new_chat}, w2)
        self.assertIn(status, (200, 201))
        new_ws = created["wa_workspace_id"]
        self.assertNotEqual(new_ws, old_ws)
        self.assertEqual(Path(self.api.registry.get(new_ws).workspace_root), selected / "personal_chats")
        ws = fresh("ws")
        self.assertEqual(self.http(second, "POST", BASE + "/workspace", {"workspace_id": ws}, w2)[0], 201)
        self.assertEqual(Path(self.api.registry.get(ws).workspace_root), selected / "chat_workspaces" / ws)
        self.assertEqual(Path(self.api.registry.get(old_ws).workspace_root), old_root)
        self.assertTrue(any(c["chat_id"] == old_chat for c in core.list_chats_bounded(old_root)["chats"]))
        self.assertEqual(second.web_alarm_ultra_chat._consent_workspace()[0].workspace_id, old_ws)
        rejected = self.root / "нет такой папки"
        self.assertEqual(self.http(second, "POST", path, {"folder": str(rejected)}, w2)[0], 409)
        self.assertFalse(rejected.exists())
        self.assertEqual(self.http(second, "GET", path, headers=r2)[1]["folder"], str(selected))
        offline = self.serve(offline_chat=self.service)
        _, _, offline_write = self.tokens(offline)
        self.assertEqual(self.http(offline, "POST", path, {"folder": str(selected)}, offline_write)[0], 403)

    def test_personal_containers_stay_personal_across_storage_changes_and_restart(self):
        first = self.serve()
        _, _, write = self.tokens(first)
        default_chat = fresh("chat")
        status, default = self.http(first, "POST", BASE + "/personal", {"chat_id": default_chat}, write)
        self.assertIn(status, (200, 201))
        default_id = default["wa_workspace_id"]
        default_root = Path(self.api.registry.get(default_id).workspace_root)
        core.commit_raw_message(default_root, default_chat, fresh("msg"), "user", "Original history")
        original = core.read_chat_history_bounded(default_root, default_chat)
        middle, latest = self.root / "Личные чаты два", self.root / "Личные чаты три"
        middle.mkdir()
        latest.mkdir()
        self.assertEqual(self.http(first, "POST", BASE + "/storage", {"folder": str(middle)}, write)[0], 200)
        second_chat = fresh("chat")
        status, second = self.http(first, "POST", BASE + "/personal", {"chat_id": second_chat}, write)
        self.assertIn(status, (200, 201))
        middle_id = second["wa_workspace_id"]
        self.api.registry.rename_display_name(middle_id, "Мои диалоги", "Личные чаты")
        self.assertEqual(self.http(first, "POST", BASE + "/storage", {"folder": str(latest)}, write)[0], 200)
        project = fresh("ws")
        self.assertEqual(self.http(first, "POST", BASE + "/workspace", {"workspace_id": project}, write)[0], 201)
        self.api.registry.rename_display_name(project, "Личные чаты", "Новый Workspace")
        # A regular externally registered Workspace can use the same path basename and display title.
        external = self.root / "Внешний проект" / "personal_chats"
        external.mkdir(parents=True)
        lookalike = self.api.registry.register("Личные чаты", external).workspace_id
        core.ensure_workspace_storage(external)

        self.api = WebAlarmApi(self.api.registry.storage_root)
        reopened = self.serve()
        _, read2, write2 = self.tokens(reopened)
        status, sidebar = self.http(reopened, "GET", BASE, headers=read2)
        self.assertEqual(status, 200)
        self.assertIsNone(sidebar["personal_workspace_id"], "latest root has no personal chat yet")
        self.assertEqual({w["wa_workspace_id"]: w["personal"] for w in sidebar["workspaces"]},
                         {default_id: True, middle_id: True, project: False, lookalike: False})
        self.assertEqual(core.read_chat_history_bounded(default_root, default_chat), original)
        self.assertTrue(any(c["chat_id"] == second_chat for w in sidebar["workspaces"]
                            if w["wa_workspace_id"] == middle_id for c in w["chats"]))
        new_chat = fresh("chat")
        status, created = self.http(reopened, "POST", BASE + "/personal", {"chat_id": new_chat}, write2)
        self.assertIn(status, (200, 201))
        self.assertEqual(Path(self.api.registry.get(created["wa_workspace_id"]).workspace_root),
                         latest / "personal_chats")
        self.assertEqual(Path(self.api.registry.get(middle_id).workspace_root), middle / "personal_chats")
        status, denied = self.http(reopened, "POST", BASE + "/archive", {"workspace_id": middle_id}, write2)
        self.assertEqual((status, denied["error"]["code"]), (409, "personal_workspace_protected"))
        status, denied = self.http(reopened, "POST", BASE + "/storage", {"folder": str(external.parent)}, write2)
        self.assertEqual((status, denied["error"]["code"]), (409, "personal_storage_conflict"))
        self.assertEqual(self.http(reopened, "POST", BASE + "/archive", {"workspace_id": lookalike}, write2)[0], 200)

    def test_sidebar_recovers_h64_personal_group_hidden_before_upgrade(self):
        legacy = self.root / "Прежняя папка H64"
        selected = self.root / "Текущая папка H64"
        legacy.mkdir()
        selected.mkdir()
        cid = fresh("chat")
        prior, root, wid = prepare_personal_chat(self.api, initial_chat_id=cid, storage_root=legacy)
        core.commit_raw_message(root, cid, fresh("msg"), "user", "H64", expected_workspace_id=wid)
        files = {path.relative_to(root): path.read_bytes() for path in root.rglob("*.json")}
        # This is the complete H64 sidebar shape after the buggy group archive.
        sidebar_path = self.api.registry.storage_root / "chat_sidebar.json"
        sidebar_path.write_text(json.dumps({"folders": {}, "hidden_workspaces": [prior.workspace_id],
                                           "hidden_chats": {}, "storage_root": str(selected)}), encoding="utf-8")
        sidebar_bytes = sidebar_path.read_bytes()
        server = self.serve()
        _, read, write = self.tokens(server)
        sidebar = self.http(server, "GET", BASE, headers=read)[1]
        self.assertIsNone(sidebar["personal_workspace_id"])
        self.assertEqual([(w["wa_workspace_id"], w["personal"], w["chats"][0]["chat_id"])
                          for w in sidebar["workspaces"]], [(prior.workspace_id, True, cid)])
        status, denied = self.http(server, "POST", BASE + "/archive", {"workspace_id": prior.workspace_id}, write)
        self.assertEqual((status, denied["error"]["code"]), (409, "personal_workspace_protected"))
        self.assertEqual(sidebar_path.read_bytes(), sidebar_bytes, "GET and rejected archive do not write")
        self.assertEqual({path.relative_to(root): path.read_bytes() for path in root.rglob("*.json")}, files)

    def test_archiving_former_personal_container_is_refused_without_hiding_its_chats(self):
        server = self.serve()
        _, read, write = self.tokens(server)
        cid = fresh("chat")
        status, created = self.http(server, "POST", BASE + "/personal", {"chat_id": cid}, write)
        self.assertIn(status, (200, 201))
        old = created["wa_workspace_id"]
        root = Path(self.api.registry.get(old).workspace_root)
        core.commit_raw_message(root, cid, fresh("msg"), "user", "Original history")
        original = core.read_chat_history_bounded(root, cid)
        selected = self.root / "Новая папка"
        selected.mkdir()
        self.assertEqual(self.http(server, "POST", BASE + "/storage", {"folder": str(selected)}, write)[0], 200)

        self.api = WebAlarmApi(self.api.registry.storage_root)
        reopened = self.serve()
        _, read2, write2 = self.tokens(reopened)
        status, denied = self.http(reopened, "POST", BASE + "/archive", {"workspace_id": old}, write2)
        self.assertEqual(status, 409)
        self.assertEqual(denied["error"]["code"], "personal_workspace_protected")
        self.assertEqual(self.http(reopened, "POST", BASE + "/archive", {"workspace_id": old, "chat_id": cid}, write2)[0],
                         200, "archiving one chat remains supported")
        sidebar = self.http(reopened, "GET", BASE, headers=read2)[1]
        old_entry = next(w for w in sidebar["workspaces"] if w["wa_workspace_id"] == old)
        self.assertTrue(old_entry["personal"])
        self.assertEqual(old_entry["chats"], [])
        self.assertEqual(core.read_chat_history_bounded(root, cid), original)

    def test_title_cap_and_manual_override(self):
        _, w = self.service.create_workspace({"title":"fixture"})
        ws=w["wa_workspace_id"]
        cid=fresh("chat")
        self.service.create_chat(ws,{"chat_id":cid,"title":"Новый чат","auto_title":True,"initialize_workspace":True})
        root=Path(self.api.registry.get(ws).workspace_root)
        core.commit_raw_message(root,cid,fresh("msg"),"user","x"*100+" second")
        self.assertEqual(core.list_chats_bounded(root)["chats"][0]["title"],"x"*40)

    def test_real_http_offline_turn_and_title(self):
        server = self.serve(offline_chat=self.service)
        cap, read, write = self.tokens(server)
        cid = fresh("chat")
        status, personal = self.http(server, "POST", BASE+"/personal", {"chat_id":cid},write)
        self.assertIn(status,(200,201))
        ws = personal["wa_workspace_id"]
        base = f"/ultra/chat/workspaces/{ws}/chats/{cid}"
        msg = "Первое сообщение с 42 цифрами"
        body = {"idempotency_key": str(uuid4()),"model_ref":"gigachat_2_pro","text":msg}
        status, turn = self.http(server,"POST",base+"/turns",body,write)
        self.assertEqual((status,turn["state"]),(200,"SUCCEEDED"),turn)
        page = self.http(server,"GET",base+"/messages?limit=50",headers=read)[1]
        self.assertEqual(page["chat"]["title"],"Первое сообщение с 42")
        self.assertEqual(page["messages"][0]["text"],msg)
        self.assertEqual(self.http(server,"POST",base+"/turns",body,write)[1],turn)
        self.assertEqual(self.http(server,"POST",BASE+"/archive",{"workspace_id":ws,"chat_id":cid},write)[0],200)
        self.assertEqual(self.http(server,"GET",base+"/messages?limit=50",headers=read)[1]["messages"],page["messages"])
        visible=self.http(server,"GET",BASE,headers=read)[1]
        self.assertEqual(visible["workspaces"][0]["chats"],[])
