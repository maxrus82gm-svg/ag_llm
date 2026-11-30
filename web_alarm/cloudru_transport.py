"""Cloud.ru OpenAI-compatible wire adapter for the explicitly isolated fixture.

This module owns protocol framing, never provider discovery URLs or network I/O.
An approved real exchange and Cloud.ru budget authority would be separate inputs.
"""
import asyncio
from dataclasses import dataclass, field, replace
import hashlib
import json

import ordinary_chat_service as chat
from model_registry import CLOUDRU_BASE_URL as BASE_URL, CLOUDRU_MODEL_ID as MODEL_ID, CLOUDRU_WIRE_ID as WIRE_MODEL
from provider_accounting import canonical_json_text

MODEL = chat.ModelSpec(MODEL_ID, "GigaChat 4 Ultra", "cloudru", WIRE_MODEL)
MODE = "CLOUDRU_OFFLINE"


@dataclass(frozen=True)
class WireRequest:
    method: str
    url: str
    headers: dict = field(repr=False)
    body: bytes = field(default=b"", repr=False)


@dataclass(frozen=True)
class FakeReply:
    status: int
    media_type: str
    chunks: object = field(repr=False)


@dataclass(frozen=True)
class CloudRuFixture:
    key: str = field(repr=False)
    exchange: object = field(repr=False)

    def __post_init__(self):
        if (type(self.key) is not str or not self.key.startswith("OFFLINE-CLOUDRU-")
                or not self.key.isascii() or not 17 <= len(self.key) <= 128
                or any(not 33 <= ord(c) <= 126 for c in self.key) or not callable(self.exchange)):
            raise ValueError("Expected an explicit synthetic Cloud.ru fixture")


def payload(prepared):
    return {**prepared.payload, "stream": True, "stream_options": {"include_usage": True}}


def prepare(context, text, context_ref, limits):
    # Reuse the common bounded role/text validator. Its built-in model is
    # used for validation only. The stored reference binds the actual Cloud.ru wire.
    validated = chat.prepare_request(model_id="gigachat_2", context=context, user_text=text,
                                     context_ref=context_ref, limits=limits)
    prepared = replace(validated, model=MODEL)
    stream_payload = payload(prepared)
    if len(canonical_json_text(stream_payload).encode("utf-8")) > limits.max_request_bytes:
        raise chat.PreparationError("limit_exceeded")
    binding = {"payload": stream_payload, "context_ref": context_ref,
               "model": vars(MODEL), "limits": vars(limits)}
    return replace(prepared, request_ref="sha256:" + hashlib.sha256(
        canonical_json_text(binding).encode("utf-8")).hexdigest())


def verify(prepared):
    return prepared == prepare([vars(m) for m in prepared.messages[:-1]], prepared.messages[-1].content,
                               prepared.context_ref, prepared.limits)


class InvalidStream(ValueError):
    pass


class TruncatedStream(RuntimeError):
    pass


