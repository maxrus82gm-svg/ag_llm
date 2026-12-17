"""Cloud.ru wire adapter shared by STANDARD and the isolated fixture."""
import asyncio
from dataclasses import dataclass, field, replace
import hashlib
import json
from contextlib import asynccontextmanager
import hmac
from pathlib import Path
import httpx

import ordinary_chat_service as chat
from model_registry import CLOUDRU_BASE_URL as BASE_URL, CLOUDRU_MODEL_ID as MODEL_ID, CLOUDRU_WIRE_ID as WIRE_MODEL
from provider_accounting import canonical_json_text

MODEL = chat.ModelSpec(MODEL_ID, "GigaChat 4 Ultra", "cloudru", WIRE_MODEL)
# Cloud.ru returns its deployment build in SSE, while /models and POST use WIRE_MODEL.
# Pin only the observed deployment. New builds need independent identity evidence.
RESPONSE_IDS = (WIRE_MODEL, "GigaChat-4-708B-A41B:4.0.17.11")
MODE = "CLOUDRU_OFFLINE"
REAL_MODE = "CLOUDRU_REAL"
STANDARD_CATALOG_BYTES = 1024 * 1024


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


def bound_model(profile_id, wire):
    from model_registry import cloudru_model_id, cloudru_text_candidate
    mid = cloudru_model_id(profile_id, wire)
    if not cloudru_text_candidate(wire):
        raise chat.PreparationError("incompatible_model")
    if mid == MODEL_ID:
        return MODEL
    return chat.ModelSpec(mid, wire, "cloudru", wire)


def prepare(context, text, context_ref, limits, *, model=MODEL):
    # Reuse the common bounded role/text validator. Its built-in model is
    # used for validation only. The stored reference binds the actual Cloud.ru wire.
    validated = chat.prepare_request(model_id="gigachat_2", context=context, user_text=text,
                                     context_ref=context_ref, limits=limits)
    prepared = replace(validated, model=model)
    stream_payload = payload(prepared)
    chat.check_limit("request", len(canonical_json_text(stream_payload).encode("utf-8")), limits.max_request_bytes)
    binding = {"payload": stream_payload, "context_ref": context_ref,
               "model": vars(model), "limits": vars(limits)}
    return replace(prepared, request_ref="sha256:" + hashlib.sha256(
        canonical_json_text(binding).encode("utf-8")).hexdigest())


def verify(prepared, *, model=MODEL):
    return prepared == prepare([vars(m) for m in prepared.messages[:-1]], prepared.messages[-1].content,
                               prepared.context_ref, prepared.limits, model=model)


class InvalidStream(ValueError):
    DIAGNOSTICS = {
        "provider model mismatch": "cloudru_model_mismatch",
        "provider error event": "cloudru_provider_error_event",
        "unsupported response": "cloudru_invalid_delta",
        "incomplete or unsupported finish": "cloudru_incomplete_finish",
        "response limit": "response_limit_exceeded",
    }

    @property
    def diagnostic(self):
        return self.DIAGNOSTICS.get(str(self), "cloudru_invalid_stream")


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


