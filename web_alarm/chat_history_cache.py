"""Discardable process-local RAW index. Never stores authorization or Turn outcomes.

The shared reader verifies every current directory entry, open handle and byte limit.
Only that reader can reuse a projection. Concurrent requests build private snapshots,
so no disk operation needs the cache lock and even an older publication is only a hint.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from hashlib import sha256
import sys
import threading


def _size(value):
    """Conservative retained bytes, counting shared references more than once."""
    amount = sys.getsizeof(value)
    if isinstance(value, dict):
        return amount + sum(_size(k) + _size(v) for k, v in value.items())
    if isinstance(value, (tuple, list, frozenset)):
        return amount + sum(map(_size, value))
    return amount


@dataclass(frozen=True, slots=True)
class _Record:
    stamp: tuple | None
    length: int
    digest: bytes
    fields: dict
    size: int


@dataclass(frozen=True, slots=True)
class _Index:
    records: dict
    order: tuple
    positions: dict
    duplicates: tuple
    answered: frozenset
    last_activity: str | None
    version: str
    size: int


class HistoryCache:
    """LRU per Studio service. Large chats can keep just the index and hot payloads."""

    def __init__(self, budget=32 * 1024 * 1024):
        self.budget = budget
        self.retained = 0
        self._lock = threading.Lock()
        self._items = OrderedDict()

    def start(self, key):
        with self._lock:
            snapshot = self._items.get(key)
        return _Scan(self, key, snapshot)

    def payload(self, key, mid):
        """Only for another checked read in the service. No Turn/RUN data here."""
        with self._lock:
            snapshot = self._items.get(key)
            if snapshot:
                body = snapshot[1].get(mid)
                if body is not None and body[1] is not None:
                    return snapshot[0].records[mid], body[1]
        return None, None

    def _publish(self, key, index, texts, size):
        with self._lock:
            old = self._items.pop(key, None)
            if old:
                self.retained -= old[2]
            if size > self.budget:
                return
            while self.retained + size > self.budget:
                self.retained -= self._items.popitem(last=False)[1][2]
            self._items[key] = (index, texts, size)
            self.retained += size


class _Scan:
    def __init__(self, cache, key, snapshot):
        self.cache, self.key = cache, key
        self.prior, self.texts, _ = snapshot or (None, {}, 0)
        self.records = {}
        self.added = {}

    def previous(self, mid):
        return self.prior.records.get(mid) if self.prior else None

    def add(self, mid, fields, data, stamp):
        self.added[mid] = (fields.pop("text"), data)
        digest = sha256(data).digest()
        # Include the record itself, its integer fields and key references.
        charge = 256 + _size((mid, stamp, fields, digest))
        self.records[mid] = _Record(stamp, len(data), digest, fields, charge)

    def index(self, order):
        if self.prior and not self.added and len(self.records) == len(self.prior.records):
            return self.prior
        ids, duplicates = order([row.fields for row in self.records.values()])
        positions = {mid: i for i, mid in enumerate(ids)}
        answered = frozenset(self.records[mid].fields["task_block_id"] for mid in ids
                             if self.records[mid].fields["role"] == "assistant"
                             and self.records[mid].fields.get("task_block_id"))
        last = max((self.records[mid].fields["created_at"] for mid in ids), default=None)
        version = sha256()
        for mid in ids:
            version.update(self.records[mid].digest)
        charge = (1024 + _size((self.key, ids, duplicates, positions, answered)) + sys.getsizeof(self.records)
                  + sum(r.size for r in self.records.values()))
        return _Index(self.records, ids, positions, duplicates, answered, last, version.hexdigest(), charge)

    def materialize(self, index, ids, reload_text):
        messages = []
        for mid in ids:
            record = index.records[mid]
            if mid not in self.added and mid not in self.texts:
                self.added[mid] = reload_text(mid, record)
            item = record.fields.copy()
            item.pop("raw_seq", None)
            if "producer" in item:
                item["producer"] = item["producer"].copy()
            item["text"] = (self.added[mid] if mid in self.added else self.texts[mid])[0]
            messages.append(item)
        return messages

    def publish(self, index, ids):
        if not self.added and index is self.prior:
            # The entire snapshot was checked again. Only update its recency.
            with self.cache._lock:
                if self.key in self.cache._items:
                    self.cache._items.move_to_end(self.key)
            return
        size = index.size + sys.getsizeof({})
        kept = {}
        # Page payloads first. No upper bound on the number of records is introduced.
        for mid in (*ids, *reversed(index.order)):
            if mid in kept:
                continue
            payload = self.added.get(mid, self.texts.get(mid))
            if payload is not None:
                charge = 192 + sys.getsizeof(payload[0])
                if size + charge <= self.cache.budget:
                    kept[mid] = (payload[0], None)
                    size += charge
        # Exact bytes for additional checked reads only get spare space. Preserving
        # the indexed text of the active conversation takes precedence.
        for mid in kept:
            payload = self.added.get(mid, self.texts.get(mid))
            if payload[1] is not None and size + sys.getsizeof(payload[1]) <= self.cache.budget:
                kept[mid] = payload
                size += sys.getsizeof(payload[1])
        self.cache._publish(self.key, index, kept, size)
