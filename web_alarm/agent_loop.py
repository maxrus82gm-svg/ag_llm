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
