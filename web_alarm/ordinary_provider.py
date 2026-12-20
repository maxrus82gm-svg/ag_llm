"""STANDARD Ordinary Chat integration and closed one-model provider preflight.

No REAL authority is minted by this revision. The only executable factory is an
explicit TEMP-bound HTTP fixture used by author/independent application tests.
All execution, persistence and accounting remain in the accepted H32/H33 core.
"""
import asyncio
from pathlib import Path
import tempfile
import threading
import time

from model_registry import CLOUDRU_MODEL_ID, get_model_spec, list_model_specs
from ordinary_gigachat_transport import OfflineHTTPFixture
from ordinary_chat_service import PreSendDenied
from .ultra_chat import OrdinaryCoreChatService, UltraChatError, UltraChatService, _chat_metadata_bytes, _core


# Reserved technical stream. Ordinary user-created chats accept UUIDs only.
DIAGNOSTICS = "chat_evm_diagnostics_v1"


class RegisteredProviderWorkspace:
    """One registered, audited Workspace bound to a shared live provider session.

    The provider grant, account OS lock and TLS authority remain in the original
    personal session. This object only scopes an individual Turn/RAW/ledger.
    """
    def __init__(self, registry, session, root, workspace_id):
        from gigachat_runtime import ProviderSession
        if type(session) is not ProviderSession:
            raise ValueError("A real provider-session object is required")
        self.registry, self.session = registry, session
        self.root = Path(root).absolute()
        self.workspace_id = workspace_id
        self.check()

    def check(self):
        from ultra_budget_ledger import BudgetLedger, LedgerDenied
        from .workspace_registry import WorkspaceRegistryError
        self.session.check()
        try:
            record = self.registry.find_by_root(self.root)
            if (record is None or Path(record.workspace_root) != self.root
                    or self.root.resolve(strict=True) != self.root
                    or _core().read_workspace_identity_bounded(self.root).get('workspace_id') != self.workspace_id):
                raise ValueError("Registered Workspace identity changed")
            BudgetLedger(self.root, self.workspace_id).recover()
        except (OSError, ValueError, LedgerDenied, WorkspaceRegistryError):
            raise UltraChatError(409, 'ordinary_workspace_not_enrolled',
                                 'Workspace identity or audit requires review') from None


class StandardColibriScope:
    """Registered STANDARD Workspace, current Client binding and existing audit."""
    def __init__(self, registry, api, root, workspace_id, binding):
        self.registry, self.api = registry, api
        self.root = Path(root).absolute()
        self.workspace_id, self.binding = workspace_id, binding
        self.check()

    def check(self):
        from ultra_budget_ledger import BudgetLedger, LedgerDenied
        from .colibri_binding import BindingStore, BindingError
        try:
            record = self.registry.find_by_root(self.root)
            if (record is None or Path(record.workspace_root) != self.root
                    or self.root.resolve(strict=True) != self.root
                    or _core().read_workspace_identity_bounded(self.root).get('workspace_id') != self.workspace_id
                    or BindingStore(self.api.ultra_connections.path.parent.parent).load() != self.binding):
                raise ValueError('STANDARD Colibri scope changed')
            BudgetLedger(self.root, self.workspace_id).recover()
        except (OSError, ValueError, LedgerDenied, BindingError):
            raise UltraChatError(409, 'local_scope_changed', 'Client or Chat storage needs review') from None


class StandardColibriGrants:
    """Server-owned, one-use permits. No browser route or implicit owner GO."""
    def __init__(self):
        self._lock = threading.Lock()
        self._grants = {}

    def issue(self, *, workspace_id, chat_id, bridge_id, launch_identity,
              target_id, instance_id, ttl_seconds):
        from .colibri_turn import model_ref
        if (type(workspace_id) is not str or not workspace_id or type(chat_id) is not str
                or not chat_id.startswith('chat_') or type(bridge_id) is not str or len(bridge_id) != 32
                or type(launch_identity) is not str or len(launch_identity) != 32
                or not model_ref(target_id) or type(instance_id) is not str or not instance_id
                or type(ttl_seconds) is not int or not 0 < ttl_seconds <= 600):
            raise ValueError('Invalid scoped local permission')
        with self._lock:
            self._grants[(workspace_id, chat_id)] = (
                bridge_id, launch_identity, target_id, instance_id,
                time.monotonic() + ttl_seconds, False)

    def revoke(self, workspace_id, chat_id):
        with self._lock:
            self._grants.pop((workspace_id, chat_id), None)

    def revoke_all(self):
        with self._lock:
            self._grants.clear()

    def check(self, workspace_id, chat_id, f=None, *, consume=False, expected=None):
        with self._lock:
            grant = self._grants.get((workspace_id, chat_id))
            if (grant is None or grant[5] or time.monotonic() >= grant[4]
                    or expected is not None and grant is not expected
                    or f is not None and (f.bridge_id, f.launch_identity,
                        f.target_id, f.instance_id) != grant[:4]):
                raise UltraChatError(403, 'local_permission_required',
                                     'Explicit scoped local permission is required')
            if consume:
                self._grants[(workspace_id, chat_id)] = (*grant[:5], True)
            return grant


MODEL_ID = "gigachat_2_pro"  # Reference to the existing registry, not a second catalog.
RELEASE_HOLDS = ("provider_caps_unverified", "account_scope_availability_unverified",
                 "usage_cost_tls_contract_unverified", "S3b_open", "S3c_open",
                 "S9_open", "S13a_open", "independent_acceptance_pending", "owner_go_required")


class OrdinaryProviderFactory:
    """Closed server construction boundary. No JSON/env/URL/client argument for REAL.

    Completion of REAL construction is intentionally deferred until the mandatory
    admission decisions exist. A verified-looking model dictionary cannot open it.
    """
    def __init__(self):
        self._registry = self._root = self._fixture = None
        self._session = None
        self._colibri_transport = None
        self._colibri_grants = None
        self._colibri_api = None
        self._agent_binding = None
        self._cloudru_fixture = None

    @classmethod
    def for_session(cls, registry, session):
        from gigachat_runtime import ProviderSession
        if cls is not OrdinaryProviderFactory or type(session) is not ProviderSession:
            raise PreSendDenied('server_provider_session_required')
        session.check()
        factory = cls()
        factory._registry, factory._session = registry, session
        return factory

    @classmethod
    def offline_application(cls, registry, root, fixture, *, colibri_transport=None, agent_binding=None,
                            cloudru_fixture=None):
        root = Path(root).absolute()
        if (cls is not OrdinaryProviderFactory or type(fixture) is not OfflineHTTPFixture
                or root.resolve() != root or Path(tempfile.gettempdir()).resolve() not in root.parents
                or registry.storage_root != root / "registry"):
            raise ValueError("Expected the isolated application fixture registry")
        # Reuse the accepted disposable-root/link checks before constructing a server.
        OrdinaryCoreChatService(registry, root, http_fixture=fixture)
        factory = cls()
        factory._registry, factory._root, factory._fixture = registry, root, fixture
        if colibri_transport is not None:
            from .colibri_bridge_transport import OfflineColibriTransport
            if type(colibri_transport) is not OfflineColibriTransport:
                raise ValueError("Explicit isolated Colibri transport required")
        factory._colibri_transport=colibri_transport
        if agent_binding is not None:
            from .agent_loop import OfflineAgentBinding
            if (type(agent_binding) is not OfflineAgentBinding or agent_binding.registry is not registry
                    or agent_binding.base != root):
                raise ValueError('Exact offline agent binding required')
        factory._agent_binding = agent_binding
        if cloudru_fixture is not None:
            from .cloudru_transport import CloudRuFixture
            if type(cloudru_fixture) is not CloudRuFixture:
                raise ValueError("Exact offline Cloud.ru fixture required")
            factory._cloudru_fixture = cloudru_fixture
        return factory

    @classmethod
    def standard_colibri(cls, registry, api, transport, grants):
        """Explicit STANDARD server authority, never selected from browser JSON."""
        from .colibri_bridge_transport import StandardColibriTransport
        if (cls is not OrdinaryProviderFactory or api.registry is not registry
                or type(transport) is not StandardColibriTransport
                or type(grants) is not StandardColibriGrants):
            raise ValueError('Verified STANDARD Client and grants required')
        factory = cls()
        factory._registry, factory._colibri_api = registry, api
        factory._colibri_transport, factory._colibri_grants = transport, grants
        return factory

    def preflight(self):
        model = get_model_spec(MODEL_ID)
        return {"model_id": model.model_id, "provider_model_id": model.provider_model_id,
                "contract": "PARTIAL", "context_tokens": None, "output_tokens": None,
                "account_availability": "UNVERIFIED", "real_available": False,
                "real_factory": "BLOCKED", "release_holds": list(RELEASE_HOLDS)}

    def require_real(self):
        # Existing gate remains the sole OAuth authority, before token cache/env/I/O.
        from gigachat_admission import require_real_authority
        require_real_authority(self._session)

    def validate_server(self, registry):
        if type(self) is not OrdinaryProviderFactory:
            raise ValueError("Expected the exact server factory")
        if self._cloudru_fixture is not None:
            from .cloudru_transport import CloudRuFixture
            if self._fixture is None or type(self._cloudru_fixture) is not CloudRuFixture:
                raise ValueError("Cloud.ru requires the isolated application fixture")
        if self._session is not None:
            if registry is not self._registry:
                raise ValueError('Provider registry changed')
        if self._colibri_grants is not None and (registry is not self._registry
                or self._colibri_api.registry is not registry):
            raise ValueError('STANDARD Colibri registry changed')
        if self._fixture is not None:
            if registry is not self._registry or type(self._fixture) is not OfflineHTTPFixture:
                raise ValueError("Application fixture scope changed")
            OrdinaryCoreChatService(registry, self._root, http_fixture=self._fixture)

    def fixture_for(self, registry, root):
        self.validate_server(registry)
        if self._session is not None:
            # One GigaChat authority, many independent registered chat stores.
            # Never authorize arbitrary filesystem paths or a browser-provided root.
            from .workspace_registry import WorkspaceRegistryError
            scope = Path(root).absolute()
            try:
                record = registry.find_by_root(scope)
                if (record is None or Path(record.workspace_root) != scope
                        or scope.resolve(strict=True) != scope):
                    raise ValueError('Workspace registration changed')
            except (ValueError, OSError, WorkspaceRegistryError):
                raise UltraChatError(403, 'provider_workspace_scope',
                                     'Only registered Workspace roots may use GigaChat') from None
            return None
        if self._fixture is None:
            return None
        # Same registry and same disposable workspace allocator as the accepted TEST
        # service. Registration alone cannot enroll arbitrary normal workspaces.
        scoped = OrdinaryCoreChatService(registry, self._root, http_fixture=self._fixture)
        if Path(root).absolute().parent != scoped.projects:
            raise UltraChatError(403, "ordinary_fixture_scope", "Workspace is outside the application fixture")
        scoped._check_scope()
        return self._fixture


