"""Ultra Chat for the web shell: read access (programme No.37 stage 1) and Chat create/rename (stage 2).

A thin adapter. Workspace roots come from the Web Alarm registry (no second registration); the Ultra identity, the
chats and every RAW message are read through the bounded functions of the shared core ``context_storage`` (no
initialization on reads, no second copy of the storage format). Private history needs its own capability, ``ultra_chat_read``,
which does not depend on the Windows folder picker. Stage 2 writes only through the shared writer contract of the
core (Workspace lock, identity, ownership, exclusive publication) and only behind a second, separate capability,
``ultra_chat_write``: the read token never authorises a write. A confirmed first-chat request may initialize an
empty storage in a registered safe folder through the same core writer. Ordinary writes require an existing identity. Nothing
here imports the GigaChat transport, the Tk shell or the agent runtime, and no response carries a filesystem path.
"""

from __future__ import annotations

import contextlib
import json
import re
import secrets
import stat
from pathlib import Path
import tempfile
import threading
from typing import Any, Callable, Mapping
from uuid import uuid4

from .workspace_registry import WorkspaceRegistry, WorkspaceRegistryError
from .chat_history_cache import HistoryCache

ULTRA_CHAT_CAPABILITY_PATH = "/ui/ultra-chat/capability"
ULTRA_CHAT_TOKEN_HEADER = "X-WebAlarm-Ultra-Chat-Token"
ULTRA_CHAT_WRITE_CAPABILITY_PATH = "/ui/ultra-chat/write-capability"
ULTRA_CHAT_WRITE_TOKEN_HEADER = "X-WebAlarm-Ultra-Chat-Write-Token"
from . import chat_context_limits as cc

MAX_WRITE_BODY_BYTES = 4096  # metadata, control operations and isolated TEST
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
# A normal page targets 8 MiB. A single STANDARD row may use the complete
# shared RAW JSON envelope, still bounded by the configured page guard.
PAGE_TARGET_BYTES = 8 * 1024 * 1024
MAX_PAGE_BYTES = 16 * 1024 * 1024
# The ledger shares the authoritative RUN index. A valid large reservation
# must remain visible to the read-only status and usage routes.
from run_store import _MAX_AUDIT_BYTES as MAX_RUN_INDEX_BYTES
MAX_INDEX_GENERATIONS = 4096
MAX_WORKSPACES = 500
# Exact prefix written by ultra_ui._format_terminal_worker_failure for a failed Tk run (TASK 147B).
LEGACY_FAILURE_PREFIX = "RUN STATUS: FAILED\n"

_WA_WORKSPACE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_CHAT_ID_RE = re.compile(r"^chat_[A-Za-z0-9_-]{16,128}$")
_MESSAGE_ID_RE = re.compile(r"^msg_[A-Za-z0-9_-]{16,128}$")
_GENERATION_RE = re.compile(r"^index-\d{20}-[0-9a-f]{32}\.json$")
# A Chat ID the page proposes for a new Chat: exactly the form the core itself mints (chat_ + uuid4 hex).
_NEW_CHAT_ID_RE = re.compile(r"^chat_[0-9a-f]{32}$")


