"""Shared provider-neutral Ordinary Chat path. Fixtures keep isolated limits."""
from . import chat_context_limits as cc
import asyncio
from contextvars import ContextVar
from dataclasses import dataclass, replace
import hashlib

import ordinary_chat_service as chat
import ultra_budget_policy as policy
from ordinary_gigachat_transport import GigaChatTransport
from gigachat_runtime import RealGigaChatTransport
from .ordinary_chat_test_adapter import OfflineTestAdapter, _FixtureTransport
from . import cloudru_transport as cloudru

FIXTURE_ENDPOINT = "fixture://ordinary/v1"
_ADMISSION = ContextVar("ordinary_fake_admission", default=None)
ORDINARY_LIMITS = chat.RequestLimits(32, 2048, 8192, 8192, 128, 8)
PROVIDER_RESPONSE_BYTES = 524288


def provider_limits(approval, contract, answer_tokens, timeout_seconds):
    if approval.user_turn_mode:
        return cc.standard_limits(ORDINARY_LIMITS, min(answer_tokens, approval.max_answer_tokens,
                                  contract.output_tokens), timeout_seconds, approval.max_request_bytes)
    return replace(ORDINARY_LIMITS, max_request_bytes=approval.max_request_bytes,
                   max_response_bytes=PROVIDER_RESPONSE_BYTES,
                   max_output_tokens=min(answer_tokens, approval.max_answer_tokens, contract.output_tokens),
                   timeout_seconds=timeout_seconds)


def cloud_limits(timeout_seconds, *, fixture, answer_tokens=10000):
    if not fixture:
        return cc.standard_limits(ORDINARY_LIMITS, answer_tokens, timeout_seconds)
    return replace(ORDINARY_LIMITS, timeout_seconds=timeout_seconds,
                   max_response_bytes=ORDINARY_LIMITS.max_response_bytes if fixture else PROVIDER_RESPONSE_BYTES)


def offline_policy():
    """Explicit synthetic caps ONLY. No empirical/real model calibration claim."""
    return dict(schema_version=1, revision_label="H32 SYNTHETIC OFFLINE ONLY",
        run=dict(max_request_bytes=8192, max_request_input_tokens_est=8192,
                 max_verification_request_bytes=8192, max_verification_request_input_tokens_est=8192,
                 max_run_liability_tokens=8320, max_run_attempts=1,
                 max_attempts_per_role={"planner": None, "executor": None, "dredd": None},
                 verification_reserve_tokens=0, verification_reserve_attempts=0),
        estimation={"profiles": [], "missing_profile": "HARD_BOUND"}, output_reserve="MAX_TOKENS",
        compressor={"mode": "DENY"}, mcp={"mode": "DENY"}, read={"max_full_read_bytes": 2048},
        ordinary=dict(mode="BUDGET", max_request_bytes=8192, max_request_input_tokens_est=8192,
                      max_scope_liability_tokens=8320, max_scope_attempts=1))


def admission_snapshot(prepared, *, endpoint=None):
    wire = policy.serialize_request_body(prepared.payload)
    raw = offline_policy()
    snapshot = policy.validate_policy(raw)
    return dict(endpoint=FIXTURE_ENDPOINT if endpoint is None else endpoint, wire_bytes=len(wire),
                wire_sha256=hashlib.sha256(wire).hexdigest(), policy=raw,
                policy_sha256=snapshot.revision_sha256)


@dataclass(frozen=True)
class BridgeUsage(chat.Usage):
    # Canonical bridge contract: reasoning is a SUBSET of completion, never
    # another addend to total. A future provider adapter must normalize it.
    reasoning_tokens: int | None = None


@dataclass(frozen=True)
class CachedBridgeUsage(BridgeUsage):
    precached_prompt_tokens: int | None = None