def decode(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise InvalidStream("duplicate field")
            value[key] = item
        return value

    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise InvalidStream("invalid structured response") from None
    if type(obj) is not dict:
        raise InvalidStream("invalid structured response")
    return obj


async def chunks(reply, limit, cancelled):
    size = 0
    iterator = aiter(reply.chunks)
    try:
        async for part in iterator:
            if cancelled():
                raise asyncio.CancelledError
            if type(part) is not bytes or not part:
                raise InvalidStream("invalid response chunk")
            size += len(part)
            if size > limit:
                raise InvalidStream("response limit")
            yield part
    finally:
        close = getattr(iterator, "aclose", None)
        if close is not None:
            await close()


async def stream_response(reply, limit, cancelled, key):
    buffer = bytearray()
    fields = []
    answer = []
    usage = None
    finished = model_seen = done = False
    async for part in chunks(reply, limit, cancelled):
        buffer.extend(part)
        while (line_end := buffer.find(b"\n")) >= 0:
            line = bytes(buffer[:line_end]).removesuffix(b"\r")
            del buffer[:line_end + 1]
            if line.startswith(b":"):
                continue
            if line.startswith(b"data:") and not done:
                fields.append(line[5:].removeprefix(b" "))
                continue
            if line:
                raise InvalidStream("invalid event framing")
            if not fields:
                continue
            data = b"\n".join(fields)
            fields.clear()
            if data == b"[DONE]":
                done = True
                continue
            event = decode(data)
            if "error" in event:
                raise InvalidStream("provider error event")
            if "model" in event:
                if event["model"] != WIRE_MODEL:
                    raise InvalidStream("provider model mismatch")
                model_seen = True
            choices = event.get("choices")
            reported = event.get("usage")
            if reported is not None:
                if usage is not None or type(reported) is not dict:
                    raise InvalidStream("ambiguous token usage")
                usage = {k: reported[k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")
                         if k in reported}
            if choices == [] and reported is not None:
                continue
            if type(choices) is not list or len(choices) != 1 or type(choices[0]) is not dict or finished:
                raise InvalidStream("invalid choices")
            choice = choices[0]
            delta = choice.get("delta")
            if (type(choice.get("index")) is not int or choice["index"] != 0
                    or type(delta) is not dict or set(delta) - {"role", "content", "reasoning_content"}
                    or delta.get("role", "assistant") != "assistant"):
                raise InvalidStream("unsupported response")
            if delta.get("content") is not None:
                if type(delta["content"]) is not str:
                    raise InvalidStream("invalid response text")
                answer.append(delta["content"])
            if choice.get("finish_reason") is not None:
                if choice["finish_reason"] != "stop":
                    raise InvalidStream("incomplete or unsupported finish")
                finished = True
    if not done or buffer or fields or not finished or not model_seen:
        raise TruncatedStream("terminal event not confirmed")
    content = "".join(answer)
    if key in content:
        raise InvalidStream("credential echo")
    return {"model": WIRE_MODEL, "choices": [{"message": {"role": "assistant", "content": content},
                                             "finish_reason": "stop"}], "usage": usage}


class CloudRuTransport:
    def __init__(self, fixture, key_for_pin, pin):
        if type(fixture) is not CloudRuFixture:
            raise chat.PreSendDenied("cloudru_fixture_required")
        self.fixture = fixture
        self.key_for_pin = key_for_pin
        self.pin = pin

    def key(self):
        if self.key_for_pin(self.pin) != self.fixture.key:
            raise chat.PreSendDenied("cloudru_profile_changed")
        return self.fixture.key

    async def exchange(self, method, suffix, *, key, body=b"", accept):
        if (method, suffix) not in {("GET", "/models"), ("POST", "/chat/completions")}:
            raise chat.PreSendDenied("cloudru_route_not_allowed")
        # Both call sites supply constants; redirect and retry paths do not exist.
        headers = {"Authorization": "Bearer " + key, "Accept": accept}
        if body:
            headers["Content-Type"] = "application/json"
        request = WireRequest(method, BASE_URL + suffix, headers, body)
        reply = await self.fixture.exchange(request)
        if type(reply) is not FakeReply:
            raise InvalidStream("invalid fixture reply")
        return reply

    async def catalog(self, timeout):
        key = self.key()
        async with asyncio.timeout(timeout):
            reply = await self.exchange("GET", "/models", key=key, accept="application/json")
            if reply.status != 200 or reply.media_type != "application/json":
                raise InvalidStream("catalog unavailable")
            body = bytearray()
            async for part in chunks(reply, 32768, lambda: False):
                body.extend(part)
            rows = decode(body).get("data")
            if type(rows) is not list or len(rows) > 256:
                raise InvalidStream("invalid catalog")
            return sum(type(row) is dict and row.get("id") == WIRE_MODEL for row in rows) == 1

    async def completion(self, prepared, wire, guard):
        key = self.key()
        guard.authorize(wire, self)  # Existing durable reserve/SENT on the exact streaming bytes.
        try:
            self.key()
        except chat.PreSendDenied:
            raise chat.PreSendUncertain("cloudru_profile_changed_after_admission") from None
        guard.check(wire, self, physical=True)
        if guard.cancelled():
            raise asyncio.CancelledError
        async with asyncio.timeout(prepared.limits.timeout_seconds):
            reply = await self.exchange("POST", "/chat/completions", key=key, body=wire,
                                        accept="text/event-stream")
            if reply.status != 200:
                return chat.ProviderResponse(reply.status, None, "provider_http_status")
            if reply.media_type != "text/event-stream":
                return chat.ProviderResponse(200, None, "invalid_response_structure")
            try:
                return await stream_response(reply, prepared.limits.max_response_bytes, guard.cancelled, key)
            except InvalidStream:
                return chat.ProviderResponse(200, None, "invalid_response_structure")
