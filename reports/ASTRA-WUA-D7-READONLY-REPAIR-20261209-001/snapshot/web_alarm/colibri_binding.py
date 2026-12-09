"""Explicit, durable READ_ONLY binding for a registered STANDARD instance."""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import tempfile
import time

from .colibri_bridge_transport import BridgeFault, ReadOnlyColibriTransport
from .models import utc_now_iso
from .store_lock import InterProcessLock, StoreLockTimeout

_HEX = re.compile(r"[0-9a-f]{32}\Z")
_ORIGIN = re.compile(r"http://127\.0\.0\.1:([1-9][0-9]{0,4})\Z")
_MAX_BYTES = 8192


class BindingError(ValueError):
    """Bounded diagnostic, no raw file or secret text."""


def require(condition, reason):
    if not condition:
        raise BindingError(reason)


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "binding_corrupt")
        result[key] = value
    return result


def validate_profile(profile, bridge_id):
    require(type(profile) is str and 0 < len(profile) <= 2048
            and all(ord(c) >= 32 and ord(c) != 127 for c in profile), "unsafe_profile")
    path = Path(profile)
    require(path.is_absolute() and not path.drive.startswith("\\\\")
            and ".." not in path.parts, "unsafe_profile")
    require(type(bridge_id) is str and _HEX.fullmatch(bridge_id), "identity_mismatch")
    return path


@dataclass(frozen=True)
class ClientBinding:
    profile: str
    bridge_id: str
    origin: str | None = None  # accepted only when reading a legacy v1 binding
    launch_identity: str | None = None
    auto_connect: bool = True

    def __post_init__(self):
        validate_profile(self.profile, self.bridge_id)
        require(type(self.auto_connect) is bool, "binding_corrupt")
        require((self.origin is None) == (self.launch_identity is None), "identity_mismatch")
        if self.origin is not None:
            require(type(self.launch_identity) is str and _HEX.fullmatch(self.launch_identity), "identity_mismatch")
            match = _ORIGIN.fullmatch(self.origin) if type(self.origin) is str else None
            require(match is not None and 1 <= int(match[1]) <= 65535, "unsafe_origin")


class BindingStore:
    def __init__(self, storage_root):
        self.path = Path(storage_root) / "ultra" / "colibri_binding.json"

    def load(self):
        try:
            with self.path.open("rb") as stream:
                raw = stream.read(_MAX_BYTES + 1)
        except FileNotFoundError:
            return None
        except OSError:
            raise BindingError("binding_unavailable") from None
        try:
            require(len(raw) <= _MAX_BYTES, "binding_corrupt")
            data = json.loads(raw, object_pairs_hook=unique_pairs)
            require(type(data) is dict and set(data) == {"schema", "binding"}
                    and type(data["schema"]) is int and data["schema"] in (1, 2), "binding_corrupt")
            value = data["binding"]
            if value is None:
                return None
            keys = ({"profile", "bridge_id", "origin", "launch_identity"} if data["schema"] == 1
                    else {"profile", "bridge_id", "auto_connect"})
            require(type(value) is dict and set(value) == keys, "binding_corrupt")
            if data["schema"] == 1:
                # The old launch was a momentary pin, never durable authority.
                ClientBinding(**value)
                return ClientBinding(value["profile"], value["bridge_id"])
            return ClientBinding(**value)
        except (ValueError, TypeError, UnicodeError, RecursionError):
            raise BindingError("binding_corrupt") from None

    def replace(self, value, *, expected):
        """Compare-and-replace under caller's store lock."""
        require(value is None or type(value) is ClientBinding, "invalid_binding")
        require(self.load() == expected, "binding_changed")
        trust = ({"profile": value.profile, "bridge_id": value.bridge_id,
                  "auto_connect": value.auto_connect} if value else None)
        body = json.dumps({"schema": 2, "binding": trust},
                          ensure_ascii=False, allow_nan=False, indent=2).encode("utf-8") + b"\n"
        require(len(body) <= _MAX_BYTES, "invalid_binding")
        temp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="wb", dir=self.path.parent,
                                             prefix=".colibri_binding-", delete=False) as stream:
                temp = Path(stream.name)
                stream.write(body)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, self.path)
        except OSError:
            raise BindingError("binding_unavailable") from None
        finally:
            if temp is not None:
                try:
                    temp.unlink(missing_ok=True)
                except OSError:
                    pass