class OrdinaryCoreAdapter(OfflineTestAdapter):
    """Reuse the existing prepared snapshot and provider-neutral send protocol.

    context_loader is server-owned and runs inside Turn's existing writer lock,
    only when accepting a NEW request. Replay always restores the saved snapshot.
    The current constructor deliberately exposes no endpoint, credentials or
    arbitrary transport injection.
    """

    def __init__(self, *, context_ref, response, context_loader=None, http_fixture=None):
        super().__init__(context=(), context_ref=context_ref,
                         limits=ORDINARY_LIMITS,
                         response=response)
        self._context_loader = context_loader
        self._evm_profile = None
        self._stream = False
        self._preview_guard = None
        self.standard = False
        self.window = None
        self.settings = cc.DEFAULTS
        if http_fixture is not None:
            self._transport = GigaChatTransport(http_fixture)

    @classmethod
    def for_provider(cls, session, *, context_ref, model_id, context_loader=None, answer_tokens=128,
                     evm_profile=None):
        from ordinary_gigachat_transport import create_real_transport
        adapter = cls(context_ref=context_ref, response=None, context_loader=context_loader)
        contract = session.contract(model_id)
        if evm_profile is not None:
            if (type(evm_profile) is not dict or set(evm_profile) !=
                    {'profile_id', 'settings_version', 'timeout_seconds'}
                    or type(evm_profile['timeout_seconds']) is not int
                    or not 5 <= evm_profile['timeout_seconds'] <= 120):
                raise chat.PreSendDenied('evm_profile_invalid')
            adapter._evm_profile = dict(evm_profile)
        adapter.standard = session.approval.user_turn_mode
        adapter.window,adapter.answer_limit = session.model_limits(contract)
        answer_tokens = min(answer_tokens, adapter.answer_limit)
        adapter._limits = provider_limits(session.approval, contract, answer_tokens,
            evm_profile['timeout_seconds'] if evm_profile is not None else ORDINARY_LIMITS.timeout_seconds)
        # Keep the canonical request_ref provider-neutral. Bind the physical
        # stream choice in the Turn before reserve, exactly like Cloud.ru.
        adapter._stream = context_ref.startswith('stage5:')
        adapter._transport = create_real_transport(model_id, authority=session)
        return adapter

    def admission_snapshot(self, prepared):
        if self._preview_guard is not None:
            self._preview_guard()
        if type(self._transport) is RealGigaChatTransport:
            session = self._transport.session
            wire = self.wire(prepared)
            contract = next(c for c in session.approval.contracts if c.model_id == prepared.model.model_id)
            raw = offline_policy()
            raw['revision_label'] = 'Ordinary bounded provider '+session.approval.grant_id
            raw['ordinary'].update(max_request_bytes=session.approval.max_request_bytes,
                max_request_input_tokens_est=session.approval.max_request_bytes,
                max_scope_liability_tokens=session.approval.max_request_bytes+prepared.limits.max_output_tokens)
            return dict(endpoint=self._transport.endpoint, wire_bytes=len(wire),
                wire_sha256=hashlib.sha256(wire).hexdigest(), policy=raw,
                policy_sha256=policy.validate_policy(raw).revision_sha256,
                **({'stream': True} if self._stream else {}),
                grant_id=session.approval.grant_id, model_contract={**vars(contract), 'context_tokens':self.window,
                    'response_models': list(contract.response_models)},
                provider_mode='PROTOCOL_TEST' if session.synthetic else 'REAL',
                **({'evm_profile': self._evm_profile} if self._evm_profile is not None else {}))
        if type(self._transport) is cloudru.CloudRuTransport:
            wire = self.wire(prepared)
            raw = offline_policy()
            if self._transport.mode == cloudru.REAL_MODE:
                # Existing exact-wire per-Turn accounting and output bound.
                raw['revision_label'] = 'Ordinary Cloud.ru STANDARD'
                raw['ordinary'].update(max_request_bytes=prepared.limits.max_request_bytes,
                    max_request_input_tokens_est=prepared.limits.max_request_bytes,
                    max_scope_liability_tokens=prepared.limits.max_request_bytes+prepared.limits.max_output_tokens)
            return dict(endpoint=cloudru.BASE_URL + "/chat/completions", wire_bytes=len(wire),
                        wire_sha256=hashlib.sha256(wire).hexdigest(), policy=raw,
                        policy_sha256=policy.validate_policy(raw).revision_sha256,
                        provider_mode=self._transport.mode, profile_revision=self._transport.pin[0],
                        profile_id=self._cloud_profile, **({'evm_profile':self._evm_profile} if self._evm_profile else {}))
        endpoint = self._transport.endpoint if type(self._transport) is GigaChatTransport else None
        return admission_snapshot(prepared, endpoint=endpoint)

    @classmethod
    def for_cloudru(cls, fixture, key_for_pin, pin, *, context_ref, context_loader, workspace=None,
                    profile_id="cloudru-default", wire_model=cloudru.WIRE_MODEL, evm_profile=None):
        adapter = cls(context_ref=context_ref, response=None, context_loader=context_loader)
        adapter.standard = fixture is None
        adapter._cloud_profile = profile_id
        adapter._cloud_model = cloudru.bound_model(profile_id, wire_model)
        adapter._evm_profile = evm_profile
        adapter._limits = cloud_limits(pin[2], fixture=fixture is not None)
        adapter._transport = cloudru.CloudRuTransport(fixture, key_for_pin, pin, workspace=workspace)
        return adapter

    def wire(self, prepared):
        payload = cloudru.payload(prepared) if type(self._transport) is cloudru.CloudRuTransport else prepared.payload
        if type(self._transport) is RealGigaChatTransport and self._stream:
            payload = {**payload, 'stream': True}
        return policy.serialize_request_body(payload)

    def valid_model(self, prepared):
        if type(self._transport) is cloudru.CloudRuTransport:
            return (self._cloud_model == cloudru.bound_model(self._cloud_profile, prepared.model.provider_model_id)
                    and cloudru.verify(prepared, model=self._cloud_model))
        return chat._model(prepared.model.model_id) == prepared.model

    def configure(self, metadata):
        if not self.standard:
            return
        self.settings = cc.preferences(metadata)
        answer = self.settings['answer_tokens']
        if type(self._transport) is cloudru.CloudRuTransport:
            self._limits = cloud_limits(self._limits.timeout_seconds, fixture=False, answer_tokens=answer)
        else:
            session = self._transport.session
            contract = next(c for c in session.approval.contracts if c.model_id == self._transport.model_id)
            self._limits = provider_limits(session.approval, contract, min(answer,self.answer_limit), self._limits.timeout_seconds)

    def freeze(self, body):
        try:
            return self._freeze(body)
        except chat.LimitExceeded as error:
            # Only a known failure BEFORE accepting a new Turn may release
            # the browser's pending key. No untrusted text enters diagnostics.
            from .ultra_chat import UltraChatError
            raise UltraChatError(400, "limit_" + error.kind, "Request limit exceeded",
                                 reason=f"{error.used}/{error.maximum}") from None

    def _freeze(self, body):
        if body["context_ref"] != self._context_ref:
            raise chat.PreparationError("invalid_context_ref")
        if self._context_loader is not None:
            self._context = self._context_loader()
        if self.standard:
            cc.check_raw(body['text'])
            self._context, self.projection = cc.select(self._context, body['text'], self.settings,
                window=self.window, output=self._limits.max_output_tokens, transport=self._limits.max_request_bytes)
            cc.ensure(self.projection)
        if type(self._transport) is cloudru.CloudRuTransport:
            key = self._transport.key()
            if key in body["text"] or any(key in item["content"] for item in self._context):
                raise chat.PreparationError("cloudru_sensitive_context")
            if body["model_ref"] != self._cloud_model.model_id:
                raise chat.PreparationError("cloudru_model_mismatch")
            prepared = cloudru.prepare(self._context, body["text"], self._context_ref, self._limits, model=self._cloud_model)
            return {"model": vars(prepared.model), "limits": vars(prepared.limits),
                    "context": [vars(message) for message in prepared.messages[:-1]],
                    "request_ref": prepared.request_ref}
        snapshot = super().freeze(body)
        if type(self._transport) is RealGigaChatTransport:
            contract = next(c for c in self._transport.session.approval.contracts
                            if c.model_id == body["model_ref"])
            prepared = self.restore(snapshot, body, body["text"])
            chat.check_limit("window", cc.token_total(prepared.payload['messages']) + self._limits.max_output_tokens,
                             self.window)
        return snapshot

    def _execute_cloudru(self, prepared, guard):
        from .turn_service import _TurnAdmission
        if type(guard) is not _TurnAdmission or not self.valid_model(prepared):
            return chat._result(prepared, chat.Outcome.REJECTED, chat.Execution.NOT_STARTED,
                                code="admission_denied")
        try:
            response = asyncio.run(self._transport.completion(prepared, self.wire(prepared), guard))
        except chat.PreSendDenied:
            return chat._result(prepared, chat.Outcome.REJECTED, chat.Execution.NOT_STARTED,
                                code="admission_denied")
        except chat.PreSendUncertain:
            return chat._result(prepared, chat.Outcome.UNKNOWN_AFTER_START, chat.Execution.MAY_HAVE_EXECUTED,
                                code="admission_commit_uncertain")
        except (TimeoutError, asyncio.CancelledError):
            return chat._result(prepared, chat.Outcome.UNKNOWN_AFTER_START, chat.Execution.MAY_HAVE_EXECUTED,
                                code="cancelled_or_timed_out_after_start")
        except Exception:
            return chat._result(prepared, chat.Outcome.TRANSPORT_ERROR, chat.Execution.MAY_HAVE_EXECUTED,
                                code="transport_failed_after_start")
        return chat.parse_response(prepared, response)

    def execute(self, prepared):
        if type(self._transport) is cloudru.CloudRuTransport:
            return self._execute_cloudru(prepared, _ADMISSION.get())
        # No Boolean, config_ref or injected object can activate a real sender.
        if type(self._transport) not in (_FixtureTransport, GigaChatTransport, RealGigaChatTransport):
            return chat.ChatResult(chat.Outcome.REJECTED, chat.Execution.NOT_STARTED,
                                   prepared.model, prepared.request_ref,
                                   error_code="provider_admission_required")
        guard = _ADMISSION.get()
        if guard is None:
            return chat.ChatResult(chat.Outcome.REJECTED, chat.Execution.NOT_STARTED,
                                   prepared.model, prepared.request_ref, error_code="turn_admission_required")
        capture = _UsageCapture(self, guard)
        result = asyncio.run(chat.execute_request(prepared, transport=capture))
        reasoning = capture.reasoning
        if (result.usage.status == "invalid" or result.usage.completion_tokens is None
                or reasoning is not None and reasoning > result.usage.completion_tokens):
            reasoning = None
        normalized = BridgeUsage(**vars(result.usage), reasoning_tokens=reasoning) if capture.cached is None else CachedBridgeUsage(
            **vars(result.usage), reasoning_tokens=reasoning, precached_prompt_tokens=capture.cached)
        return replace(result, usage=normalized)

    def execute_turn(self, prepared, guard):
        # Thread/task-local binding; concurrent Turns never share mutable callbacks.
        token = _ADMISSION.set(guard)
        try:
            return self.execute(prepared)
        finally:
            _ADMISSION.reset(token)


