"""Compact browser sidebar: registration/visibility only; no history deletion or migration."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat
import tempfile
from uuid import uuid4

from .store_lock import InterProcessLock, StoreLockTimeout
from .ultra_chat import UltraChatError, _core, _NEW_CHAT_ID_RE, _CHAT_ID_RE
from .workspace_registry import WorkspaceRegistryError

WS = re.compile(r"ws_[0-9a-f]{32}")
BASE = "/ultra/chat/sidebar"
STORAGE = BASE + "/storage"
NEW_TITLE = "Новый чат"
TEST_PERSONAL = "ws_" + "0" * 31 + "1"
MAX_STATE = 2 * 1024 * 1024


class ChatSidebar:
    def __init__(self, service):
        self.service = service
        self.registry = service.registry
        self.path = self.registry.storage_root / "chat_sidebar.json"
        self.lock = self.path.with_suffix(".lock")

    @staticmethod
    def is_write_path(path):
        return path in {BASE + suffix for suffix in ("/workspace", "/personal", "/chat", "/archive", "/folder", "/storage", "/link")}

    @property
    def test(self):
        return not hasattr(self.service, "_factory")

    def personal_id(self, state=None):
        if not self.test:
            from .standard_live import personal_chat_registration
            record = personal_chat_registration(self.registry, storage_root=self.configured_root(state))
            return record.workspace_id if record else None
        try:
            self.service._registration(TEST_PERSONAL)
        except UltraChatError as e:
            if e.code == "unknown_workspace":
                return None
            raise
        return TEST_PERSONAL

    def _is_personal(self, record, state):
        if self.test:
            return record.workspace_id == TEST_PERSONAL
        from .standard_live import PERSONAL_DIRNAME, PERSONAL_LABEL
        root = Path(record.workspace_root)
        if (record.workspace_id in state.get("personal_workspaces", ())
                or root in (self.registry.storage_root / PERSONAL_DIRNAME,
                            self.configured_root(state) / PERSONAL_DIRNAME)):
            return True
        # H64 did not record roles for previously selected folders. Recover its
        # generated layout only when the matching Ultra identity was enrolled.
        if root.name != PERSONAL_DIRNAME or record.display_name != PERSONAL_LABEL:
            return False
        from ultra_budget_ledger import MARKER_NAME
        core = _core()
        identity = core.read_workspace_identity_bounded(root)
        if identity["status"] != "ok":
            return False
        try:
            marker = core.read_ultra_json_bounded(root, ("audit", MARKER_NAME), max_bytes=2048)
        except core.StorageReadError:
            return False
        return isinstance(marker, dict) and marker.get("workspace_id") == identity["workspace_id"]

    def _safe(self, p, *, directory=False):
        if not os.path.lexists(p):
            return
        info = p.lstat()
        ok = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        if not ok or p.resolve(strict=True) != p or _core()._is_link_or_reparse(info):
            raise UltraChatError(409, "sidebar_storage_unsafe", "Sidebar storage requires review")

    def _state(self):
        self._safe(self.path)
        if not self.path.exists():
            return {"folders": {}, "hidden_workspaces": [], "hidden_chats": {}}
        try:
            if self.path.stat().st_size > MAX_STATE:
                raise ValueError()
            s = json.loads(self.path.read_bytes())
            required = {"folders", "hidden_workspaces", "hidden_chats"}
            if type(s) is not dict or set(s) - {"storage_root", "personal_workspaces", "chat_links"} != required:
                raise ValueError()
            if "storage_root" in s:
                root = s["storage_root"]
                if type(root) is not str or not 0 < len(root) <= 4096 or not Path(root).is_absolute():
                    raise ValueError()
            if (type(s["folders"]) is not dict or type(s["hidden_workspaces"]) is not list
                    or type(s["hidden_chats"]) is not dict):
                raise ValueError()
            valid_id = lambda x: type(x) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", x)
            links = s.get("chat_links", {})
            if type(links) is not dict:
                raise ValueError()
            for owner, chats in links.items():
                if not valid_id(owner) or type(chats) is not dict:
                    raise ValueError()
                for cid, projects in chats.items():
                    if (type(cid) is not str or not _CHAT_ID_RE.fullmatch(cid) or type(projects) is not dict
                            or any(not valid_id(pid) or type(mark) is not str or not re.fullmatch('[a-f0-9]{64}',mark)
                                   for pid,mark in projects.items())):
                        raise ValueError()
            personal = s.get("personal_workspaces", [])
            if (type(personal) is not list or not all(valid_id(x) for x in personal)
                    or not all(valid_id(x) and type(y) is str and len(y) <= 4096 for x,y in s["folders"].items())
                    or not all(valid_id(x) for x in s["hidden_workspaces"])
                    or not all(valid_id(x) and type(y) is list and all(type(cid) is str and re.fullmatch(r"chat_[A-Za-z0-9_-]{16,128}", cid) for cid in y)
                               for x,y in s["hidden_chats"].items())):
                raise ValueError()
            return s
        except (OSError, UnicodeError, ValueError, TypeError):
            raise UltraChatError(409, "sidebar_storage_invalid", "Sidebar state requires review") from None

    def _save(self, s):
        data = json.dumps(s, ensure_ascii=False, indent=2).encode("utf-8")
        if len(data) > MAX_STATE:
            raise UltraChatError(409, "sidebar_limit", "Sidebar state limit")
        self._safe(self.path)
        tmp = self.path.with_name(".sidebar-" + uuid4().hex + ".tmp")
        try:
            with tmp.open("xb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        finally:
            tmp.unlink(missing_ok=True)

    @property
    def storage_available(self):
        return not self.test and self.service._api is not None and self.service._factory._fixture is None

    def configured_root(self, state=None):
        if self.storage_available:
            state = self._state() if state is None else state
            if "storage_root" in state:
                return Path(state["storage_root"])
        return self.registry.storage_root

    def storage(self):
        if not self.storage_available:
            raise UltraChatError(403, "chat_storage_unavailable", "Chat storage settings require STANDARD")
        return {"folder": str(self.configured_root())}

    def _save_storage(self, folder, state):
        if not self.storage_available:
            raise UltraChatError(403, "chat_storage_unavailable", "Chat storage settings require STANDARD")
        if type(folder) is not str or not 0 < len(folder) <= 4096 or not Path(folder).is_absolute():
            raise UltraChatError(400, "invalid_folder", "Expected an absolute existing directory")
        root = Path(folder)
        if not root.is_dir():
            raise UltraChatError(409, "chat_storage_unavailable", "Selected chat folder is unavailable")
        for directory in (root, root / "personal_chats", root / "chat_workspaces"):
            self._safe(directory, directory=True)
            if directory.is_dir():
                with tempfile.TemporaryFile(dir=directory):
                    pass
        from .standard_live import PERSONAL_DIRNAME
        target = root / PERSONAL_DIRNAME
        if target.is_dir():
            record = self.registry.find_by_root(target)
            if record is None:
                raise UltraChatError(409, "personal_storage_existing_unregistered", "Existing personal history requires review")
            if not self._is_personal(record, state):
                raise UltraChatError(409, "personal_storage_conflict", "A Workspace occupies the personal chat folder")
        previous = self.configured_root(state) / PERSONAL_DIRNAME
        ids = set(state.get("personal_workspaces", ()))
        # The registry path is enough to preserve a known role even if the
        # outgoing location is temporarily unreadable.
        ids.update(r.workspace_id for r in self.registry.list() if Path(r.workspace_root) == previous)
        state["personal_workspaces"] = sorted(ids)
        state["storage_root"] = str(root)
        self._save(state)
        return 200, {"folder": str(root)}

    def _managed_parent(self, *, verify=True, state=None):
        if self.test:
            self.service._check_scope()
            parent = self.service.projects
        elif self.service._factory._fixture is not None:
            parent = self.service._factory._root / "projects"
        else:
            parent = self.configured_root(state) / "chat_workspaces"
        if verify:
            self._safe(parent.parent, directory=True)
            self._safe(parent, directory=True)
        return parent

    def _allocated(self, ws, title):
        if not WS.fullmatch(ws):
            raise UltraChatError(400, "invalid_workspace_id", "Expected a new Workspace ID")
        parent = self._managed_parent(verify=False)
        try:
            existing = self.registry.get(ws)
        except WorkspaceRegistryError:
            existing = None
        if existing is not None:
            root = Path(existing.workspace_root)
            if root.name != ws or (root.parent != parent and (self.test or root.parent.name != "chat_workspaces")):
                raise UltraChatError(409, "workspace_id_conflict", "Workspace ID already used")
            self._safe(root, directory=True)
            if not root.is_dir():
                raise UltraChatError(409, "workspace_unavailable", "Workspace storage missing")
            return existing
        parent = self._managed_parent()
        parent.mkdir(exist_ok=True)
        self._safe(parent, directory=True)
        root = parent / ws
        if os.path.lexists(root):
            raise UltraChatError(409, "workspace_storage_unconfirmed", "Existing unregistered storage requires review")
        root.mkdir()
        return self.registry.register(title, root, workspace_id=ws)

    @staticmethod
    def _identity(record, state):
        # Display-only relation. A moved or rebound folder needs explicit relinking.
        import hashlib
        ws = record.workspace_id
        body = [ws,record.created_at,str(record.workspace_root),state["folders"].get(ws)]
        return hashlib.sha256(json.dumps(body,ensure_ascii=False).encode()).hexdigest()

    def view(self):
        s = self._state()
        data = self.service.workspaces()
        personal = self.personal_id(s)
        if data["state"] != "ok":
            return data
        items = []
        total = 0
        parent = self._managed_parent(verify=False, state=s)
        for w in data["workspaces"]:
            ws = w["wa_workspace_id"]
            record = self.service._registration(ws)
            is_personal = self._is_personal(record, s)
            if ws in s["hidden_workspaces"] and not is_personal:
                continue
            root = Path(record.workspace_root)
            managed = (root.parent == parent)
            project = None if is_personal else s["folders"].get(ws, None if managed else str(root))
            listing = self.service.chats(ws) if w["history"] == "ok" else {"chats": [], "state": "unavailable"}
            hidden = set(s["hidden_chats"].get(ws, []))
            chats = [c for c in listing["chats"] if c["chat_id"] not in hidden]
            total += len(chats)
            if total > 10000:
                raise UltraChatError(409, "sidebar_limit", "Too many chats for compact sidebar")
            items.append({**w, "folder": project, "personal": is_personal, "managed": managed,
                          "created_at": record.created_at,
                          "chats": chats, "hidden_chats": list(hidden), "chat_state": listing["state"]})
        by_id = {w["wa_workspace_id"]:w for w in items if not w["personal"]}
        for owner in items:
            if owner['personal']:
                links=s.get('chat_links',{}).get(owner['wa_workspace_id'],{})
                for row in owner['chats']:
                    if row['status']!='ok':
                        continue
                    linked=[]
                    for target,mark in links.get(row['chat_id'],{}).items():
                        if target in by_id and self._identity(self.service._registration(target),s)==mark:
                            linked.append(target)
                    if linked:
                        row['linked_workspaces']=linked
        items.sort(key=lambda w: (w["created_at"], w["wa_workspace_id"]))
        return {**data, "workspaces": items, "personal_workspace_id": personal}

    def _new_chat(self, ws, cid):
        record = self.service._registration(ws)
        identity = _core().read_workspace_identity_bounded(record.workspace_root)
        body = {"chat_id": cid, "title": NEW_TITLE, "auto_title": True}
        if identity["status"] == "missing_history":
            body["initialize_workspace"] = True
        return self.service.create_chat(ws, body)

    def mutate(self, path, body):
        if type(body) is not dict:
            raise UltraChatError(400, "invalid_ultra_chat_request", "Expected an object")
        self._safe(self.lock)
        try:
            with InterProcessLock(self.lock):
                s = self._state()
                return self._mutate(path, body, s)
        except (WorkspaceRegistryError, StoreLockTimeout, OSError, ValueError) as exc:
            raise UltraChatError(409, "sidebar_change_unconfirmed", "Sidebar change requires review") from None

    def _mutate(self, path, body, s):
        action = path.removeprefix(BASE + "/")
        allowed = {"link":{"workspace_id","chat_id","project_id","attach"}, "workspace": {"workspace_id"}, "personal": {"chat_id"}, "chat": {"workspace_id", "chat_id"},
                   "archive": {"workspace_id"}, "folder": {"workspace_id", "folder"}, "storage": {"folder"}}
        keys = set(body)
        if action not in allowed or (keys != allowed[action] and not (action == "archive" and keys == {"workspace_id", "chat_id"})):
            raise UltraChatError(400, "invalid_ultra_chat_request", "Unexpected fields")
        if action == "storage":
            return self._save_storage(body["folder"], s)
        ws, cid = body.get("workspace_id"), body.get("chat_id")
        if "chat_id" in body and (type(cid) is not str or not (_CHAT_ID_RE if action in ("archive","link") else _NEW_CHAT_ID_RE).fullmatch(cid)):
            raise UltraChatError(400, "invalid_chat_id", "Invalid Chat ID")
        if action == "personal":
            if self.test:
                record = self._allocated(TEST_PERSONAL, "Личные чаты")
            else:
                from .standard_live import prepare_personal_chat
                if self.service._api is None:
                    raise UltraChatError(403, "personal_creation_unavailable", "Personal creation unavailable")
                with self.service._personal_lock:
                    try:
                        record, _, _ = prepare_personal_chat(self.service._api, initial_chat_id=cid,
                                                             storage_root=self.configured_root(s))
                    except Exception:
                        raise UltraChatError(409, "personal_storage_unavailable", "Personal storage requires review") from None
                personal = s.setdefault("personal_workspaces", [])
                if record.workspace_id not in personal:
                    personal.append(record.workspace_id)
                    self._save(s)
            return self._new_chat(record.workspace_id, cid)
        if type(ws) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", ws):
            raise UltraChatError(400, "invalid_workspace_id", "Invalid Workspace")
        if action == "workspace":
            if ws == TEST_PERSONAL:
                raise UltraChatError(409, "workspace_id_conflict", "Reserved personal ID")
            if ws in s["hidden_workspaces"]:
                raise UltraChatError(409, "workspace_archived", "Workspace is archived")
            record = self._allocated(ws, "Новый Workspace")
            return 201, {"wa_workspace_id": ws, "display_name": record.display_name}
        record = self.service._registration(ws)
        is_personal = self._is_personal(record, s)
        workspace_archived = ws in s["hidden_workspaces"] and not is_personal
        if action == "chat":
            if workspace_archived or cid in s["hidden_chats"].get(ws, []):
                raise UltraChatError(409, "workspace_archived", "Archived entry")
            return self._new_chat(ws, cid)
        if action == "link":
            target = body["project_id"]
            if not is_personal or type(body["attach"]) is not bool or type(target) is not str or not WS.fullmatch(target):
                raise UltraChatError(400,"invalid_project_link","Select a registered project and personal chat")
            if cid in s["hidden_chats"].get(ws,[]) or not any(
                    x["chat_id"]==cid and x["status"]=="ok" for x in self.service.chats(ws)["chats"]):
                raise UltraChatError(404,"chat_not_found","Chat not found")
            projects=s.setdefault("chat_links",{}).setdefault(ws,{}).setdefault(cid,{})
            if body["attach"]:
                project=self.service._registration(target)
                if self._is_personal(project,s) or target in s["hidden_workspaces"]:
                    raise UltraChatError(409,"workspace_unavailable","Project unavailable")
                projects[target]=self._identity(project,s)
            else:
                projects.pop(target,None)
            self._save(s)
            return 200,dict(wa_workspace_id=ws,chat_id=cid,project_id=target,attached=body["attach"])
        if action == "archive":
            if cid is None:
                if is_personal:
                    raise UltraChatError(409, "personal_workspace_protected", "Archive individual personal chats")
                if ws not in s["hidden_workspaces"]:
                    s["hidden_workspaces"].append(ws)
            else:
                chats = self.service.chats(ws)
                if chats["state"] != "ok" or not any(c["chat_id"] == cid and c["status"] == "ok" for c in chats["chats"]):
                    raise UltraChatError(404, "chat_not_found", "Chat not found")
                hidden = s["hidden_chats"].setdefault(ws, [])
                if cid not in hidden:
                    hidden.append(cid)
            self._save(s)
            return 200, {"wa_workspace_id": ws, "chat_id": cid, "archived": True}
        if is_personal or workspace_archived:
            raise UltraChatError(409, "workspace_unavailable", "Folder cannot be attached here")
        folder = body["folder"]
        if self.test:
            if folder is not None:
                raise UltraChatError(403, "offline_scope_invalid", "TEST accepts only simulated selection")
            display = "TEST · " + str(record.workspace_root)
        else:
            if type(folder) is not str or not 0 < len(folder) <= 4096 or not Path(folder).is_absolute():
                raise UltraChatError(400, "invalid_folder", "Expected an absolute existing directory")
            root = Path(folder).resolve(strict=True)
            if not root.is_dir():
                raise UltraChatError(400, "invalid_folder", "Expected a directory")
            display = str(root)
        # Association only: registered history location, identity, and files are untouched.
        s["folders"][ws] = display
        self._save(s)
        return 200, {"wa_workspace_id": ws, "folder": display}