class OrdinaryApplicationChatService(OrdinaryCoreChatService):
    """Normal application routes, using existing Ordinary/Turn/RAW/usage methods.

    Explicit base delegates remove the disposable registry/allocator behavior.
    The factory supplies execution only in isolated tests. Normal installation
    reads history and preferences, but accepts no provider Turn while HOLD is open.
    """
    def __init__(self, registry, factory, *, api=None):
        if type(factory) is not OrdinaryProviderFactory:
            raise ValueError("Expected the exact server factory")
        factory.validate_server(registry)
        UltraChatService.__init__(self, registry)
        if api is not None and api.registry is not registry:
            raise ValueError('Personal chat API must use the same registry')
        self._api = api
        if api is not None:
            from .model_cards import LiveCheckNotAuthorized
            if type(api.model_cards.checker) is LiveCheckNotAuthorized:
                api.model_cards.checker = _OrdinaryTurnChecker(self)
        self._personal_lock = threading.Lock()
        self._connection_failure = None
        if api is not None and factory._fixture is None:
            api.model_cards.gigachat_runtime = self._connection_state
            if factory._session is not None:
                factory._session._model_enabled = api.model_cards.is_enabled
        self._factory = factory
        self._standard_chat = factory._fixture is None
        if self._standard_chat:
            from .chat_context_limits import history_limits
            self._history_cache.read_limits = history_limits()
        self._cloudru_catalog_pin = None
        self._cloudru_catalog_lock = threading.Lock()
        self._cloudru_check_epoch = 0
        self._colibri_transport=factory._colibri_transport
        self._colibri_enabled=None
        self._auto_colibri=factory._fixture is None and factory._colibri_transport is None
        self._colibri_standard=factory._colibri_grants is not None or self._auto_colibri
        self._colibri_grants=factory._colibri_grants or (StandardColibriGrants() if self._auto_colibri else None)
        if self._auto_colibri and api is not None:
            api.ultra_connections._colibri_grants=self._colibri_grants
        if self._auto_colibri:
            self._colibri_enabled=self._standard_enabled_targets
        if self._colibri_transport is not None:
            if api is None:
                raise ValueError("Colibri requires shared EVM")
            if self._colibri_standard:
                if factory._colibri_api is not api or factory._fixture is not None:
                    raise ValueError('STANDARD Colibri server changed')
                self._colibri_enabled=self._standard_enabled_targets
            else:
                if factory._fixture is None:
                    raise ValueError("Offline Colibri requires isolated application")
                api.ultra_connections.bind_offline_colibri(self._colibri_transport)
                self._colibri_enabled=api.ultra_connections.enabled_local_targets
        self._http_fixture = factory._fixture
        from .chat_recovery_writer import Backlog
        self._drafts = Backlog(validate=self._can_resume_draft)
        self._owners = {}
        self._owner_lock = threading.Lock()
        self._registered_standard = lambda: False

    def _can_resume_draft(self, key):
        from .chat_recovery_writer import identity
        from .turn_service import TurnService
        from .workspace_registry import WorkspaceRegistryError
        root, wid, cid, tid = key[:4]
        try:
            record = self.registry.find_by_root(root)
            if not record:
                return False
            actual, current = self._writable_workspace(_core(), record.workspace_id)
            if current != wid or Path(actual) != Path(root):
                return False
            reader = TurnService(test_roots=[actual])
            with reader._read_session(actual, wid, cid):
                turn = reader._load(actual, wid, cid, tid)
                reader._view(actual, turn)
                return (turn['state'] in ('UNKNOWN','FAILED','ATTEMPTING')
                        and identity(actual, turn) == key)
        except (WorkspaceRegistryError, UltraChatError, OSError, TypeError, KeyError, ValueError):
            return False

    def resume_standard(self):
        """One bounded index pass at registration, no RAW walk or sender construction."""
        from .turn_service import TURN, TurnService
        from .ultra_chat import _run_index, MAX_WORKSPACES
        from .workspace_registry import WorkspaceRegistryError
        from ultra_budget_ledger import LedgerDenied
        if self._factory._fixture is not None or not self._registered_standard():
            return
        try:
            workspaces = self.registry.list()
        except (WorkspaceRegistryError, OSError):
            return
        if len(workspaces) > MAX_WORKSPACES:
            return
        core = _core()
        for record in workspaces:
            try:
                root, wid = self._writable_workspace(core, record.workspace_id)
                if Path(root).resolve(strict=True) != Path(root):
                    continue
                entries, _, source = _run_index(core, root)
                if source != 'run_index':
                    continue
                reader = TurnService(test_roots=[root])
            except (UltraChatError, WorkspaceRegistryError, OSError, ValueError):
                continue
            for tid, entry in entries.items():
                if not TURN.fullmatch(tid) or entry.get('run_status') != 'RUNNING':
                    continue
                try:
                    def registered():
                        return (self._registered_standard()
                                and self._writable_workspace(core, record.workspace_id) == (root, wid))
                    recovered = reader.resume_ordinary(root, wid, entry['chat_id'], tid, registered)
                    if recovered and recovered.get('state') == 'SUCCEEDED':
                        self._publish_card_result(recovered['references'], recovered, False)
                except (UltraChatError, WorkspaceRegistryError, LedgerDenied, OSError, ValueError,
                        TypeError, KeyError, core.StorageReadError, core.StorageWriteError):
                    # Preserve damaged/uncertain attempts. Never guess a success,
                    # retry inference, or prevent unrelated chats from opening.
                    continue

    def _cloudru_ready(self, model_id=CLOUDRU_MODEL_ID, *, probe=False):
        from .model_cards import ModelCardsError
        fixture = self._factory._cloudru_fixture
        if self._api is None or (fixture is None and not self._cloudru_standard()):
            return None
        try:
            with self._cloudru_catalog_lock:
                from model_registry import cloudru_text_candidate
                cards = self._api.model_cards
                pin = cards.external_pin(model_id)
                if pin is None:
                    return None
                _, _, models, _ = cards._external_snapshot()
                wire = models.get(model_id, {}).get("provider_model_id")
                if not wire or not cloudru_text_candidate(wire):
                    return None
                key = cards.external_fixture_key(pin, model_id)
                if fixture is not None:
                    allowed = probe or (model_id == CLOUDRU_MODEL_ID and pin == self._cloudru_catalog_pin)
                    return pin if allowed and key == fixture.key else None
                return pin if key and not key.startswith("OFFLINE-CLOUDRU-") else None
        except ModelCardsError:
            return None

    def _cloudru_standard(self):
        session = self._factory._session
        return (self._factory._fixture is None and self._api is not None
                and self._registered_standard()
                and (session is None or not session.synthetic))

    def check_cloudru(self, *, profile_id=None, revision=None):
        import httpx
        from .cloudru_transport import CloudRuTransport, InvalidStream
        from .model_cards import CheckRefusedError, ModelCardsError
        fixture = self._factory._cloudru_fixture
        if self._api is None or (fixture is None and not self._cloudru_standard()):
            raise CheckRefusedError("Cloud.ru network access requires separate authorization")
        cards = self._api.model_cards
        if profile_id is not None:
            # A directory read has no authority to open chat admission or write settings.
            pin = cards.catalog_pin(profile_id, revision)
            transport = CloudRuTransport(fixture, lambda expected: cards.external_fixture_key(
                expected, profile_id=profile_id), pin)
            try:
                rows = asyncio.run(transport.catalog_models(min(pin[2], 10)))
                if cards.catalog_pin(profile_id) != pin:
                    raise CheckRefusedError("Catalog profile changed")
            except (InvalidStream, httpx.HTTPError, RuntimeError, OSError, PreSendDenied):
                raise CheckRefusedError("Cloud.ru catalog unavailable") from None
            return {"outcome": "CATALOG_READ", "models": list(dict.fromkeys(rows)),
                    "generation_confirmed": False, "synthetic": fixture is not None}
        with self._cloudru_catalog_lock:
            self._cloudru_check_epoch += 1
            epoch = self._cloudru_check_epoch
            self._cloudru_catalog_pin = None
        try:
            pin = cards.external_pin()
            if pin is None:
                raise ValueError("Cloud.ru profile unavailable")
            transport = CloudRuTransport(fixture, cards.external_fixture_key, pin)
            found = asyncio.run(transport.catalog(min(pin[2], 10)))
            with self._cloudru_catalog_lock:
                # Publish and report this check together. A superseded call cannot
                # borrow the verified pin of another request.
                verified = epoch == self._cloudru_check_epoch and found and cards.external_pin() == pin
                if verified:
                    self._cloudru_catalog_pin = pin
                return {"outcome": "CATALOG_VERIFIED" if verified else "MODEL_UNAVAILABLE",
                        "provider": "cloudru", "synthetic": fixture is not None,
                        "network_calls": 1 if fixture is None else 0}
        except InvalidStream as exc:
            raise CheckRefusedError("Cloud.ru: " + str(exc)) from None
        except httpx.HTTPError as exc:
            raise CheckRefusedError("Cloud.ru connection: " + type(exc).__name__) from None
        except (ValueError, RuntimeError, OSError, ModelCardsError, PreSendDenied):
            raise CheckRefusedError("Cloud.ru catalog could not be verified") from None

    def _standard_catalog(self):
        from .colibri_bridge_transport import BridgeFault
        self._ensure_standard_transport()
        if self._colibri_transport is None:
            return None
        try:
            return self._colibri_transport.catalog()
        except BridgeFault:
            return None

    def _ensure_standard_transport(self):
        if not self._auto_colibri or self._api is None:
            return
        from .colibri_binding import BindingError
        from .colibri_bridge_transport import BridgeFault, StandardColibriTransport
        try:
            connections = self._api.ultra_connections
            controller = connections.managed_client()
            controller.reconcile()
            # BindingStore publishes by atomic replace. Reuse the bounded load
            # and persisted-vs-cache comparison without creating a writer lock.
            with connections._catalog_lock:
                try:
                    controller._check_store()
                    binding = controller.current if controller.current is not None and controller.current.auto_connect else None
                    launch = controller.active_launch
                except (BindingError, OSError) as exc:
                    controller._mark_unavailable(str(exc) if isinstance(exc, BindingError) else "binding_unavailable")
                    binding = None
        except ValueError:
            binding=None
        if binding is None or launch is None:
            self._colibri_transport=None
            return
        current=self._colibri_transport
        if (current is not None and str(current.profile)==binding.profile
                and current.expected==binding.bridge_id
                and current._expected_launch==launch):
            return
        try:
            self._colibri_transport=StandardColibriTransport(
                binding.profile,expected_bridge_id=binding.bridge_id,
                expected_launch=launch)
        except BridgeFault as exc:
            self._colibri_transport=None
            return exc.code

    def _standard_enabled_targets(self):
        catalog=self._standard_catalog()
        return {t['target_id'] for t in catalog['targets']
                if t['status']=='READY' and t['instance_id'] and 'chat' in t['allowed_operations']
                and self._api.model_cards.is_enabled(t['target_id'])} if catalog else set()

    _registration = UltraChatService._registration
    workspaces = UltraChatService.workspaces
    rename_workspace = UltraChatService.rename_workspace

    def _writable_workspace(self, core, wa_workspace_id, *, initialize=False):
        root, wid = UltraChatService._writable_workspace(self, core, wa_workspace_id, initialize=initialize)
        fixture = self._factory.fixture_for(self.registry, root)
        if initialize and fixture is not None:
            # Same explicit first-chat enrollment as H32; never bootstrap on send/read.
            from ultra_budget_ledger import BudgetLedger, LedgerDenied
            try:
                if wid is None:
                    wid = core.ensure_workspace_storage(root)["workspace_id"]
                with core._existing_workspace_writer(root, wid):
                    BudgetLedger(root, wid).initialize()
            except (LedgerDenied, OSError, ValueError):
                raise UltraChatError(503, "ordinary_enrollment_required", "Audit enrollment requires review") from None
        return root, wid

    def capability(self):
        from .standard_live import personal_chat_registration
        self._ensure_standard_transport()
        contract = self._factory.preflight()
        fixture = self._factory._fixture is not None
        sidebar = self.sidebar()
        try:
            personal = personal_chat_registration(self.registry, storage_root=sidebar.configured_root())
        except (UltraChatError, OSError):
            personal = None
        catalog = self._standard_catalog() if self._colibri_standard else None
        local_context = None
        if self._api is not None:
            snapshot = self._api.ultra_connections.registry_snapshot(catalog=catalog) if catalog is not None else None
            local_context = self._api.model_cards._context(snapshot=snapshot)
        state, reason, session, _ = (local_context.get('gigachat_runtime') if local_context is not None else None) or self._connection_state()
        active = state == 'ACTIVE'
        selected_root = self.registry.find_by_root(session.root) if active and not session.synthetic else None
        models = []
        for m in list_model_specs():
            if not m.enabled or m.provider != 'gigachat' or m.is_local:
                continue
            card = self._api.model_cards._card(local_context, m) if local_context is not None else None
            if card is not None and not card['enabled']:
                continue
            availability = ('UNAVAILABLE' if m.provider_model_id not in session._available else
                            'AVAILABLE' if any(c.model_id == m.model_id for c in session.approval.contracts)
                            else 'NOT_APPROVED') if active else state if state != 'INACTIVE' else 'UNVERIFIED'
            if card is not None:
                availability = card['api'].get('availability', availability)
            models.append(dict(model_id=m.model_id, display_name=card["display_name"] if card else m.display_name,
                               provider_model_id=m.provider_model_id, provider_id=m.provider, availability=availability,
                               api=card['api'] if card is not None else None))
        if local_context is not None:
            registry,targets,_state=local_context["snapshot"]
            local={t["target_id"]:t for t in targets}
            # Same EVM switch, no shadow enabled list.
            models.extend(dict(model_id=s.model_id,display_name=s.display_name,
                provider_model_id=s.provider_model_id,provider_id="colibri",is_local=True,
                api=self._api.model_cards._card(local_context,s)["api"],
                availability="AVAILABLE" if s.enabled and self._colibri_transport is not None else "UNAVAILABLE",
                instance_id=local[s.model_id]["instance_id"],
                manager_name=local[s.model_id]["manager_name"],
                slot_id=local[s.model_id]["slot_id"],
                local_status=local[s.model_id]["status"],
                execution_mode=local[s.model_id]["execution_mode"],
                decode_tokens_per_second=None)
                for s in registry.list_model_specs() if s.is_local
                and self._api.model_cards.is_enabled(s.model_id))
        cloudru = False
        ready_profiles = {}
        if local_context is not None:
            for spec in local_context["snapshot"][0].list_model_specs():
                if spec.provider != "cloudru":
                    continue
                from model_registry import cloudru_text_candidate
                settings = local_context["settings"]
                row = settings["models"].get(spec.model_id, {})
                pid = row.get("profile_id")
                p = settings["profiles"].get(pid, {})
                if not p.get("enabled") or not row.get("enabled") or not cloudru_text_candidate(spec.provider_model_id):
                    continue
                cache_key = spec.model_id if fixture else pid
                if cache_key not in ready_profiles:
                    ready_profiles[cache_key] = self._cloudru_ready(spec.model_id) is not None
                ready = ready_profiles[cache_key]
                cloudru = cloudru or ready
                models.append(dict(model_id=spec.model_id, display_name=spec.display_name, connection_title=p.get("title"),
                    provider_model_id=spec.provider_model_id, provider_id="cloudru", is_local=False,
                    availability="AVAILABLE" if ready else "NOT_APPROVED",
                    api=self._api.model_cards._card(local_context,spec)["api"]))
        real_available = active and not session.synthetic
        if real_available:
            contract.update(real_factory='ACTIVE', release_holds=[], account_availability='VERIFIED')
        elif state == 'RESTORE_REQUIRED':
            contract['real_factory'] = 'RESTORE_REQUIRED'
        return {**contract, 'available': fixture or active or cloudru or state == 'RESTORE_REQUIRED' or
                self._colibri_standard and self._colibri_transport is not None,
                'provider_state': state, 'provider_reason': reason, 'real_available': real_available,
                'mode': 'ORDINARY', 'core_bridge': True, 'chat_preferences': True, 'compact_sidebar': True,
                'chat_storage_settings': sidebar.storage_available,
                'execution_mode': ('PROTOCOL_TEST' if session.synthetic else 'REAL') if active else 'OFFLINE_APPLICATION' if fixture else 'HOLD',
                'agent_read': {'available':self._factory._agent_binding is not None,
                    'models':[self._factory._agent_binding.model] if self._factory._agent_binding else [],
                    'mode':'OFFLINE_ONLY'},
                'models': models,
                **({'colibri_offline':True} if self._colibri_transport is not None and not self._colibri_standard else {}),
                **({'colibri_standard':True} if self._colibri_standard and self._colibri_transport is not None else {}),
                'personal_workspace_id': personal.workspace_id if personal else None,
                'live_workspace_id': selected_root.workspace_id if selected_root else None}

    @staticmethod
    def _model_path(path):
        return OrdinaryCoreChatService._settings_path(path.removesuffix("/model") + "/settings") if path.endswith("/model") else False

    @staticmethod
    def is_write_path(path):
        from .chat_sidebar import ChatSidebar
        return (ChatSidebar.is_write_path(path) or path in ('/ultra/chat/personal', '/ultra/chat/live/start', '/ultra/chat/live/stop')
                or OrdinaryApplicationChatService._model_path(path)
                or OrdinaryCoreChatService._settings_path(path) or UltraChatService.is_write_path(path))

    def create_personal_chat(self, body):
        """Browser-only local registration; never creates OAuth or model grants."""
        if type(body) is not dict or body:
            raise UltraChatError(400, 'invalid_ultra_chat_request', 'Expected empty personal chat request')
        if self._api is None:
            raise UltraChatError(403, 'personal_creation_unavailable', 'Personal creation is unavailable here')
        from .standard_live import prepare_personal_chat, personal_chat_registration
        with self._personal_lock:
            try:
                storage_root = self.sidebar().configured_root()
                existed = personal_chat_registration(self.registry, storage_root=storage_root) is not None
                record, _, _ = prepare_personal_chat(self._api, storage_root=storage_root)
            except Exception:
                raise UltraChatError(409, 'personal_storage_unavailable',
                                     'Personal history needs storage review; no existing data changed') from None
        return (200 if existed else 201), {'wa_workspace_id': record.workspace_id, 'created': not existed}


    def _consent_workspace(self):
        from .live_bootstrap import _verified_workspace
        from .standard_live import personal_chat_registration
        record = personal_chat_registration(self.registry)
        if record is None:
            return None, None, None
        try:
            root, wid = _verified_workspace(self._api, record.workspace_id)
        except Exception:
            raise PreSendDenied('personal_storage_unavailable') from None
        return record, root, wid

    def _connection_state(self):
        from .standard_live import read_standard_consent, standard_approval
        session = self._factory._session
        if session is not None:
            if getattr(session, '_close_error', False):
                return ('BLOCKED', 'provider_session_close_unverified', None, None)
            try:
                session.check()
                if session._available:
                    return ('ACTIVE', None, session, getattr(session, '_permission_revision', None))
            except PreSendDenied as exc:
                if str(exc) != 'provider_session_inactive':
                    return ('BLOCKED', str(exc), None, None)
            except Exception:
                return ('BLOCKED', 'provider_session_state_unverifiable', None, None)
        if self._api is not None and self._factory._fixture is None:
            try:
                _, root, wid = self._consent_workspace()
                consent = read_standard_consent(root, wid, standard_approval()) if root is not None else None
                if consent is not None:
                    return ('RESTORE_REQUIRED', self._connection_failure, None, consent['salt'])
            except PreSendDenied as exc:
                return ('BLOCKED', str(exc), None, None)
        return ('INACTIVE', None, None, None)

    def _open_standard_session(self, *, explicit=False):
        import asyncio
        from gigachat_runtime import ProviderSession
        from .standard_live import (personal_chat_registration, prepare_personal_chat,
                                    read_standard_consent, save_standard_consent, standard_approval,
                                    standard_credentials)

        current = self._factory._session
        if current is not None:
            try:
                current.check()
            except PreSendDenied as exc:
                renewable = {'provider_session_inactive'}
                if explicit:
                    renewable |= {'consent_policy_changed', 'consent_credentials_changed',
                                  'credentials_or_scope_invalid', 'consent_revoked_or_replaced'}
                if str(exc) not in renewable:
                    raise
                current.close()
                self._factory._session = None
            else:
                if explicit:
                    raise PreSendDenied('live_already_active')
                return current

        _, root, wid = self._consent_workspace()
        if root is None and explicit:
            storage = self.sidebar().configured_root()
            if storage != self.registry.storage_root and personal_chat_registration(self.registry, storage_root=storage):
                _, root, wid = prepare_personal_chat(self._api)
        if root is None:
            raise PreSendDenied('personal_chat_required')
        approval = standard_approval()
        credential = standard_credentials()
        consent = None if explicit else read_standard_consent(root, wid, approval)
        if not explicit and consent is None:
            raise PreSendDenied('user_permission_required')
        session = ProviderSession(root, wid, approval)

        try:
            if explicit:
                consent = save_standard_consent(root, wid, approval, credential=credential)

            def check_consent():
                if read_standard_consent(root, wid, approval) != consent:
                    raise PreSendDenied('consent_revoked_or_replaced')

            session._check_user_permission = check_consent
            session._permission_revision = consent['salt']
            session._model_enabled = self._api.model_cards.is_enabled
            # Read again under the account lease before any provider I/O.
            check_consent()
            available = asyncio.run(session.discover_models())
            approved = {get_model_spec(c.model_id).provider_model_id for c in approval.contracts}
            if not available.intersection(approved):
                raise PreSendDenied('no_gigachat_models_in_catalog')
        except Exception as exc:
            try:
                session.close()
            except Exception:
                self._factory._session = session
                raise PreSendDenied('live_session_unresolved') from None
            self._connection_failure = str(exc) if isinstance(exc, PreSendDenied) else 'provider_control_request_failed'
            raise PreSendDenied(self._connection_failure) from None
        self._factory._registry = self.registry
        self._factory._session = session
        self._connection_failure = None
        return session

    def start_live(self, body):
        """Explicit owner approval on the established same-origin write route."""
        if type(body) is not dict or body != {'confirmation': 'GIGACHAT 6'}:
            raise UltraChatError(400, 'live_confirmation_required', 'Confirm persistent GigaChat permission')
        if self._api is None or self._factory._fixture is not None:
            raise UltraChatError(403, 'live_unavailable', 'Only normal local STANDARD can start GigaChat')
        if not any(self._api.model_cards.is_enabled(m.model_id) for m in list_model_specs()
                   if m.enabled and m.provider == 'gigachat' and not m.is_local):
            raise UltraChatError(409, 'no_enabled_models', 'Enable a GigaChat model in EVM first')
        from .standard_live import standard_credentials
        try:
            standard_credentials()
        except PreSendDenied:
            raise UltraChatError(409, 'live_credentials_missing',
                                 'Configure the existing GIGACHAT_CREDENTIALS and PERS profile, then restart STANDARD') from None
        with self._personal_lock:
            try:
                restore = self._connection_state()[0] == "RESTORE_REQUIRED"
                session = self._open_standard_session(explicit=not restore)
            except PreSendDenied as exc:
                raise UltraChatError(409, str(exc), 'GigaChat: ' + str(exc)) from None
            except Exception:
                raise UltraChatError(503, 'live_storage_unavailable', 'Provider state requires storage review') from None
            return 200, {'state': 'ACTIVE', 'limits': {'sends': 'PER_USER_TURN',
                         'output_tokens': session.approval.max_answer_tokens,
                         'request_bytes': session.approval.max_request_bytes},
                         'models': self.capability()['models']}

    def stop_live(self, body):
        """Revoke consent even when the runtime has already stopped."""
        if type(body) is not dict or body:
            raise UltraChatError(400, 'invalid_ultra_chat_request', 'Expected empty stop request')
        if self._api is None or self._factory._fixture is not None:
            raise UltraChatError(403, 'live_unavailable', 'Only normal local STANDARD can stop GigaChat')
        from gigachat_runtime import account_owner_lock
        from .standard_live import save_standard_consent, standard_approval
        with self._personal_lock:
            session = self._factory._session
            try:
                _, root, wid = self._consent_workspace()

                def revoke():
                    if root is not None:
                        save_standard_consent(root, wid)

                if session is not None:
                    session.close(before_release=revoke)
                elif root is not None:
                    owner = account_owner_lock(standard_approval().account_id)
                    owner.acquire()
                    try:
                        revoke()
                    finally:
                        owner.release()
            except PreSendDenied as exc:
                raise UltraChatError(409, 'live_session_busy', 'GigaChat: ' + str(exc)) from None
            except Exception:
                raise UltraChatError(503, 'live_storage_unavailable', 'Provider state requires storage review') from None
            self._factory._session = None
            self._connection_failure = None
            return 200, {'state': 'INACTIVE'}

    def create_workspace(self, body):
        raise UltraChatError(405, "method_not_allowed", "Use normal Workspace registration")

    def route(self, path, raw_query):
        from .chat_sidebar import STORAGE
        from .ultra_chat import parse_query
        if path == STORAGE:
            parse_query(raw_query, frozenset())
            return self.sidebar().storage
        if self._model_path(path):
            ws, cid = self._settings_route(path, raw_query)
            return lambda: self.chat_model(ws, cid)
        return super().route(path, raw_query)

    def write_route(self, path, raw_query):
        if path in ('/ultra/chat/live/start', '/ultra/chat/live/stop'):
            if raw_query:
                raise UltraChatError(400, 'invalid_ultra_chat_request', 'Query parameters are not supported')
            return self.start_live if path.endswith('/start') else self.stop_live
        if path == '/ultra/chat/personal':
            if raw_query:
                raise UltraChatError(400, 'invalid_ultra_chat_request', 'Query parameters are not supported')
            return self.create_personal_chat
        if path == "/ultra/chat/workspaces":
            raise UltraChatError(405, "method_not_allowed", "Use normal Workspace registration")
        if self._model_path(path):
            ws, cid = self._settings_route(path, raw_query)
            return lambda body: (200, self.chat_model(ws, cid, body))
        return super().write_route(path, raw_query)

    _incremental_progress = True

    def _default_model(self):
        session = self._factory._session
        if session is not None and not session.synthetic and len(session.approval.contracts) == 1:
            return session.approval.contracts[0].model_id
        return MODEL_ID

    def _selectable_local_models(self):
        if self._colibri_standard:
            catalog = self._standard_catalog()
            return {target['target_id'] for target in catalog['targets']
                    if target['status'] == 'READY' and target['instance_id']
                    and 'chat' in target['allowed_operations']} if catalog else set()
        self._ensure_standard_transport()
        if self._colibri_transport is None:
            return set()
        registry, _, _ = self._api.ultra_connections.registry_snapshot()
        return {spec.model_id for spec in registry.list_model_specs() if spec.is_local and spec.enabled}

    def chat_model(self, wa_workspace_id, chat_id, update=...):
        import re
        from ultra_budget_ledger import BudgetLedger, LedgerDenied
        from .turn_service import read_chat_snapshot

        saving = update is not ...
        if saving and (type(update) is not dict or set(update) != {'model_ref'}
                       or type(update['model_ref']) is not str):
            raise UltraChatError(400, "ordinary_model_not_allowed", "Select the admitted model")
        core = _core()
        root, wid = self._writable_workspace(core, wa_workspace_id)
        allowed = {spec.model_id for spec in list_model_specs()
                   if spec.enabled and spec.provider == 'gigachat' and not spec.is_local}

        def ledger_available(*, enroll=False):
            if self._factory._fixture is not None:
                return True
            ledger = BudgetLedger(root, wid)
            try:
                try:
                    ledger._load()  # The caller already holds and verifies this Workspace lock.
                except FileNotFoundError:
                    if not enroll:
                        return False
                    # Only an explicit user choice can enroll a fresh audit.
                    # initialize checks the marker and refuses adoption of older facts.
                    ledger.initialize()
                return True
            except (LedgerDenied, OSError, ValueError, TypeError, core.StorageReadError, core.StorageWriteError):
                return False

        def is_enabled(model):
            return self._api is None or self._api.model_cards.is_enabled(model)

        def project(model, persisted, enrolled, enabled, availability=None):
            view = {'model_ref': model, 'persisted': persisted, 'enabled': enabled, 'enrolled': enrolled}
            if availability is not None:
                view['availability'] = availability
            return view

        if not saving:
            with read_chat_snapshot(root, wid, chat_id) as metadata:
                model = metadata.get('ordinary_chat_model', self._default_model())
                persisted = 'ordinary_chat_model' in metadata
                enrolled = ledger_available()
            # Catalog discovery is only needed for a local model. It can wait
            # on Client, so do it after releasing the Workspace read lock.
            if isinstance(model, str) and re.fullmatch(r'tgt_[a-f0-9]{64}', model):
                available = 'AVAILABLE' if model in self._selectable_local_models() else 'UNAVAILABLE'
                return project(model, persisted, enrolled, is_enabled(model), available)
            if isinstance(model, str) and (model == CLOUDRU_MODEL_ID or re.fullmatch(r'cloudru_[0-9a-f]{64}', model)):
                ready = self._cloudru_ready(model) is not None
                return project(model, persisted, enrolled, ready, 'AVAILABLE' if ready else 'NOT_APPROVED')
            if not isinstance(model, str) or model not in allowed:
                raise UltraChatError(409, "ordinary_model_invalid", "Saved model requires review")
            return project(model, persisted, enrolled, is_enabled(model))

        model = update['model_ref']
        local = model.startswith('tgt_')
        cloud = model.startswith('cloudru_')
        local_ready = local and model in self._selectable_local_models()
        if not (model in allowed or local_ready or cloud):
            raise UltraChatError(400, "ordinary_model_not_allowed", "Select the admitted model")
        try:
            with core._existing_workspace_writer(root, wid) as writer:
                parts, metadata = core._require_chat_for_write(writer, chat_id)
                if not is_enabled(model) or (cloud and self._cloudru_ready(model) is None):
                    raise UltraChatError(400, "ordinary_model_not_allowed", "Select the admitted model")
                enrolled = ledger_available(enroll=True)
                if metadata.get('ordinary_chat_model') != model:
                    core._replace_verified(writer.anchor, parts + ('metadata.json',),
                        _chat_metadata_bytes(core, {**metadata, 'ordinary_chat_model': model}))
                return project(model, True, enrolled, True, 'AVAILABLE' if local or cloud else None)
        except (core.StorageWriteError, core.ChatNotFoundError, OSError, ValueError):
            raise UltraChatError(503, "ordinary_model_unavailable", "Chat model could not be verified") from None

    def submit_turn(self, wa_workspace_id, chat_id, body, *, diagnostic=False):
        if type(body) is dict and 'agent_mode' in body:
            if body.get('agent_mode') != 'READ' or set(body) != {'idempotency_key','model_ref','text','agent_mode'}:
                raise UltraChatError(400, 'invalid_turn_request', 'Invalid agent mode')
            return self._submit_agent(wa_workspace_id, chat_id, body)
        if type(body) is dict and type(body.get("text")) is str:
            from .ordinary_chat_bridge import ORDINARY_LIMITS
            try:
                used = len(body["text"].encode("utf-8"))
            except UnicodeError:
                raise UltraChatError(400, "invalid_turn_request", "Expected valid UTF-8") from None
            if self._standard_chat:
                from .chat_context_limits import check_raw
                check_raw(body['text'])
            elif used > ORDINARY_LIMITS.max_message_bytes:
                raise UltraChatError(400, "limit_question", "Question exceeds the UTF-8 limit",
                                     reason=f"{used}/{ORDINARY_LIMITS.max_message_bytes}")
        if type(body) is dict and type(body.get("model_ref")) is str and body["model_ref"].startswith("cloudru_"):
            return self._submit_cloudru(wa_workspace_id, chat_id, body)
        root, wid = self._writable_workspace(_core(), wa_workspace_id)
        with self._owner_lock:
            active = self._owners.get((wid, chat_id))
            if active is not None and active[3] == 'agent-read-offline:v1':
                raise UltraChatError(409, 'test_chat_busy', 'Wait for the active agent Turn')
        if type(body) is not dict or set(body) != {"idempotency_key", "model_ref", "text"}:
            raise UltraChatError(400, "invalid_turn_request", "Expected model, text and retry key")
        registry_allowed = {m.model_id for m in list_model_specs() if m.enabled and m.provider == 'gigachat' and not m.is_local}
        import re
        ref=body.get("model_ref")
        local=type(ref) is str and re.fullmatch(r"tgt_[a-f0-9]{64}",ref) is not None
        if type(ref) is not str or (ref not in registry_allowed and not local):
            raise UltraChatError(400, "ordinary_model_not_allowed", "Select the admitted model")
        local_transport_problem = self._ensure_standard_transport() if local else None
        if local and self._colibri_transport is None:
            # Only a previously accepted local Turn may be replayed read-only.
            from .turn_service import KEY, TurnService, identities
            key=body.get("idempotency_key")
            if type(key) is not str or not KEY.fullmatch(key):
                raise UltraChatError(403,local_transport_problem or "local_provider_unavailable","Local provider is not enabled")
            root,wid=self._writable_workspace(_core(),wa_workspace_id)
            reader=TurnService(test_roots=[root])
            try:
                with reader._session(root,wid,chat_id):
                    previous=reader._load(root,wid,chat_id,identities(wid,chat_id,key)["turn_id"])
                    if previous["schema_version"]!=3:
                        raise UltraChatError(403,"local_provider_unavailable","Local provider is not enabled")
            except UltraChatError:
                raise UltraChatError(403,local_transport_problem or "local_provider_unavailable","Local provider is not enabled") from None
        if local and self._colibri_standard:
            from .turn_service import KEY, TurnService, identities
            key=body.get('idempotency_key')
            if type(key) is not str or not KEY.fullmatch(key):
                raise UltraChatError(400,'invalid_turn_request','Invalid retry key')
            root,wid=self._writable_workspace(_core(),wa_workspace_id)
            reader=TurnService(test_roots=[root])
            try:
                with reader._session(root,wid,chat_id):
                    previous=reader._load(root,wid,chat_id,identities(wid,chat_id,key)['turn_id'])
            except UltraChatError as exc:
                if exc.code not in ('turn_not_found','turn_acceptance_incomplete'):
                    raise
                previous=None
            if previous is None:
                selected=self.chat_model(wa_workspace_id,chat_id)
                if selected['model_ref']!=ref or not selected['enabled']:
                    raise UltraChatError(409,'ordinary_model_selection_changed','Saved model is unavailable')
                if not self._auto_colibri:
                    self._standard_grant(root,wid,chat_id,ref)
            elif previous['schema_version']!=3 or previous['references']['config_ref']!='colibri-standard:v1':
                raise UltraChatError(409,'idempotency_conflict','Retry key belongs to another Turn')
        replay = None
        if self._factory._fixture is None and not local:
            replay = self._prepare_standard_turn(wa_workspace_id, chat_id, body)
        elif self._api is not None and not self._api.model_cards.is_enabled(body['model_ref']):
            from .turn_service import KEY, TurnService, identities
            accepted = False
            key = body.get('idempotency_key')
            if type(key) is str and KEY.fullmatch(key):
                root, wid = self._writable_workspace(_core(), wa_workspace_id)
                reader = TurnService(test_roots=[root])
                try:
                    with reader._session(root, wid, chat_id):
                        reader._load(root, wid, chat_id, identities(wid, chat_id, key)['turn_id'])
                    accepted = True
                except UltraChatError as exc:
                    if exc.code not in ('turn_not_found', 'turn_acceptance_incomplete'):
                        raise
            if not accepted:
                raise UltraChatError(403, "ordinary_model_disabled", "Model is disabled in EVM")
        # Preserve the existing Turn/error contract: the immutable admitted wire
        # is refused by session.validate_wire before physical POST for an absent
        # catalog model; UI availability alone must not change stored outcomes.
        root, _ = self._writable_workspace(_core(), wa_workspace_id)
        self._factory.fixture_for(self.registry, root)
        result = replay if replay is not None else super().submit_turn(wa_workspace_id, chat_id, body)
        return self._publish_card_result(body, result, diagnostic)

    def _publish_card_result(self, body, result, diagnostic):
        if (self._api is not None and result.get('execution_mode') == 'COLIBRI_STANDARD'
                and result.get('state') == 'SUCCEEDED' and result.get('target_id') == body.get('model_ref')):
            try:
                cards = self._api.model_cards
                synced = cards.record_chat_success(result['target_id'],
                    cards.local_version(result['target_id'], result['model_id']),
                    turn_id=result['turn_id'], completed_at=result['completed_at'],
                    local_model=result['model_id'])
                result = {**result, 'evm_status_sync':'UPDATED' if synced else 'NO_CHANGE'}
            except Exception:
                result = {**result, 'evm_status_sync':'UNAVAILABLE'}
        if (self._api is not None and result.get('execution_mode') in ('REAL','CLOUDRU_REAL')
                and type(result.get('evm_profile')) is dict):
            try:
                if result.get('state') == 'SUCCEEDED':
                    synced = self._api.model_cards.record_chat_success(body['model_ref'],
                        result['evm_profile']['settings_version'], turn_id=result['turn_id'], diagnostic=diagnostic,
                        completed_at=result.get('completed_at'))
                elif result.get('state') == 'UNKNOWN':
                    synced = self._api.model_cards.record_chat_unknown(body['model_ref'],
                        result['evm_profile']['settings_version'], turn_id=result['turn_id'], diagnostic=diagnostic)
                elif result.get('state') == 'FAILED':
                    synced = self._api.model_cards.record_chat_failure(body['model_ref'],
                        result['evm_profile']['settings_version'],
                        code=result.get('diagnostic_code') or result['state'].lower(), turn_id=result['turn_id'],
                        diagnostic=diagnostic)
                else:
                    synced = False
                result = {**result, 'evm_status_sync': 'UPDATED' if synced else 'NO_CHANGE'}
            except Exception:
                # The committed Turn/RAW/ledger must remain readable even if
                # the secondary EVM indicator store needs repair.
                result = {**result, 'evm_status_sync': 'UNAVAILABLE'}
        return self._application_view(result)

    def _submit_cloudru(self, wa_workspace_id, chat_id, body):
        from .cloudru_transport import MODE, REAL_MODE
        from .turn_service import KEY, _digest, identities
        if (set(body) != {"idempotency_key", "model_ref", "text"}
                or type(body.get("idempotency_key")) is not str
                or not KEY.fullmatch(body["idempotency_key"]) or type(body.get("text")) is not str):
            raise UltraChatError(400, "invalid_turn_request", "Expected model, text and retry key")
        root, wid = self._writable_workspace(_core(), wa_workspace_id)
        reader = self._turns_for(root, wid, chat_id)
        with reader._read_session(root, wid, chat_id) as metadata:
            turn_id = identities(wid, chat_id, body["idempotency_key"])["turn_id"]
            try:
                previous = reader._load(root, wid, chat_id, turn_id)
            except UltraChatError as error:
                if error.code != "turn_not_found":
                    raise
            else:
                refs = previous["references"]
                if (previous.get("ordinary_admission", {}).get("provider_mode") not in (MODE, REAL_MODE)
                        or refs["model_ref"] != body["model_ref"]
                        or previous["request_sha256"] != _digest({**body, **refs})):
                    raise UltraChatError(409, "idempotency_conflict", "Retry key belongs to another request")
                return self._application_view(reader._view(root, previous))
            selected = metadata.get("ordinary_chat_model", self._default_model())
        pin = self._cloudru_ready(body["model_ref"])
        if pin is None:
            if body["model_ref"] != CLOUDRU_MODEL_ID:
                raise UltraChatError(400, "ordinary_model_not_allowed", "Select an admitted model")
            raise UltraChatError(403, "cloudru_hold", "Cloud.ru profile or credential is unavailable")
        key = self._api.model_cards.external_fixture_key(pin, body["model_ref"])
        if key is None:
            raise UltraChatError(409, "cloudru_turn_changed", "Cloud.ru profile changed")
        if key in body["text"]:
            raise UltraChatError(400, "invalid_turn_request", "The message contains a credential")
        if selected != body["model_ref"]:
            raise UltraChatError(409, "ordinary_model_selection_changed", "Select the available Cloud.ru model")
        result = super().submit_turn(wa_workspace_id, chat_id, body)
        return self._publish_card_result(body, result, False)

    def _submit_agent(self, wa_workspace_id, chat_id, body):
        root, wid = self._writable_workspace(_core(), wa_workspace_id)
        scope = (wid, chat_id)
        with self._owner_lock:
            if scope in self._owners:
                raise UltraChatError(409, 'test_chat_busy', 'Wait for the active Chat Turn')
            from .turn_service import TurnService
            self._owners[scope] = (body.get('idempotency_key'), TurnService(test_roots=[root]), 'agent:'+chat_id, 'agent-read-offline:v1')
        try:
            return self._submit_agent_bound(wa_workspace_id, chat_id, body)
        finally:
            with self._owner_lock:
                self._owners.pop(scope, None)

    def _submit_agent_bound(self, wa_workspace_id, chat_id, body):
        from .turn_service import TurnService, KEY, identities
        clean = {k:body[k] for k in ('idempotency_key','model_ref','text')}
        key = clean['idempotency_key']
        if type(key) is not str or not KEY.fullmatch(key):
            raise UltraChatError(400, 'invalid_turn_request', 'Invalid retry key')
        root, wid = self._writable_workspace(_core(), wa_workspace_id)
        # A restarted/default server may inspect a prior agent Turn without a grant.
        reader = TurnService(test_roots=[root])
        try:
            with reader._session(root, wid, chat_id):
                previous = reader._load(root,wid,chat_id,identities(wid,chat_id,key)['turn_id'])
        except UltraChatError as exc:
            if exc.code not in ('turn_not_found','turn_acceptance_incomplete'): raise
            previous = None
        if previous is not None:
            if previous['schema_version'] != 4:
                raise UltraChatError(409, 'idempotency_conflict', 'Retry mode differs')
            turns = reader
        else:
            binding = self._factory._agent_binding
            if binding is None or binding.model != clean['model_ref']:
                raise UltraChatError(403,'agent_capability_unavailable','Provider Tool Calling is not admitted')
            if self._api is not None and not self._api.model_cards.is_enabled(clean['model_ref']):
                raise UltraChatError(403,'ordinary_model_disabled','Model is disabled in EVM')
            binding.check(root,wid,chat_id)
            # Shared history validation refuses any nonterminal Chat Turn.
            turns = TurnService(test_roots=[root],agent_binding=binding)
            turns._agent_context_loader = lambda: self._chat_context(root,chat_id)
        with self._owner_lock:
            self._owners[(wid,chat_id)] = (key,turns,'agent:'+chat_id,'agent-read-offline:v1')
        return turns.submit(root,wid,chat_id,{**clean,'context_ref':'agent:'+chat_id,
                                              'config_ref':'agent-read-offline:v1'})

    @staticmethod
    def _require_resolved_local_chat(root, wid, chat_id):
        from .turn_service import TURN, TurnService
        from .ultra_chat import _run_index
        turns = TurnService(test_roots=[root])
        with turns._read_session(root, wid, chat_id):
            runs, _, source = _run_index(_core(), root)
            if source == "run_index_unavailable":
                raise UltraChatError(503, "turn_storage_unavailable", "Run index could not be verified")
            for run_id, entry in runs.items():
                if (entry.get("chat_id") != chat_id or not TURN.fullmatch(run_id)
                        or entry.get("run_status") in {"COMPLETED", "FAILED", "CANCELLED"}):
                    continue
                turn = turns._view(root, turns._load(root, wid, chat_id, run_id))
                if turn["state"] not in {"SUCCEEDED", "FAILED", "CANCELLED"}:
                    raise UltraChatError(409, "local_request_unresolved", "A prior Chat Turn is unresolved")

    def _standard_binding(self, transport):
        from .colibri_binding import BindingError, BindingStore
        connections=self._api.ultra_connections
        if transport is None:
            raise UltraChatError(403, "local_provider_unavailable", "Client is unavailable")
        try:
            binding=BindingStore(connections.path.parent.parent).load()
        except BindingError:
            raise UltraChatError(403, "local_binding_changed", "Client binding requires review") from None
        launch=(connections.managed_client().active_launch if self._auto_colibri else transport._expected_launch)
        if (binding is None or not binding.auto_connect or launch is None
                or str(transport.profile)!=binding.profile or transport.expected!=binding.bridge_id
                or transport._expected_launch!=launch):
            raise UltraChatError(403,'local_binding_changed','Client binding requires review')
        return binding, launch

    @staticmethod
    def _local_admission_target(transport, target_id, instance_id=None):
        from .colibri_bridge_transport import BridgeFault
        try:
            return transport.admission_target(target_id, instance_id)
        except BridgeFault as exc:
            raise UltraChatError(409, exc.code, "Local model admission refused") from None

    def _standard_grant(self,root,wid,chat_id,target_id):
        transport = self._colibri_transport
        binding, launch = self._standard_binding(transport)
        grant=self._colibri_grants.check(wid,chat_id)
        if grant[:3]!=(binding.bridge_id,launch[1],target_id):
            raise UltraChatError(403,'local_permission_required','Scoped local permission changed')
        StandardColibriScope(self.registry,self._api,root,wid,binding)
        return binding,grant,transport

    def _cloud_adapter(self, root, wid, mid, pin, context_ref, context_loader):
        from .ordinary_chat_bridge import OrdinaryCoreAdapter
        cards = self._api.model_cards
        card = cards.card(mid)
        profile = cards.execution_snapshot(mid)
        fixture = self._factory._cloudru_fixture

        def current_key(expected):
            if fixture is None and not self._cloudru_standard():
                return None
            return cards.external_fixture_key(expected, mid)

        if (card["provider_id"] != "cloudru" or not card["enabled"] or pin is None
                or current_key(pin) is None or card["settings_version"] != profile["settings_version"]):
            raise UltraChatError(409, "cloudru_turn_changed", "Model or connection changed")
        adapter = OrdinaryCoreAdapter.for_cloudru(fixture, current_key, pin, context_ref=context_ref,
            context_loader=context_loader, profile_id=card["profile_id"], wire_model=card["provider_model_id"],
            evm_profile=profile, workspace=(self.registry, Path(root), wid) if fixture is None else None)
        adapter.presentation_name = card["display_name"]
        return adapter

    def _turns_for(self, root, workspace_id, chat_id):
        turns = super()._turns_for(root, workspace_id, chat_id)
        turns.drafts = self._drafts
        return turns

    def _submission_turns(self,root,context,context_ref,response,body,previous):
        turns, config = self._build_submission(root, context, context_ref, response, body, previous)
        turns.drafts = self._drafts
        return turns, config

    def _build_submission(self,root,context,context_ref,response,body,previous):
        from .colibri_turn import ColibriTurnAdapter, STANDARD_CONFIG_REF, model_ref
        from .turn_service import OFFLINE_REF, TurnService
        if body["model_ref"].startswith("cloudru_"):
            from .turn_service import read_chat_snapshot
            pin = self._cloudru_ready(body["model_ref"])
            if previous is not None or pin is None:
                raise UltraChatError(409, "cloudru_turn_changed", "Cloud.ru Turn or configuration changed")
            chat_id = context_ref.removeprefix("stage5:")
            core = _core()
            wid = core.read_workspace_identity_bounded(root).get("workspace_id")

            def context_loader():
                with read_chat_snapshot(root, wid, chat_id) as metadata:
                    if metadata.get("ordinary_chat_model") != body["model_ref"]:
                        raise UltraChatError(409, "ordinary_model_selection_changed", "Saved model changed")
                    return self._chat_context(root, chat_id)

            adapter = self._cloud_adapter(root, wid, body["model_ref"], pin, context_ref, context_loader)
            return TurnService(test_roots=[root], offline_adapter=adapter), OFFLINE_REF
        local=(previous['schema_version']==3 if previous is not None else model_ref(body['model_ref']))
        if not self._colibri_standard or not local:
            turns, config = super()._submission_turns(root,context,context_ref,response,body,previous)
            # A pre-stream ACCEPTING/READY Turn retains its original admitted
            # representation. The exact envelope is checked again before send.
            if previous is not None and not local and turns._ordinary():
                turns._offline_adapter._stream = previous.get('ordinary_admission', {}).get('stream') is True
            if previous is None and not local and self._api is not None and turns._ordinary():
                turns._offline_adapter.presentation_name = self._api.model_cards.card(body["model_ref"])["display_name"]
            return turns, config
        if previous is not None:
            if previous['references']['config_ref']!=STANDARD_CONFIG_REF:
                raise UltraChatError(409,'idempotency_conflict','Retry mode changed')
            return TurnService(test_roots=[root]),STANDARD_CONFIG_REF
        chat_id=context_ref.removeprefix('stage5:')
        wid=_core().read_workspace_identity_bounded(root)['workspace_id']
        self._require_resolved_local_chat(root, wid, chat_id)
        target_id = body['model_ref']
        if self._auto_colibri:
            if not self._registered_standard():
                raise UltraChatError(403, 'local_scope_changed', 'Trusted Client sending requires normal STANDARD')
            connections = self._api.ultra_connections
            controller = connections.managed_client()
            with connections._catalog_lock:
                transport = self._colibri_transport
                binding, launch = self._standard_binding(transport)
                generation = controller._generation
            target = self._local_admission_target(transport, target_id)
            instance = target['instance_id']
            scope = StandardColibriScope(self.registry, self._api, root, wid, binding)

            def authorize(f):
                scope.check()
                with connections._catalog_lock:
                    if (controller._generation != generation or self._standard_binding(transport) != (binding, launch)
                            or (f.bridge_id, f.launch_identity, f.target_id, f.instance_id) !=
                                (binding.bridge_id, launch[1], target_id, instance)):
                        raise UltraChatError(403, 'local_binding_changed', 'Trusted Client or selected instance changed')
        else:
            binding, grant, transport = self._standard_grant(root, wid, chat_id, target_id)
            instance = grant[3]
            self._local_admission_target(transport, target_id, instance)
            scope = StandardColibriScope(self.registry, self._api, root, wid, binding)

            def authorize(f):
                scope.check()
                self._colibri_grants.check(wid, chat_id, f, consume=True, expected=grant)
        adapter = ColibriTurnAdapter(transport, lambda: self._chat_context(root, chat_id),
            self._colibri_enabled, authorize=authorize, expected_instance=instance)
        return TurnService(test_roots=[root],colibri_adapter=adapter,
                           colibri_scope=scope),STANDARD_CONFIG_REF

    def _prepare_standard_turn(self, wa_workspace_id, chat_id, body):
        from .turn_service import TurnService, read_chat_snapshot
        from ultra_budget_ledger import BudgetLedger, LedgerDenied

        root, wid = self._writable_workspace(_core(), wa_workspace_id)
        reader = TurnService(test_roots=[root])
        reader.drafts = self._drafts
        session = self._factory._session
        provider_mode = 'PROTOCOL_TEST' if session is not None and session.synthetic else 'REAL'
        replay = reader.recover_existing_ordinary(root, wid, chat_id, body, provider_mode=provider_mode)
        if replay is not None:
            return replay
        if self._api is not None and not self._api.model_cards.is_enabled(body['model_ref']):
            raise UltraChatError(403, 'ordinary_model_disabled', 'Model is disabled in EVM')
        with read_chat_snapshot(root, wid, chat_id) as metadata:
            if metadata.get('ordinary_chat_model', self._default_model()) != body['model_ref']:
                raise UltraChatError(409, 'ordinary_model_selection_changed', 'Chat model changed; reload the saved selection')
        connection, reason, _, _ = self._connection_state()
        if connection in ('INACTIVE', 'BLOCKED'):
            reason = reason or 'user_permission_required'
            raise UltraChatError(403, 'ordinary_real_hold', 'GigaChat: ' + reason, reason=reason)
        try:
            BudgetLedger(root, wid).initialize()
        except LedgerDenied:
            raise UltraChatError(409, 'ordinary_workspace_not_enrolled',
                                 'Workspace audit needs review before sending') from None
        with self._personal_lock:
            try:
                self._open_standard_session()
                self._factory.require_real()
            except PreSendDenied as exc:
                self._connection_failure = str(exc)
                raise UltraChatError(403, 'ordinary_real_hold', 'GigaChat: ' + str(exc), reason=str(exc)) from None
            except Exception:
                raise UltraChatError(503, 'live_storage_unavailable', 'Provider state requires storage review') from None
        return None

    def _application_view(self, result):
        # Durable TEST_OFFLINE provenance is retained; only the browser envelope
        # names its actual application route. No synthetic result is called REAL.
        session = self._factory._session
        return {**result, "mode": "ORDINARY", "execution_mode":
                result.get('execution_mode') or (('PROTOCOL_TEST' if session.synthetic else 'REAL') if session else "OFFLINE_APPLICATION")}

    def _turn_request(self, action, wa_workspace_id, chat_id, value, body=None):
        result = super()._turn_request(action, wa_workspace_id, chat_id, value, body)
        return result if action == "submit" else self._application_view(result)

    def latest_turn(self, wa_workspace_id, chat_id):
        result = super().latest_turn(wa_workspace_id, chat_id)
        return {**result, "turn": self._application_view(result["turn"]) if result["turn"] else None}

    def chats(self, wa_workspace_id):
        listing = super().chats(wa_workspace_id)
        listing["chats"] = [c for c in listing["chats"] if c.get("chat_id") != DIAGNOSTICS]
        core = _core()
        root = self._registration(wa_workspace_id).workspace_root
        for item in listing['chats']:
            if item['status'] != 'ok':
                continue
            try:
                history = core.read_chat_history_bounded(root, item['chat_id'],
                                                         cache=self._history_cache, summary=True)
            except core.StorageReadError:
                continue
            item['last_activity_at'] = history['last_activity_at']
            if 'model_ref' in history:
                item['model_ref'] = history['model_ref']
        return listing

    def messages(self, wa_workspace_id, chat_id, before, limit):
        if self._factory._fixture is not None:
            # Synthetic application tests retain Stage 5's strict TEST Turn/RAW checks.
            page = super().messages(wa_workspace_id, chat_id, before, limit)
        else:
            # STANDARD must read historical Tk/Ultra RAW without requiring a
            # TEST_OFFLINE Turn. The shared bounded reader still verifies the
            # workspace identity, message ownership, limits and damaged records.
            page = UltraChatService.messages(self, wa_workspace_id, chat_id, before, limit)
            try:
                # Usage is optional display data; missing historical Turn/ledger
                # enrollment cannot make otherwise readable RAW disappear.
                page['usage_summary'] = self._project_message_usage(wa_workspace_id, chat_id, page)
            except (UltraChatError, OSError, ValueError, KeyError, TypeError):
                page['usage_summary'] = {'available': False, 'synthetic': False}
        page['usage_summary']['synthetic'] = bool(self._factory._fixture is not None
            or self._factory._session and self._factory._session.synthetic)
        if page['usage_summary'].get('attempts') == 0:
            page['usage_summary']['available'] = False
        return page

    def _limit_profile(self, metadata, limits):
        """Local configuration only. No authorization, key, catalog refresh or token lookup."""
        import re
        from dataclasses import replace
        from .ordinary_chat_bridge import ORDINARY_LIMITS, PROVIDER_RESPONSE_BYTES, cloud_limits, provider_limits
        from .chat_recovery_writer import INTERVAL_MS, BATCH_BYTES, QUEUE_BYTES

        model = metadata.get("ordinary_chat_model", self._default_model())
        if type(model) is not str:
            raise ValueError("Invalid selection")
        if re.fullmatch(r"tgt_[a-f0-9]{64}", model):
            from .colibri_bridge_transport import MAX_BODY, MAX_EVENT, MAX_SSE_BYTES
            from .colibri_turn import MAX_RAW_JSON
            if self._api is not None:
                target = self._api.ultra_connections.local_target(model, refresh=False)
                if target:
                    config = target.get('limits') or {}
                    limits.update(window=config.get('context_tokens'), confirmed_window=config.get('context_tokens'), provider_answer=config.get('max_output_tokens'),
                                  wire_limit=min(MAX_BODY,config.get('request_bytes') or MAX_BODY),
                                  capabilities=target.get('capabilities',{}),
                                  reserve=min(metadata.get('ordinary_chat_settings',{}).get('answer_tokens',10000),
                                              config.get('max_output_tokens') or 9007199254740991))
            limits.update(source="Client", model=model, request=None,
                          local=dict(body=MAX_BODY, event=MAX_EVENT, stream=MAX_SSE_BYTES, raw=MAX_RAW_JSON))
            return None

        session = self._factory._session
        cards = self._api.model_cards if self._api is not None else None
        answer = metadata.get("ordinary_chat_settings", {}).get("answer_tokens")
        limits["saved_answer"] = answer is not None
        if model.startswith("cloudru_"):
            from .cloudru_transport import bound_model
            if cards is None:
                raise ValueError("No Cloud.ru profile")
            _, profiles, models, _ = cards._external_snapshot()
            entry = models[model]
            spec = bound_model(entry["profile_id"], entry["provider_model_id"])
            if spec.model_id != model:
                raise ValueError("Model changed")
            request = cloud_limits(profiles[entry["profile_id"]]["timeout_seconds"],
                                   fixture=self._factory._cloudru_fixture is not None, answer_tokens=answer or 10000)
            limits["source"] = "Cloud.ru"
        else:
            spec = get_model_spec(model)
            if spec.provider != "gigachat" or spec.is_local:
                raise ValueError("Unknown provider")
            timeout = ORDINARY_LIMITS.timeout_seconds
            if cards is not None and self._factory._fixture is None and not (session and session.synthetic):
                settings = cards._settings()
                if settings["state"] == "CORRUPT":
                    raise ValueError("Invalid profile")
                timeout = cards._profile_for(settings, spec)["timeout_seconds"]
            if session is not None:
                approval = session.approval
                contract = next((c for c in approval.contracts if c.model_id == model), None)
                if contract is None:
                    raise ValueError("Model not in session")
                window, maximum = session.model_limits(contract)
                requested = answer or (10000 if approval.user_turn_mode else approval.max_answer_tokens)
                request = provider_limits(approval, contract, min(maximum,requested), timeout)
                facts = session._catalog_limits.get(spec.provider_model_id, {}) if contract.use_catalog_window else {}
                limits.update(source="GigaChat", window=window, confirmed_window=window,
                              profile_estimate=contract.context_tokens if contract.use_catalog_window else None,
                              session_answer=approval.max_answer_tokens, model_answer=maximum,
                              provider_answer=facts.get("max_output_tokens", contract.provider_output_cap_tokens))
                for name, ceiling in (("inference", approval.max_inference), ("liability", approval.max_liability_tokens)):
                    if ceiling is not None:
                        limits[name] = dict(maximum=ceiling, used=session._counts[name])
            elif self._factory._fixture is None:
                from .standard_live import standard_approval
                approval = standard_approval()
                contract = next(c for c in approval.contracts if c.model_id == model)
                request = provider_limits(approval, contract, answer or 10000, timeout)
                limits.update(source="STANDARD", window=None, confirmed_window=None,
                              profile_estimate=contract.context_tokens,
                              session_answer=approval.max_answer_tokens, model_answer=contract.output_tokens)
            else:
                request = ORDINARY_LIMITS
        limits.update(model=model, request=vars(request).copy())
        if limits["source"] != "OFFLINE":
            limits["recovery"] = dict(interval_ms=INTERVAL_MS, batch_bytes=BATCH_BYTES,
                                      queue_bytes=min(QUEUE_BYTES, request.max_response_bytes))
        return spec

    def chat_preferences(self, wa_workspace_id, chat_id, update=..., *, measure=False):
        result = super().chat_preferences(wa_workspace_id, chat_id, update, measure=measure)
        if self._factory._session is not None:
            caps = result["limits"]
            result["effective_answer_tokens"] = (caps["request"]["max_output_tokens"]
                                                  if caps["source"] == "GigaChat" else None)
            result["applied_to_provider"] = caps["source"] == "GigaChat" and self.capability()["available"]
        return result

    def _fixture_turns(self, root, context=(), context_ref='offline-read:v1', response_text='TEST'):
        from .turn_service import TurnService
        from .ordinary_chat_bridge import OrdinaryCoreAdapter
        session = self._factory._session
        if session is None:
            if self._factory._fixture is not None:
                return super()._fixture_turns(root, context, context_ref, response_text)
            return TurnService(test_roots=[root])  # Read-only recovery; no sender.
        chat_id = context_ref.removeprefix('stage5:') if context_ref.startswith('stage5:') else None
        model_id = self._default_model()
        answer = session.approval.max_answer_tokens
        if chat_id:
            identity = _core().read_workspace_identity_bounded(root)
            workspace_id = identity.get('workspace_id') if identity.get('status') == 'ok' else None
            if not workspace_id:
                raise UltraChatError(409, 'workspace_unavailable', 'Workspace identity needs review')
            with _core()._existing_workspace_writer(root, workspace_id) as writer:
                _, metadata = _core()._require_chat_for_write(writer, chat_id)
                model_id = metadata.get('ordinary_chat_model', model_id)
                answer = metadata.get('ordinary_chat_settings', {}).get('answer_tokens', answer)
        if not chat_id:
            return TurnService(test_roots=[root])
        evm_profile = None
        if self._api is not None and not session.synthetic:
            from .model_cards import ModelCardsError
            try:
                evm_profile = self._api.model_cards.execution_snapshot(model_id)
            except ModelCardsError:
                raise PreSendDenied('evm_profile_unavailable') from None
        adapter = OrdinaryCoreAdapter.for_provider(session, context_ref=context_ref, model_id=model_id,
            context_loader=lambda: self._chat_context(root, chat_id), answer_tokens=answer,
            evm_profile=evm_profile)
        scope = (None if Path(root).absolute() == session.root and workspace_id == session.workspace_id
                 else RegisteredProviderWorkspace(self.registry, session, root, workspace_id))
        return TurnService(test_roots=[root], offline_adapter=adapter, provider_session=session,
                           provider_workspace=scope)