class _UsageCapture:
    """Extract only an explicitly nested numeric metric, never retain raw data."""
    def __init__(self, adapter, guard):
        self.adapter = adapter
        self.transport = adapter._transport
        self.guard = guard
        self.used = False
        self.reasoning = None
        self.cached = None

    async def send(self, payload, *, timeout_seconds):
        if self.used or type(self.transport) not in (_FixtureTransport, GigaChatTransport, RealGigaChatTransport):
            raise chat.PreSendDenied("fixture_admission_required")
        self.used = True
        if type(self.transport) is RealGigaChatTransport:
            prepared = self.guard.args[-1]
            if payload != prepared.payload:
                raise chat.PreSendDenied("ordinary_payload_changed")
            wire = self.adapter.wire(prepared)
        else:
            wire = policy.serialize_request_body(payload)
        if type(self.transport) is _FixtureTransport:
            self.guard(wire)
        if self.adapter._transport is not self.transport:
            raise chat.PreSendDenied("fixture_transport_changed")
        if type(self.transport) in (GigaChatTransport, RealGigaChatTransport):
            response = await self.transport.send_bytes(wire, timeout_seconds=timeout_seconds,
                max_response_bytes=self.adapter._limits.max_response_bytes, admission=self.guard)
        else:
            response = await self.transport.send_bytes(wire, timeout_seconds=timeout_seconds)
        decoded = response.data if type(response) is chat.ProviderResponse else response
        if type(decoded) is dict and type(decoded.get("usage")) is dict:
            cached = decoded['usage'].get('precached_prompt_tokens')
            if type(cached) is int and cached >= 0:
                self.cached = cached
            details = decoded["usage"].get("completion_tokens_details")
            value = details.get("reasoning_tokens") if type(details) is dict else None
            if type(value) is int and value >= 0:
                self.reasoning = value
        return response
