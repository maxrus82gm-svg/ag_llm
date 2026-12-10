"""A1b: bounded, provider-neutral, in-memory READ_ONLY agent loop.

Trusted server code owns both the session and the model/cancellation callbacks.
The adapter must normalize provider replies to the exact two shapes below.
No provider client, filesystem implementation, persistence or network here.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import re
from threading import Lock
from typing import Callable

from .agent_tool_runtime import AgentToolDenied, ReadOnlyToolSession, MAX_CALLS

MAX_MODEL_STEPS = MAX_CALLS + 1
MAX_TEXT_BYTES = 128 * 1024
_CALL_ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
_DENIALS = frozenset({"invalid_call_id", "duplicate_call_id", "tool_denied",
    "invalid_arguments", "invalid_path", "protected_path", "arguments_too_large",
    "outside_read_scope", "grant_denied", "session_closed", "backend_refused",
    "session_already_claimed", "session_not_fresh"})


@dataclass(frozen=True)
class LoopResult:
    status: str
    reason: str
    model_steps: int
    tool_attempts: int
    text: str | None = None


class _Stop(Exception):
    def __init__(self, status: str, reason: str):
        self.status, self.reason = status, reason


def _valid_text(value: object) -> bool:
    if type(value) is not str or not value.strip() or len(value) > MAX_TEXT_BYTES:
        return False
    try:
        return len(value.encode("utf-8")) <= MAX_TEXT_BYTES
    except UnicodeError:
        return False


def _check_reply(reply: object) -> dict:
    if type(reply) is not dict:
        raise _Stop("INVALID_RESPONSE", "invalid_reply")
    kind = reply.get("kind")
    if type(kind) is str and kind == "final" and set(reply) == {"kind", "text"}:
        if _valid_text(reply["text"]):
            return reply
    if type(kind) is str and kind == "tool_call" and set(reply) == {
            "kind", "call_id", "name", "arguments"}:
        cid, name, args = reply["call_id"], reply["name"], reply["arguments"]
        if (type(cid) is str and _CALL_ID.fullmatch(cid) and
                type(name) is str and 1 <= len(name) <= 128 and type(args) is dict):
            return reply
    raise _Stop("INVALID_RESPONSE", "invalid_reply")


class AgentLoop:
    """One invocation; ownership of a fresh session transfers to this loop.

    Model callback(messages, schemas) returns either
      {"kind":"final", "text": str} or
      {"kind":"tool_call", "call_id": str, "name": str, "arguments": dict}.
    Only one call per reply in A1b. No automatic retry. Cancellation is
    cooperative between synchronous callbacks, not interruption of blocked I/O.
    Transcript is transient and never emitted as diagnostic evidence by this layer.
    """

    def __init__(self, session: ReadOnlyToolSession,
                 model_step: Callable[[list[dict], list[dict]], dict],
                 cancelled: Callable[[], bool], *, max_model_steps: int = 8):
        if type(session) is not ReadOnlyToolSession or not callable(model_step) or not callable(cancelled):
            raise ValueError("invalid_loop_configuration")
        if type(max_model_steps) is not int or not 1 <= max_model_steps <= MAX_MODEL_STEPS:
            raise ValueError("invalid_model_budget")
        self._session, self._model_step, self._cancelled = session, model_step, cancelled
        self._max_model_steps = max_model_steps
        self._start_lock = Lock()
        self._started = False

    def _checkpoint(self):
        try:
            cancelled = self._cancelled()
        except Exception:
            raise _Stop("UNKNOWN", "cancellation_check_error") from None
        if type(cancelled) is not bool:
            raise _Stop("UNKNOWN", "cancellation_check_error")
        if cancelled:
            raise _Stop("CANCELLED", "cancel_requested")
        # Unlike schemas(), active check also runs at exhausted tool budget.
        self._session.assert_active()

    def run(self, prompt: str) -> LoopResult:
        with self._start_lock:
            if self._started:
                return LoopResult("DENIED", "loop_already_started", 0, 0)
            self._started = True
        steps = attempts = 0
        claimed = False
        try:
            if not _valid_text(prompt):
                raise _Stop("INVALID_REQUEST", "invalid_prompt")
            # Atomic in-process claim prevents two loops sharing one session.
            self._session.claim_for_loop()
            claimed = True
            messages = [{"role": "user", "content": prompt}]
            while steps < self._max_model_steps:
                self._checkpoint()
                schemas = self._session.schemas()
                self._checkpoint()
                steps += 1
                try:
                    reply = self._model_step(deepcopy(messages), schemas)
                except Exception:
                    raise _Stop("UNKNOWN", "model_step_error") from None
                self._checkpoint()
                reply = _check_reply(reply)
                if reply["kind"] == "final":
                    return LoopResult("COMPLETED", "final_reply", steps, attempts, reply["text"])
                # No tool execution when there is no remaining model round to consume it.
                if steps >= self._max_model_steps:
                    raise _Stop("LIMIT", "model_step_budget_exhausted")
                self._checkpoint()
                attempts += 1
                result = self._session.dispatch(reply["call_id"], reply["name"], reply["arguments"])
                self._checkpoint()
                messages.extend([
                    {"role": "assistant", "tool_call": deepcopy(reply)},
                    {"role": "tool", "call_id": reply["call_id"], "result": result},
                ])
            raise _Stop("LIMIT", "model_step_budget_exhausted")
        except _Stop as exc:
            return LoopResult(exc.status, exc.reason, steps, attempts)
        except AgentToolDenied as exc:
            reason = str(exc)
            if reason in _DENIALS:
                return LoopResult("DENIED", reason, steps, attempts)
            if reason == "tool_budget_exhausted":
                return LoopResult("LIMIT", reason, steps, attempts)
            # A backend could have run but not returned a usable result.
            return LoopResult("UNKNOWN", "tool_result_unavailable", steps, attempts)
        except Exception:
            return LoopResult("UNKNOWN", "loop_error", steps, attempts)
        finally:
            if claimed:
                self._session.close()


# AG-0006 integration authority. Deliberately restricted to disposable OFFLINE
# application roots; a browser mode selection never mints file permission.
class OfflineAgentBinding:
    def __init__(self, registry, base, *, model, transport, legacy, supports_tools):
        from pathlib import Path
        import tempfile
        from .agent_provider_codec import OpenAIReadStep
        self.base = Path(base).resolve(strict=True)
        if (Path(tempfile.gettempdir()).resolve() not in self.base.parents
                or registry.storage_root != self.base / "registry"):
            raise ValueError("isolated_agent_workspace_required")
        OpenAIReadStep(model=model, transport=transport, supports_tools=supports_tools)
        self.registry, self.model, self.transport, self.legacy = registry, model, transport, legacy
        self._lock = Lock()
        self._grants = {}

    def issue(self, root, workspace_id, chat_id, *, read_scope, ttl=300):
        import time
        from pathlib import Path
        from uuid import uuid4
        from .agent_tool_runtime import ReadGrant
        from .agent_legacy_read import LegacyReadAdapter
        root = Path(root).absolute()
        record = self.registry.find_by_root(root)
        if (record is None or root.parent != self.base / "projects"
                or type(ttl) is not int or not 0 < ttl <= 600):
            raise ValueError("isolated_agent_workspace_required")
        from .ultra_chat import _core
        with _core()._existing_workspace_writer(root, workspace_id) as writer:
            _core()._require_chat_for_write(writer, chat_id)
        grant = ReadGrant("preflight", workspace_id, str(root), read_scope)
        adapter = LegacyReadAdapter(self.legacy)
        adapter._validate_workspace_root(str(root))
        fingerprint = self._fingerprint(root, grant.read_scope)
        with self._lock:
            self._grants[(str(root), workspace_id, chat_id)] = dict(
                revision=uuid4().hex, scope=grant.read_scope, expires=time.monotonic()+ttl,
                fingerprint=fingerprint)

    def revoke(self, root, workspace_id, chat_id):
        with self._lock:
            self._grants.pop((str(root), workspace_id, chat_id), None)

    @staticmethod
    def _fingerprint(root, scope):
        import hashlib
        from pathlib import Path
        from .agent_legacy_read import _walk, _inspect
        path = _walk(Path(root), scope)
        rows = []
        # Bounded immutable fixture proof; no following links during enumeration.
        pending = [path]
        inspected = 0
        while pending:
            item = pending.pop()
            _walk(Path(root), item.relative_to(root))
            inspected += 1
            if inspected > 500: raise PermissionError("fixture limit")
            info = _inspect(item)
            if info.st_nlink != 1 and not item.is_dir():
                raise PermissionError("linked file")
            if item.is_dir():
                pending.extend(item.iterdir())
            else:
                rows.append((str(item.relative_to(root)), info.st_dev, info.st_ino,
                             info.st_size, info.st_mtime_ns, hashlib.sha256(item.read_bytes()).hexdigest()))
            if len(rows)+len(pending) > 500 or sum(r[3] for r in rows) > 2*1024*1024:
                raise PermissionError("fixture limit")
        return hashlib.sha256(repr(sorted(rows)).encode()).hexdigest()

    def check(self, root, workspace_id, chat_id, revision=None):
        import time
        from pathlib import Path
        from .ultra_chat import _core
        try:
            with self._lock:
                value = dict(self._grants[(str(root), workspace_id, chat_id)])
            record = self.registry.find_by_root(root)
            if (record is None or Path(record.workspace_root) != Path(root)
                    or _core().read_workspace_identity_bounded(root).get("workspace_id") != workspace_id
                    or time.monotonic() >= value["expires"]
                    or revision is not None and revision != value["revision"]
                    or self._fingerprint(root, value["scope"]) != value["fingerprint"]):
                raise ValueError()
            return value
        except Exception:
            from .ultra_chat import UltraChatError
            raise UltraChatError(403, "agent_permission_required", "Current scoped READ permission required") from None


class AgentTurnSupport:
    """Glue to the existing Turn journal/RAW/Run; no second scheduler or store."""
    def _agent_verify(self, root, summary, turn):
        import run_store as runs
        refs, snap = turn.get("references", {}), turn.get("prepared", {})
        if (refs.get("config_ref") != "agent-read-offline:v1"
                or refs.get("context_ref") != "agent:"+turn["chat_id"]
                or set(snap) != {"model", "scope", "revision", "context"}
                or snap["model"] != refs.get("model_ref")
                or type(snap["context"]) is not list
                or turn.get("binding_sha256") != self._binding(turn)):
            raise ValueError("Invalid agent binding")
        entry = runs.get_run_index_entry(root, turn["run_id"])
        if (not entry or any(summary.get(k) != turn[k] or entry.get(k) != turn[k]
                              for k in ("run_id", "chat_id", "task_block_id"))
                or summary.get("run_status") != self._run_status(turn["state"])):
            raise ValueError("Invalid agent Run identity")

    def _agent_view(self, root, turn, records):
        from .turn_service import _digest
        from .agent_tool_runtime import READ_TOOLS
        import context_storage as core
        if turn["state"] != "ACCEPTING":
            user = self._raw(root, turn, "user")
            if _digest(dict(idempotency_key=turn["idempotency_key"],
                            text=user["original_text"], **turn["references"])) != turn["request_sha256"]:
                raise ValueError("Invalid agent RAW")
        started = terminal = None
        tools, seen, current = [], set(), None
        for record in records:
            event, payload = record["event"], record["payload"]
            if type(payload) is not dict:
                raise ValueError("Invalid agent event")
            if event == "turn_started":
                if started or payload != self._started(turn):
                    raise ValueError("Invalid agent start")
                started = payload
            elif event in ("agent_tool_started", "agent_tool_result"):
                if not started or terminal or payload.get("attempt_id") != turn["attempt_id"]:
                    raise ValueError("Invalid agent correlation")
                cid = payload.get("call_id")
                if type(cid) is not str or not _CALL_ID.fullmatch(cid):
                    raise ValueError("Invalid agent call ID")
                expected = {"attempt_id", "call_id", "name"}
                if event == "agent_tool_result": expected |= {"status", "result"}
                if set(payload) != expected:
                    raise ValueError("Invalid agent event fields")
                if event == "agent_tool_started":
                    if current or cid in seen or payload.get("name") not in READ_TOOLS:
                        raise ValueError("Invalid agent call")
                    current = dict(payload); seen.add(cid)
                    tools.append({"call_id": cid, "name": payload["name"], "status": "RUNNING"})
                else:
                    if (not current or cid != current["call_id"] or payload.get("name") != current["name"]
                            or payload.get("status") not in ("RESULT", "REFUSED")):
                        raise ValueError("Invalid agent result")
                    tools[-1].update(status=payload["status"], result=payload.get("result"))
                    current = None
            elif event == "agent_terminal":
                if not started or terminal or payload.get("attempt_id") != turn["attempt_id"]:
                    raise ValueError("Invalid agent terminal")
                if set(payload) != {"attempt_id", "state", "reason", "answer"}:
                    raise ValueError("Invalid agent terminal fields")
                terminal = payload
            elif event == "turn_cancel_requested":
                if payload != self._started(turn) or not turn["cancel_requested"]:
                    raise ValueError("Invalid agent cancellation")
            else:
                raise ValueError("Unexpected agent event")
        state = turn["state"]
        answer = None
        if terminal:
            if terminal["state"] not in ("SUCCEEDED", "FAILED", "CANCELLED", "UNKNOWN"):
                raise ValueError("Invalid agent outcome")
            if state not in ("ATTEMPTING", "UNKNOWN", terminal["state"]):
                raise ValueError("Invalid agent projection")
            if terminal["state"] == "SUCCEEDED":
                answer = terminal["answer"]
                if type(answer) is not str or not answer.strip() or current or turn["cancel_requested"]:
                    raise ValueError("Invalid agent success")
        if state in ("READY", "ACCEPTING") and records:
            raise ValueError("Unstarted agent has events")
        if state in ("FAILED", "SUCCEEDED") and not terminal:
            raise ValueError("Terminal agent lacks durable evidence")
        if state == "ATTEMPTING" and not started:
            raise ValueError("Attempting agent lacks start")
        try:
            assistant = self._raw(root, turn, "assistant")
        except core.StorageReadError as exc:
            if exc.code != "missing": raise
            assistant = None
        if assistant is not None and (not terminal or terminal["state"] != "SUCCEEDED"
                                     or assistant["original_text"] != answer):
            raise ValueError("Agent assistant lacks matching result")
        if state == "SUCCEEDED" and (not terminal or terminal["state"] != state
                or self._raw(root, turn, "assistant")["original_text"] != answer):
            raise ValueError("Unproven agent success")
        if state == "ATTEMPTING" and not self._is_active(root, turn):
            state = "UNKNOWN"
        return {**{k:turn[k] for k in ("turn_id", "run_id", "attempt_id", "user_message_id",
                    "assistant_message_id", "idempotency_key")},
                "state":state, "cancel_requested":turn["cancel_requested"],
                "references":dict(turn["references"]), "answer":answer if state=="SUCCEEDED" else None,
                "mode":"ORDINARY", "execution_mode":"AGENT_READ_OFFLINE", "tools":tools,
                "diagnostic_code": terminal["reason"] if terminal else None, "usage":None}

    def _settle_agent(self, root, turn):
        records = self._records(root, turn)
        view = self._agent_view(root, turn, records)
        terminal = next((r["payload"] for r in records if r["event"] == "agent_terminal"), None)
        if terminal and not turn["cancel_requested"]:
            if terminal["state"] == "SUCCEEDED":
                self._commit(root, turn, "assistant", terminal["answer"])
            turn["state"] = terminal["state"]; self._save(root, turn)
        return self._agent_view(root, turn, records)

    def _execute_agent(self, root, workspace_id, chat_id, turn_id):
        from .agent_tool_runtime import ReadGrant, ReadOnlyToolSession
        from .agent_legacy_read import LegacyReadAdapter
        from .agent_provider_codec import OpenAIReadStep
        binding = self._agent_binding
        with self._session(root, workspace_id, chat_id):
            turn = self._load(root, workspace_id, chat_id, turn_id)
            prompt = self._raw(root, turn, "user")["original_text"]
        def cancelled():
            with self._session(root, workspace_id, chat_id):
                return self._load(root, workspace_id, chat_id, turn_id)["cancel_requested"]
        def authorize(grant):
            if cancelled(): return False
            binding.check(root, workspace_id, chat_id, turn["prepared"]["revision"])
            return grant.run_id == turn_id and grant.workspace_id == workspace_id
        owner = self
        class ObservedLegacy(LegacyReadAdapter):
            def _execute_agent_function(self, rt, call, policy, backup):
                # Correlation is set by ReadOnlyToolSession after argument/scope checks.
                cid = session.current_call_id
                base = {"attempt_id":turn["attempt_id"], "call_id":cid, "name":call["name"]}
                with owner._session(root, workspace_id, chat_id):
                    owner._event(root, turn, "agent_tool_started", base)
                try:
                    if not authorize(grant): raise PermissionError("revoked")
                    result = super()._execute_agent_function(rt, call, policy, backup)
                    if not authorize(grant): raise PermissionError("revoked")
                except Exception:
                    with owner._session(root, workspace_id, chat_id):
                        owner._event(root, turn, "agent_tool_result", {**base, "status":"REFUSED", "result":None})
                    raise
                with owner._session(root, workspace_id, chat_id):
                    owner._event(root, turn, "agent_tool_result", {**base, "status":"RESULT", "result":result})
                return result
        try:
            grant = ReadGrant(turn_id, workspace_id, str(root), turn["prepared"]["scope"])
            session = ReadOnlyToolSession(grant, ObservedLegacy(binding.legacy), authorize)
            step = OpenAIReadStep(model=binding.model, supports_tools=True,
                transport=binding.transport, context=turn["prepared"]["context"])
            result = AgentLoop(session, step, cancelled).run(prompt)
            state = {"COMPLETED":"SUCCEEDED", "CANCELLED":"CANCELLED", "UNKNOWN":"UNKNOWN"}.get(result.status,"FAILED")
            reason, answer = result.reason, result.text
        except Exception:
            state, reason, answer = "UNKNOWN", "agent_execution_unverified", None
        with self._session(root, workspace_id, chat_id, publish=state == "SUCCEEDED"):
            current = self._load(root, workspace_id, chat_id, turn_id)
            if current["cancel_requested"]:
                state, reason, answer = "CANCELLED", "cancel_requested", None
            self._event(root, current, "agent_terminal", {"attempt_id":current["attempt_id"],
                "state":state,"reason":reason,"answer":answer})
            if state == "SUCCEEDED": self._commit(root, current, "assistant", answer)
            current["state"] = state; self._save(root, current)
            return self._view(root, current)