async def stream_response(reply, limit, cancelled, key, *, expected=WIRE_MODEL, progress=None,
                          direct_model=None, wire_limit=None):
    # Both providers use data frames. Identity, usage and terminal rules
    # differ. The direct validator belongs to the already admitted session.
    allowed = RESPONSE_IDS if expected == WIRE_MODEL else (expected,)
    buffer = bytearray()
    fields = []
    answer = []
    usage = None
    finished = done = False
    model_seen = None
    forwarded = matched = 0
    # Prefix table for the credential only. Linear even with overlapping
    # prefixes and one-character events. No rescanning the accumulated reply.
    if not key:
        raise InvalidStream("credential echo")
    prefix = [0] * len(key)
    for i in range(1, len(key)):
        j = prefix[i - 1]
        while j and key[j] != key[i]:
            j = prefix[j - 1]
        prefix[i] = j + (key[j] == key[i])
    content_bytes = 0
    async for part in chunks(reply, wire_limit or limit, cancelled):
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
                mismatch = (event["model"] not in allowed if direct_model is None else not direct_model(event["model"]))
                if mismatch or model_seen not in (None, event["model"]):
                    raise InvalidStream("provider model mismatch")
                model_seen = event["model"]
            choices = event.get("choices")
            reported = event.get("usage")
            if reported is not None:
                if usage is not None or type(reported) is not dict:
                    raise InvalidStream("ambiguous token usage")
                keys = ("prompt_tokens", "completion_tokens", "total_tokens")
                if direct_model is not None:
                    keys += ("precached_prompt_tokens", "completion_tokens_details")
                usage = {k: reported[k] for k in keys if k in reported}
            if choices == [] and reported is not None:
                continue
            if type(choices) is not list or len(choices) != 1 or type(choices[0]) is not dict or finished:
                raise InvalidStream("invalid choices")
            choice = choices[0]
            delta = choice.get("delta")
            if (type(choice.get("index")) is not int or choice["index"] != 0
                    or type(delta) is not dict
                    or any(value is not None for name, value in delta.items()
                           if name not in {"role", "content", "reasoning_content", "reasoning"})
                    # Reasoning is private. Validate its shape without publishing or storing it.
                    or any(delta.get(k) is not None and type(delta[k]) is not str
                           for k in ("reasoning", "reasoning_content"))
                    or delta.get("role") not in (None, "assistant")):
                raise InvalidStream("unsupported response")
            if delta.get("content") is not None:
                if type(delta["content"]) is not str:
                    raise InvalidStream("invalid response text")
                try:
                    content_bytes += len(delta["content"].encode("utf-8"))
                    if content_bytes > limit:
                        raise InvalidStream("response limit")
                except UnicodeError:
                    raise InvalidStream("invalid response text") from None
                answer.append(delta["content"])
            if choice.get("finish_reason") is not None:
                if choice["finish_reason"] != "stop" and not (
                        direct_model is not None and choice["finish_reason"] == "eos"):
                    raise InvalidStream("incomplete or unsupported finish")
                finished = True
            if progress is not None and model_seen and forwarded < len(answer):
                # Never expose a suffix that a later SSE delta could complete
                # into the credential. Only the validated final may release it.
                delta_text = "".join(answer[forwarded:])
                forwarded = len(answer)
                previous = matched
                for char in delta_text:
                    while matched and key[matched] != char:
                        matched = prefix[matched - 1]
                    if key[matched] == char:
                        matched += 1
                        if matched == len(key):
                            raise InvalidStream("credential echo")
                safe = previous + len(delta_text) - matched
                if safe:
                    progress((key[:previous] + delta_text)[:safe])
    # GigaChat also documents content followed directly by [DONE].
    # A missing [DONE] never confirms either provider.
    if not done or buffer or fields or (not finished and direct_model is None) or not model_seen:
        raise TruncatedStream("terminal event not confirmed")
    content = "".join(answer)
    if key in content:
        raise InvalidStream("credential echo")
    return {"model": expected if direct_model is None else model_seen,
            "choices": [{"message": {"role": "assistant", "content": content},
                                             "finish_reason": "stop"}], "usage": usage}