class UltraChatError(Exception):
    """A refused request; ``code`` and ``message`` are safe to send to the browser."""

    def __init__(self, status: int, code: str, message: str, *, reason: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.reason = reason


class UltraChatAccess:
    """Read capability of this server process: one scope, GET /ultra/chat/*; the token lives in memory only."""

    def __init__(self, *, enabled: bool, loopback: bool) -> None:
        self.reason = None if enabled and loopback else ("disabled" if not enabled else "non_loopback_bind")
        self._token = secrets.token_urlsafe(32) if self.reason is None else None

    def capability(self) -> dict[str, Any]:
        return {"available": self._token is not None, "reason": self.reason, "scope": "ultra_chat_read",
                "header": ULTRA_CHAT_TOKEN_HEADER, "token": self._token}

    def require(self, headers: Any) -> None:
        if self._token is None:
            raise UltraChatError(403, "ultra_chat_unavailable", "Neuropolis Chat reading is not available on this server")
        values = headers.get_all(ULTRA_CHAT_TOKEN_HEADER, [])
        if (len(values) != 1 or not values[0] or len(values[0]) > 200 or not values[0].isascii()
                or not secrets.compare_digest(values[0], self._token)):
            raise UltraChatError(403, "ultra_chat_token_invalid", "A valid Neuropolis Chat read capability is required")


class UltraChatWriteAccess:
    """Write capability of this server process: its own scope and token, never derived from the read token.

    One scope, POST /ultra/chat/workspaces/<id>/chats (create) and .../chats/<chat_id>/title (rename). The token
    lives in memory only; it exists only on a loopback bind, with Ultra Chat reading on and writing not switched off.
    """

    def __init__(self, *, enabled: bool, loopback: bool) -> None:
        self.reason = None if enabled and loopback else ("disabled" if not enabled else "non_loopback_bind")
        self._token = secrets.token_urlsafe(32) if self.reason is None else None

    def capability(self) -> dict[str, Any]:
        return {"available": self._token is not None, "reason": self.reason, "scope": "ultra_chat_write",
                "header": ULTRA_CHAT_WRITE_TOKEN_HEADER, "token": self._token}

    def require(self, headers: Any) -> None:
        if self._token is None:
            raise UltraChatError(403, "ultra_chat_write_unavailable", "Neuropolis Chat changes are not available on this server")
        values = headers.get_all(ULTRA_CHAT_WRITE_TOKEN_HEADER, [])
        if (len(values) != 1 or not values[0] or len(values[0]) > 200 or not values[0].isascii()
                or not secrets.compare_digest(values[0], self._token)):
            raise UltraChatError(403, "ultra_chat_write_token_invalid", "A valid Neuropolis Chat write capability is required")


def parse_query(raw_query: str, allowed: frozenset[str]) -> dict[str, str]:
    """Only the listed keys, each at most once; anything else is a 400 before any token or disk access."""
    values: dict[str, str] = {}
    if not raw_query:
        return values
    for pair in raw_query.split("&"):
        key, separator, value = pair.partition("=")
        if not separator or key not in allowed or key in values:
            raise UltraChatError(400, "invalid_ultra_chat_request", "Unsupported query parameters")
        values[key] = value
    return values


def _core():
    try:
        import context_storage  # the shared Ultra core at the repository root
    except ImportError as exc:
        raise UltraChatError(503, "ultra_core_unavailable", "The shared Ultra core is not importable") from exc
    return context_storage


def _context_read_limits():
    return _core().ReadLimits(max_message_files=256, max_history_bytes=8 * 1024 * 1024,
                              max_message_bytes=1024 * 1024)


def _chat_metadata_bytes(core, metadata):
    payload = core._json_bytes(metadata)
    maximum = core.DEFAULT_READ_LIMITS.max_chat_metadata_bytes
    if len(payload) > maximum:
        raise UltraChatError(400, "limit_metadata", "Chat metadata exceeds the read limit",
                             reason=f"{len(payload)}/{maximum}")
    return payload


def _storage_limits(core, metadata):
    from .ordinary_chat_bridge import ORDINARY_LIMITS
    from run_store import _MAX_AUDIT_BYTES
    read = core.DEFAULT_READ_LIMITS
    return dict(history=vars(read).copy(), context=vars(_context_read_limits()).copy(),
                http_bytes=MAX_WRITE_BODY_BYTES, question_bytes=ORDINARY_LIMITS.max_message_bytes,
                system_bytes=ORDINARY_LIMITS.max_message_bytes, page_size=MAX_PAGE_SIZE,
                page_bytes=min(PAGE_TARGET_BYTES,MAX_PAGE_BYTES), audit_bytes=_MAX_AUDIT_BYTES,
                workspaces=MAX_WORKSPACES, title_chars=core.MAX_CHAT_TITLE_CHARS,
                run_index_bytes=MAX_RUN_INDEX_BYTES, index_generations=MAX_INDEX_GENERATIONS,
                metadata_bytes=len(core._json_bytes(metadata)))


class UltraChatService:
    """Routes of /ultra/chat/*; every answer is built from the registry and the bounded core functions."""

    def __init__(self, registry: WorkspaceRegistry, *, test_turn_roots=()) -> None:
        self.registry = registry
        self._history_cache = HistoryCache()
        from .turn_service import TurnService
        self.turns = TurnService(test_roots=test_turn_roots)

    def route(self, path: str, raw_query: str) -> Callable[[], dict[str, Any]]:
        """Validate route, IDs and query without touching any disk; the caller checks the token, then runs it."""
        parts = path.split("/")[1:]
        if len(parts) == 9 and parts[:3] == ['ultra','chat','workspaces'] and parts[4] == 'chats' and parts[6:8] == ['turns','by-key']:
            query = parse_query(raw_query, frozenset({'progress'}) if getattr(self, '_incremental_progress', False) else frozenset())
            workspace, chat_id = _wa_id(parts[3]), parts[5]
            if not _CHAT_ID_RE.fullmatch(chat_id):
                raise UltraChatError(400,'invalid_ultra_chat_request','Invalid chat_id')
            if 'progress' in query:
                if not re.fullmatch(r'[0-9]{1,9}', query['progress']):
                    raise UltraChatError(400, 'invalid_ultra_chat_request', 'Invalid progress cursor')
                return lambda: self._turn_request('lookup', workspace, chat_id, parts[8], int(query['progress']))
            return lambda: self._turn_request('lookup',workspace,chat_id,parts[8])
        if len(parts) == 8 and parts[:3] == ['ultra','chat','workspaces'] and parts[4] == 'chats' and parts[6] == 'turns':
            parse_query(raw_query, frozenset())
            workspace, chat_id = _wa_id(parts[3]), parts[5]
            if not _CHAT_ID_RE.fullmatch(chat_id):
                raise UltraChatError(400,'invalid_ultra_chat_request','Invalid chat_id')
            return lambda: self._turn_request('get',workspace,chat_id,parts[7])
        if parts == ["ultra", "chat", "workspaces"]:
            parse_query(raw_query, frozenset())
            return self.workspaces
        if len(parts) == 5 and parts[:3] == ["ultra", "chat", "workspaces"] and parts[4] == "chats":
            parse_query(raw_query, frozenset())
            wa_workspace_id = _wa_id(parts[3])
            return lambda: self.chats(wa_workspace_id)
        if (len(parts) == 7 and parts[:3] == ["ultra", "chat", "workspaces"] and parts[4] == "chats"
                and parts[6] == "messages"):
            query = parse_query(raw_query, frozenset({"before", "limit", "offset"}))
            chat_id = parts[5]
            if not _CHAT_ID_RE.fullmatch(chat_id):
                raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid chat_id")
            before = query.get("before") or None
            if before is not None and not _MESSAGE_ID_RE.fullmatch(before):
                raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid cursor")
            if "offset" in query:
                if "before" in query or not re.fullmatch(r"[0-9]{1,9}", query["offset"]):
                    raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid page offset")
                before = int(query["offset"])  # Forward range. String cursors still read backwards.
            limit_text = query.get("limit", str(DEFAULT_PAGE_SIZE))
            if not limit_text.isdigit() or len(limit_text) > 3 or not 1 <= int(limit_text) <= MAX_PAGE_SIZE:
                raise UltraChatError(400, "invalid_ultra_chat_request", "limit must be 1..200")
            wa_workspace_id, limit = _wa_id(parts[3]), int(limit_text)
            return lambda: self.messages(wa_workspace_id, chat_id, before, limit)
        if self._is_rename_path(parts) or self._is_workspace_rename_path(parts):
            raise UltraChatError(405, "method_not_allowed", "Renaming requires POST")
        raise UltraChatError(404, "not_found", "Unknown Neuropolis Chat route")

    # --- stage 2: create and rename (POST only, write capability) ------------------------------------------

    @staticmethod
    def _is_rename_path(parts: list[str]) -> bool:
        return (len(parts) == 7 and parts[:3] == ["ultra", "chat", "workspaces"] and parts[4] == "chats"
                and parts[6] == "title")

    @staticmethod
    def _is_workspace_rename_path(parts: list[str]) -> bool:
        return len(parts) == 5 and parts[:3] == ["ultra", "chat", "workspaces"] and parts[4] == "title"

    @staticmethod
    def is_write_path(path: str) -> bool:
        parts = path.split("/")[1:]
        create = len(parts) == 5 and parts[:3] == ["ultra", "chat", "workspaces"] and parts[4] == "chats"
        turn = (len(parts) in {7,9} and parts[:3] == ['ultra','chat','workspaces'] and parts[4] == 'chats'
                and parts[6] == 'turns' and (len(parts)==7 or parts[8]=='cancel'))
        return create or turn or UltraChatService._is_rename_path(parts) or UltraChatService._is_workspace_rename_path(parts)

    def write_route(self, path: str, raw_query: str) -> Callable[[Any], tuple[int, dict[str, Any]]]:
        """Validate a POST route and its IDs without touching any disk; the caller checks the token first."""
        parse_query(raw_query, frozenset())
        parts = path.split("/")[1:]
        if (len(parts) in {7,9} and parts[:3] == ['ultra','chat','workspaces'] and parts[4] == 'chats'
                and parts[6] == 'turns' and (len(parts)==7 or parts[8]=='cancel')):
            workspace, chat_id = _wa_id(parts[3]), parts[5]
            if not _CHAT_ID_RE.fullmatch(chat_id):
                raise UltraChatError(400,'invalid_ultra_chat_request','Invalid chat_id')
            action = 'submit' if len(parts)==7 else 'cancel'
            return lambda body: (200,self._turn_request(action,workspace,chat_id,body if action=='submit' else parts[7],body))
        if len(parts) == 5 and parts[:3] == ["ultra", "chat", "workspaces"] and parts[4] == "chats":
            wa_workspace_id = _wa_id(parts[3])
            return lambda body: self.create_chat(wa_workspace_id, body)
        if self._is_rename_path(parts):
            wa_workspace_id, chat_id = _wa_id(parts[3]), parts[5]
            if not _CHAT_ID_RE.fullmatch(chat_id):
                raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid chat_id")
            return lambda body: self.rename_chat(wa_workspace_id, chat_id, body)
        if self._is_workspace_rename_path(parts):
            wa_workspace_id = _wa_id(parts[3])
            return lambda body: self.rename_workspace(wa_workspace_id, body)
        raise UltraChatError(404, "not_found", "Unknown Neuropolis Chat route")

    def _turn_request(self, action, wa_workspace_id, chat_id, value, body=None):
        root, workspace_id = self._writable_workspace(_core(),wa_workspace_id)
        if action == 'submit': return self.turns.submit(root,workspace_id,chat_id,value)
        if action == 'cancel': return self.turns.cancel(root,workspace_id,chat_id,value,body)
        if action == 'lookup': return self.turns.lookup(root,workspace_id,chat_id,value)
        return self.turns.get(root,workspace_id,chat_id,value)

    def rename_workspace(self, wa_workspace_id: str, body: Any) -> tuple[int, dict[str, Any]]:
        """Rename only the registered label. Existing shared Ultra data is never changed."""
        if (not isinstance(body, dict) or set(body) != {"title", "expected_title"}
                or not isinstance(body["title"], str) or not isinstance(body["expected_title"], str)):
            raise UltraChatError(400, "invalid_ultra_chat_request", "Expected {title, expected_title}")
        try:
            record = self.registry.rename_display_name(wa_workspace_id, body["title"], body["expected_title"])
        except WorkspaceRegistryError as exc:
            code = str(exc)
            if code == "invalid_workspace_title":
                raise UltraChatError(400, "invalid_workspace_title", "Invalid Workspace name") from None
            if code == "workspace_title_changed":
                raise UltraChatError(409, "workspace_title_changed", "Workspace name changed elsewhere") from None
            raise UltraChatError(409, "workspace_registry_unavailable", "Workspace registration unavailable") from None
        return 200, {"wa_workspace_id": wa_workspace_id, "display_name": record.display_name}

    def _writable_workspace(self, core: Any, wa_workspace_id: str, *, initialize: bool = False) -> tuple[str, str | None]:
        """Read-only preflight. Only an explicit first-chat create may use the core's initialization path."""
        record = self._registration(wa_workspace_id)
        identity = core.read_workspace_identity_bounded(record.workspace_root)
        if identity["status"] == "missing_history" and initialize:
            root = Path(record.workspace_root)
            try:
                # The registry stored a resolved root. Refuse a later link/ancestor substitution before bootstrap.
                if root.resolve(strict=True) != root:
                    raise UltraChatError(409, "workspace_unavailable", "The Workspace root changed",
                                         reason="unsafe_storage_link")
                storage = root / core.ULTRA_DIRNAME
                try:
                    info = storage.lstat()
                except FileNotFoundError:
                    return record.workspace_root, None
                linked = stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
                if stat.S_ISDIR(info.st_mode) and not linked and not any(storage.iterdir()):
                    return record.workspace_root, None
            except OSError:
                raise UltraChatError(409, "workspace_unavailable", "The Workspace cannot be initialized",
                                     reason="unreadable") from None
            # Missing identity beside existing data is a recovery case, never permission to mint a new identity.
        if identity["status"] != "ok":
            raise UltraChatError(409, "workspace_unavailable", "The Ultra history of this Workspace is not writable",
                                 reason=identity["status"])
        return record.workspace_root, identity["workspace_id"]

    def create_chat(self, wa_workspace_id: str, body: Any) -> tuple[int, dict[str, Any]]:
        if (not isinstance(body, dict) or "chat_id" not in body or set(body) - {"chat_id", "title", "initialize_workspace", "auto_title"}
                or ("initialize_workspace" in body and body["initialize_workspace"] is not True)):
            raise UltraChatError(400, "invalid_ultra_chat_request", "Expected {chat_id, title?, initialize_workspace?: true}")
        chat_id, title = body["chat_id"], body.get("title")
        if not isinstance(chat_id, str) or not _NEW_CHAT_ID_RE.fullmatch(chat_id):
            raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid chat_id")
        if title is not None and not isinstance(title, str):
            raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid title")
        if "auto_title" in body and (body["auto_title"] is not True or title != "Новый чат"):
            raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid automatic title request")
        core = _core()
        root, ultra_workspace_id = self._writable_workspace(core, wa_workspace_id, initialize=body.get("initialize_workspace") is True)
        try:
            result = core.create_chat_record(root, title, chat_id=chat_id, expected_workspace_id=ultra_workspace_id,
                                             auto_title=body.get("auto_title") is True)
        except Exception as exc:  # mapped to a safe code; anything unknown stays a 500 without detail
            raise _write_error(core, exc) from None
        status = 201 if result["created"] else 200
        return status, {"wa_workspace_id": wa_workspace_id, "chat": _chat_view(result["chat"]),
                        "created": result["created"]}

    def rename_chat(self, wa_workspace_id: str, chat_id: str, body: Any) -> tuple[int, dict[str, Any]]:
        if (not isinstance(body, dict) or set(body) != {"title", "expected_title"}
                or not isinstance(body["title"], str) or not isinstance(body["expected_title"], str)):
            raise UltraChatError(400, "invalid_ultra_chat_request", "Expected {title, expected_title}")
        core = _core()
        root, ultra_workspace_id = self._writable_workspace(core, wa_workspace_id)
        try:
            chat = core.rename_chat(root, chat_id, body["title"], expected_title=body["expected_title"],
                                    expected_workspace_id=ultra_workspace_id)
        except Exception as exc:
            raise _write_error(core, exc) from None
        return 200, {"wa_workspace_id": wa_workspace_id, "chat": _chat_view(chat)}

    # --- workspaces -----------------------------------------------------------------------------------------

    def _registration(self, wa_workspace_id: str):
        try:
            return self.registry.get(wa_workspace_id)
        except WorkspaceRegistryError:
            raise UltraChatError(404, "unknown_workspace", "Workspace is not registered in Neuropolis Studio") from None

    def workspaces(self) -> dict[str, Any]:
        core = _core()
        try:
            records = self.registry.list()
        except WorkspaceRegistryError:
            return {"state": "unavailable", "reason": "registry_unavailable", "workspaces": []}
        if len(records) > MAX_WORKSPACES:
            return {"state": "too_large", "reason": "too_many_workspaces", "workspaces": []}
        items = []
        for record in records:
            item: dict[str, Any] = {"wa_workspace_id": record.workspace_id, "display_name": record.display_name}
            if not _WA_WORKSPACE_ID_RE.fullmatch(record.workspace_id):
                item["history"] = "unsupported_registration_id"
            else:
                item["history"] = core.read_workspace_identity_bounded(record.workspace_root)["status"]
            items.append(item)
        return {"state": "ok", "workspaces": items}

    # --- chats ----------------------------------------------------------------------------------------------

    def chats(self, wa_workspace_id: str) -> dict[str, Any]:
        core = _core()
        record = self._registration(wa_workspace_id)
        base = {"wa_workspace_id": wa_workspace_id, "display_name": record.display_name}
        try:
            listing = core.list_chats_bounded(record.workspace_root)
        except core.StorageReadError as exc:
            state = "too_large" if exc.code == "chats_listing_too_large" else "unavailable"
            return {**base, "state": state, "reason": exc.code, "chats": [], "excluded": {}}
        return {**base, "state": "ok", "chats": listing["chats"], "excluded": listing["excluded"]}

    _standard_chat = False

    # --- messages -------------------------------------------------------------------------------------------

    def messages(self, wa_workspace_id: str, chat_id: str, before: str | int | None, limit: int) -> dict[str, Any]:
        core = _core()
        record = self._registration(wa_workspace_id)
        base = {"wa_workspace_id": wa_workspace_id, "chat_id": chat_id}
        try:
            history = core.read_chat_history_bounded(record.workspace_root, chat_id, cache=self._history_cache,
                                                     page=(before, limit))
        except core.StorageReadError as exc:
            if exc.code == "cursor_not_found":
                raise UltraChatError(404, "cursor_not_found", "The cursor message is not in this chat") from None
            if exc.code == "chat_not_found":
                raise UltraChatError(404, "chat_not_found", "Chat is not found in this Workspace") from None
            state = "too_large" if exc.code == "history_too_large" else "unavailable"
            return {**base, "history_state": state, "reason": exc.code, "messages": [], "excluded": {},
                    "excluded_ids": [], "page": {"limit": limit, "returned": 0, "has_more": False, "next_before": None}}
        runs, tasks, classification = _run_index(core, record.workspace_root)
        messages = _classify(history["messages"], runs, tasks, history["answered"])
        page = _page(messages, history["offset"], limit, forward=isinstance(before, int),
                     single_max=min(MAX_PAGE_BYTES,core._MAX_WRITER_JSON_BYTES if self._standard_chat else PAGE_TARGET_BYTES))
        page["page"]["version"] = history["version"]
        if history["excluded"]:
            state = "partial"
        elif not history["total_messages"]:
            state = "empty"
        else:
            state = "complete"
        return {**base, "chat": history["chat"], "history_state": state, "excluded": history["excluded"],
                "excluded_ids": history["excluded_ids"], "total_messages": history["total_messages"],
                "outcome_source": classification, **page}


class OfflineUltraChatService(UltraChatService):
    """Stage 5 shell adapter for a disposable registry and its synthetic projects."""

    def __init__(self, registry: WorkspaceRegistry, root: Path) -> None:
        super().__init__(registry)
        self.root = Path(root).absolute()
        self.projects = self.root / "projects"
        self._owners = {}
        self._owner_lock = threading.Lock()
        if (Path(tempfile.gettempdir()).resolve() not in self.root.parents
                or registry.storage_root != self.root / "registry"):
            raise ValueError("Stage 5 requires an explicit disposable root and its own registry")
        self._plain_dir(self.root)
        self.projects.mkdir(exist_ok=True)
        self._check_scope()

    @staticmethod
    def _plain_dir(path):
        if (not path.is_dir() or path.is_symlink() or path.is_junction()
                or path.resolve(strict=True) != path):
            raise UltraChatError(403, "offline_scope_invalid", "TEST storage is outside the fixture scope")

    def _check_scope(self):
        self._plain_dir(self.root)
        self._plain_dir(self.projects)
        self._plain_dir(self.registry.storage_root)
        self._plain_dir(self.registry.workspaces_dir)
        for path in self.registry.workspaces_dir.glob("*.json"):
            info = path.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                raise UltraChatError(403, "offline_scope_invalid", "TEST registry contains an unsafe entry")

    def _check_record(self, record):
        expected = self.projects / record.workspace_id
        if (not re.fullmatch(r"ws_[0-9a-f]{32}", record.workspace_id)
                or Path(record.workspace_root) != expected):
            raise UltraChatError(403, "offline_scope_invalid", "Workspace is outside the TEST scope")
        if expected.exists() or expected.is_symlink() or expected.is_junction():
            self._plain_dir(expected)

    def _registration(self, wa_workspace_id):
        self._check_scope()
        record = super()._registration(wa_workspace_id)
        self._check_record(record)
        return record

    def workspaces(self):
        self._check_scope()
        try:
            records = self.registry.list()
        except WorkspaceRegistryError:
            raise UltraChatError(503, "registry_unavailable", "TEST registry could not be read") from None
        if len(records) > MAX_WORKSPACES:
            return {"state": "too_large", "reason": "too_many_workspaces", "workspaces": []}
        items = []
        for record in records:
            self._check_record(record)
            items.append({"wa_workspace_id": record.workspace_id, "display_name": record.display_name,
                          "history": _core().read_workspace_identity_bounded(record.workspace_root)["status"]})
        return {"state": "ok", "workspaces": items}

    def create_workspace(self, body):
        if (type(body) is not dict or set(body) != {"title"} or type(body["title"]) is not str
                or not body["title"].strip() or len(body["title"]) > 120
                or any(ord(char) < 32 for char in body["title"])):
            raise UltraChatError(400, "invalid_workspace_title", "Expected a TEST Workspace title")
        self._check_scope()
        workspace_id = "ws_" + uuid4().hex
        try:
            body["title"].encode("utf-8")
            root = self.projects / workspace_id
            root.mkdir()
            record = self.registry.register(body["title"], root, workspace_id=workspace_id)
        except (OSError, ValueError, WorkspaceRegistryError):
            raise UltraChatError(503, "workspace_unavailable", "TEST Workspace could not be created") from None
        return 201, {"wa_workspace_id": record.workspace_id, "display_name": record.display_name}

    def rename_workspace(self, wa_workspace_id, body):
        self._registration(wa_workspace_id)
        return super().rename_workspace(wa_workspace_id, body)

    def messages(self, wa_workspace_id, chat_id, before, limit):
        page = super().messages(wa_workspace_id, chat_id, before, limit)
        tracked = [item for item in page["messages"] if item["role"] in {"user", "assistant"}]
        if not tracked:
            return page
        core = _core()
        root, workspace_id = self._writable_workspace(core, wa_workspace_id)
        turns = self._turns_for(root, workspace_id, chat_id)
        try:
            with turns._read_session(root, workspace_id, chat_id), core._reuse_history_payloads(self._history_cache):
                self._verify_offline_page(core, root, workspace_id, chat_id, tracked, turns)
        except (KeyError, TypeError, ValueError, core.StorageReadError, UltraChatError):
            raise UltraChatError(503, "offline_history_invalid", "TEST answer could not be verified") from None
        return page

    @staticmethod
    def _verify_offline_page(core, root, workspace_id, chat_id, tracked, turns):
        # A user/assistant pair shares one verified Turn within this snapshot only.
        views = {}
        for item in tracked:
            raw = core.read_ultra_json_bounded(root, ("chats", chat_id, "messages", item["message_id"] + ".json"),
                                              max_bytes=1048576)
            agent = raw.get("producer", {}).get("provider") == "agent_offline"
            if item["role"] == "user" and raw.get("producer", {}).get("kind") != "offline_chat_fixture" and not agent:
                continue
            run_id = raw["producer"]["run_id"]
            if run_id not in views:
                views[run_id] = turns._view(root, turns._load(root, workspace_id, chat_id, run_id))
            turn = views[run_id]
            if item["role"] == "user":
                if (turn["mode"] != "TEST_OFFLINE" and not (agent and turn.get("execution_mode")=="AGENT_READ_OFFLINE")) or turn["user_message_id"] != item["message_id"]:
                    raise ValueError("TEST user RAW has no matching Turn")
                # RUNNING in the durable index alone cannot prove that an owner is alive.
                # The same TurnService used for execution distinguishes active from lost-owner UNKNOWN.
                item["turn_state"] = turn["state"]
                item["outcome"] = {"ACCEPTING": "pending", "READY": "pending", "ATTEMPTING": "running",
                                   "SUCCEEDED": "request", "FAILED": "request_failed",
                                   "CANCELLED": "cancelled", "UNKNOWN": "unknown"}[turn["state"]]
                continue
            if ((turn["mode"] != "TEST_OFFLINE" and not (agent and turn.get("execution_mode")=="AGENT_READ_OFFLINE")) or turn["state"] != "SUCCEEDED"
                    or turn["assistant_message_id"] != item["message_id"] or turn["answer"] != item["text"]):
                raise ValueError("TEST assistant RAW has no confirmed result")

    def capability(self):
        return {"available": True, "mode": "TEST_OFFLINE", "label": "TEST · локальный имитатор"}

    @staticmethod
    def is_write_path(path):
        return path == "/ultra/chat/workspaces" or UltraChatService.is_write_path(path)

    def write_route(self, path, raw_query):
        if path == "/ultra/chat/workspaces":
            parse_query(raw_query, frozenset())
            return self.create_workspace
        return super().write_route(path, raw_query)

    def route(self, path, raw_query):
        parts = path.split("/")[1:]
        if (len(parts) == 8 and parts[:3] == ["ultra", "chat", "workspaces"]
                and parts[4] == "chats" and parts[6:] == ["turns", "latest"]):
            parse_query(raw_query, frozenset())
            workspace, chat = _wa_id(parts[3]), parts[5]
            if not _CHAT_ID_RE.fullmatch(chat):
                raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid chat_id")
            return lambda: self.latest_turn(workspace, chat)
        return super().route(path, raw_query)

    @staticmethod
    def _fixture_turns(root, context=(), context_ref="offline-read:v1", response_text="TEST"):
        from ordinary_chat_service import RequestLimits
        from .ordinary_chat_test_adapter import OfflineTestAdapter
        from .turn_service import TurnService
        fixture = OfflineTestAdapter(
            context=context, context_ref=context_ref,
            limits=RequestLimits(4, 2048, 8192, 8192, 128, 8),
            response={"choices": [{"message": {"role": "assistant", "content": response_text}}]},
        )
        return TurnService(test_roots=[root], offline_adapter=fixture)

    def _turns_for(self, root, workspace_id, chat_id):
        with self._owner_lock:
            owner = self._owners.get((workspace_id, chat_id))
        return owner[1] if owner else self._fixture_turns(root)

    def _turn_request(self, action, wa_workspace_id, chat_id, value, body=None):
        if action == "submit":
            return self.submit_turn(wa_workspace_id, chat_id, value)
        root, workspace_id = self._writable_workspace(_core(), wa_workspace_id)
        turns = self._turns_for(root, workspace_id, chat_id)
        if action == "cancel":
            return turns.cancel(root, workspace_id, chat_id, value, body)
        if action == "lookup":
            if body is not None:
                return turns.lookup(root, workspace_id, chat_id, value, progress=body)
            return turns.lookup(root, workspace_id, chat_id, value)
        return turns.get(root, workspace_id, chat_id, value)

    def _context(self, root, workspace_id, chat_id, turns):
        """Project one bounded, verified completed pair from this Chat only."""
        from provider_accounting import canonical_json_text
        core = _core()
        try:
            history = core.read_chat_history_bounded(root, chat_id)
        except core.StorageReadError as error:
            raise UltraChatError(503, "offline_history_invalid", "TEST context could not be read") from error
        if history["excluded"]:
            raise UltraChatError(503, "offline_history_invalid", "TEST history contains damaged records")
        context = [{"role": "system", "content": "TEST offline chat " + chat_id}]
        messages = history["messages"]
        for assistant in reversed(messages):
            producer = assistant.get("producer", {})
            if assistant["role"] != "assistant" or producer.get("kind") != "offline_chat_fixture":
                continue
            turn = turns.get(root, workspace_id, chat_id, producer.get("run_id"))
            user = next((m for m in messages if m["message_id"] == turn["user_message_id"]), None)
            if (turn["state"] != "SUCCEEDED" or assistant["message_id"] != turn["assistant_message_id"]
                    or not user or user["role"] != "user"):
                raise UltraChatError(503, "offline_history_invalid", "TEST pair is not backed by its Turn")
            if all(len(canonical_json_text(m["text"]).encode("utf-8")) <= 1024 for m in (user, assistant)):
                context.extend({"role": m["role"], "content": m["text"]} for m in (user, assistant))
            break
        return context

    def _submission_turns(self, root, context, context_ref, response, body, previous):
        from .turn_service import OFFLINE_REF
        return self._fixture_turns(root, context, context_ref, response), OFFLINE_REF

    def submit_turn(self, wa_workspace_id, chat_id, body):
        from .turn_service import KEY, OFFLINE_REF, identities
        if (type(body) is not dict or set(body) != {"idempotency_key", "model_ref", "text"}
                or type(body["idempotency_key"]) is not str or not KEY.fullmatch(body["idempotency_key"])
                or type(body["model_ref"]) is not str or not 0 < len(body["model_ref"]) <= 256
                or type(body["text"]) is not str or not body["text"].strip()):
            raise UltraChatError(400, "invalid_turn_request", "Expected an explicit TEST model, text and retry key")
        try:
            valid_size = len(body["text"].encode("utf-8")) <= (cc.question_bytes() if self._standard_chat else 2048)
        except UnicodeError:
            valid_size = False
        if not valid_size:
            raise UltraChatError(400, "invalid_turn_request", "TEST message must be valid UTF-8 up to 2048 bytes")
        root, workspace_id = self._writable_workspace(_core(), wa_workspace_id)
        scope = (workspace_id, chat_id)
        key = body["idempotency_key"]
        with self._owner_lock:
            entry = self._owners.get(scope)
            if entry:
                if entry[0] != key:
                    raise UltraChatError(409, "test_chat_busy", "Wait for the active TEST Turn")
                _, turns, context_ref, config_ref = entry
                owns_entry = False
            else:
                reader = self._fixture_turns(root)
                try:
                    turn_id = identities(workspace_id, chat_id, key)["turn_id"]
                    # Read the accepted binding without projecting an interrupted
                    # stream. The real submit owns explicit Run Store recovery.
                    with reader._session(root, workspace_id, chat_id):
                        previous = reader._load(root, workspace_id, chat_id, turn_id)
                except UltraChatError as error:
                    if error.code not in {"turn_not_found", "turn_acceptance_incomplete"}:
                        raise
                    context = self._context(root, workspace_id, chat_id, reader)
                    # The reference names this Chat's projection. The actual
                    # snapshot is bound by the accepted Turn's request_ref.
                    context_ref = "stage5:" + chat_id
                    previous = None
                else:
                    context, context_ref = (), previous["references"]["context_ref"]
                answer = "TEST · локальный имитатор\nОтвет на: " + body["text"][:256]
                turns, config_ref = self._submission_turns(root, context, context_ref, answer, body, previous)
                if config_ref == 'colibri-standard:v1' and previous is None:
                    context_ref = 'standard:' + chat_id
                self._owners[scope] = (key, turns, context_ref, config_ref)
                owns_entry = True
        try:
            return turns.submit(root, workspace_id, chat_id,
                                {**body, "context_ref": context_ref, "config_ref": config_ref})
        finally:
            if owns_entry:
                with self._owner_lock:
                    self._owners.pop(scope, None)

    def latest_turn(self, wa_workspace_id, chat_id):
        from .turn_service import TURN
        core = _core()
        root, workspace_id = self._writable_workspace(core, wa_workspace_id)
        turns = self._turns_for(root, workspace_id, chat_id)
        try:
            with turns._read_session(root, workspace_id, chat_id):
                runs, _, source = _run_index(core, root)
                if source == "run_index_unavailable":
                    raise ValueError("Run index could not be verified")
                entries = [(entry["display_id"], run_id) for run_id, entry in runs.items()
                           if entry.get("chat_id") == chat_id and TURN.fullmatch(run_id)]
                if not entries:
                    return {"turn": None, "text": None}
                _, run_id = max(entries, key=lambda item: int(item[0].split("-")[-1]))
                turn = turns._view(root, turns._load(root, workspace_id, chat_id, run_id))
                text = None
                if turn["state"] != "ACCEPTING":
                    raw = core.read_ultra_json_bounded(root, ("chats", chat_id, "messages", turn["user_message_id"] + ".json"),
                                                      max_bytes=32768)
                    text = raw["original_text"]
                return {"turn": turn, "text": text}
        except UltraChatError as error:
            if error.code == "turn_acceptance_incomplete":
                return {"turn": None, "text": None}
            raise
        except (OSError, ValueError, KeyError, core.StorageReadError):
            raise UltraChatError(503, "turn_storage_unavailable", "TEST Turn could not be read") from None


# Safe text for every refusal of the shared writer; the core's own message (which may name a path) is never sent.
class OrdinaryCoreChatService(OfflineUltraChatService):
    """Full selected-Chat projection through the existing Turn/Core, fake only.

    Deliberately inherits the disposable storage and capability boundaries of
    Stage5. STANDARD remains disabled. The original Stage5 class is unchanged.
    """

    def __init__(self, registry, root, *, http_fixture=None, colibri_transport=None, colibri_enabled=None):
        # Internal synthetic fixture only. Existing launcher/profile has no flag
        # or route to select this; REAL stays unavailable in every capability.
        if http_fixture is not None:
            from ordinary_gigachat_transport import OfflineHTTPFixture
            if type(http_fixture) is not OfflineHTTPFixture:
                raise ValueError('Expected exact offline HTTP fixture')
        self._http_fixture = http_fixture
        if colibri_transport is not None:
            from .colibri_bridge_transport import OfflineColibriTransport
            if (type(self) is not OrdinaryCoreChatService
                    or type(colibri_transport) is not OfflineColibriTransport
                    or not callable(colibri_enabled)):
                raise ValueError("Explicit isolated Colibri admission only")
        elif colibri_enabled is not None:
            raise ValueError("Colibri admission without transport")
        self._colibri_transport=colibri_transport
        self._colibri_enabled=colibri_enabled
        super().__init__(registry, root)

    def _submission_turns(self, root, context, context_ref, response, body, previous):
        # Do not touch the local provider module on legacy STANDARD/TEST paths.
        transport=getattr(self,'_colibri_transport',None)
        if transport is None and (previous is None or previous['schema_version']!=3):
            return super()._submission_turns(root,context,context_ref,response,body,previous)
        from .colibri_turn import ColibriTurnAdapter, CONFIG_REF, model_ref
        from .turn_service import TurnService
        # Existing accepted identity controls replay, even when the requested
        # model body conflicts. New admission uses the explicit current target.
        if previous is not None and previous['references']['model_ref']!=body['model_ref']:
            raise UltraChatError(409,'idempotency_conflict','This key already belongs to different content')
        local = previous['schema_version']==3 if previous is not None else model_ref(body['model_ref'])
        if local and getattr(self,'_colibri_transport',None) is not None:
            chat_id=context_ref.removeprefix('stage5:')
            adapter=ColibriTurnAdapter(self._colibri_transport,
                lambda:self._chat_context(root,chat_id),self._colibri_enabled)
            return TurnService(test_roots=[root],colibri_adapter=adapter),CONFIG_REF
        if previous is not None and local:
            return TurnService(test_roots=[root]),CONFIG_REF
        return super()._submission_turns(root,context,context_ref,response,body,previous)

    def _writable_workspace(self, core, wa_workspace_id, *, initialize=False):
        root, workspace_id = super()._writable_workspace(core, wa_workspace_id, initialize=initialize)
        if initialize:
            from ultra_budget_ledger import BudgetLedger, LedgerDenied
            try:
                if workspace_id is None:
                    workspace_id = core.ensure_workspace_storage(root)["workspace_id"]
                with core._existing_workspace_writer(root, workspace_id):
                    # Only an explicit first-chat initialization can enroll. Never bootstrap at send.
                    BudgetLedger(root, workspace_id).initialize()
            except (LedgerDenied, OSError, ValueError):
                raise UltraChatError(503, "ordinary_enrollment_required",
                                     "TEST audit requires verified enrollment or explicit migration") from None
        return root, workspace_id

    def capability(self):
        return {**super().capability(), "core_bridge": True, "real_available": False,
                "real_denial_reason": "provider_admission_required", "chat_preferences": True,
                "chat_model_preferences": True, "compact_sidebar": True,
                "personal_workspace_id": self.sidebar().personal_id()}

    def sidebar(self):
        from .chat_sidebar import ChatSidebar
        return ChatSidebar(self)

    @staticmethod
    def _test_model_path(path):
        parts = path.split("/")[1:]
        return (len(parts) == 7 and parts[:3] == ["ultra", "chat", "workspaces"]
                and parts[4] == "chats" and parts[6] == "model")

    @staticmethod
    def _settings_path(path):
        parts = path.split("/")[1:]
        return (len(parts) == 7 and parts[:3] == ["ultra", "chat", "workspaces"]
                and parts[4] == "chats" and parts[6] == "settings")

    @staticmethod
    def is_write_path(path):
        from .chat_sidebar import ChatSidebar
        return (ChatSidebar.is_write_path(path) or OrdinaryCoreChatService._settings_path(path) or OrdinaryCoreChatService._test_model_path(path)
                or OfflineUltraChatService.is_write_path(path))

    def _settings_route(self, path, query):
        parse_query(query, frozenset())
        parts = path.split("/")[1:]
        if not _CHAT_ID_RE.fullmatch(parts[5]):
            raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid chat_id")
        return _wa_id(parts[3]), parts[5]

    def route(self, path, raw_query):
        if path == "/ultra/chat/sidebar":
            parse_query(raw_query, frozenset())
            return self.sidebar().view
        if self._test_model_path(path):
            ws, chat = self._settings_route(path, raw_query)
            return lambda: self.test_chat_model(ws, chat)
        if self._settings_path(path):
            if raw_query == "limits=1":
                ws, chat = self._settings_route(path, "")
                return lambda: self.chat_preferences(ws, chat, measure=True)
            ws, chat = self._settings_route(path, raw_query)
            return lambda: self.chat_preferences(ws, chat)
        return super().route(path, raw_query)

    def write_route(self, path, raw_query):
        from .chat_sidebar import ChatSidebar
        if ChatSidebar.is_write_path(path):
            parse_query(raw_query, frozenset())
            return lambda body: self.sidebar().mutate(path, body)
        if self._test_model_path(path):
            ws, chat = self._settings_route(path, raw_query)
            return lambda body: (200, self.test_chat_model(ws, chat, body))
        if self._settings_path(path):
            if self._standard_chat and raw_query == 'preview=1':
                ws, chat = self._settings_route(path, '')
                def preview(body):
                    if type(body) is not dict or set(body) != {'text'} or type(body['text']) is not str:
                        raise UltraChatError(400, 'invalid_chat_settings', 'Expected draft text')
                    try:
                        cc.check_raw(body['text'])
                    except UnicodeError:
                        raise UltraChatError(400, 'invalid_turn_request', 'Invalid Unicode') from None
                    return 200, self.chat_preferences(ws, chat, measure=body)
                return preview
            ws, chat = self._settings_route(path, raw_query)
            return lambda body: (200, self.chat_preferences(ws, chat, body))
        return super().write_route(path, raw_query)

    def test_chat_model(self, wa_workspace_id, chat_id, update=...):
        # STANDARD has its own route/method/metadata. Never extend its model scope
        # through inheritance or enroll existing data while reading a preference.
        if type(self) is not OrdinaryCoreChatService:
            raise UltraChatError(403, "test_model_unavailable", "TEST model selection is unavailable")
        from .test_model_selector import allowed_test_model_ids
        allowed = allowed_test_model_ids()
        if not allowed:
            raise UltraChatError(503, "test_models_unavailable", "TEST model catalog is unavailable")
        if update is not ... and (type(update) is not dict or set(update) != {"model_ref"}
                or type(update["model_ref"]) is not str or update["model_ref"] not in allowed):
            raise UltraChatError(400, "invalid_test_model", "Select an available TEST model")
        core = _core()
        root, workspace_id = self._writable_workspace(core, wa_workspace_id)

        if update is ...:
            from .turn_service import read_chat_snapshot
            with read_chat_snapshot(root, workspace_id, chat_id) as metadata:
                selected = metadata.get("test_chat_model", allowed[0])
                if type(selected) is not str or selected not in allowed:
                    raise UltraChatError(409, "test_chat_model_invalid", "Saved TEST model requires a new selection")
                return {"model_ref": selected, "persisted": "test_chat_model" in metadata}
        try:
            with core._existing_workspace_writer(root, workspace_id) as writer:
                parts, metadata = core._require_chat_for_write(writer, chat_id)
                selected = update["model_ref"]
                if metadata.get("test_chat_model") != selected:
                    core._replace_verified(writer.anchor, parts + ("metadata.json",),
                        core._json_bytes({**metadata, "test_chat_model": selected}))
                return {"model_ref": selected, "persisted": True}
        except (core.ChatNotFoundError, core.StorageWriteError, ValueError, OSError) as error:
            raise _write_error(core, error) from None

    def _limit_profile(self, metadata, limits):
        return None  # The separate TEST catalog is not a STANDARD provider contract.

    def _chat_limits(self, core, metadata, root, chat_id, measure):
        from .ordinary_chat_bridge import ORDINARY_LIMITS
        from .model_cards import ModelCardsError
        limits = _storage_limits(core, metadata)
        limits.update(source="OFFLINE", request=vars(ORDINARY_LIMITS).copy())
        if self._standard_chat:
            limits.update(history=vars(cc.history_limits()), context=vars(cc.history_limits()),
                          http_bytes=cc.transport_bytes(), question_bytes=cc.question_bytes(),
                          system_bytes=core._MAX_PROJECT_CONTEXT_READ_BYTES, standard=True)
        try:
            spec = self._limit_profile(metadata, limits)
        except (ModelCardsError, KeyError, ValueError, OSError, TypeError):
            limits.update(source="UNKNOWN", request=None)
            spec = None
        if measure:
            # Only on explicit expansion. The caller holds the same snapshot
            # guard as for the settings, never admit or send a provider Turn.
            usage = limits["usage"] = {}
            try:
                context = self._chat_context(root, chat_id, usage=usage)
                usage["messages"] = len(context) + 1
                for role in ("assistant", "user"):
                    usage[role] = max((len(item["content"].encode("utf-8"))
                                      for item in context if item["role"] == role), default=0)
                if self._standard_chat:
                    settings = cc.preferences(metadata)
                    request = limits.get("request") or {}
                    question = measure['text'] if type(measure) is dict else ""
                    if limits["source"] == "Client" and context and context[0] == {
                            "role":"system","content":core.PROJECT_CONTEXT_TEMPLATE}:
                        context = context[1:]
                    context, info = cc.select(context,question,settings,window=limits.get('window'),
                        output=request.get("max_output_tokens") or limits.get('reserve'),
                        transport=request.get("max_request_bytes") or limits.get('wire_limit'))
                    info.update(unconfirmed=usage.get('unconfirmed',0))
                    limits['projection'] = info
                    if limits['source'] == 'Client' and context and context[0]['role']=='system':
                        info['issue'] = 'unsupported_capability'
                    if spec is not None and request:
                        import ordinary_chat_service as chat
                        from ultra_budget_policy import serialize_request_body
                        messages = tuple(chat.Message(**item) for item in context)+(chat.Message("user",question),)
                        preview = chat.PreparedRequest(spec,messages,"",chat.RequestLimits(**request),"")
                        if spec.provider == "cloudru":
                            from .cloudru_transport import payload
                            wire = payload(preview)
                        else:
                            wire = {**preview.payload, "stream": True}
                        info['wire_bytes'] = len(serialize_request_body(wire))
                        if info['wire_bytes'] > request["max_request_bytes"]:
                            info.update(issue="limit_request",reason=f"{info['wire_bytes']}/{request['max_request_bytes']}")
                    return limits
                if (spec is not None and usage["messages"] <= limits["request"]["max_messages"]
                        and max(usage["assistant"], usage["user"]) <= limits["request"]["max_message_bytes"]):
                    # Measure the exact JSON envelope with an empty final question.
                    # No text leaves the server and this object is never admitted.
                    import ordinary_chat_service as chat
                    from ultra_budget_policy import serialize_request_body
                    messages = tuple(chat.Message(**item) for item in context) + (chat.Message("user", ""),)
                    request = chat.PreparedRequest(spec, messages, "", chat.RequestLimits(**limits["request"]), "")
                    if spec.provider == "cloudru":
                        from .cloudru_transport import payload
                        usage["envelope"] = len(serialize_request_body(payload(request)))
                    else:
                        usage["envelope"] = len(serialize_request_body(request.payload))
            except UltraChatError as exc:
                usage["issue"] = exc.code
                if exc.code in ("limit_context_files", "limit_context_total", "limit_context_file"):
                    try:
                        history = core.read_chat_history_bounded(root, chat_id, cache=self._history_cache, summary=True)
                        usage.update(files=history["files_read"], bytes=history["bytes_read"])
                    except core.StorageReadError:
                        pass  # The independent viewing budget can also be exceeded.
            except (core.StorageReadError, OSError, ValueError, KeyError, TypeError):
                usage["issue"] = "offline_history_invalid"
        return limits

    def chat_preferences(self, wa_workspace_id, chat_id, update=..., *, measure=False):
        defaults = cc.DEFAULTS
        valid = cc.valid_settings
        if update is not ... and not valid(update):
            raise UltraChatError(400, "invalid_chat_settings", "Use positive integer token preferences")
        core = _core()
        root, workspace_id = self._writable_workspace(core, wa_workspace_id)

        def result(metadata, settings):
            return {"settings": dict(settings), "applied_to_provider": False, "automatic_compression": False,
                    "limits": self._chat_limits(core, metadata, root, chat_id, measure)}

        if update is ...:
            from .turn_service import read_chat_snapshot
            snapshot = (self._turns_for(root, workspace_id, chat_id)._read_session if measure
                        else read_chat_snapshot)
            with snapshot(root, workspace_id, chat_id) as metadata:
                settings = metadata.get("ordinary_chat_settings", defaults)
                if not valid(settings):
                    raise UltraChatError(503, "chat_settings_damaged", "Chat preferences could not be verified")
                return result(metadata, settings)
        try:
            with core._existing_workspace_writer(root, workspace_id) as writer:
                parts, metadata = core._require_chat_for_write(writer, chat_id)
                settings = metadata.get("ordinary_chat_settings", defaults)
                if not valid(settings):
                    raise UltraChatError(503, "chat_settings_damaged", "Chat preferences could not be verified")
                if update != settings or "ordinary_chat_settings" not in metadata:
                    metadata = {**metadata, "ordinary_chat_settings": dict(update)}
                    core._replace_verified(writer.anchor, parts + ("metadata.json",),
                        _chat_metadata_bytes(core, metadata))
                    settings = update
                return result(metadata, settings)
        except (core.ChatNotFoundError, core.StorageWriteError, ValueError, OSError) as error:
            raise _write_error(core, error) from None

    def messages(self, wa_workspace_id, chat_id, before, limit):
        page = super().messages(wa_workspace_id, chat_id, before, limit)
        try:
            page["usage_summary"] = self._project_message_usage(wa_workspace_id, chat_id, page)
        except (UltraChatError, OSError, ValueError, KeyError, TypeError):
            # Optional display projection is not authority and never replaces
            # missing/corrupt accounting with a fabricated zero.
            page["usage_summary"] = {"available": False, "synthetic": True}
        return page

    def _project_message_usage(self, wa_workspace_id, chat_id, page):
        if page["history_state"] in {"unavailable", "too_large"}:
            return {"available": False, "synthetic": True}
        ids = {m["message_id"] for m in page["messages"]
               if m["role"] == "assistant" and not m.get("too_large_for_page")}
        summary = self.chat_usage(wa_workspace_id, chat_id, message_ids=ids,
                                  empty_history=page["history_state"] == "empty")
        metrics = summary.pop("message_metrics", {})
        limited = summary.pop("limited_messages", {})
        drafts = summary.pop("drafts", {})
        for item in page["messages"]:
            if item["role"] == "user" and item["message_id"] in drafts:
                item.update(drafts[item["message_id"]])
            if item["role"] == "user" and item["message_id"] in limited:
                item["diagnostic_code"] = limited[item["message_id"]]
            if item["message_id"] in metrics:
                item["metrics"] = metrics[item["message_id"]]
        return summary

    def chat_usage(self, wa_workspace_id, chat_id, *, message_ids=None, empty_history=False):
        """Read existing durable attempts once each; no ledger or stored totals."""
        from .turn_service import TURN
        core = _core()
        root, workspace_id = self._writable_workspace(core, wa_workspace_id)
        turns = self._turns_for(root, workspace_id, chat_id)
        keys = ("prompt_tokens", "completion_tokens", "reasoning_tokens", "total_tokens")
        known, missing = dict.fromkeys(keys, 0), dict.fromkeys(keys, 0)
        cached_input = dict(known=0, missing=0, full_input_known=0, full_input_missing=0)
        last, seen = None, set()
        incomplete_local_usage = False
        message_metrics = {}
        limited_messages = {}
        drafts = {}
        with turns._read_session(root, workspace_id, chat_id), core._reuse_history_payloads(self._history_cache):
            runs, _, source = _run_index(core, root)
            if source != "run_index" and not (source == "no_run_index" and empty_history):
                return {"available": False, "synthetic": True}
            entries = [(int(entry["display_id"].split("-")[-1]), run_id)
                       for run_id, entry in runs.items()
                       if entry.get("chat_id") == chat_id and TURN.fullmatch(run_id)]
            # The verified, size-bounded RUN index is the census. Read each
            # attempt in order; an arbitrary count may hide the newest usage.
            for _, run_id in sorted(entries):
                turn = turns._load(root, workspace_id, chat_id, run_id)
                records = turns._records(root, turn)
                view = turns._view(root, turn, records=records)
                if not any(r["event"] == "turn_started" for r in records):
                    continue  # READY/cancel-before-start is not a provider attempt
                if (view.get("provider") == "colibri"
                        and not any(r["event"] == "turn_bridge_dispatch" for r in records)):
                    continue  # local guard/cancel proved zero physical dispatch
                if any(r["event"] == "turn_failed" and r["payload"].get("execution") == "not_started"
                       for r in records):
                    continue  # a trusted preflight refusal proves no execution
                # Only a verified terminal may explain the exact saved user RAW.
                if (message_ids is not None and view["state"] == "FAILED"
                        and view.get("diagnostic_code") in {"provider_http_429", "provider_http_503"}):
                    limited_messages[view["user_message_id"]] = view["diagnostic_code"]
                if message_ids is not None and view.get("draft_answer") and view["state"] in ("UNKNOWN","FAILED"):
                    # Attach a locator to the verified user RAW. Do not copy
                    # draft text to history or include it in model context.
                    drafts[view["user_message_id"]] = dict(draft_turn_id=run_id,
                        recovery_status=view["recovery_status"])
                attempt = view["attempt_id"]
                if attempt in seen:
                    raise ValueError("Duplicate attempt identity")
                seen.add(attempt)
                usage = view.get("usage") or {}
                local = view.get("provider") == "colibri"
                if local and usage.get("status") != "reported":
                    incomplete_local_usage = True
                if (message_ids is not None and view["state"] == "SUCCEEDED"
                        and view["assistant_message_id"] in message_ids):
                    mode = view.get("execution_mode")
                    synthetic = (mode not in {"REAL", "COLIBRI_STANDARD", "CLOUDRU_REAL"}
                                 or mode == "COLIBRI_STANDARD" and not getattr(self, "_auto_colibri", False))
                    metric = {"usage": {key: usage.get(key) for key in (*keys, "precached_prompt_tokens")},
                              "synthetic": synthetic}
                    if mode:
                        metric["provenance"] = "TEST" if synthetic else "REAL"
                    if local:
                        telemetry = view.get("telemetry") or {}
                        ttft = telemetry.get("engine_ttft_ms")
                        elapsed_ms = telemetry.get("engine_elapsed_ms")
                        metric.update(usage=dict(usage), model=view.get("display_name") or view.get("model_id"),
                                      manager=view.get("manager_name") or view.get("manager_id"), slot=view.get("slot_id"),
                                      engine=view.get("engine"),
                                      ttft_ms=ttft if ttft is not None else view.get("ttft_ms"),
                                      decode_tokens_per_second=telemetry.get("engine_decode_tokens_per_second"))
                        if elapsed_ms is None:
                            elapsed_ms = view.get("elapsed_ms")
                        if elapsed_ms is not None:
                            metric["elapsed_seconds"] = elapsed_ms / 1000
                    started = next((r.get("timestamp") for r in records if r["event"] == "turn_started"), None)
                    ended = next((r.get("timestamp") for r in records if r["event"] == "turn_result"), None)
                    if ("elapsed_seconds" not in metric and type(started) in (int, float) and type(ended) in (int, float)
                            and 0 <= ended - started < float("inf")):
                        metric["elapsed_seconds"] = ended - started
                    message_metrics[view["assistant_message_id"]] = metric
                cached = usage.get('cached_prompt_tokens' if local else 'precached_prompt_tokens')
                if cached is None:
                    cached_input['missing'] += 1
                else:
                    cached_input['known'] += cached
                prompt=usage.get('prompt_tokens')
                basis=usage.get('prompt_basis') if local else 'excludes_cached'
                if prompt is not None and basis=='includes_cached':
                    cached_input['full_input_known'] += prompt
                elif cached is not None and prompt is not None and basis=='excludes_cached':
                    cached_input['full_input_known'] += prompt+cached
                else:
                    cached_input['full_input_missing'] += 1
                for key in keys:
                    value = usage.get(key)
                    # Existing aggregate prompt counter excludes cached input.
                    # Preserve the provider's original count and basis per Turn.
                    if key=='prompt_tokens' and local:
                        if basis=='includes_cached':
                            value=prompt-cached if prompt is not None and cached is not None else None
                        elif basis!='excludes_cached':
                            value=None
                    if value is None:
                        missing[key] += 1
                    else:
                        known[key] += value
                last = {"turn_id": run_id, "state": view["state"], "usage": usage}
        return {"available": True, "synthetic": True, "attempts": len(seen),
                "known": known, "missing": missing, "complete": missing["total_tokens"] == 0 and not incomplete_local_usage,
                "last": last, 'cached_input': cached_input,
                **({"limited_messages": limited_messages} if limited_messages else {}),
                **({"drafts": drafts} if drafts else {}),
                **({"message_metrics": message_metrics} if message_ids is not None else {})}

    def _context(self, root, workspace_id, chat_id, turns):
        # Actual projection happens in adapter.freeze under Turn's shared writer
        # lock. A context assembled here could become stale before acceptance.
        return ()

    def _fixture_turns(self, root, context=(), context_ref="offline-read:v1", response_text="TEST"):
        from .ordinary_chat_bridge import OrdinaryCoreAdapter
        from .turn_service import TurnService
        loader = None
        if context_ref.startswith("stage5:"):
            chat_id = context_ref.removeprefix("stage5:")
            if not _CHAT_ID_RE.fullmatch(chat_id):
                raise UltraChatError(400, "invalid_context_ref", "Invalid Chat context")
            loader = lambda: self._chat_context(root, chat_id)
        adapter = OrdinaryCoreAdapter(context_ref=context_ref, context_loader=loader,
            response={"choices": [{"message": {"role": "assistant", "content": response_text}}]},
            http_fixture=self._http_fixture)
        return TurnService(test_roots=[root], offline_adapter=adapter)

    def _chat_context(self, root, chat_id, *, usage=None):
        core = _core()
        # Use the existing bounded/no-follow storage reader for PROJECT CONTEXT.
        anchor, identity = core._open_workspace_bounded(root, core.DEFAULT_READ_LIMITS)
        try:
            system = core._read_file_bounded(anchor, (core.ULTRA_DIRNAME, core.PROJECT_CONTEXT_NAME),
                                             core._MAX_PROJECT_CONTEXT_READ_BYTES if self._standard_chat else 2048).decode("utf-8")
        except core.StorageReadError as error:
            if error.code == "too_large":
                raise UltraChatError(400, "limit_system", "Project context exceeds UTF-8 bytes", reason=str(core._MAX_PROJECT_CONTEXT_READ_BYTES if self._standard_chat else 2048)) from None
            if error.code != "missing":
                raise
            system = ""
        limits = cc.history_limits() if self._standard_chat else _context_read_limits()
        if usage is not None:
            usage.update(system=len(system.encode("utf-8")))
        try:
            history = core.read_chat_history_bounded(root, chat_id, limits=limits, cache=self._history_cache)
        except core.StorageReadError as error:
            if error.code != "history_too_large":
                raise
            if error.limit == "files":
                raise UltraChatError(400, "limit_context_files", "Too many context files",
                                     reason=str(limits.max_message_files)) from None
            raise UltraChatError(400, "limit_context_total", "Context files exceed byte limit",
                                 reason=str(limits.max_history_bytes)) from None
        if history["workspace_id"] != identity["workspace_id"]:
            raise UltraChatError(409, "workspace_identity_changed", "Chat workspace changed")
        if usage is not None:
            usage.update(files=history["files_read"], bytes=history["bytes_read"])
        if history["excluded"].get("too_large"):
            raise UltraChatError(400, "limit_context_file", "A context file exceeds byte limit",
                                 reason=str(limits.max_message_bytes))
        if history["excluded"]:
            raise UltraChatError(503, "offline_history_invalid", "Chat context contains unreadable records")
        context = [{"role": "system", "content": system}] if system.strip() else []
        messages = history["messages"]
        turns = self._fixture_turns(root)
        # The limits dialog already owns a verified Turn read session. A second
        # byte lock here would deadlock. On send, retain the checked session and
        # derive both durable state and projection from the very same summary.
        if messages:
            grant = (contextlib.nullcontext() if usage is not None
                     else turns._read_session(root, identity["workspace_id"], chat_id))
            with grant, core._reuse_history_payloads(self._history_cache):
                prior = len(context)
                self._verified_context(context, messages, turns, root, identity["workspace_id"], chat_id)
                if usage is not None:
                    usage["unconfirmed"] = len(messages) - (len(context)-prior)
        return context

    @staticmethod
    def _verified_context(context, messages, turns, root, workspace_id, chat_id):
        by_id = {m["message_id"]: m for m in messages}
        included = set()
        for user in messages:
            if user["role"] != "user":
                continue
            producer = user.get("producer", {})
            if producer.get("kind") not in ("offline_chat_fixture", "ordinary_chat_provider"):
                # Keep historical/manual records visible, but exclude them from
                # the LLM context. Only verified Ordinary Turns are admissible.
                # Never infer that a legacy assistant/user pair succeeded.
                continue
            stored = turns._load(root, workspace_id, chat_id, producer.get("run_id"))
            turn = turns._view(root, stored)
            if turn["user_message_id"] != user["message_id"]:
                raise ValueError("Chat user does not match its Turn")
            if stored["state"] in {"ACCEPTING", "READY", "ATTEMPTING"}:
                raise UltraChatError(409, "test_chat_busy", "Wait for the active Chat Turn")
            if turn["state"] != "SUCCEEDED":
                continue  # failed/cancelled/UNKNOWN user requests are not model context
            assistant = by_id.get(turn["assistant_message_id"])
            if not assistant or assistant["role"] != "assistant" or assistant["text"] != turn["answer"]:
                raise ValueError("Chat answer does not match its Turn")
            included.add(assistant["message_id"])
            context.extend({"role": m["role"], "content": m["text"]} for m in (user, assistant))
        if any(m["role"] == "assistant" and m["message_id"] not in included for m in messages):
            raise ValueError("Unverified assistant context")
        # prepare_request enforces the complete aggregate limits. No last-pair
        # projection or silent truncation is allowed on this bridge.


_WRITE_REFUSALS = {
    "title_changed": (409, "The chat was renamed elsewhere meanwhile"),
    "chat_id_conflict": (409, "This chat ID is already used differently"),
    "foreign_identity": (409, "The chat belongs to another Workspace"),
    "chat_damaged": (409, "The chat card is damaged"),
    "unsupported_version": (409, "The stored data has a newer format"),
    "chats_limit_reached": (409, "This Workspace has too many chats"),
    "workspace_identity_changed": (409, "The folder now holds another Ultra Workspace"),
    "missing_history": (409, "The Ultra history of this Workspace is not writable"),
    "invalid_metadata": (409, "The Ultra history of this Workspace is not writable"),
    "unsafe_storage_link": (409, "A link replaces a folder or file inside the Ultra storage"),
    "workspace_busy": (503, "The Workspace is busy with another change; try again"),
}


def _write_error(core: Any, exc: Exception) -> UltraChatError:
    if isinstance(exc, UltraChatError):
        return exc
    if isinstance(exc, core.ChatNotFoundError):
        return UltraChatError(404, "chat_not_found", "Chat is not found in this Workspace")
    if isinstance(exc, core.StorageWriteError):
        status, message = _WRITE_REFUSALS.get(exc.code, (503, "The change could not be stored"))
        return UltraChatError(status, exc.code if exc.code in _WRITE_REFUSALS else "storage_write_failed", message)
    if isinstance(exc, ValueError):
        return UltraChatError(400, "invalid_title", "The title is empty, too long or has control characters")
    if isinstance(exc, OSError):
        return UltraChatError(503, "storage_write_failed", "The change could not be stored")
    raise exc


def _chat_view(metadata: Mapping[str, Any]) -> dict[str, Any]:
    return {"chat_id": metadata["chat_id"], "status": "ok", "title": metadata["title"],
            "created_at": metadata.get("created_at")}


def _wa_id(value: str) -> str:
    if not _WA_WORKSPACE_ID_RE.fullmatch(value):
        raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid wa_workspace_id")
    return value


def _run_index(core: Any, workspace_root: str) -> tuple[dict, dict, str]:
    """Run Store v2 index (canonical or newest generation, as run_store picks it), bounded; never required."""
    candidates: list[tuple[int, bool, dict]] = []
    try:
        names = core.list_ultra_files_bounded(workspace_root, ("audit", "index_generations"),
                                              max_entries=MAX_INDEX_GENERATIONS)
    except core.StorageReadError as exc:
        if exc.code != "missing":
            return {}, {}, "run_index_unavailable"
        names = []
    sources = [(("audit", "index.json"), True)]
    generations = [name for name in names if _GENERATION_RE.fullmatch(name)]
    if generations:
        sources.append((("audit", "index_generations", max(generations)), False))
    for parts, canonical in sources:
        try:
            value = core.read_ultra_json_bounded(workspace_root, parts, max_bytes=MAX_RUN_INDEX_BYTES)
        except core.StorageReadError as exc:
            if exc.code == "missing":
                continue
            return {}, {}, "run_index_unavailable"
        # Validate the already bounded JSON in memory; do not reopen the index or acquire a writer.
        import run_store
        try:
            value = run_store._validate_index(value)
        except ValueError:
            return {}, {}, "run_index_unavailable"
        candidates.append((value["revision"], canonical, value))
    if not candidates:
        return {}, {}, "no_run_index"
    index = max(candidates, key=lambda item: (item[0], item[1]))[2]
    return index["runs"], index["tasks"], "run_index"


def _status_of(run: Any) -> str | None:
    status = run.get("run_status") if isinstance(run, dict) else None
    return status if isinstance(status, str) else None


def _classify(messages: list[dict[str, Any]], runs: Mapping, tasks: Mapping, answered) -> list[dict[str, Any]]:
    """Outcome of each message for display only (contract section 4); RAW is never rewritten."""
    result = []
    for message in messages:
        item = {key: message[key] for key in ("message_id", "role", "created_at", "text")}
        block = message.get("task_block_id")
        task = tasks.get(block) if block else None
        block_statuses = [_status_of(runs.get(run_id)) for run_id in task.get("runs", [])] if isinstance(task, dict) \
            and isinstance(task.get("runs"), list) else []
        block_statuses = [status for status in block_statuses if status]
        producer = message.get("producer") or {}
        if message["role"] == "assistant":
            own = _status_of(runs.get(producer.get("run_id"))) if producer.get("run_id") else None
            statuses = [own] if own else block_statuses
            if message["text"].startswith(LEGACY_FAILURE_PREFIX) or "FAILED" in statuses:
                item["outcome"] = "failed"
            elif statuses and all(status == "RUNNING" for status in statuses):
                item["outcome"] = "unknown"
            elif statuses:
                item["outcome"] = "completed"
            else:
                item["outcome"] = "legacy"
            if statuses:
                item["run_status"] = statuses[-1]
            if producer.get("model_display_name"):
                item["model"] = producer["model_display_name"]
        elif message["role"] == "user":
            if block and block not in answered:
                item["outcome"] = "interrupted" if block_statuses and all(
                    status == "RUNNING" for status in block_statuses) else "no_answer"
            else:
                item["outcome"] = "request"
        else:
            item["outcome"] = "service"
        result.append(item)
    return result


def _page(messages: list[dict[str, Any]], offset: int, limit: int, *, forward=False, single_max=MAX_PAGE_BYTES) -> dict[str, Any]:
    """Apply the wire cap to a verified range, preserving the requested end of that range."""
    selected: list[dict[str, Any]] = []
    used = 0
    for item in (messages if forward else reversed(messages)):
        size = len(json.dumps(item, ensure_ascii=False).encode("utf-8"))
        if size > single_max:
            placeholder = {key: item[key] for key in ("message_id", "role", "created_at", "outcome")}
            item, size = {**placeholder, "text": None, "too_large_for_page": True, "size_bytes": size}, 256
        if used + size > min(MAX_PAGE_BYTES, PAGE_TARGET_BYTES) and selected:
            break
        selected.append(item)
        used += size
    if not forward:
        selected.reverse()
    first = offset if forward else offset + len(messages) - len(selected)
    has_more = first > 0
    return {"messages": selected,
            "page": {"limit": limit, "returned": len(selected), "has_more": has_more, "offset": first,
                     "next_before": selected[0]["message_id"] if has_more and selected else None}}