class ManagedClient:
    """Shares the existing registry/catalog lock and the H46 transport."""
    def __init__(self, connections):
        self.connections = connections
        root = connections.path.parent.parent
        self.store = BindingStore(root)
        self.lock_path = root / "locks" / "ultra" / "colibri_binding.lock"
        self.current = None
        self.loaded = False
        self.last_success_at = None
        self.active_launch = None
        self._generation = 0  # Changes only when explicit trust actions invalidate a probe.
        self._probe_inflight = None
        self._next_probe = 0.0

    def _store_lock(self):
        return InterProcessLock(self.lock_path, timeout=self.connections.lock_timeout)

    def _restore(self):
        if self.loaded:
            return
        value = self.store.load()
        if value is not None:
            self.connections._local_catalog = ((), "UNAVAILABLE", "refresh_required") if value.auto_connect else ((), "DISCONNECTED", None)
        self.current = value
        self.loaded = True

    def _check_store(self):
        self._restore()
        require(self.store.load() == self.current, "binding_changed")

    @contextmanager
    def _read_binding(self):
        """Validate the binding under the existing lock when one is present."""
        lock = self._store_lock()
        try:
            acquired = lock.acquire_existing()
            self._check_store()
            # The first writer creates the lock before replacing the binding.
            # If it appeared during the read, wait for the writer and recheck.
            if not acquired and lock.acquire_existing():
                self._check_store()
            yield
        finally:
            lock.release()

    def _status(self):
        _, state, reason = self.connections._local_catalog
        binding = ({"profile": self.current.profile, "bridge_id": self.current.bridge_id,
                    "auto_connect": self.current.auto_connect} if self.current else None)
        return {"available": True, "binding": binding,
                "state": state, "reason": reason, "last_success_at": self.last_success_at}

    def status(self):
        return self.reconcile()

    def reconcile(self, *, force=False):
        """Bounded pre-dispatch discovery; a late probe cannot restore revoked trust."""
        with self.connections._catalog_lock:
            try:
                with self._read_binding():
                    trusted = self.current
            except (BindingError, StoreLockTimeout, OSError) as exc:
                reason = str(exc) if isinstance(exc, BindingError) else "binding_unavailable"
                self._mark_unavailable(reason)
                return {**self._status(), "state": "ERROR", "reason": reason}
            if trusted is None or not trusted.auto_connect:
                return self._status()
            # A slow protected discovery remains the one probe for this trust,
            # even after the normal retry interval expires. Forced refreshes
            # coalesce as well; callers do not wait or queue more network I/O.
            if self._probe_inflight is not None:
                return self._status()
            now = time.monotonic()
            if not force and now < self._next_probe:
                return self._status()
            self._next_probe = now + 1.0
            generation = self._generation
            flight = object()
            self._probe_inflight = flight
        try:
            candidate = None
            try:
                candidate = ReadOnlyColibriTransport(trusted.profile, expected_bridge_id=trusted.bridge_id)
                targets = self._read(candidate)
                # The Client may restart after /models but before publication.
                # Revalidate protected Discovery outside the catalog/store locks.
                candidate._fresh()
                launch = candidate.confirmed_launch()
                fault = None
            except BridgeFault as exc:
                targets, launch, fault = None, None, exc.code
            with self.connections._catalog_lock:
                try:
                    with self._read_binding():
                        if self._generation != generation or self.current != trusted or not self.current.auto_connect:
                            return self._status()
                        if fault is None:
                            self.connections._colibri_transport = candidate
                            self.connections._local_catalog = (targets, "AVAILABLE", None)
                            self.active_launch = launch
                            self.last_success_at = utc_now_iso()
                        else:
                            self._mark_unavailable(fault)
                        return self._status()
                except (BindingError, StoreLockTimeout, OSError) as exc:
                    reason = str(exc) if isinstance(exc, BindingError) else "binding_unavailable"
                    self._mark_unavailable(reason)
                    return {**self._status(), "state": "ERROR", "reason": reason}
        finally:
            with self.connections._catalog_lock:
                if self._probe_inflight is flight:
                    self._probe_inflight = None

    @staticmethod
    def _read(transport):
        targets = deepcopy(transport.catalog()["targets"])
        if len(targets) > 500:
            raise BridgeFault("response_limit")
        for target in targets:
            target["allowed_operations"] = []
        return tuple(targets)

    def _mark_unavailable(self, reason):
        self.connections._colibri_transport = None
        self.active_launch = None
        previous = self.connections._local_catalog[0]
        targets = tuple({**t, "status": "UNKNOWN", "allowed_operations": []} for t in previous)
        self.connections._local_catalog = (targets, "UNAVAILABLE", reason)

    def act(self, action, body):
        require(action in {"connect", "refresh", "disconnect", "delete"}, "invalid_binding_action")
        require(type(body) is dict, "invalid_binding")
        if action == "connect":
            require(set(body) == {"profile", "bridge_id"}, "invalid_binding")
            validate_profile(body["profile"], body["bridge_id"])
        elif action == "refresh":
            require(not body, "invalid_binding")
        else:
            require(body == {"confirmation": "DISCONNECT COLIBRI" if action == "disconnect" else "DELETE COLIBRI"},
                    "binding_confirmation_required")
        if action == "refresh":
            with self.connections._catalog_lock:
                with self._store_lock():
                    self._check_store()
                    require(self.current is not None, "not_connected")
            return self.reconcile(force=True)
        if action == "connect":
            candidate = ReadOnlyColibriTransport(body["profile"], expected_bridge_id=body["bridge_id"])
            with self.connections._catalog_lock:
                with self._store_lock():
                    self._check_store()
                    self._generation += 1
                    generation = self._generation
            targets = self._read(candidate)
            launch = candidate.confirmed_launch()
        with self.connections._catalog_lock:
            try:
                with self._store_lock():
                    self._check_store()
                    if action == "connect":
                        require(self._generation == generation, "binding_changed")
                        value = ClientBinding(str(candidate.profile), candidate.expected)
                        self.store.replace(value, expected=self.current)
                        # A poll may have started while this explicit connect was
                        # doing network I/O. Supersede it at the commit boundary,
                        # even when the durable trust value is unchanged.
                        self._generation += 1
                        self.current = value
                        self.connections._colibri_transport = candidate
                        self.connections._local_catalog = (targets, "AVAILABLE", None)
                        self.active_launch = launch
                        self._probe_inflight = None
                        self._next_probe = time.monotonic() + 1.0
                        self.last_success_at = utc_now_iso()
                    else:
                        self._generation += 1
                        self._probe_inflight = None
                        grants = getattr(self.connections, "_colibri_grants", None)
                        if grants is not None:
                            grants.revoke_all()
                        value = (ClientBinding(self.current.profile, self.current.bridge_id,
                                               auto_connect=False) if action == "disconnect" and self.current else None)
                        self.store.replace(value, expected=self.current)
                        self.current = value
                        self.connections._colibri_transport = None
                        self.connections._local_catalog = ((), "DISCONNECTED" if value else "NOT_CONNECTED", None)
                        self.active_launch = None
                        self.last_success_at = None
                    return self._status()
            except (StoreLockTimeout, OSError):
                raise BindingError("binding_unavailable") from None