class CloudRuTransport:
    def __init__(self, fixture, key_for_pin, pin, *, workspace=None):
        if fixture is not None and (type(fixture) is not CloudRuFixture or workspace is not None):
            raise chat.PreSendDenied("cloudru_fixture_required")
        self.fixture = fixture
        self.key_for_pin = key_for_pin
        self.pin = pin
        self.workspace = workspace

    @property
    def mode(self):
        return REAL_MODE if self.fixture is None else MODE

    def check_workspace(self):
        from .workspace_registry import WorkspaceRegistry, WorkspaceRegistryError
        from ultra_budget_ledger import BudgetLedger, LedgerDenied
        from .ultra_chat import _core, UltraChatError
        try:
            registry, root, wid = self.workspace
            record = registry.find_by_root(root) if type(registry) is WorkspaceRegistry else None
            if (record is None or Path(record.workspace_root) != root or root.resolve(strict=True) != root
                    or _core().read_workspace_identity_bounded(root).get("workspace_id") != wid):
                raise ValueError("Cloud.ru Workspace identity changed")
            BudgetLedger(root, wid).recover()
        except (OSError, ValueError, TypeError, WorkspaceRegistryError, LedgerDenied):
            raise UltraChatError(409, "ordinary_workspace_not_enrolled", "Cloud.ru Workspace requires review") from None

    def key(self):
        key = self.key_for_pin(self.pin)
        if (type(key) is not str or not 1 <= len(key) <= 4096 or any(not 33 <= ord(c) <= 126 for c in key)
                or (self.fixture is not None and key != self.fixture.key)
                or (self.fixture is None and key.startswith("OFFLINE-CLOUDRU-"))):
            raise chat.PreSendDenied("cloudru_profile_changed")
        return key

    @asynccontextmanager
    async def exchange(self, method, suffix, *, key, body=b"", accept):
        if (method, suffix) not in {("GET", "/models"), ("POST", "/chat/completions")}:
            raise chat.PreSendDenied("cloudru_route_not_allowed")
        # Both call sites supply constants; redirect and retry paths do not exist.
        headers = {"Authorization": "Bearer " + key, "Accept": accept}
        if body:
            headers["Content-Type"] = "application/json"
        request = WireRequest(method, BASE_URL + suffix, headers, body)
        if self.fixture is not None:
            reply = await self.fixture.exchange(request)
            if type(reply) is not FakeReply:
                raise InvalidStream("invalid fixture reply")
            yield reply
            return
        transport = httpx.AsyncHTTPTransport(verify=True, retries=0, trust_env=False)
        async with httpx.AsyncClient(transport=transport, follow_redirects=False, trust_env=False) as client:
            async with client.stream(method, request.url, headers=headers, content=body or None) as response:
                yield FakeReply(response.status_code, response.headers.get("content-type", "").split(";")[0].strip().lower(),
                                response.aiter_bytes())

    async def catalog_models(self, timeout):
        key = self.key()
        async with asyncio.timeout(timeout):
            async with self.exchange("GET", "/models", key=key, accept="application/json") as reply:
                if reply.status != 200:
                    raise InvalidStream(f"catalog_http_{reply.status}")
                if reply.media_type != "application/json":
                    raise InvalidStream("catalog_invalid_media_type")
                body = bytearray()
                maximum = STANDARD_CATALOG_BYTES if self.fixture is None else 32768
                async for part in chunks(reply, maximum, lambda: False):
                    body.extend(part)
            rows = decode(body).get("data")
            # Bound resource use by the byte ceiling above, not the number of models.
            if type(rows) is not list:
                raise InvalidStream("invalid catalog")
            import re
            return tuple(row["id"] for row in rows if type(row) is dict and type(row.get("id")) is str
                         and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", row["id"])
                         and key not in row["id"])

    async def catalog(self, timeout):
        return (await self.catalog_models(timeout)).count(WIRE_MODEL) == 1

    async def completion(self, prepared, wire, guard):
        if self.fixture is None:
            self.check_workspace()
        key = self.key()
        guard.authorize(wire, self)  # Existing durable reserve/SENT on the exact streaming bytes.
        try:
            if not hmac.compare_digest(self.key(), key):
                raise chat.PreSendDenied("cloudru_profile_changed")
        except chat.PreSendDenied:
            raise chat.PreSendUncertain("cloudru_profile_changed_after_admission") from None
        guard.check(wire, self, physical=True)
        if guard.cancelled():
            raise asyncio.CancelledError
        async with asyncio.timeout(prepared.limits.timeout_seconds):
            async with self.exchange("POST", "/chat/completions", key=key, body=wire,
                                     accept="text/event-stream") as reply:
                if reply.status != 200:
                    known = {301, 302, 307, 308, 400, 401, 402, 403, 404, 413, 422, 429, 500, 503}
                    code = f"provider_http_{reply.status}" if reply.status in known else "provider_http_status"
                    return chat.ProviderResponse(reply.status, None, code)
                if reply.media_type != "text/event-stream":
                    return chat.ProviderResponse(200, None, "cloudru_invalid_stream")
                try:
                    publish = getattr(guard, "publish_content", None)
                    from .chat_context_limits import transport_bytes
                    return await stream_response(reply, prepared.limits.max_response_bytes, guard.cancelled, key,
                                                 wire_limit=transport_bytes() if self.fixture is None else None,
                                                 expected=prepared.model.provider_model_id,
                                                 progress=(lambda text: publish(self, text)) if publish else None)
                except InvalidStream as exc:
                    return chat.ProviderResponse(200, None, exc.diagnostic)
