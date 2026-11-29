"""First isolated agent tool boundary; no chat/provider integration or I/O at import.

Only READ tools are admitted. The existing Ultra dispatcher owns actual filesystem
operations. A future server adapter must supply a trusted, current run grant and
bind a session to its existing Turn/Run. Do not instantiate from browser input.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import PurePosixPath, PureWindowsPath
from threading import Lock
from typing import Callable, Protocol

READ_TOOLS = frozenset({"list_dir", "read_file", "find_text", "read_file_range"})
MAX_CALLS = 64
MAX_RESULT_BYTES = 128 * 1024
MAX_ARGUMENT_BYTES = 16 * 1024
_KEYS = {
    "list_dir": {"path"}, "read_file": {"path"},
    "find_text": {"path", "text"},
    "read_file_range": {"path", "start_line", "end_line"},
}


class AgentToolDenied(ValueError):
    """Bounded diagnostic, not raw filesystem/provider exception content."""


class LegacyToolbox(Protocol):
    def _validate_workspace_root(self, workspace_root: str): ...
    def _normalize_permissions(self, permissions: dict): ...
    def _prepare_policy_for_workspace(self, root, policy: dict): ...
    def _functions_for_policy(self, policy: dict, allowed_capabilities: set[str]): ...
    def _execute_agent_function(self, root, function_call: dict, policy: dict,
                                backup_session): ...


def _relative_path(value: object) -> str:
    if type(value) is not str or not value.strip() or "\x00" in value:
        raise AgentToolDenied("invalid_path")
    normalized = value.replace("\\", "/")
    w = PureWindowsPath(value)
    p = PurePosixPath(normalized)
    if w.drive or w.anchor or p.is_absolute() or ":" in normalized or ".." in p.parts:
        raise AgentToolDenied("invalid_path")
    # Protect service namespaces; legacy dispatcher also checks resolved paths.
    if any(part.rstrip(" .").casefold() in {".ultra", ".git"} for part in p.parts):
        raise AgentToolDenied("protected_path")
    if any(part != part.rstrip(" .") or any(ord(c) < 32 for c in part) for part in p.parts):
        raise AgentToolDenied("invalid_path")
    return p.as_posix()


def _validate_arguments(name: str, arguments: object) -> dict:
    if type(arguments) is not dict or set(arguments) != _KEYS[name]:
        raise AgentToolDenied("invalid_arguments")
    result = dict(arguments)
    result["path"] = _relative_path(result["path"])
    if name == "find_text" and (type(result["text"]) is not str or not result["text"]):
        raise AgentToolDenied("invalid_arguments")
    if name == "read_file_range":
        a, b = result["start_line"], result["end_line"]
        if type(a) is not int or type(b) is not int or not 1 <= a <= b:
            raise AgentToolDenied("invalid_arguments")
    try:
        size = len(json.dumps(result, ensure_ascii=False, allow_nan=False).encode("utf-8"))
    except (TypeError, ValueError, UnicodeError):
        raise AgentToolDenied("invalid_arguments") from None
    if size > MAX_ARGUMENT_BYTES:
        raise AgentToolDenied("arguments_too_large")
    return result


@dataclass(frozen=True)
class ReadGrant:
    """Trusted server snapshot; issuance, persistence and expiry belong upstream."""
    run_id: str
    workspace_id: str
    workspace_root: str
    read_scope: str
    max_calls: int = 12

    def __post_init__(self):
        for value in (self.run_id, self.workspace_id, self.workspace_root):
            if type(value) is not str or not value.strip():
                raise AgentToolDenied("invalid_grant")
        if type(self.max_calls) is not int or not 1 <= self.max_calls <= MAX_CALLS:
            raise AgentToolDenied("invalid_grant")
        object.__setattr__(self, "read_scope", _relative_path(self.read_scope))


class ReadOnlyToolSession:
    """Single in-process run, explicit dispatcher, no network/model requests.

    authorize must be a server-owned current-state check, never supplied by an
    LLM or browser. The lock serializes this session only; durable cross-process
    replay protection, TOCTOU and atomic revocation require integration gates.
    """

    def __init__(self, grant: ReadGrant, toolbox: LegacyToolbox,
                 authorize: Callable[[ReadGrant], bool]):
        if type(grant) is not ReadGrant or not callable(authorize):
            raise AgentToolDenied("invalid_grant")
        self._grant, self._toolbox, self._authorize = grant, toolbox, authorize
        self._lock = Lock()
        self._seen: set[str] = set()
        self._events: list[dict] = []
        self._closed = False
        self._loop_claimed = False
        self._check_grant()
        self._root = toolbox._validate_workspace_root(grant.workspace_root)
        self._policy = toolbox._prepare_policy_for_workspace(self._root,
            toolbox._normalize_permissions({
                "allow_read": True, "allow_write": False, "allow_delete": False,
                "allow_verify": False, "read_scope": grant.read_scope,
                "write_scope": ".", "delete_scope": ".", "auto_backup": True,
                "tool_limit": grant.max_calls,
            }))
        if (self._policy.get("allow_read") is not True or
                any(self._policy.get(k) is not False for k in
                    ("allow_write", "allow_delete", "allow_verify"))):
            raise AgentToolDenied("unsafe_policy")
        schemas = toolbox._functions_for_policy(self._policy, {"READ"})
        if not isinstance(schemas, list) or any(type(s) is not dict for s in schemas):
            raise AgentToolDenied("invalid_catalog")
        names = [s.get("name") for s in schemas]
        if len(names) != len(READ_TOOLS) or any(type(n) is not str for n in names) or set(names) != READ_TOOLS:
            raise AgentToolDenied("invalid_catalog")
        self._schemas = deepcopy(schemas)

    def _check_grant(self):
        try:
            allowed = self._authorize(self._grant) is True
        except Exception:
            allowed = False
        if not allowed:
            raise AgentToolDenied("grant_denied")

    def claim_for_loop(self) -> None:
        """Reserve a fresh session for exactly one loop in this process."""
        with self._lock:
            if self._closed:
                raise AgentToolDenied("session_closed")
            if self._loop_claimed:
                raise AgentToolDenied("session_already_claimed")
            if self._events:
                raise AgentToolDenied("session_not_fresh")
            self._check_grant()
            self._loop_claimed = True

    def assert_active(self) -> None:
        """Recheck trusted authority even when the tool budget is exhausted."""
        with self._lock:
            if self._closed:
                raise AgentToolDenied("session_closed")
            self._check_grant()

    def schemas(self) -> list[dict]:
        with self._lock:
            if self._closed or len(self._events) >= self._grant.max_calls:
                return []
            self._check_grant()
            return deepcopy(self._schemas)

    def close(self):
        with self._lock:
            self._closed = True

    def events(self) -> list[dict]:
        with self._lock:
            return deepcopy(self._events)

    def dispatch(self, call_id: str, name: str, arguments: dict) -> dict:
        """At most one attempt per id for this in-memory session; no auto retry."""
        with self._lock:
            if self._closed:
                raise AgentToolDenied("session_closed")
            if len(self._events) >= self._grant.max_calls:
                raise AgentToolDenied("tool_budget_exhausted")
            # Invalid and refused attempts consume budget; never record raw args.
            event = {"sequence": len(self._events) + 1,
                     "name": name if type(name) is str and name in READ_TOOLS else None,
                     "status": "DENIED"}
            self._events.append(event)
            if type(call_id) is not str or not 1 <= len(call_id) <= 128:
                raise AgentToolDenied("invalid_call_id")
            if call_id in self._seen:
                raise AgentToolDenied("duplicate_call_id")
            self._seen.add(call_id)
            self.current_call_id = call_id
            if type(name) is not str or name not in READ_TOOLS:
                raise AgentToolDenied("tool_denied")
            args = _validate_arguments(name, arguments)
            scope = PurePosixPath(self._grant.read_scope)
            if not PurePosixPath(args["path"]).is_relative_to(scope):
                raise AgentToolDenied("outside_read_scope")
            # Check again at dispatch; permissions are never inferred from schema visibility.
            self._check_grant()
            try:
                result = self._toolbox._execute_agent_function(self._root,
                    {"name": name, "arguments": args}, deepcopy(self._policy), None)
                if type(result) is not dict:
                    raise AgentToolDenied("invalid_result")
                raw = json.dumps(result, ensure_ascii=False, allow_nan=False).encode("utf-8")
                if len(raw) > MAX_RESULT_BYTES:
                    raise AgentToolDenied("result_too_large")
                clean = json.loads(raw)
            except AgentToolDenied:
                event["status"] = "ERROR"
                raise
            except (PermissionError, FileNotFoundError, NotADirectoryError, ValueError):
                event["status"] = "REFUSED"
                raise AgentToolDenied("backend_refused") from None
            except Exception:
                event["status"] = "ERROR"
                raise AgentToolDenied("backend_error") from None
            event["status"] = "RESULT"
            return clean
