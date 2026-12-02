"""A1d: isolated OpenAI-compatible non-streaming tool-call codec.

The trusted server selects model/capability and supplies a transport callback.
No provider discovery, HTTP, persistence, automatic retry or ordinary chat changes.
Only the four existing READ schemas can be exposed. The runtime owns authorization.
"""
from copy import deepcopy
import json
import re

from .agent_tool_runtime import MAX_ARGUMENT_BYTES, MAX_RESULT_BYTES
from .agent_loop import MAX_TEXT_BYTES, MAX_MODEL_STEPS

_MAX_RESPONSE_BYTES = 512 * 1024
_MAX_REQUEST_BYTES = 10 * 1024 * 1024
_ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
_FIELDS = {
    "list_dir": {"path": "string"},
    "read_file": {"path": "string"},
    "find_text": {"path": "string", "text": "string"},
    "read_file_range": {"path": "string", "start_line": "integer", "end_line": "integer"},
}


class ProtocolRejected(ValueError):
    """Fixed diagnostic; never contains raw provider or file data."""


def _require(condition):
    if not condition:
        raise ProtocolRejected("invalid_agent_protocol")


def _json(value, limit):
    try:
        size = 0
        chunks = []
        for chunk in json.JSONEncoder(ensure_ascii=False, allow_nan=False,
                                      separators=(",", ":")).iterencode(value):
            size += len(chunk.encode("utf-8"))
            _require(size <= limit)
            chunks.append(chunk)
        return "".join(chunks)
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise ProtocolRejected("invalid_agent_protocol") from None


def _text(value, limit=MAX_TEXT_BYTES):
    _require(type(value) is str and 0 < len(value) <= limit and bool(value.strip()))
    try:
        _require(len(value.encode("utf-8")) <= limit)
    except UnicodeError:
        raise ProtocolRejected("invalid_agent_protocol") from None
    return value


def _unique_pairs(pairs):
    result = {}
    for k, v in pairs:
        _require(k not in result)
        result[k] = v
    return result


def _invalid_constant(_):
    raise ProtocolRejected("invalid_agent_protocol")


def _arguments(raw, name):
    _require(type(raw) is str and len(raw) <= MAX_ARGUMENT_BYTES)
    _text(raw, MAX_ARGUMENT_BYTES)
    try:
        obj = json.loads(raw, object_pairs_hook=_unique_pairs,
                         parse_constant=_invalid_constant)
    except (ValueError, RecursionError):
        raise ProtocolRejected("invalid_agent_protocol") from None
    _validate_args(obj, name)
    return obj


def _validate_args(obj, name):
    _require(type(name) is str and name in _FIELDS)
    _require(type(obj) is dict and set(obj) == set(_FIELDS[name]))
    for k, kind in _FIELDS[name].items():
        if kind == "string":
            _text(obj[k], MAX_ARGUMENT_BYTES)
        else:
            _require(type(obj[k]) is int)
    _json(obj, MAX_ARGUMENT_BYTES)


def _call_id(value):
    _require(type(value) is str and _ID.fullmatch(value) is not None)
    return value


def encode_tools(schemas):
    _require(type(schemas) is list and len(schemas) <= len(_FIELDS))
    result, seen = [], set()
    for entry in schemas:
        _require(type(entry) is dict)
        name = entry.get("name")
        _require(type(name) is str and name in _FIELDS and name not in seen)
        seen.add(name)
        params = entry.get("parameters")
        _require(type(params) is dict and params.get("type") == "object")
        props, required = params.get("properties"), params.get("required")
        _require(type(props) is dict and set(props) == set(_FIELDS[name]))
        _require(type(required) is list and all(type(k) is str for k in required)
                 and len(required) == len(props) and set(required) == set(props))
        clean_props = {}
        for k, kind in _FIELDS[name].items():
            prop = props[k]
            _require(type(prop) is dict and prop.get("type") == kind)
            clean_props[k] = {"type": kind}
            if "description" in prop:
                clean_props[k]["description"] = _text(prop["description"], 8192)
        spec = {"name": name, "parameters": {"type": "object",
                "properties": clean_props, "required": list(required),
                "additionalProperties": False}}
        if "description" in entry:
            spec["description"] = _text(entry["description"], 8192)
        result.append({"type": "function", "function": spec})
    return result


