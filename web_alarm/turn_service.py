"""TEST Turns. Identity/projection in the existing RUN summary, events in Run Store, RAW in Ultra.

The explicit S4B fixture uses the same writer and lifecycle. A lost owner is UNKNOWN;
only an already durable result can be published on an explicit repeat of the same request.
"""
from __future__ import annotations

import asyncio
import contextlib
import copy
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import threading
import time

import context_storage as core
import run_store as runs
from .ultra_chat import UltraChatError
from . import chat_recovery_writer as recovery

REFERENCES = {'model_ref': 'local-test:v1', 'context_ref': 'empty:v1', 'config_ref': 'test-only:v1'}
ANSWER = 'TEST: сообщение принято.'
OFFLINE_REF = 's4b-offline:v1'
OFFLINE_OUTCOMES = {
    ('completed', 'response_received'): ('turn_result', 'SUCCEEDED'),
    ('invalid_response', 'response_received'): ('turn_failed', 'FAILED'),
    ('rejected', 'not_started'): ('turn_failed', 'FAILED'),
    ('transport_error', 'may_have_executed'): ('turn_uncertain', 'UNKNOWN'),
    ('unknown_after_start', 'may_have_executed'): ('turn_uncertain', 'UNKNOWN'),
    ('unknown_after_start', 'response_received'): ('turn_uncertain', 'UNKNOWN'),
}
KEY = re.compile(r'^[A-Za-z0-9_-]{16,128}$')
TURN = re.compile(r'^turn_[0-9a-f]{64}$')
STATES = {'ACCEPTING', 'READY', 'ATTEMPTING', 'SUCCEEDED', 'FAILED', 'CANCELLED', 'UNKNOWN'}