class _OrdinaryTurnChecker:
    """EVM check uses the visible Ordinary Chat Turn, never a second sender."""
    def __init__(self, service):
        self.service = service

    @property
    def authorized(self):
        state, _, session, _ = self.service._connection_state()
        return state == 'RESTORE_REQUIRED' or (state == 'ACTIVE' and not session.synthetic)

    @property
    def reason(self):
        state, reason, _, _ = self.service._connection_state()
        if state == 'BLOCKED':
            return 'GigaChat: ' + reason
        return "Провайдер не подключён. Подключите GigaChat в EVM." if state == 'INACTIVE' else ""

    def cloud_available(self):
        return self.service._factory._cloudru_fixture is not None or self.service._cloudru_standard()

    def server_catalog(self):
        """One explicit, non-generating provider operation. Never issue consent."""
        from dataclasses import replace
        from gigachat_runtime import ProviderSession
        from .standard_live import standard_credentials, standard_approval
        service = self.service
        if service._factory._fixture is not None or not service._registered_standard():
            return None
        with service._personal_lock:
            state, _, current, _ = service._connection_state()
            if state == 'BLOCKED' or (current is not None and current.synthetic):
                raise PreSendDenied("provider_blocked")
            if state == 'ACTIVE':
                # The single discovery on this lease has already been consumed.
                # Validate the current authority/token and use that discovery.
                from gigachat_transport import get_access_token
                current.check()
                asyncio.run(get_access_token(authority=current))
                current.check()
                return current._available, True
            standard_credentials()
            _, root, wid = service._consent_workspace()
            if root is None:
                from .standard_live import prepare_personal_chat
                _, root, wid = prepare_personal_chat(service._api, technical=True)
            if service._factory._session is not None:
                service._factory._session.close()
                service._factory._session = None
            control = replace(standard_approval(), user_turn_mode=False, contracts=(), max_oauth=1,
                              max_request_bytes=4096, max_answer_tokens=1,
                              max_inference=0, max_liability_tokens=1, user_go="Explicit provider catalog only")
            session = ProviderSession(root, wid, control)
            try:
                return asyncio.run(session.discover_models()), False
            finally:
                session.close()

    def confirm(self, cards, mid, preview):
        """One verified selection, one technical Ordinary Turn. No working chat loader."""
        from .model_cards import CheckRefusedError, safe_text, SettingsConflictError
        from .ordinary_chat_bridge import OrdinaryCoreAdapter
        from .turn_service import TurnService, OFFLINE_REF
        from .standard_live import prepare_personal_chat
        from .api_profiles import verified_preview
        service = self.service
        if service._api is None or service._api.model_cards is not cards:
            raise CheckRefusedError("Model directory unavailable")
        card, message, limit = verified_preview(cards, mid, preview)
        cloud = card["provider_id"] == "cloudru"
        session = None
        ref = "evm-check:" + preview["request_id"]

        def current():
            if cards._external_snapshot()[0] != preview["revision"]:
                raise PreSendDenied("settings_changed")
            if session is not None and service._factory._session is not session:
                raise PreSendDenied("session_changed")

        try:
            if cloud:
                pin = service._cloudru_ready(mid, probe=True)
                if pin is None:
                    raise CheckRefusedError("Cloud.ru profile unavailable")
                with service._personal_lock:
                    _, root, wid = service._consent_workspace()
                    if root is None:
                        _, root, wid = prepare_personal_chat(service._api, technical=True)
                adapter = service._cloud_adapter(root, wid, mid, pin, ref, lambda: ())
            else:
                session, record = self._authorized_session(mid, card["provider_model_id"])
                root, wid = session.root, session.workspace_id
                profile = cards.execution_snapshot(mid)
                adapter = OrdinaryCoreAdapter.for_provider(session, context_ref=ref, model_id=mid,
                    context_loader=lambda: (), evm_profile=profile)
            # The single technical check is not a user conversation. Preserve
            # the original diagnostic envelope irrespective of chat preferences.
            from .ordinary_chat_bridge import ORDINARY_LIMITS, PROVIDER_RESPONSE_BYTES
            from dataclasses import replace
            adapter.standard = False
            adapter._limits = replace(ORDINARY_LIMITS, timeout_seconds=adapter._limits.timeout_seconds,
                max_request_bytes=ORDINARY_LIMITS.max_request_bytes if cloud else min(4096,session.approval.max_request_bytes),
                max_output_tokens=min(ORDINARY_LIMITS.max_output_tokens,adapter._limits.max_output_tokens),
                max_response_bytes=min(PROVIDER_RESPONSE_BYTES,adapter._limits.max_response_bytes))
            if adapter._evm_profile["settings_version"] != preview["settings_version"]:
                raise SettingsConflictError("Diagnostic binding changed")
            current()
            adapter._preview_guard = current
            turns = TurnService(test_roots=[root], offline_adapter=adapter, provider_session=session)
            _core().create_chat_record(root, "Диагностика EVM", chat_id=DIAGNOSTICS, expected_workspace_id=wid)
        except (PreSendDenied, UltraChatError):
            raise CheckRefusedError("Provider permission, identity or connection changed") from None
        try:
            result = turns.submit(root, wid, DIAGNOSTICS, dict(idempotency_key=preview["request_id"],
                model_ref=mid, context_ref=ref, config_ref=OFFLINE_REF, text=message))
        except (UltraChatError, PreSendDenied) as exc:
            if isinstance(exc, UltraChatError) and exc.code in ("invalid_offline_request", "idempotency_conflict"):
                raise CheckRefusedError("Diagnostic request refused") from None
            return {"outcome":"UNKNOWN", "text":"Результат не подтверждён."}
        except Exception:
            return {"outcome":"UNKNOWN", "text":"Результат не подтверждён."}
        ok = result["state"] == "SUCCEEDED" and bool(result.get("answer"))
        uncertain = result["state"] not in ("SUCCEEDED", "FAILED")
        text = safe_text(result["answer"] if ok else result.get("diagnostic_code") or result["state"], limit)
        if result.get("execution_mode") != ("CLOUDRU_REAL" if cloud else "REAL"):
            return {"outcome":"SIMULATED", "state":result["state"], "text":text}
        if cards._external_snapshot()[0] != preview["revision"] or cards.card(mid)["settings_version"] != card["settings_version"]:
            return {"outcome":"UNKNOWN", "text":"Параметры изменились во время проверки."}
        args = (mid, card["settings_version"])
        kwargs = dict(turn_id=result["turn_id"], diagnostic=True)
        if ok:
            cards.record_chat_success(*args, **kwargs, reply=text)
        elif uncertain:
            cards.record_chat_unknown(*args, **kwargs)
        else:
            cards.record_chat_failure(*args, **kwargs, code=text)
        return {"outcome":"CONFIRMED" if ok else "UNKNOWN" if uncertain else "FAILED", "text":text}

    def _authorized_session(self, mid, wire):
        from .model_cards import CheckRefusedError
        from .standard_live import personal_chat_registration
        if not self.authorized:
            raise CheckRefusedError('A verified provider permission is required')
        try:
            with self.service._personal_lock:
                session = self.service._open_standard_session()
        except PreSendDenied as exc:
            raise CheckRefusedError('GigaChat: ' + str(exc)) from None
        if (session.synthetic
                or mid not in {c.model_id for c in session.approval.contracts}
                or wire not in session._available):
            raise CheckRefusedError('A verified active provider session is required')
        try:
            self.service._factory.require_real()
        except PreSendDenied:
            raise CheckRefusedError('Provider session is not active; no check Turn was submitted') from None
        record = personal_chat_registration(self.service.registry)
        if record is None or Path(record.workspace_root).resolve() != session.root:
            raise CheckRefusedError('Personal chat Workspace is not the approved provider Workspace')
        return session, record

    def check(self, request):
        from uuid import uuid4
        from .model_cards import CheckRefusedError, CheckResult
        if request.provider_id != "gigachat":
            raise CheckRefusedError("Expected GigaChat")
        session, record = self._authorized_session(request.model_id, request.provider_model_id)
        chat_id = 'chat_' + uuid4().hex
        self.service.create_chat(record.workspace_id,
            {'chat_id': chat_id, 'title': 'Проверка EVM — ' + request.model_id})
        self.service.chat_model(record.workspace_id, chat_id, {'model_ref': request.model_id})
        result = self.service.submit_turn(record.workspace_id, chat_id,
            {'idempotency_key': uuid4().hex, 'model_ref': request.model_id, 'text': request.message}, diagnostic=True)
        if result.get('execution_mode') != 'REAL':
            raise CheckRefusedError('The provider did not execute a real Turn')
        if result.get('state') == 'SUCCEEDED' and result.get('answer'):
            return CheckResult(ok=True, live=True, reply=result['answer'], turn_id=result.get('turn_id'))
        return CheckResult(ok=False, live=True, error_code=result.get('diagnostic_code') or 'turn_not_succeeded',
                           error_message=result.get('state') or 'unknown',
                           uncertain=result.get('state') == 'UNKNOWN', turn_id=result.get('turn_id'))