def encode_messages(messages):
    _require(type(messages) is list and 1 <= len(messages) <= 2 * MAX_MODEL_STEPS - 1
             and len(messages) % 2 == 1)
    user = messages[0]
    _require(type(user) is dict and set(user) == {"role", "content"}
             and user["role"] == "user")
    wire = [{"role": "user", "content": _text(user["content"])}]
    seen = set()
    for i in range(1, len(messages), 2):
        a, t = messages[i:i+2]
        _require(type(a) is dict and set(a) == {"role", "tool_call"}
                 and a["role"] == "assistant")
        call = a["tool_call"]
        _require(type(call) is dict and set(call) == {"kind", "call_id", "name", "arguments"}
                 and call["kind"] == "tool_call")
        cid, name = _call_id(call["call_id"]), call["name"]
        _require(cid not in seen)
        seen.add(cid)
        _validate_args(call["arguments"], name)
        _require(type(t) is dict and set(t) == {"role", "call_id", "result"}
                 and t["role"] == "tool" and t["call_id"] == cid and type(t["result"]) is dict)
        wire.append({"role": "assistant", "content": None, "tool_calls": [{
            "id": cid, "type": "function", "function": {
                "name": name, "arguments": _json(call["arguments"], MAX_ARGUMENT_BYTES)}}]})
        wire.append({"role": "tool", "tool_call_id": cid,
                     "content": _json(t["result"], MAX_RESULT_BYTES)})
    return wire, seen


def decode_response(response, model, exposed_names, seen_ids):
    _require(type(response) is dict and "error" not in response)
    _json(response, _MAX_RESPONSE_BYTES)
    _require(response.get("model") == model)
    choices = response.get("choices")
    _require(type(choices) is list and len(choices) == 1 and type(choices[0]) is dict)
    choice = choices[0]
    msg = choice.get("message")
    _require(type(msg) is dict and msg.get("role") == "assistant"
             and "function_call" not in msg and not msg.get("refusal"))
    finish = choice.get("finish_reason")
    if finish in ("stop", "eos"):
        _require("tool_calls" not in msg or msg["tool_calls"] is None)
        return {"kind": "final", "text": _text(msg.get("content"))}
    _require(finish == "tool_calls" and msg.get("content") in (None, ""))
    calls = msg.get("tool_calls")
    _require(type(calls) is list and len(calls) == 1 and type(calls[0]) is dict)
    call = calls[0]
    _require(set(call) == {"id", "type", "function"} and call["type"] == "function")
    cid = _call_id(call["id"])
    _require(cid not in seen_ids)
    f = call["function"]
    _require(type(f) is dict and set(f) == {"name", "arguments"})
    name = f["name"]
    _require(type(name) is str and name in exposed_names)
    return {"kind": "tool_call", "call_id": cid, "name": name,
            "arguments": _arguments(f["arguments"], name)}


class OpenAIReadStep:
    """Adapter implementing AgentLoop's synchronous model_step callback.

    supports_tools=True is a trusted server attestation, not model self-report.
    Only complete, decoded JSON is accepted. Transport failure propagates so the
    loop reports UNKNOWN; protocol rejection returns an invalid reply (no dispatch).
    """
    def __init__(self, *, model, supports_tools, transport, context=()):
        self._model = _text(model, 256)
        _require(supports_tools is True and callable(transport))
        self._transport = transport
        _require(type(context) in (tuple, list) and len(context) <= 128)
        self._context = []
        for msg in context:
            _require(type(msg) is dict and set(msg) == {"role", "content"}
                     and msg["role"] in ("system", "user", "assistant"))
            self._context.append({"role":msg["role"], "content":_text(msg["content"])})

    def __call__(self, messages, schemas):
        try:
            tools = encode_tools(schemas)
            wire, seen = encode_messages(messages)
            payload = {"model": self._model, "messages": deepcopy(self._context)+wire, "stream": False}
            if tools:
                payload["tools"] = tools
                payload["tool_choice"] = "auto"
            _json(payload, _MAX_REQUEST_BYTES)
        except ProtocolRejected:
            return {}
        # Deliberately outside parser exception handler; no retry/fallback.
        response = self._transport(deepcopy(payload))
        try:
            return decode_response(response, self._model,
                                   {x["function"]["name"] for x in tools}, seen)
        except ProtocolRejected:
            return {}