def _observed_writer_lock(anchor, parts):
    try:
        core._verify_directory(anchor, parts[:-1])
        info = anchor.path(parts).lstat()
    except FileNotFoundError:
        return None
    except core.StorageReadError as error:
        if error.code == "missing":
            return None
        raise
    if core._is_link_or_reparse(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise core.StorageReadError("unsafe_storage_link")
    return info.st_dev, info.st_ino


@contextlib.contextmanager
def read_chat_snapshot(root, workspace_id, chat_id):
    """Hold the existing Workspace lock through a read-only handle, or verify it stayed absent."""
    try:
        if not isinstance(chat_id, str) or not core._CHAT_ID_RE.fullmatch(chat_id):
            raise UltraChatError(400, "invalid_ultra_chat_request", "Invalid chat_id")
        if Path(root).resolve(strict=True) != Path(root):
            raise core.StorageReadError("unsafe_storage_link")
        limits = core.DEFAULT_READ_LIMITS
        anchor, identity = core._open_workspace_bounded(root, limits)
        if identity["workspace_id"] != workspace_id:
            raise core.StorageReadError("workspace_identity_changed")
        lock = (core.ULTRA_DIRNAME, core.LOCKS_DIRNAME, core.WRITER_LOCK_NAME)
        observed = _observed_writer_lock(anchor, lock)
        with contextlib.ExitStack() as cleanup:
            if observed is not None and anchor.expected(lock) not in core._held_writer_locks():
                fd = core._open_file_no_follow(anchor.path(lock))
                handle = cleanup.enter_context(os.fdopen(fd, "rb"))
                info = os.fstat(fd)
                if (not stat.S_ISREG(info.st_mode) or core._is_link_or_reparse(info) or info.st_nlink != 1
                        or (info.st_dev, info.st_ino) != observed
                        or os.path.normcase(core._final_path_of_fd(fd)) != anchor.expected(lock)):
                    raise core.StorageReadError("unsafe_storage_link")
                deadline = time.monotonic() + core.WRITER_LOCK_TIMEOUT_SECONDS
                while not core._try_lock_byte(handle):
                    if time.monotonic() >= deadline:
                        raise core.StorageReadError("workspace_busy")
                    time.sleep(core._WRITER_LOCK_POLL_SECONDS)
                cleanup.callback(core._release_lock_byte, handle)

            def verify():
                current, seen = core._open_workspace_bounded(root, limits)
                if (current.final != anchor.final or seen["workspace_id"] != workspace_id
                        or _observed_writer_lock(anchor, lock) != observed):
                    raise core.StorageReadError("workspace_changed")
                chat_parts = (core.ULTRA_DIRNAME, "chats", chat_id)
                for depth in (2, 3):
                    core._verify_directory(anchor, chat_parts[:depth])
                data = core._read_json_bounded(anchor, (*chat_parts, "metadata.json"), limits.max_chat_metadata_bytes)
                if (core._chat_metadata_problem(data, chat_id, workspace_id)
                        or data.get("schema_version", core.SCHEMA_VERSION) != core.SCHEMA_VERSION):
                    raise core.StorageReadError("chat_damaged")
                return data

            try:
                metadata = verify()
            except core.StorageReadError as error:
                if error.code == "missing":
                    raise UltraChatError(404, "chat_not_found", "Chat is not in this Workspace") from None
                raise
            yield metadata
            if verify() != metadata:
                raise core.StorageReadError("chat_changed")
    except UltraChatError:
        raise
    except (OSError, ValueError, core.StorageReadError):
        raise UltraChatError(503, "turn_storage_unavailable", "Chat storage could not be verified") from None
DIAGNOSTICS = frozenset({'response_model_version_mismatch', 'invalid_json_response',
    'response_limit_exceeded', 'provider_http_status', 'admission_denied',
    'admission_commit_uncertain', 'transport_failed_after_start',
    'provider_http_301', 'provider_http_302', 'provider_http_307', 'provider_http_308',
    'provider_http_400', 'provider_http_401', 'provider_http_402', 'provider_http_403',
    'provider_http_404', 'provider_http_413', 'provider_http_422', 'provider_http_429', 'provider_http_500', 'provider_http_503',
    'cloudru_model_mismatch', 'cloudru_provider_error_event', 'cloudru_invalid_delta',
    'cloudru_incomplete_finish', 'cloudru_invalid_stream', 'invalid_assistant_message'})


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def identities(workspace_id, chat_id, key):
    token = _digest([workspace_id, chat_id, key])
    return dict(turn_id='turn_'+token, run_id='turn_'+token, task_block_id='tb_'+token[:32],
                user_message_id='msg_'+_digest([token, 'user'])[:32],
                assistant_message_id='msg_'+_digest([token, 'assistant'])[:32], attempt_id='attempt_'+token)


class _TurnAdmission:
    """Ephemeral server capability, never serialized or accepted from a client.

    The existing ledger remains the authority. This object only binds an exact
    active owner to the new byte transport and rechecks its durable SENT state.
    """
    def __init__(self, owner, root, workspace_id, chat_id, turn_id, start, prepared):
        self.owner = owner
        self.args = (root, workspace_id, chat_id, turn_id, start, prepared)
        self.used = False
        self.dispatched = False
        self._active_key = None
        self._stop = threading.Event()
        self._stamp = None
        self._task = None
        self._draft = None

    def publish_content(self, transport, text):
        """Ephemeral preview only. Never acquire a Workspace lock from here."""
        self._transport(transport)
        if not (self.used and self.dispatched):
            raise ValueError('progress_before_dispatch')
        with self.owner._active_lock:
            if self.owner._cloud_progress.get(self._active_key) is self and not self._stop.is_set():
                self._draft.publish(text)

    def __call__(self, wire):
        import ordinary_chat_service as chat
        if self.used:
            raise chat.PreSendDenied('turn_admission_replayed')
        self.used = True
        self.owner._ordinary_admit(*self.args, wire)

    def _transport(self, transport):
        import ordinary_chat_service as chat
        from ordinary_gigachat_transport import GigaChatTransport
        from gigachat_runtime import RealGigaChatTransport
        from .cloudru_transport import CloudRuTransport
        if (type(self.owner) is not TurnService or not self.owner._ordinary()
                or type(transport) not in (GigaChatTransport, RealGigaChatTransport, CloudRuTransport)
                or self.owner._offline_adapter._transport is not transport):
            raise chat.PreSendDenied('server_transport_required')

    def cancelled(self):
        return self._stop.is_set()

    def signal_stop(self):
        self._stop.set()
        task = self._task
        if task is not None and not task.done():
            with contextlib.suppress(RuntimeError):
                task.get_loop().call_soon_threadsafe(task.cancel)

    def _watch(self):
        # A local Stop signals the exact active attempt after durable cancellation.
        # Other processes atomically replace summary.json. Check even while the
        # transport is waiting for headers, EOF or an idle connection.
        if self._task.done() or self.cancelled():
            return
        root, wid, cid, tid, start, _ = self.args
        try:
            stamp = _summary_stamp(root, cid, tid)
            if stamp is None or stamp != self._stamp:
                with self.owner._read_session(root, wid, cid):
                    turn = self.owner._load(root, wid, cid, tid)
                    if (turn['state'] != 'ATTEMPTING' or turn['cancel_requested']
                            or self.owner._started(turn) != start):
                        self.signal_stop()
                        return
                    self._stamp = stamp
        except (OSError, UltraChatError, ValueError, core.StorageReadError):
            self.signal_stop()
            return
        self._task.get_loop().call_later(.05, self._watch)

    def authorize(self, wire, transport):
        self._transport(transport)
        self(wire)

    def limits(self, timeout_seconds, max_response_bytes):
        import ordinary_chat_service as chat
        prepared = self.args[-1]
        if (type(prepared) is not chat.PreparedRequest
                or timeout_seconds != prepared.limits.timeout_seconds
                or max_response_bytes != prepared.limits.max_response_bytes):
            raise chat.PreSendDenied('transport_limits_changed')

    def check(self, wire, transport, *, physical=False):
        import ordinary_chat_service as chat
        try:
            self._transport(transport)
            if not self.used or self.dispatched:
                raise ValueError('admission_not_fresh')
            turn, stamp = self.owner._ordinary_recheck(*self.args, wire)
            if physical:
                root, _, _, tid, _, prepared = self.args
                self._active_key = (str(Path(root).resolve()), tid)
                self._draft = recovery.Draft(recovery.identity(root, turn),
                                             capacity=prepared.limits.max_response_bytes)
                self._stamp = stamp
                self._task = asyncio.current_task()
                with self.owner._active_lock:
                    if self._active_key not in self.owner._active:
                        raise ValueError('inactive_owner')
                    self.owner._cloud_progress[self._active_key] = self
                self._watch()
                if self.cancelled():
                    raise ValueError('cancelled')
                self.dispatched = True
        except Exception:
            raise chat.PreSendUncertain('physical_admission_not_verified') from None


def _summary_stamp(root, cid, tid):
    path = Path(root) / core.ULTRA_DIRNAME / 'audit' / cid / tid / 'summary.json'
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or core._is_link_or_reparse(info):
        raise ValueError('unsafe_summary')
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


from .agent_loop import AgentTurnSupport


class TurnService(AgentTurnSupport):
    def __init__(self, *, test_roots=(), offline_adapter=None, provider_session=None,
                 provider_workspace=None, colibri_adapter=None, colibri_scope=None, agent_binding=None):
        self.test_roots = frozenset(Path(p).resolve() for p in test_roots)
        if offline_adapter is not None:
            from .cloudru_transport import CloudRuTransport, REAL_MODE
            from .ordinary_chat_test_adapter import OfflineTestAdapter
            from .ordinary_chat_bridge import OrdinaryCoreAdapter
            from gigachat_runtime import ProviderSession, RealGigaChatTransport
            from .ordinary_provider import RegisteredProviderWorkspace
            temp_root = Path(tempfile.gettempdir()).resolve()
            if provider_session is not None:
                if (type(provider_session) is not ProviderSession or type(offline_adapter) is not OrdinaryCoreAdapter
                        or type(offline_adapter._transport) is not RealGigaChatTransport
                        or offline_adapter._transport.session is not provider_session
                        or (provider_workspace is None and self.test_roots != {provider_session.root})
                        or (provider_workspace is not None and (
                            type(provider_workspace) is not RegisteredProviderWorkspace
                            or provider_workspace.session is not provider_session
                            or self.test_roots != {provider_workspace.root}))):
                    raise ValueError('Provider session must own an exact registered Workspace and transport')
                provider_session.check()
                if provider_workspace is not None:
                    provider_workspace.check()
            elif (type(offline_adapter) is OrdinaryCoreAdapter
                  and type(offline_adapter._transport) is CloudRuTransport
                  and offline_adapter._transport.mode == REAL_MODE):
                transport = offline_adapter._transport
                transport.check_workspace()
                if self.test_roots != {transport.workspace[1]}:
                    raise ValueError('Cloud.ru adapter requires its exact registered Workspace')
            elif (type(offline_adapter) not in (OfflineTestAdapter, OrdinaryCoreAdapter) or not self.test_roots
                    or any(temp_root not in p.parents for p in self.test_roots)
                    or type(getattr(offline_adapter, '_transport', None)) is RealGigaChatTransport):
                raise ValueError('Offline adapter requires explicit temporary Workspace roots')
        if provider_workspace is not None and provider_session is None:
            raise ValueError('Provider Workspace cannot exist without provider session')
        if colibri_adapter is not None:
            from .colibri_turn import ColibriTurnAdapter
            from .ordinary_provider import StandardColibriScope
            temp_root = Path(tempfile.gettempdir()).resolve()
            if (type(colibri_adapter) is not ColibriTurnAdapter or provider_session is not None
                    or provider_workspace is not None or not self.test_roots
                    or (colibri_adapter.standard and (type(colibri_scope) is not StandardColibriScope
                        or self.test_roots != {colibri_scope.root}))
                    or (not colibri_adapter.standard and (colibri_scope is not None
                        or any(temp_root not in p.parents for p in self.test_roots)))):
                raise ValueError('Colibri adapter requires a verified Workspace scope')
        elif colibri_scope is not None:
            raise ValueError('Colibri scope without adapter')
        if agent_binding is not None:
            from .agent_loop import OfflineAgentBinding
            if (type(agent_binding) is not OfflineAgentBinding or not self.test_roots
                    or any(agent_binding.base / "projects" != p.parent for p in self.test_roots)
                    or offline_adapter is not None or colibri_adapter is not None or provider_session is not None):
                raise ValueError('Isolated agent binding required')
        self._agent_binding = agent_binding
        self._colibri_adapter = colibri_adapter
        self._colibri_scope = colibri_scope
        self._provider_session = provider_session
        self._provider_workspace = provider_workspace
        self._offline_adapter = offline_adapter
        self._active = set()
        self._active_lock = threading.Lock()
        self._cloud_progress = {}
        self.drafts = recovery.Backlog()

    def capability(self):
        return {'available': bool(self.test_roots), 'mode': 'TEST' if self.test_roots else 'DISABLED',
                'references': dict(REFERENCES), 'label': 'TEST · локальный имитатор · без LLM'}

    def _require_root(self, root):
        if Path(root).resolve() not in self.test_roots:
            raise UltraChatError(403, 'test_turn_unavailable', 'TEST sending is disabled for this Workspace')

    def _require_test(self, root):
        self._require_root(root)
        if self._provider_workspace is not None:
            self._provider_workspace.check()  # registry + identity + audit + live authority on every operation
        elif self._provider_session is not None:
            self._provider_session.check()
        if self._colibri_scope is not None:
            self._colibri_scope.check()
        from .cloudru_transport import CloudRuTransport, REAL_MODE
        transport = getattr(self._offline_adapter, '_transport', None)
        if type(transport) is CloudRuTransport and transport.mode == REAL_MODE:
            transport.check_workspace()

    def _ordinary(self):
        from .ordinary_chat_bridge import OrdinaryCoreAdapter
        return type(self._offline_adapter) is OrdinaryCoreAdapter

    @contextlib.contextmanager
    def _session(self, root, workspace_id, chat_id, *, publish=False):
        from ordinary_chat_service import PreSendDenied
        self._require_root(root)  # Reject an unlisted root before opening its writer.
        authority = ((self._provider_session.root, self._provider_session.workspace_id)
                     if self._provider_workspace is not None else None)

        turn_access = self._provider_session.turn_access if self._provider_session else contextlib.nullcontext

        @contextlib.contextmanager
        def checked_writer():
            with core._existing_workspace_writer(root, workspace_id, authority_workspace=authority) as writer:
                with turn_access():
                    self._require_test(root)
                    yield writer

        try:
            session = (core._raw_publication_writer(root, workspace_id, chat_id, checked_writer=checked_writer,
                                                    read_access=turn_access)
                       if publish else checked_writer())
            with session as writer:
                _, metadata = core._require_chat_for_write(writer, chat_id)
                yield metadata
        except (UltraChatError, PreSendDenied):
            raise
        except core.ChatNotFoundError:
            raise UltraChatError(404, 'chat_not_found', 'Chat is not in this Workspace') from None
        except (OSError, ValueError, core.StorageWriteError, core.StorageReadError):
            raise UltraChatError(503, 'turn_storage_unavailable', 'Turn could not be verified or stored') from None

    @contextlib.contextmanager
    def _publication_session(self, root, workspace_id, chat_id, turn_id, *, accepting=False, cancelling=False):
        """Only drop our own preliminary session, before any acceptance, dispatch or settlement.

        Keep the lock for non-publishing paths, including terminal replay. When preparation
        is needed the caller reloads all authoritative state under the final lock.
        """
        with self._session(root, workspace_id, chat_id) as metadata:
            summary = runs.load_run_summary(root, turn_id, chat_id)
            turn = summary.get('turn') if isinstance(summary, dict) else None
            state = turn.get('state') if isinstance(turn, dict) else None
            prepare = state == 'ATTEMPTING' or (accepting and state in (None, 'ACCEPTING'))
            if cancelling and prepare:
                # A normal active cancellation must not wait for history. Only a durable
                # result (including a repaired pending event) can lead to assistant RAW.
                turn = self._load(root, workspace_id, chat_id, turn_id)
                prepare = False
                if turn['schema_version'] in (2, 3):
                    runs.recover_run_records(root, turn_id)
                    records = self._records(root, turn)
                    if turn['schema_version'] == 3:
                        terminal = self._colibri_evidence(turn, records)['terminal']
                        prepare = terminal is not None and terminal['state'] == 'SUCCEEDED'
                    elif not turn['cancel_requested']:
                        terminal = self._offline_evidence(turn, records)
                        prepare = terminal is not None and terminal[0] == 'SUCCEEDED'
            if not prepare:
                yield metadata
                return
        with self._session(root, workspace_id, chat_id, publish=True) as metadata:
            yield metadata

    def _body(self, body):
        from .chat_context_limits import question_bytes
        large = (isinstance(body,dict) and (body.get('config_ref')=='colibri-standard:v1'
                 or (body.get('config_ref')==OFFLINE_REF and getattr(self._offline_adapter,'standard',False))))
        try:
            text_size = len(body['text'].encode('utf-8')) if isinstance(body,dict) and isinstance(body.get('text'),str) else 0
        except UnicodeError:
            raise UltraChatError(400,'invalid_turn_request','Text must be valid Unicode') from None
        if (not isinstance(body, dict) or set(body) != {'idempotency_key', 'text', *REFERENCES}
                or not isinstance(body['idempotency_key'], str) or not KEY.fullmatch(body['idempotency_key'])
                or not isinstance(body['text'], str) or not body['text'].strip()
                or text_size > (question_bytes() if large else 2048)):
            raise UltraChatError(400, 'invalid_turn_request', 'Expected a small message and a stable retry key')
        if body['config_ref'] == OFFLINE_REF and self._offline_adapter is not None:
            if any(type(body[k]) is not str or not body[k].strip() or len(body[k]) > 256
                   for k in ('model_ref', 'context_ref')):
                raise UltraChatError(400, 'invalid_turn_reference', 'Invalid offline reference')
        elif body['config_ref'] == 'agent-read-offline:v1':
            if (type(body['model_ref']) is not str or not 0 < len(body['model_ref']) <= 256
                    or type(body['context_ref']) is not str or not body['context_ref'].startswith('agent:chat_')):
                raise UltraChatError(400, 'invalid_turn_reference', 'Invalid agent reference')
        elif body['config_ref'] in ('colibri-offline:v1', 'colibri-standard:v1'):
            from .colibri_turn import model_ref
            if (not model_ref(body['model_ref']) or type(body['context_ref']) is not str
                    or not body['context_ref'].startswith(
                        'standard:' if body['config_ref']=='colibri-standard:v1' else 'stage5:')
                    or len(body['context_ref']) > 256):
                raise UltraChatError(400, 'invalid_turn_reference', 'Invalid local reference')
        elif any(body[k] != v for k, v in REFERENCES.items()):
            raise UltraChatError(409, 'invalid_turn_reference', 'Only the explicit TEST references are allowed')
        return copy.deepcopy(body)

    def _load(self, root, workspace_id, chat_id, turn_id):
        if not isinstance(turn_id, str) or not TURN.fullmatch(turn_id):
            raise UltraChatError(400, 'invalid_turn_id', 'Invalid Turn ID')
        # Use the same validated, versioned index entry for locating the
        # summary and checking its binding, within the caller's Workspace lock.
        entry = runs.get_run_index_entry(root, turn_id)
        if not entry or entry.get('chat_id') != chat_id:
            raise UltraChatError(404, 'turn_not_found', 'Turn is not in this Chat')
        try:
            summary = runs._read_json(runs.audit_root(root) / entry['summary_path'])
        except FileNotFoundError:
            raise UltraChatError(404, 'turn_not_found', 'Turn is not in this Chat') from None
        if not isinstance(summary, dict):
            raise ValueError('Damaged RUN summary')
        turn = summary.get('turn')
        if turn is None:
            raise UltraChatError(409, 'turn_acceptance_incomplete', 'Repeat the original request to finish acceptance')
        if (not isinstance(turn, dict) or type(turn.get('schema_version')) is not int
                or turn['schema_version'] not in (1, 2, 3, 4)
                or summary.get('workspace_id') != workspace_id or turn.get('workspace_id') != workspace_id
                or turn.get('chat_id') != chat_id or not isinstance(turn.get('state'), str)
                or turn['state'] not in STATES
                or not isinstance(turn.get('idempotency_key'), str) or not KEY.fullmatch(turn['idempotency_key'])
                or not isinstance(turn.get('request_sha256'), str) or not re.fullmatch('[0-9a-f]{64}',turn['request_sha256'])
                or any(turn.get(k) != v for k, v in identities(workspace_id,chat_id,turn['idempotency_key']).items())
                or turn.get('turn_id') != turn_id or type(turn.get('cancel_requested')) is not bool):
            raise ValueError('Damaged Turn binding')
        if turn['schema_version'] == 1:
            if turn.get('references') != REFERENCES:
                raise ValueError('Damaged TEST references')
        elif turn['schema_version'] == 2:
            self._verify_offline_binding(root, summary, turn, entry)
        elif turn['schema_version'] == 4:
            self._agent_verify(root, summary, turn)
        else:
            from .colibri_turn import CONFIG_REF, STANDARD_CONFIG_REF, restore
            refs = turn.get('references')
            if (type(refs) is not dict or set(refs) != set(REFERENCES)
                    or refs['config_ref'] not in (CONFIG_REF, STANDARD_CONFIG_REF)
                    or refs['context_ref'] != ('standard:' if refs['config_ref'] == STANDARD_CONFIG_REF
                                               else 'stage5:') + chat_id
                    or turn.get('binding_sha256') != self._binding(turn)):
                raise ValueError('Damaged local Turn binding')
            restore(turn['prepared'], turn)
            entry = runs.get_run_index_entry(root, turn['run_id'])
            if (not entry or any(summary.get(k) != turn[k] or entry.get(k) != turn[k]
                                 for k in ('run_id','chat_id','task_block_id'))
                    or summary.get('run_status') != self._run_status(turn['state'])):
                raise ValueError('Damaged local RUN binding')
        return turn

    @staticmethod
    def _binding(turn):
        return _digest({k: v for k, v in turn.items()
                        if k not in {'state', 'cancel_requested', 'binding_sha256'}})

    def _verify_offline_binding(self, root, summary, turn, entry):
        # A reader without an adapter can validate/recover old v2 evidence.
        # _body still refuses v2 submission without an executable adapter.
        refs, snapshot = turn.get('references'), turn.get('prepared')
        if (type(refs) is not dict or set(refs) != set(REFERENCES)
                or refs['config_ref'] != OFFLINE_REF
                or any(type(refs[k]) is not str or not refs[k].strip() or len(refs[k]) > 256
                       for k in ('model_ref', 'context_ref'))
                or type(snapshot) is not dict
                or set(snapshot) != {'model', 'context', 'limits', 'request_ref'}
                or type(snapshot['model']) is not dict
                or snapshot['model'].get('model_id') != refs['model_ref']
                or not isinstance(snapshot['request_ref'], str)
                or not re.fullmatch('sha256:[0-9a-f]{64}', snapshot['request_ref'])
                or turn.get('binding_sha256') != self._binding(turn)):
            raise ValueError('Damaged offline request binding')
        from .cloudru_transport import BASE_URL, MODEL, MODEL_ID, MODE, REAL_MODE, bound_model
        admission = turn.get("ordinary_admission", {})
        if type(admission) is not dict:
            raise ValueError('Damaged admission')
        if admission.get('provider_mode') in ('REAL','CLOUDRU_REAL'):
            if (type(admission.get('wire_bytes')) is not int or admission['wire_bytes'] <= 0
                    or not isinstance(admission.get('wire_sha256'), str)
                    or not re.fullmatch('[a-f0-9]{64}', admission['wire_sha256'])
                    or type(admission.get('policy')) is not dict
                    or type(snapshot.get('context')) is not list or type(snapshot.get('limits')) is not dict):
                raise ValueError('Incomplete persisted request proof')
        if refs["model_ref"].startswith("cloudru_") or admission.get("provider_mode") in (MODE, REAL_MODE):
            # Old v2 admissions predate profile_id and only support the original model.
            expected = (bound_model(admission["profile_id"], snapshot["model"].get("provider_model_id"))
                        if "profile_id" in admission else MODEL)
            if (refs["model_ref"] != expected.model_id or snapshot["model"] != vars(expected)
                    or admission.get("endpoint") != BASE_URL + "/chat/completions"
                    or admission.get("provider_mode") not in (MODE, REAL_MODE)
                    or type(admission.get("profile_revision")) is not int):
                raise ValueError("Damaged Cloud.ru binding")
        for key in ('run_id', 'chat_id', 'task_block_id'):
            if summary.get(key) != turn[key] or not entry or entry.get(key) != turn[key]:
                raise ValueError('Damaged offline RUN identity')
        if summary.get('run_status') != self._run_status(turn['state']):
            raise ValueError('Damaged offline RUN status')

    @staticmethod
    def _run_status(state):
        return 'COMPLETED' if state == 'SUCCEEDED' else state if state in {'FAILED', 'CANCELLED', 'UNKNOWN'} else 'RUNNING'

    @staticmethod
    def _save(root, turn):
        runs.update_run_summary_index(root, turn['run_id'],
                                      {'turn': turn, 'run_status': TurnService._run_status(turn['state'])})

    @staticmethod
    def _event(root, turn, event, payload):
        return runs.append_run_record(root, turn['run_id'], source='SERVER', event=event,
                                      payload=payload, timestamp=time.time())

    @staticmethod
    def _producer(turn):
        if turn['schema_version'] == 4:
            return {'kind':'ordinary_chat_provider', 'provider':'agent_offline',
                    'run_id':turn['run_id'], 'turn_id':turn['turn_id'],
                    'model_id':turn['references']['model_ref'], 'model_display_name':'Агент · READ · OFFLINE',
                    'binding_sha256':turn['binding_sha256']}
        if turn['schema_version'] == 3:
            binding = turn['prepared']['binding']
            standard = turn['references']['config_ref'] == 'colibri-standard:v1'
            return {'kind':'ordinary_chat_provider' if standard else 'offline_chat_fixture',
                    'provider':'colibri','run_id':turn['run_id'],
                    'turn_id':turn['turn_id'],'model_id':binding['target_id'],
                    'model_display_name':binding['model_id'],'request_ref':turn['prepared']['request_ref'],
                    'binding_sha256':turn['binding_sha256']}
        if turn['schema_version'] == 2:
            mode = turn.get('ordinary_admission', {}).get('provider_mode')
            real = mode in ('REAL', 'CLOUDRU_REAL')
            cloudru = mode in ('CLOUDRU_OFFLINE', 'CLOUDRU_REAL')
            return {'kind': 'ordinary_chat_provider' if real else 'offline_chat_fixture', 'run_id': turn['run_id'], 'turn_id': turn['turn_id'],
                    'model_id': turn['references']['model_ref'],
                    'model_display_name': turn.get('model_display_name',
                        'GigaChat 4 Ultra' if cloudru else turn['references']['model_ref'] if real else 'TEST · S4A offline'),
                    **({'provider': 'cloudru'} if cloudru else {}),
                    'request_ref': turn['prepared']['request_ref'], 'binding_sha256': turn['binding_sha256']}
        return {'kind': 'test_imitation', 'run_id': turn['run_id'], 'turn_id': turn['turn_id'],
                'model_display_name': 'TEST · локальный имитатор'}

    @staticmethod
    def _raw(root, turn, role):
        message_id = turn[role+'_message_id']
        value = core.read_ultra_json_bounded(root, ('chats', turn['chat_id'], 'messages', message_id+'.json'), max_bytes=core._MAX_WRITER_JSON_BYTES)
        if (not isinstance(value, dict) or value.get('workspace_id') != turn['workspace_id'] or value.get('chat_id') != turn['chat_id']
                or value.get('message_id') != message_id or value.get('role') != ('user' if role == 'user' else 'assistant')
                or value.get('producer') != TurnService._producer(turn) or value.get('task_block_id') != turn['task_block_id']
                or (turn['schema_version'] in (2,3,4) and value.get('schema_version') != core.SCHEMA_VERSION)):
            raise ValueError('RAW identity mismatch')
        return value

    @staticmethod
    def _commit(root, turn, role, text):
        core.commit_raw_message(root, turn['chat_id'], turn[role+'_message_id'], role, text,
            expected_workspace_id=turn['workspace_id'], task_block_id=turn['task_block_id'],
            producer=TurnService._producer(turn))

    def _records(self, root, turn):
        return runs.load_stream_records(root, turn['run_id'], 'SERVER')

    def _result(self, root, turn):
        results = [r for r in self._records(root, turn) if r['event'] == 'turn_result']
        if not results: return None
        if len(results) != 1 or results[0]['payload'] != {'attempt_id':turn['attempt_id'],'answer':ANSWER}:
            raise ValueError('Result identity/content mismatch')
        return results[0]

    @staticmethod
    def _started(turn):
        if turn['schema_version'] == 4:
            return {'attempt_id':turn['attempt_id'], 'mode':'AGENT_READ_OFFLINE',
                    'binding_sha256':turn['binding_sha256']}
        if turn['schema_version'] == 3:
            from .colibri_turn import start
            return start(turn)
        payload = {'attempt_id': turn['attempt_id'], 'mode': 'TEST'}
        if turn['schema_version'] == 2:
            payload.update(mode='ORDINARY_REAL' if turn.get('ordinary_admission', {}).get('provider_mode') in ('REAL', 'CLOUDRU_REAL') else 'TEST_OFFLINE', request_ref=turn['prepared']['request_ref'],
                           binding_sha256=turn['binding_sha256'])
        return payload

    @staticmethod
    def _check_usage(usage):
        keys = ('prompt_tokens', 'completion_tokens', 'total_tokens')
        if (type(usage) is not dict or not {'status', *keys} <= set(usage)
                or set(usage) - {'status', *keys, 'reasoning_tokens', 'precached_prompt_tokens'}):
            raise ValueError('Invalid offline usage')
        cached = usage.get('precached_prompt_tokens')
        if cached is not None and (type(cached) is not int or cached < 0):
            raise ValueError('Invalid cached usage')
        reasoning = usage.get('reasoning_tokens')
        if reasoning is not None and (type(reasoning) is not int or reasoning < 0
                or type(usage.get('completion_tokens')) is not int or reasoning > usage['completion_tokens']):
            raise ValueError('Invalid nested reasoning usage')
        counts = [usage[key] for key in keys]
        if any(n is not None and (type(n) is not int or n < 0) for n in counts):
            raise ValueError('Invalid offline usage counts')
        known = sum(n is not None for n in counts)
        status = usage['status']
        if ((status == 'complete' and known == 3 and counts[0] + counts[1] == counts[2])
                or (status == 'partial' and known < 3)
                or (status in ('missing', 'invalid') and known == 0)):
            return
        raise ValueError('Invalid offline usage status')

    def _offline_evidence(self, turn, records):
        """Validate the v2 stream against the accepted request and projection."""
        events = [r['event'] for r in records]
        payloads = {r['event']: r['payload'] for r in records}
        if any(type(payload) is not dict for payload in payloads.values()):
            raise ValueError('Invalid offline event payload')
        start = self._started(turn)
        started = 'turn_started' in payloads
        order = ['turn_started'] if started else []
        state = turn['state']
        terminal = None
        if started and payloads['turn_started'] != start:
            raise ValueError('Offline start binding mismatch')
        if turn['cancel_requested']:
            if state not in ('CANCELLED', 'UNKNOWN') or (state == 'CANCELLED' and started):
                raise ValueError('Offline cancellation projection mismatch')
            if 'turn_cancel_requested' in payloads:
                order.append('turn_cancel_requested')
                if payloads['turn_cancel_requested'] != start:
                    raise ValueError('Offline cancellation binding mismatch')
            if started and 'turn_result_discarded' in payloads:
                order.append('turn_result_discarded')
                discarded = payloads['turn_result_discarded']
                self._check_usage(discarded.get('usage'))
                if discarded != {**start, 'usage': discarded['usage']}:
                    raise ValueError('Offline discarded result binding mismatch')
        else:
            for event in ('turn_result', 'turn_failed', 'turn_uncertain'):
                if event not in payloads:
                    continue
                order.append(event)
                payload = payloads[event]
                outcome, execution = payload.get('outcome'), payload.get('execution')
                mapped = OFFLINE_OUTCOMES.get((outcome, execution)) if isinstance(outcome, str) and isinstance(execution, str) else None
                if (not started or mapped is None or mapped[0] != event or terminal is not None
                        or state not in ('ATTEMPTING', mapped[1])):
                    raise ValueError('Offline terminal projection mismatch')
                answer = payload.get('answer')
                if event == 'turn_result':
                    if type(answer) is not str or not answer.strip() or len(answer.encode('utf-8')) > turn['prepared']['limits']['max_response_bytes']:
                        raise ValueError('Invalid offline answer')
                elif answer is not None:
                    raise ValueError('Answer on unsuccessful offline result')
                self._check_usage(payload.get('usage'))
                diagnostic = {'diagnostic_code': payload['diagnostic_code']} if 'diagnostic_code' in payload else {}
                model_version = {'response_model': payload['response_model']} if 'response_model' in payload else {}
                if model_version:
                    from gigachat_runtime import response_model_allowed
                    contract = turn.get('ordinary_admission', {}).get('model_contract', {})
                    if not response_model_allowed(contract, model_version['response_model']):
                        raise ValueError('Unapproved provider model version')
                if diagnostic and diagnostic['diagnostic_code'] not in DIAGNOSTICS:
                    raise ValueError('Invalid diagnostic code')
                if payload != {**start, 'outcome': outcome, 'execution': execution,
                               'usage': payload['usage'], 'answer': answer, **diagnostic, **model_version}:
                    raise ValueError('Offline result binding mismatch')
                terminal = mapped[1], payload
            if terminal is None and (state not in ('ACCEPTING', 'READY', 'ATTEMPTING')
                                     or (started and state != 'ATTEMPTING')):
                raise ValueError('Offline execution projection mismatch')
        if events != order:
            raise ValueError('Unexpected offline event order or multiplicity')
        return terminal

    def _view(self, root, turn, *, records=None, progress=None):
        state = turn['state']
        if records is None:
            records = self._records(root, turn)  # verify checksums/tails even in a terminal projection
        if turn['schema_version'] == 4:
            return self._agent_view(root, turn, records)
        if turn['schema_version'] == 3:
            return self._colibri_view(root, turn, records)
        offline = turn['schema_version'] == 2
        terminal = self._offline_evidence(turn, records) if offline else None
        events = [r['event'] for r in records]
        allowed = {'turn_started','turn_result','turn_failed','turn_cancel_requested','turn_result_discarded'}
        if not offline and (any(event not in allowed for event in events)
                or any(events.count(event)>1 for event in allowed)
                or (state in {'ACCEPTING','READY'} and events)
                or (state=='CANCELLED' and 'turn_started' in events)
                or ('turn_result' in events and ('turn_started' not in events or 'turn_failed' in events))
                or ('turn_failed' in events and 'turn_started' not in events)
                or (state=='FAILED' and 'turn_failed' not in events)
                or (turn['cancel_requested'] and state not in {'CANCELLED','UNKNOWN'})):
            raise ValueError('Turn projection contradicts durable execution facts')
        if state != 'ACCEPTING':
            user = self._raw(root, turn, 'user')
            request = dict(idempotency_key=turn['idempotency_key'],text=user.get('original_text'),**turn['references'])
            if _digest(request) != turn['request_sha256']: raise ValueError('User RAW mismatch')
        if offline and state not in ('ACCEPTING', 'SUCCEEDED'):
            try:
                assistant = self._raw(root, turn, 'assistant')
            except core.StorageReadError as error:
                if error.code != 'missing':
                    raise
            else:
                if not terminal or terminal[0] != 'SUCCEEDED' or assistant.get('original_text') != terminal[1]['answer']:
                    raise ValueError('Offline assistant RAW lacks a matching durable result')
        answer = None
        if state == 'SUCCEEDED':
            answer = terminal[1]['answer'] if offline else ANSWER
            if (turn['cancel_requested'] or (not offline and self._result(root,turn) is None)
                    or self._raw(root,turn,'assistant').get('original_text') != answer):
                raise ValueError('Success not backed by result and RAW')
        if state == 'ATTEMPTING' and not self._is_active(root, turn): state = 'UNKNOWN'
        view = {**{k:turn[k] for k in ('turn_id','run_id','attempt_id','user_message_id','assistant_message_id','idempotency_key')},
                'state':state,'cancel_requested':turn['cancel_requested'],'references':dict(turn['references']),
                'answer':answer,'mode':'TEST'}
        if offline and state == 'SUCCEEDED':
            view['completed_at'] = next(r['timestamp'] for r in records if r['event'] == 'turn_result')
        if offline:
            discarded = next((r['payload'] for r in records if r['event'] == 'turn_result_discarded'), None)
            view.update(mode='TEST_OFFLINE', request_ref=turn['prepared']['request_ref'],
                        usage=terminal[1]['usage'] if terminal else discarded['usage'] if discarded else None)
            provider_mode = turn.get('ordinary_admission', {}).get('provider_mode')
            if provider_mode in ('REAL', 'PROTOCOL_TEST', 'CLOUDRU_OFFLINE', 'CLOUDRU_REAL'):
                view['execution_mode'] = provider_mode
            if provider_mode in ('CLOUDRU_OFFLINE', 'CLOUDRU_REAL'):
                view['provider'] = 'cloudru'
            if (provider_mode in ('REAL', 'PROTOCOL_TEST', 'CLOUDRU_OFFLINE', 'CLOUDRU_REAL')
                    and state == 'ATTEMPTING' and not turn['cancel_requested'] and terminal is None):
                key = (str(Path(root).resolve()), turn['turn_id'])
                with self._active_lock:
                    guard = self._cloud_progress.get(key)
                    parts = guard._draft.parts if guard else None
                    if parts:
                        view.update(guard._draft.status())
                        # Count validated fragments, independent of UTF-8/UTF-16 widths.
                        # Each reader keeps its own cursor. No client can consume another's prefix.
                        if progress is not None and 0 <= progress <= len(parts):
                            view['progress_from'] = progress
                        view['progress_cursor'] = len(parts)
                        tail = parts[view.get('progress_from', 0):]
                    else:
                        tail = None
                if tail is not None:
                    view['partial_answer'] = ''.join(tail)
            if (state in ('UNKNOWN', 'FAILED') and 'turn_started' in events
                    and provider_mode in ('REAL','PROTOCOL_TEST','CLOUDRU_OFFLINE','CLOUDRU_REAL')):
                with self._active_lock:
                    guard = self._cloud_progress.get((str(Path(root).resolve()), turn['turn_id']))
                    if guard and guard._draft.parts:
                        view.update(guard._draft.status(), draft_answer=''.join(guard._draft.parts))
                if 'draft_answer' not in view:
                    view.update(self.drafts.read(recovery.identity(root, turn)))
            evm_profile = turn.get('ordinary_admission', {}).get('evm_profile')
            if provider_mode in ('REAL','CLOUDRU_REAL') and type(evm_profile) is dict:
                view['evm_profile'] = evm_profile
            if terminal and 'diagnostic_code' in terminal[1]:
                view['diagnostic_code'] = terminal[1]['diagnostic_code']
            if terminal and 'response_model' in terminal[1]:
                view['response_model'] = terminal[1]['response_model']
        return view

    def _colibri_evidence(self, turn, records):
        from .colibri_turn import evidence
        from .colibri_bridge_transport import BridgeFault
        try:
            return evidence(turn, records)
        except (BridgeFault, KeyError, TypeError, UnicodeError):
            raise ValueError('Invalid local evidence') from None

    def _colibri_view(self, root, turn, records):
        from .colibri_turn import restore
        f, req = restore(turn['prepared'], turn)
        ev = self._colibri_evidence(turn, records)
        if turn['state'] != 'ACCEPTING':
            user = self._raw(root, turn, 'user')
            request = dict(idempotency_key=turn['idempotency_key'],text=user['original_text'],**turn['references'])
            if _digest(request) != turn['request_sha256'] or req['messages'][-1]['content'] != user['original_text']:
                raise ValueError('Local user RAW mismatch')
        try:
            assistant = self._raw(root, turn, 'assistant')
        except core.StorageReadError as error:
            if error.code != 'missing':
                raise
            assistant = None
        terminal = ev['terminal']
        if assistant is not None and (not terminal or terminal['state'] != 'SUCCEEDED'
                                       or assistant['original_text'] != ev['answer']):
            raise ValueError('Local assistant RAW lacks a verified success')
        state = turn['state']
        if state == 'SUCCEEDED' and assistant is None:
            raise ValueError('Local success lacks assistant RAW')
        owner_unverified = state == 'ATTEMPTING' and not self._is_active(root, turn)
        if owner_unverified:
            # This process cannot prove another process has finished. Show
            # UNKNOWN read-only; never re-dispatch or mutate another owner.
            state = 'UNKNOWN'
        return {**{k:turn[k] for k in ('turn_id','run_id','attempt_id','user_message_id',
                    'assistant_message_id','idempotency_key')},
                'state':state,'cancel_requested':turn['cancel_requested'],
                'owner_unverified':owner_unverified,
                'references':dict(turn['references']),
                'mode':'ORDINARY' if turn['references']['config_ref']=='colibri-standard:v1' else 'TEST_OFFLINE',
                'execution_mode':'COLIBRI_STANDARD' if turn['references']['config_ref']=='colibri-standard:v1' else 'COLIBRI_OFFLINE',
                'provider':'colibri','request_ref':turn['prepared']['request_ref'],
                **({'completed_at': next(r['timestamp'] for r in records if r['event']=='turn_bridge_terminal')}
                   if state == 'SUCCEEDED' else {}),
                'target_id':f.target_id,'instance_id':f.instance_id,
                'model_id':f.model_id,'manager_id':f.manager_id,'slot_id':f.slot_id,
                'display_name':f.display_name,'manager_name':f.manager_name,
                'engine':ev['engine'],'event_count':ev['event_count'],
                'answer':ev['answer'] if state == 'SUCCEEDED' else None,
                'partial_answer':ev['answer'] if state != 'SUCCEEDED' else None,
                'reasoning':ev['reasoning'],'usage':ev['usage'],'telemetry':ev['telemetry'],
                'cancel_ack':ev['cancel_ack']['ack'] if ev['cancel_ack'] else None,
                'remote_state':terminal['remote_state'] if terminal else None,
                'diagnostic_code':terminal['error_code'] if terminal else None,
                'ttft_ms':terminal['ttft_ms'] if terminal else None,
                'elapsed_ms':terminal['elapsed_ms'] if terminal else None}

    def _settle_colibri(self, root, turn):
        records = self._records(root, turn)
        view = self._colibri_view(root, turn, records)
        ev = self._colibri_evidence(turn, records)
        if turn['state'] == 'ATTEMPTING' and ev['terminal'] is not None:
            state = ev['terminal']['state']
            if state == 'SUCCEEDED':
                self._commit(root, turn, 'assistant', ev['answer'])
            turn['state'] = state
            self._save(root, turn)
            return self._view(root, self._load(root, turn['workspace_id'], turn['chat_id'], turn['turn_id']))
        return view

    def _verified_success(self, root, turn, payload):
        """Check committed proof without a credential, current model selection or sender."""
        from .ordinary_chat_test_adapter import OfflineTestAdapter
        from . import cloudru_transport
        import ordinary_chat_service as chat
        import ultra_budget_policy as policy
        from ultra_budget_ledger import BudgetLedger

        admission = turn['ordinary_admission']
        text = self._raw(root, turn, 'user')['original_text']
        snapshot = turn['prepared']
        request = OfflineTestAdapter.restore(snapshot, turn['references'], text)
        if admission.get('provider_mode') in ('CLOUDRU_REAL', 'CLOUDRU_OFFLINE'):
            if not cloudru_transport.verify(request, model=request.model):
                return False
            wire = policy.serialize_request_body(cloudru_transport.payload(request))
        else:
            if request != chat.prepare_request(model_id=turn['references']['model_ref'],
                    context=snapshot['context'], user_text=text, context_ref=request.context_ref,
                    limits=request.limits):
                return False
            body = request.payload
            if admission.get('stream') is True:
                body = {**body, 'stream': True}
            wire = policy.serialize_request_body(body)
        receipt, saved = BudgetLedger(root, turn['workspace_id']).reservation(turn['attempt_id'])
        record = receipt.record
        usage = payload['usage']
        if usage.get('status') != 'complete':
            return False
        counts = {k: usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens')}
        if usage.get('precached_prompt_tokens') is not None:
            counts['precached_prompt_tokens'] = usage['precached_prompt_tokens']
        status, expected, _ = policy.validate_usage(counts)
        return (not turn['cancel_requested'] and status == 'KNOWN'
                and receipt.record.attempt_id == turn['attempt_id']
                and record.state == policy.KNOWN_TERMINAL and not record.anomalies
                and record.terminal_events == (('completed', expected),)
                and record.provider_model_id == request.model.provider_model_id
                and admission['wire_bytes'] == len(wire)
                and admission['wire_sha256'] == hashlib.sha256(wire).hexdigest()
                and saved == self._bound_envelope(turn, admission, wire, request.model))

    def resume_ordinary(self, root, workspace_id, chat_id, turn_id, registered):
        """Startup only. Recheck the index candidate under both ownership and publication locks."""
        from .colibri_owner_lease import claim, OwnerLeaseBusy, OwnerLeaseUnavailable
        with self._read_session(root, workspace_id, chat_id):
            candidate = self._load(root, workspace_id, chat_id, turn_id)
            if (candidate['schema_version'] != 2 or candidate['state'] != 'ATTEMPTING'
                    or candidate['cancel_requested']
                    or candidate.get('ordinary_admission', {}).get('provider_mode') not in ('REAL','CLOUDRU_REAL')):
                return
            terminal = self._offline_evidence(candidate, self._records(root, candidate))
            if not terminal or terminal[0] != 'SUCCEEDED':
                return
        try:
            with claim(root, turn_id), self._publication_session(root, workspace_id, chat_id, turn_id):
                current = self._load(root, workspace_id, chat_id, turn_id)
                if current != candidate or not registered():
                    return
                return self._settle_offline(root, current, owner_lease=True)
        except (OwnerLeaseBusy, OwnerLeaseUnavailable):
            return

    def _settle_offline(self, root, turn, *, owner_lease=False):
        records = self._records(root, turn)
        view = self._view(root, turn, records=records)
        if turn['state'] == 'ATTEMPTING' and not turn['cancel_requested']:
            terminal = self._offline_evidence(turn, records)
            if terminal:
                state, payload = terminal
                if state == 'SUCCEEDED':
                    if (turn.get('ordinary_admission', {}).get('provider_mode') in ('REAL','CLOUDRU_REAL')
                            and not self._is_active(root, turn)):
                        if not owner_lease:
                            # An explicit repeat or Stop may meet an owner in
                            # another instance. It cannot publish for that owner.
                            from .colibri_owner_lease import claim, OwnerLeaseBusy, OwnerLeaseUnavailable
                            try:
                                with claim(root, turn['turn_id']):
                                    return self._settle_offline(root, turn, owner_lease=True)
                            except (OwnerLeaseBusy, OwnerLeaseUnavailable):
                                return view
                        if not self._verified_success(root, turn, payload):
                            return view
                    self._commit(root, turn, 'assistant', payload['answer'])
                turn['state'] = state
                self._save(root, turn)
                saved = self._load(root, turn['workspace_id'], turn['chat_id'], turn['turn_id'])
                result = self._view(root, saved)
                if state == 'SUCCEEDED' and turn.get('ordinary_admission') and not self._is_active(root, turn):
                    key = recovery.identity(root, saved)
                    self.drafts.forget(key)
                    recovery.discard(key)
                return result
        return view

    def _is_active(self, root, turn):
        with self._active_lock: return (str(Path(root).resolve()),turn['turn_id']) in self._active

    @contextlib.contextmanager
    def _read_session(self, root, workspace_id, chat_id):
        from .workspace_registry import WorkspaceRegistryError
        scope = self._provider_workspace or self._colibri_scope
        try:
            if (Path(root).resolve() not in self.test_roots
                    or (scope is not None and (Path(root) != scope.root or workspace_id != scope.workspace_id
                        or scope.registry.find_by_root(scope.root) is None))):
                raise UltraChatError(403, 'test_turn_unavailable', 'Turn reading is disabled for this Workspace')
            with read_chat_snapshot(root, workspace_id, chat_id) as metadata:
                yield metadata
        except (WorkspaceRegistryError, OSError, ValueError, TypeError, KeyError,
                core.StorageReadError, core.StorageWriteError):
            raise UltraChatError(503, "turn_storage_unavailable", "Turn could not be verified") from None

    def get(self, root, workspace_id, chat_id, turn_id):
        with self._read_session(root, workspace_id, chat_id):
            return self._view(root, self._load(root,workspace_id,chat_id,turn_id))

    def lookup(self, root, workspace_id, chat_id, key, *, progress=None):
        if not isinstance(key,str) or not KEY.fullmatch(key):
            raise UltraChatError(400,'invalid_turn_request','Invalid retry key')
        turn_id = identities(workspace_id, chat_id, key)['turn_id']
        if progress is None:
            return self.get(root, workspace_id, chat_id, turn_id)
        with self._read_session(root, workspace_id, chat_id):
            return self._view(root, self._load(root, workspace_id, chat_id, turn_id), progress=progress)

    def recover_existing_ordinary(self, root, workspace_id, chat_id, body, *, provider_mode):
        """Reconcile already-started work without constructing a provider sender."""
        key = body['idempotency_key']
        raw = body['text']
        try:
            from .chat_context_limits import question_bytes
            valid_text = type(raw) is str and raw.strip() and len(raw.encode('utf-8')) <= question_bytes()
        except UnicodeError:
            valid_text = False
        if type(key) is not str or not KEY.fullmatch(key) or not valid_text:
            raise UltraChatError(400, 'invalid_turn_request', 'Expected a small message and a stable retry key')
        turn_id = identities(workspace_id, chat_id, key)['turn_id']
        with self._publication_session(root, workspace_id, chat_id, turn_id):
            try:
                turn = self._load(root, workspace_id, chat_id, turn_id)
            except UltraChatError as exc:
                if exc.code in ('turn_not_found', 'turn_acceptance_incomplete'):
                    return None
                raise
            if (turn['schema_version'] != 2
                    or turn.get('ordinary_admission', {}).get('provider_mode') != provider_mode):
                raise UltraChatError(403, 'ordinary_real_hold', 'Turn belongs to a different execution mode')
            if _digest({**turn['references'], **body}) != turn['request_sha256']:
                raise UltraChatError(409, 'idempotency_conflict', 'This key already belongs to different content')
            if turn['state'] in ('ACCEPTING', 'READY'):
                return None
            runs.recover_run_records(root, turn['run_id'])
            return self._settle_offline(root, turn)

    def submit(self, root, workspace_id, chat_id, body):
        body = self._body(body)
        with contextlib.ExitStack() as permits:
            return self._submit(root, workspace_id, chat_id, body, permits)

    def _submit(self, root, workspace_id, chat_id, body, permits):
        ids = identities(workspace_id, chat_id, body['idempotency_key'])
        offline = body['config_ref'] == OFFLINE_REF
        local = body['config_ref'] in ('colibri-offline:v1', 'colibri-standard:v1')
        agent = body['config_ref'] == 'agent-read-offline:v1'
        with self._publication_session(root, workspace_id, chat_id, ids['turn_id'], accepting=True) as metadata:
            summary = runs.load_run_summary(root, ids['run_id'], chat_id)
            if summary is not None and not isinstance(summary, dict):
                raise ValueError('Damaged RUN summary')
            snapshot = None
            previous = summary.get('turn') if summary else None
            # Recheck the selection in the same writer transaction as the first
            # acceptance. The earlier HTTP check cannot fence a second window.
            native = offline and self._ordinary() and self._offline_adapter.standard
            bridge = local and self._colibri_adapter is not None and self._colibri_adapter.standard
            if previous is None and (native or bridge) and body['context_ref'].startswith(('stage5:', 'standard:')):
                if metadata.get('ordinary_chat_model', body['model_ref']) != body['model_ref']:
                    raise UltraChatError(409, 'ordinary_model_selection_changed', 'Chat model changed before acceptance')
            if previous is None and offline and self._ordinary():
                self._offline_adapter.configure(metadata)
            if previous is None and local and self._colibri_adapter is not None and self._colibri_adapter.standard:
                from .chat_context_limits import preferences
                self._colibri_adapter.settings = preferences(metadata)
            if (offline and self._ordinary() and
                    (previous is None or previous.get('state') in ('ACCEPTING','READY'))):
                # Guarantee space for the entire accepted stream, even if the
                # disk goes offline immediately after physical dispatch.
                amount = (previous['prepared']['limits']['max_response_bytes'] if previous
                          else self._offline_adapter._limits.max_response_bytes)
                ticket = (os.path.normcase(os.path.abspath(root)), workspace_id, chat_id, ids['turn_id'])
                try:
                    permits.enter_context(self.drafts.reserve(ticket, amount))
                except BufferError:
                    raise UltraChatError(409, 'recovery_buffer_full',
                        'Часть ответа пока не сохранена. Дождитесь записи перед новой отправкой.') from None
            if offline and (summary is None or summary.get('turn') is None):
                if self._ordinary():
                    # Check headroom for both question and answer before the
                    # first reservation. Imported sequences can be higher, so
                    # the authoritative RAW writer still checks at publication.
                    from .ultra_chat import _chat_metadata_bytes
                    reserved = metadata.get('raw_seq_reserved', 0)
                    if type(reserved) is not int or reserved < 0:
                        raise ValueError('Invalid RAW reservation')
                    _chat_metadata_bytes(core, {**metadata, 'raw_seq_reserved': reserved + 2})
                try:
                    snapshot = self._offline_adapter.freeze(body)
                except ValueError:
                    raise UltraChatError(400, 'invalid_offline_request', 'Offline request could not be prepared') from None
            if local and (summary is None or summary.get('turn') is None):
                if self._colibri_adapter is None:
                    raise UltraChatError(403,'local_provider_unavailable','Local provider is not enabled')
                snapshot = self._colibri_adapter.freeze(body, ids, chat_id)
            if agent and (summary is None or summary.get('turn') is None):
                if self._agent_binding is None or self._agent_binding.model != body['model_ref']:
                    raise UltraChatError(403, 'agent_capability_unavailable', 'Tool Calling is not admitted')
                index = runs.load_workspace_run_index(root)
                for other_id, entry in index['runs'].items():
                    if entry.get('chat_id') != chat_id or other_id == ids['run_id']:
                        continue
                    other = runs.load_run_summary(root, other_id, chat_id)
                    if other and other.get('turn', {}).get('state') in ('ACCEPTING','READY','ATTEMPTING'):
                        raise UltraChatError(409, 'test_chat_busy', 'Wait for the active Chat Turn')
                permit = self._agent_binding.check(root, workspace_id, chat_id)
                snapshot = dict(model=body['model_ref'], scope=permit['scope'], revision=permit['revision'],
                                context=self._agent_context_loader())
            create_with_turn = summary is None and offline and self._ordinary()
            if summary is None and not create_with_turn:
                runs.create_run_summary(root, workspace_id, chat_id, ids['task_block_id'], ids['run_id'])
                summary = runs.load_run_summary(root, ids['run_id'], chat_id)
            if not create_with_turn and (not isinstance(summary, dict) or summary.get('workspace_id') != workspace_id):
                raise ValueError('Missing or foreign RUN')
            if create_with_turn or summary.get('turn') is None:
                turn = dict(schema_version=1,workspace_id=workspace_id,chat_id=chat_id,**ids,
                            idempotency_key=body['idempotency_key'],request_sha256=_digest(body),
                            references=dict(REFERENCES),state='ACCEPTING',cancel_requested=False)
                if offline:
                    turn.update(schema_version=2, prepared=snapshot, references={k: body[k] for k in REFERENCES})
                    if self._ordinary():
                        prepared = self._offline_adapter.restore(snapshot, turn['references'], body['text'])
                        turn['ordinary_admission'] = self._offline_adapter.admission_snapshot(prepared)
                        label = getattr(self._offline_adapter, 'presentation_name', None)
                        if label is not None:
                            turn['model_display_name'] = label
                    turn['binding_sha256'] = self._binding(turn)
                elif agent:
                    turn.update(schema_version=4, prepared=snapshot, references={k: body[k] for k in REFERENCES})
                    turn['binding_sha256'] = self._binding(turn)
                elif local:
                    turn.update(schema_version=3, prepared=snapshot, references={k: body[k] for k in REFERENCES})
                    turn['binding_sha256'] = self._binding(turn)
                if create_with_turn:
                    # An interrupted index commit can be resumed. RAW is still
                    # published only after the bound ACCEPTING summary is verified.
                    runs.create_run_summary(root, workspace_id, chat_id, turn['task_block_id'], turn['run_id'],
                                            initial_turn=turn)
                else:
                    self._save(root,turn)
            turn = self._load(root,workspace_id,chat_id,ids['turn_id'])
            if turn['request_sha256'] != _digest(body):
                raise UltraChatError(409,'idempotency_conflict','This key already belongs to different content')
            # This explicit repeat may repair an interrupted append, never execute a started attempt again.
            runs.recover_run_records(root,turn['run_id'])
            if turn['state'] == 'ACCEPTING':
                if offline or local or agent:
                    self._view(root, turn)
                self._commit(root,turn,'user',body['text'])
                turn['state']='READY'; self._save(root,turn)
            if turn['state'] == 'ATTEMPTING':
                if agent:
                    return self._settle_agent(root, turn)
                if local:
                    return self._settle_colibri(root, turn)
                if offline:
                    return self._settle_offline(root, turn)
                if not turn['cancel_requested'] and self._result(root,turn):
                    self._commit(root,turn,'assistant',ANSWER)
                    turn['state']='SUCCEEDED'; self._save(root,turn)
                return self._view(root,turn)
            if turn['state'] != 'READY': return self._view(root,turn)
        return self._execute(root,workspace_id,chat_id,ids['turn_id'])

    @staticmethod
    def _imitate():
        """Fixed local reply. No transport dispatch, plugin/model lookup or external execution."""
        return ANSWER

    def _execute(self, root, workspace_id, chat_id, turn_id):
        # A dedicated Ordinary adapter cannot execute local or agent Turns.
        # Do the READY check once in the same writer as ATTEMPTING.
        if self._ordinary():
            return self._execute_owned(root, workspace_id, chat_id, turn_id)
        # Claim an OS-held owner lease BEFORE the durable ATTEMPTING transition.
        # The lease spans external HTTP/streaming and terminal persistence; a
        # crashed process loses its lock, not its immutable request identity.
        with self._session(root,workspace_id,chat_id):
            turn=self._load(root,workspace_id,chat_id,turn_id)
            local=turn['schema_version'] in (3,4)
        if local:
            return self._execute_owned(root, workspace_id, chat_id, turn_id)
        return self._execute_bound(root,workspace_id,chat_id,turn_id)

    def _execute_owned(self, root, workspace_id, chat_id, turn_id):
        from .colibri_owner_lease import claim,OwnerLeaseBusy,OwnerLeaseUnavailable
        try:
            with claim(root,turn_id):
                return self._execute_bound(root,workspace_id,chat_id,turn_id)
        except OwnerLeaseBusy:
            with self._session(root,workspace_id,chat_id):
                return self._view(root,self._load(root,workspace_id,chat_id,turn_id))
        except OwnerLeaseUnavailable:
            raise UltraChatError(503,'local_owner_lock_unavailable',
                                 'Local owner lock could not be verified') from None

    def _execute_bound(self, root, workspace_id, chat_id, turn_id):
        active_key = (str(Path(root).resolve()),turn_id)
        with self._session(root,workspace_id,chat_id):
            turn = self._load(root,workspace_id,chat_id,turn_id)
            if turn['state'] != 'READY': return self._view(root,turn)
            if self._ordinary() and turn['schema_version'] != 2:
                raise ValueError('Ordinary adapter requires a bound v2 Turn')
            self._view(root,turn)  # validate the accepted RAW again immediately before reserving execution
            offline = turn['schema_version'] == 2
            local = turn['schema_version'] == 3
            agent = turn['schema_version'] == 4
            if agent:
                if self._agent_binding is None:
                    raise UltraChatError(403, 'agent_capability_unavailable', 'Tool Calling is not admitted')
                self._agent_binding.check(root, workspace_id, chat_id, turn['prepared']['revision'])
                prepared = None
            elif local:
                from .colibri_turn import restore
                if self._colibri_adapter is None:
                    raise UltraChatError(403,'local_provider_unavailable','Local provider is not enabled')
                prepared, _ = restore(turn['prepared'],turn)
            else:
                prepared = (self._offline_adapter.restore(turn['prepared'], turn['references'],
                       self._raw(root, turn, 'user')['original_text']) if offline else None)
            turn['state']='ATTEMPTING'; self._save(root,turn)
            start = self._started(turn)
            self._event(root,turn,'turn_started',start)
            with self._active_lock: self._active.add(active_key)
        try:
            if agent:
                return self._execute_agent(root, workspace_id, chat_id, turn_id)
            if local:
                return self._execute_colibri(root, workspace_id, chat_id, turn_id, start, prepared)
            if offline:
                return self._execute_offline(root, workspace_id, chat_id, turn_id, start, prepared)
            try:
                answer = self._imitate()  # outside the shared lock; cancellation remains possible
                if answer != ANSWER: raise ValueError('Unexpected TEST answer')
            except Exception:
                with self._session(root,workspace_id,chat_id):
                    turn=self._load(root,workspace_id,chat_id,turn_id)
                    if not turn['cancel_requested']:
                        self._event(root,turn,'turn_failed',{'attempt_id':turn['attempt_id']})
                        turn['state']='FAILED'; self._save(root,turn)
                    return self._view(root,turn)
            with self._session(root, workspace_id, chat_id, publish=True):
                turn=self._load(root,workspace_id,chat_id,turn_id)
                if turn['state'] != 'ATTEMPTING' or turn['cancel_requested']:
                    self._event(root,turn,'turn_result_discarded',{'attempt_id':turn['attempt_id']})
                    return self._view(root,turn)
                self._event(root,turn,'turn_result',{'attempt_id':turn['attempt_id'],'answer':answer})
                self._commit(root,turn,'assistant',answer)
                turn['state']='SUCCEEDED'; self._save(root,turn)
                return self._view(root,turn)
        finally:
            with self._active_lock:
                self._active.discard(active_key)
                self._cloud_progress.pop(active_key, None)

    def _ordinary_envelope(self, root, turn, prepared, wire):
        import ordinary_chat_service as chat
        accepted = turn.get('ordinary_admission')
        current = self._offline_adapter.admission_snapshot(prepared)
        restored = self._offline_adapter.restore(turn['prepared'], turn['references'],
                                                 self._raw(root, turn, 'user')['original_text'])
        if (type(wire) is not bytes or accepted != current or restored != prepared
                or wire != self._offline_adapter.wire(restored)
                or not self._offline_adapter.valid_model(prepared)):
            raise chat.PreSendDenied('ordinary_binding_changed')
        return self._bound_envelope(turn, accepted, wire, prepared.model)

    @staticmethod
    def _bound_envelope(turn, accepted, wire, model):
        binding = dict(run_id=turn['run_id'], chat_id=turn['chat_id'], turn_id=turn['turn_id'],
                       logical_call_id='ordinary:'+_digest(dict(admission=accepted,
                           workspace=turn['workspace_id'], chat=turn['chat_id'], attempt=turn['attempt_id'],
                         binding=turn['binding_sha256'], model=vars(model))))
        return dict(policy=accepted['policy'], route_id='ordinary_chat', wire_utf8=wire.decode('utf-8'),
                    context=dict(scope_id=turn['attempt_id'], final_audit_enabled=False), binding=binding)

    def _ordinary_admit(self, root, workspace_id, chat_id, turn_id, start, prepared, wire):
        import ordinary_chat_service as chat
        import ultra_budget_policy as policy
        from ultra_budget_ledger import BudgetLedger, LedgerDenied, Receipt
        marking = False
        try:
            with self._session(root, workspace_id, chat_id):
                turn = self._load(root, workspace_id, chat_id, turn_id)
                self._view(root, turn)
                if (turn['state'] != 'ATTEMPTING' or turn['cancel_requested']
                        or self._started(turn) != start or not self._is_active(root, turn)):
                    raise chat.PreSendDenied('ordinary_owner_or_cancel')
                envelope = self._ordinary_envelope(root, turn, prepared, wire)
                ledger = BudgetLedger(root, workspace_id)
                # reserve validates the enrolled ledger under its write lock
                # before changing it. It cannot initialize or replace prior facts.
                receipt = ledger.reserve(turn['attempt_id'], envelope['policy'], 'ordinary_chat', wire,
                    policy.RunContext(**envelope['context']), envelope['binding'])
                proof, saved = ledger.reservation(turn['attempt_id'])
                if (type(receipt) is not Receipt or receipt.replayed is not False
                        or receipt.record.state != policy.RESERVED or saved != envelope
                        or proof.record != receipt.record or proof.revision != receipt.revision):
                    raise chat.PreSendDenied('ordinary_reserve_not_fresh')
                marking = True
                sent = ledger.mark_sent(turn['attempt_id'])
                proof, saved = ledger.reservation(turn['attempt_id'])
                if (type(sent) is not Receipt or sent.replayed is not False or sent.record.state != policy.SENT
                        or proof.record != sent.record or proof.revision != sent.revision or saved != envelope):
                    raise chat.PreSendUncertain('ordinary_sent_not_verified')
                latest = self._load(root, workspace_id, chat_id, turn_id)
                if (latest['state'] != 'ATTEMPTING' or latest['cancel_requested']
                        or self._started(latest) != start
                        or self._ordinary_envelope(root, latest, prepared, wire) != envelope):
                    raise chat.PreSendUncertain('ordinary_binding_changed_after_commit')
        except chat.PreSendDenied:
            raise
        except Exception:
            if marking:
                raise chat.PreSendUncertain('ordinary_sent_commit_uncertain') from None
            raise chat.PreSendDenied('ordinary_admission_unavailable') from None

    def _ordinary_recheck(self, root, workspace_id, chat_id, turn_id, start, prepared, wire):
        import ultra_budget_policy as policy
        from ultra_budget_ledger import BudgetLedger
        with self._session(root, workspace_id, chat_id):
            turn = self._load(root, workspace_id, chat_id, turn_id)
            if (turn['state'] != 'ATTEMPTING' or turn['cancel_requested']
                    or self._started(turn) != start or not self._is_active(root, turn)):
                raise ValueError('inactive_owner')
            expected = self._ordinary_envelope(root, turn, prepared, wire)
            receipt, saved = BudgetLedger(root, workspace_id).reservation(turn['attempt_id'])
            if receipt.record.state != policy.SENT or saved != expected:
                raise ValueError('sent_binding_changed')
            return turn, _summary_stamp(root, chat_id, turn_id)

    def _ordinary_terminal(self, root, workspace_id, turn, prepared, result):
        import ordinary_chat_service as chat
        import ultra_budget_policy as policy
        from ultra_budget_ledger import BudgetLedger, Receipt
        if result is not None and result.execution is chat.Execution.NOT_STARTED:
            return  # ZERO send; any uncertain reserve remains committed, never silently released.
        ledger = BudgetLedger(root, workspace_id)
        receipt, envelope = ledger.reservation(turn['attempt_id'])
        if receipt.record.state != 'SENT':
            raise ValueError('Ordinary terminal has no committed SENT')
        try:
            expected_envelope = self._ordinary_envelope(root, turn, prepared, self._offline_adapter.wire(prepared))
        except chat.PreSendDenied as exc:
            if exc.code != 'ordinary_binding_changed':
                raise
            # SENT is durable. A changed binding cannot prove zero send or settle the reservation.
            raise UltraChatError(409, 'ordinary_binding_changed',
                                 'Turn binding changed after admission. The outcome is unknown.') from None
        if envelope != expected_envelope:
            raise ValueError('Ordinary terminal envelope changed')
        usage = None
        outcome = 'transport_error'
        if result is not None:
            if result.model != prepared.model or result.request_ref != prepared.request_ref:
                raise ValueError('Ordinary result binding changed')
            outcome = ('completed' if result.execution is chat.Execution.RESPONSE_RECEIVED else
                       'transport_error' if (result.outcome is chat.Outcome.TRANSPORT_ERROR
                           or result.error_code == 'admission_commit_uncertain') else
                       'cancelled' if turn['cancel_requested'] else 'timeout')
            if result.outcome is chat.Outcome.INVALID_RESPONSE:
                outcome = 'provider_error' if (result.error_code or '').startswith('provider_http_') else 'parse_error'
            if result.usage.status == 'complete':
                usage = {k: getattr(result.usage, k) for k in ('prompt_tokens','completion_tokens','total_tokens')}
                cached = getattr(result.usage, 'precached_prompt_tokens', None)
                if cached is not None:
                    usage['precached_prompt_tokens'] = cached
        expected_record = policy.apply_terminal(receipt.record, outcome, usage)
        settled = ledger.terminal(receipt.record.attempt_id, outcome, usage)
        proof, saved = ledger.reservation(receipt.record.attempt_id)
        if (type(settled) is not Receipt or settled.record != expected_record or proof.record != expected_record
                or proof.revision != settled.revision or saved != envelope
                or proof.record.state not in (policy.KNOWN_TERMINAL, policy.UNKNOWN_TERMINAL, policy.RECONCILED)):
            raise ValueError('Ordinary terminal not durably verified')

    def _execute_offline(self, root, workspace_id, chat_id, turn_id, start, prepared):
        guard = None
        try:
            if self._ordinary():
                guard = _TurnAdmission(self, root, workspace_id, chat_id, turn_id, start, prepared)
                result = self._offline_adapter.execute_turn(prepared, guard)
            else:
                result = self._offline_adapter.execute(prepared)
        except Exception:
            # An adapter exception cannot prove that execution never happened.
            result = None
        draft = guard._draft if guard else None
        if draft and draft.parts:
            # Overlap the last fsync with accounting and RAW publication.
            draft.finish()
        view = None
        try:
            view = self._publish_offline(root, workspace_id, chat_id, turn_id, start, prepared, result)
            return view
        finally:
            # Never wait for the pipe under a Workspace lock. A lost writer
            # cannot cancel an already verified result or trigger a resend.
            if draft and draft.parts:
                complete = draft.drain()
                self._last_writer_metrics = draft.metrics
                if view and view['state'] == 'SUCCEEDED':
                    self.drafts.forget(draft.key)
                    recovery.discard(draft.key)
                else:
                    if not complete:
                        self.drafts.remember(draft)
                    if view is not None:
                        view.update(draft.status(), draft_answer=''.join(draft.parts))

    def _publish_offline(self, root, workspace_id, chat_id, turn_id, start, prepared, result):
        with self._session(root, workspace_id, chat_id, publish=result is not None):
            turn = self._load(root, workspace_id, chat_id, turn_id)
            records = self._records(root, turn)
            self._view(root, turn, records=records)
            if self._ordinary():
                self._ordinary_terminal(root, workspace_id, turn, prepared, result)
            if (self._started(turn) != start or not records or records[0]['event'] != 'turn_started'
                    or records[0]['payload'] != start):
                raise ValueError('Offline request changed during execution')
            if result is None:
                outcome, execution, answer = 'transport_error', 'may_have_executed', None
                usage = dict(status='missing', prompt_tokens=None, completion_tokens=None, total_tokens=None)
            else:
                if result.request_ref != prepared.request_ref or result.model != prepared.model:
                    raise ValueError('Offline adapter result identity mismatch')
                outcome, execution, answer = result.outcome.value, result.execution.value, result.text
                usage = asdict(result.usage)
            self._check_usage(usage)
            if turn['cancel_requested']:
                event, payload = 'turn_result_discarded', {**start, 'usage': usage}
                self._offline_evidence(turn, [*records, {'event': event, 'payload': payload}])
                self._event(root, turn, event, payload)
                return self._view(root, turn)
            if turn['state'] != 'ATTEMPTING':
                raise ValueError('Offline attempt no longer owns the Turn')
            mapped = OFFLINE_OUTCOMES.get((outcome, execution))
            if mapped is None:
                raise ValueError('Unexpected offline adapter outcome')
            event = mapped[0]
            payload = {**start, 'outcome': outcome, 'execution': execution, 'answer': answer, 'usage': usage}
            if result is not None and result.error_code in DIAGNOSTICS:
                payload['diagnostic_code'] = result.error_code
            if (result is not None and result.metadata.model
                    and turn.get('ordinary_admission', {}).get('model_contract')):
                payload['response_model'] = result.metadata.model
            self._offline_evidence(turn, [*records, {'event': event, 'payload': payload}])
            self._event(root, turn, event, payload)
            return self._settle_offline(root, turn)

    def _execute_colibri(self, root, workspace_id, chat_id, turn_id, start, prepared):
        from .colibri_turn import MAX_RAW_JSON, restore
        from .colibri_bridge_transport import canonical, BridgeFault

        def guard():
            with self._session(root, workspace_id, chat_id):
                turn = self._load(root, workspace_id, chat_id, turn_id)
                ev = self._colibri_evidence(turn,self._records(root,turn))
                f,_ = restore(turn['prepared'],turn)
                if (f != prepared or self._started(turn) != start or not self._is_active(root,turn)
                        or turn['state'] != 'ATTEMPTING' or turn['cancel_requested'] or ev['dispatched']
                        or f.target_id not in self._colibri_adapter.enabled_targets()):
                    raise BridgeFault('local_dispatch_refused')
                self._event(root,turn,'turn_bridge_dispatch',start)

        from .colibri_turn import MAX_BATCH_PACKETS, MAX_BATCH_BYTES
        queued=[]
        queued_bytes=0
        first_text=False
        flushed_at=time.monotonic()

        def durable(event, *, batch):
            with self._session(root, workspace_id, chat_id):
                turn=self._load(root,workspace_id,chat_id,turn_id)
                if turn['state']!='ATTEMPTING' or not self._is_active(root,turn):
                    raise ValueError('Local owner lost')
                name='turn_bridge_batch' if batch else 'turn_bridge_packet'
                payload={'packets':list(event)} if batch else {'packet':event}
                # Validate the complete durable journal and every proposed
                # original SSE identity/sequence BEFORE publishing the batch.
                self._colibri_evidence(turn,[*self._records(root,turn),
                                            {'event':name,'payload':payload}])
                self._event(root,turn,name,payload)

        def flush():
            nonlocal queued_bytes,flushed_at
            if queued:
                durable(queued,batch=True)
                queued.clear()
                queued_bytes=0
            flushed_at=time.monotonic()

        def packet(event):
            nonlocal queued_bytes,first_text
            # The transport has already schema/identity-validated each event.
            # Large single packets use the original format and retain the
            # existing Run Store bound, rather than being silently truncated.
            encoded=len(canonical(event))
            if encoded+16>MAX_BATCH_BYTES:
                flush()
                durable(event,batch=False)
                return
            if (queued and (len(queued)>=MAX_BATCH_PACKETS or queued_bytes+encoded+64>MAX_BATCH_BYTES)):
                flush()
            queued.append(event)
            queued_bytes+=encoded
            first_fragment=event['type'] in {'reasoning','delta'} and not first_text
            if event['type'] in {'reasoning','delta'}:
                first_text=True
            # Persist metadata and first visible text immediately. Subsequent
            # fast fragments are coalesced; a slow stream flushes periodically
            # on the next received packet. Completion and failure always flush.
            if (event['type'] in {'meta','done','error'} or first_fragment
                    or len(queued)>=MAX_BATCH_PACKETS
                    or time.monotonic()-flushed_at>=.25):
                flush()

        result=None
        error_code=None
        try:
            result=self._colibri_adapter.execute(prepared,on_event=packet,before_dispatch=guard)
        except BridgeFault as exc:
            error_code=exc.code
        except Exception:
            error_code='local_execution_uncertain'
        # Never declare a terminal outcome while received, validated SSE
        # packets are waiting only in RAM. A failed flush leaves an ambiguous
        # Turn, not a forged complete answer or a second upstream request.
        flush()
        with self._session(root, workspace_id, chat_id, publish=result is not None and result.state == 'SUCCEEDED'):
            turn=self._load(root,workspace_id,chat_id,turn_id)
            ev=self._colibri_evidence(turn,self._records(root,turn))
            if result is None:
                state='UNKNOWN' if ev['dispatched'] else 'CANCELLED' if turn['cancel_requested'] else 'FAILED'
                payload=dict(state=state,error_code=error_code,remote_state=None,ttft_ms=None,elapsed_ms=None)
            else:
                state='FAILED' if result.state=='REJECTED' else result.state
                error_code=result.error_code
                if state=='SUCCEEDED' and (not result.complete or result.answer!=ev['answer']
                        or not result.answer.strip() or len(canonical(result.answer))>MAX_RAW_JSON):
                    state,error_code='UNKNOWN','local_raw_bound_or_incomplete'
                payload=dict(state=state,error_code=error_code,remote_state=result.remote_state,
                             ttft_ms=result.ttft_ms,elapsed_ms=result.elapsed_ms)
            self._colibri_evidence(turn,[*self._records(root,turn),{'event':'turn_bridge_terminal','payload':payload}])
            self._event(root,turn,'turn_bridge_terminal',payload)
            return self._settle_colibri(root,turn)

    def inspect_orphaned_colibri(self, root, workspace_id, chat_id, turn_id):
        """Read-only operator preview, intentionally not an HTTP or UI route.

        The OS lease establishes only local owner absence. Every return code
        is a *decision suggestion* requiring a separate explicit operator
        reconciliation call, never authority to restart Colibri inference.
        """
        from .colibri_owner_lease import claim, OwnerLeaseBusy, OwnerLeaseUnavailable
        with self._session(root, workspace_id, chat_id):
            turn = self._load(root, workspace_id, chat_id, turn_id)
            if turn['schema_version'] != 3:
                raise UltraChatError(409, 'local_recovery_not_applicable',
                                     'Only local Colibri Turns have this decision preview')
            if turn['state'] != 'ATTEMPTING':
                self._view(root, turn)
                return {'decision': 'ALREADY_TERMINAL', 'turn_id': turn_id,
                        'state': turn['state'], 'requires_explicit_action': False,
                        'remote_stop_proven': False}
            if not runs.run_component_path(root, turn_id, 'colibri-owner.lock').is_file():
                return {'decision': 'MANUAL_HOLD', 'turn_id': turn_id,
                        'reason': 'legacy_lease_absent', 'requires_explicit_action': True,
                        'remote_stop_proven': False}
        try:
            with claim(root, turn_id):
                with self._session(root, workspace_id, chat_id):
                    turn = self._load(root, workspace_id, chat_id, turn_id)
                    if turn['state'] != 'ATTEMPTING':
                        self._view(root, turn)
                        return {'decision': 'ALREADY_TERMINAL', 'turn_id': turn_id,
                                'state': turn['state'], 'requires_explicit_action': False,
                                'remote_stop_proven': False}
                    try:
                        inspection = runs.recover_run_records(
                            root, turn['run_id'], dry_run=True)
                        if inspection['pending']:
                            return {'decision': 'PENDING_APPEND_REVIEW', 'turn_id': turn_id,
                                    'journal_action': ('KEEP_COMMITTED' if inspection['committed']
                                                       else 'ROLLBACK_UNINDEXED'),
                                    'uncommitted_bytes': dict(inspection['removed_bytes']),
                                    'requires_explicit_action': True, 'remote_stop_proven': False}
                        records = self._records(root, turn)
                        ev = self._colibri_evidence(turn, records)
                        decision = ('RECONCILE_DURABLE_TERMINAL' if ev['terminal'] is not None
                                    else 'SEAL_UNKNOWN' if ev['started']
                                    else 'MANUAL_HOLD')
                        return {'decision': decision, 'turn_id': turn_id,
                                'reason': 'start_not_durable' if decision=='MANUAL_HOLD' else None,
                                'requires_explicit_action': True, 'remote_stop_proven': False}
                    except (OSError, ValueError, runs.RunStoreRecoveryRequired):
                        return {'decision': 'MANUAL_HOLD', 'turn_id': turn_id,
                                'reason': 'unverified_run_store',
                                'requires_explicit_action': True, 'remote_stop_proven': False}
        except OwnerLeaseBusy:
            return {'decision': 'WAIT_ORIGINAL_OWNER', 'turn_id': turn_id,
                    'requires_explicit_action': False, 'remote_stop_proven': False}
        except OwnerLeaseUnavailable:
            return {'decision': 'MANUAL_HOLD', 'turn_id': turn_id,
                    'reason': 'owner_lease_unverifiable',
                    'requires_explicit_action': True, 'remote_stop_proven': False}

    def reconcile_orphaned_colibri(self, root, workspace_id, chat_id, turn_id,
                                  *, approve_pending_repair=False):
        """Explicit OFFLINE administrative recovery; no upstream network call.

        Only the absence of a held OS lease permits recovery. Durable producer
        packets stay partial UNKNOWN unless a matching WUA terminal was
        previously confirmed. No unknown physical attempt is repeated.
        """
        from .colibri_owner_lease import claim,OwnerLeaseBusy,OwnerLeaseUnavailable
        with self._session(root,workspace_id,chat_id):
            prior=self._load(root,workspace_id,chat_id,turn_id)
            if prior['schema_version']!=3:
                raise UltraChatError(409,'local_recovery_not_applicable',
                                     'Only Colibri Turns support this recovery')
            # Legacy #662 owner processes never held a lease. An upgrade must
            # not mistake their still-running network attempt for an orphan.
            if (prior['state']=='ATTEMPTING' and
                    not runs.run_component_path(root,turn_id,'colibri-owner.lock').is_file()):
                raise UltraChatError(409,'local_owner_lease_unrecorded',
                                     'Old Turn has no verifiable OS owner lease; manual review required')
        try:
            with claim(root,turn_id):
                with self._publication_session(root, workspace_id, chat_id, turn_id):
                    turn=self._load(root,workspace_id,chat_id,turn_id)
                    if turn['state']!='ATTEMPTING':
                        return self._view(root,turn)
                    # An interrupted append might contain valid yet unindexed
                    # producer bytes. Changing that journal requires a second,
                    # explicit operator approval after read-only preview.
                    try:
                        snapshot=runs.recover_run_records(root,turn['run_id'],dry_run=True)
                        if snapshot['pending'] and approve_pending_repair is not True:
                            raise UltraChatError(409,'local_append_repair_approval_required',
                                                 'Review the pending append and explicitly approve storage repair')
                        runs.recover_run_records(root,turn['run_id'])
                        records=self._records(root,turn)
                    except (OSError,ValueError,runs.RunStoreRecoveryRequired):
                        raise UltraChatError(409,'local_recovery_manual_hold',
                                             'Run Store evidence cannot be repaired automatically') from None
                    ev=self._colibri_evidence(turn,records)
                    if ev['terminal'] is not None:
                        return self._settle_colibri(root,turn)
                    if not ev['started']:
                        # Crash between state transition and start append:
                        # there is no durable execution proof to reconcile.
                        raise UltraChatError(409,'local_recovery_incomplete',
                                             'Start evidence is incomplete; manual inspection required')
                    payload=dict(state='UNKNOWN',error_code='owner_process_lost',
                                 remote_state=None,ttft_ms=None,elapsed_ms=None)
                    self._colibri_evidence(turn,[*records,
                        {'event':'turn_bridge_terminal','payload':payload}])
                    self._event(root,turn,'turn_bridge_terminal',payload)
                    return self._settle_colibri(root,turn)
        except OwnerLeaseBusy:
            raise UltraChatError(409,'local_owner_still_running',
                                 'The original execution owner still holds the lease') from None
        except OwnerLeaseUnavailable:
            raise UltraChatError(503,'local_owner_lock_unavailable',
                                 'Could not prove the original owner has stopped') from None

    def _cancel_colibri(self, root, workspace_id, chat_id, turn_id):
        from .colibri_turn import restore
        from .colibri_bridge_transport import BridgeFault
        with self._publication_session(root, workspace_id, chat_id, turn_id, cancelling=True):
            turn=self._load(root,workspace_id,chat_id,turn_id)
            runs.recover_run_records(root,turn['run_id'])
            view=self._settle_colibri(root,turn)
            turn=self._load(root,workspace_id,chat_id,turn_id)
            if turn['state'] in {'SUCCEEDED','FAILED','CANCELLED','UNKNOWN'} or turn['cancel_requested']:
                return view
            if turn['state']=='ACCEPTING':
                raise UltraChatError(409,'turn_acceptance_incomplete','Complete acceptance before cancellation')
            ev=self._colibri_evidence(turn,self._records(root,turn))
            turn['cancel_requested']=True
            if turn['state']=='READY':
                turn['state']='CANCELLED'
            self._save(root,turn)
            self._event(root,turn,'turn_cancel_requested',self._started(turn))
            if (not ev['dispatched'] or not self._is_active(root,turn) or self._colibri_adapter is None):
                return self._view(root,turn)
            f,_=restore(turn['prepared'],turn)
        # Never hold the Workspace writer lock across a remote cancel.
        # The generation may finish while cancel is in flight; ACK alone is not stop.
        try:
            ack=self._colibri_adapter.cancel(f)
        except (BridgeFault,OSError,ValueError):
            ack=None
        with self._session(root,workspace_id,chat_id):
            turn=self._load(root,workspace_id,chat_id,turn_id)
            payload={'ack':ack}
            self._colibri_evidence(turn,[*self._records(root,turn),{'event':'turn_bridge_cancel_ack','payload':payload}])
            self._event(root,turn,'turn_bridge_cancel_ack',payload)
            return self._view(root,turn)

    def cancel(self, root, workspace_id, chat_id, turn_id, body):
        if body != {}: raise UltraChatError(400,'invalid_turn_request','Cancellation body must be empty')
        with self._session(root,workspace_id,chat_id):
            is_local = self._load(root,workspace_id,chat_id,turn_id)['schema_version'] == 3
        if is_local:
            return self._cancel_colibri(root,workspace_id,chat_id,turn_id)
        with self._publication_session(root, workspace_id, chat_id, turn_id, cancelling=True):
            turn=self._load(root,workspace_id,chat_id,turn_id)
            if turn['state'] in {'SUCCEEDED','FAILED','CANCELLED','UNKNOWN'}: return self._view(root,turn)
            runs.recover_run_records(root,turn['run_id'])
            offline = turn['schema_version'] == 2
            if offline:
                view = self._settle_offline(root, turn)
                if turn['state'] in {'SUCCEEDED', 'FAILED', 'UNKNOWN'}:
                    return view
                if view['state']=='UNKNOWN' and any(r['event']=='turn_result' for r in self._records(root,turn)):
                    # A blocked reconciliation does not authorize contradicting
                    # its already recorded result with a later cancellation.
                    return view
            turn['cancel_requested']=True
            # ACCEPTING has no confirmed user RAW; retain the unaccepted state rather than forge acceptance.
            if turn['state']=='ACCEPTING':
                raise UltraChatError(409,'turn_acceptance_incomplete','Complete acceptance before cancellation')
            turn['state']='UNKNOWN' if turn['state']=='ATTEMPTING' else 'CANCELLED'
            self._save(root,turn)
            if offline:
                with self._active_lock:
                    guard = self._cloud_progress.get((str(Path(root).resolve()), turn_id))
                    if guard and guard.args[4] == self._started(turn):
                        guard.signal_stop()
            self._event(root,turn,'turn_cancel_requested',self._started(turn) if offline or turn['schema_version']==4 else {'attempt_id':turn['attempt_id']})
            return self._view(root,turn)
