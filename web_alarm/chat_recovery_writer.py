"""Short-lived draft, never a source of context, usage or Turn state.

Only validated public deltas enter this pipe. The child holds one OS lock on the
draft, acknowledges groups after fsync and exits on EOF, including parent death.
"""
from __future__ import annotations

import hashlib
import contextlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import threading
import time

if __name__ == "__main__":
    # -I -S: no user site, working directory or PYTHONPATH in the writer.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import context_storage as core

INTERVAL_MS = 250
BATCH_BYTES = 32768
BACKLOG_BYTES = 8 * 1024 * 1024  # original total RAM budget, including reservations
QUEUE_BYTES = BACKLOG_BYTES  # per-turn allocation is computed from its selected output
BACKLOG_SLOTS = 32
_HEADER = struct.Struct(">II")
_DIGEST = 32
_MAX_FILE = QUEUE_BYTES * (1 + _HEADER.size + _DIGEST)
_NAME = "ordinary.draft"
_ERRORS = (OSError, ValueError, core.StorageReadError)


def identity(root, turn):
    return (os.path.normcase(os.path.abspath(root)), turn["workspace_id"], turn["chat_id"],
            turn["turn_id"], turn["attempt_id"], turn["assistant_message_id"], turn["binding_sha256"])


def _seed(key):
    return hashlib.sha256(json.dumps(key, separators=(",", ":")).encode("ascii")).digest()


def _location(key):
    root, wid, chat, turn, attempt, message, binding = key
    if not (core._CHAT_ID_RE.fullmatch(chat) and re.fullmatch("turn_[a-f0-9]{64}", turn)
            and attempt == "attempt_" + turn[5:] and core._MESSAGE_ID_RE.fullmatch(message)
            and re.fullmatch("[a-f0-9]{64}", binding)):
        raise ValueError("invalid_draft_identity")
    anchor, meta = core._open_workspace_bounded(root, core.DEFAULT_READ_LIMITS)
    # Windows final handle names include a device prefix. Compare both
    # canonical paths, retaining anchor.expected for every handle check.
    if meta["workspace_id"] != wid or Path(root).resolve(strict=True) != Path(root):
        raise ValueError("workspace_changed")
    parts = (core.ULTRA_DIRNAME, "audit", chat, turn, _NAME)
    for i in range(1, len(parts)):
        core._verify_directory(anchor, parts[:i])
    return anchor, parts


def _frame(number, data, previous):
    payload = _HEADER.pack(number, len(data)) + data
    return payload + hashlib.sha256(previous + payload).digest()


def _scan(raw, key):
    """Preserve the verified prefix. Never skip a gap or accept a foreign frame."""
    pos, count, size, digest = 0, 0, 0, _seed(key)
    parts = []
    while pos < len(raw):
        if len(raw) - pos < _HEADER.size:
            break
        number, length = _HEADER.unpack_from(raw, pos)
        if number != count + 1 or not 0 < length <= QUEUE_BYTES - size:
            return parts, digest, pos, "corrupt"
        end = pos + _HEADER.size + length
        if end + _DIGEST > len(raw):
            break
        check = hashlib.sha256(digest + raw[pos:end]).digest()
        if check != raw[end:end + _DIGEST]:
            return parts, digest, pos, "corrupt"
        try:
            parts.append(raw[pos + _HEADER.size:end].decode("utf8"))
        except UnicodeError:
            return parts, digest, pos, "corrupt"
        size += length
        pos, count, digest = end + _DIGEST, number, check
    return parts, digest, pos, "ok" if pos == len(raw) else "tail"


def recover(key):
    try:
        anchor, parts = _location(key)
        raw = core._read_file_bounded(anchor, parts, _MAX_FILE)
        texts, _, _, status = _scan(raw, key)
        return "".join(texts), status
    except core.StorageReadError as exc:
        if exc.code == "missing":
            return "", "missing"
    except (ValueError, OSError):
        pass
    return "", "unavailable"


def _verify_fd(anchor, parts, fd):
    st = os.fstat(fd)
    other = anchor.path(parts).lstat()
    if (st.st_nlink != 1 or not stat.S_ISREG(st.st_mode) or core._is_link_or_reparse(other)
            or (other.st_dev, other.st_ino) != (st.st_dev, st.st_ino)
            or os.path.normcase(core._final_path_of_fd(fd)) != anchor.expected(parts)):
        raise ValueError("unsafe_draft")


def discard(key):
    """Only invoked after the original validated Turn result equals its RAW."""
    try:
        anchor, parts = _location(key)
        path = anchor.path(parts)
        with os.fdopen(core._open_file_no_follow(path), "rb") as f:
            _verify_fd(anchor, parts, f.fileno())
            if not core._try_lock_byte(f):
                return False
            core._release_lock_byte(f)
        path.unlink(missing_ok=True)
        return True
    except _ERRORS:
        return False


def _read_existing(fd):
    """The framing ceiling bounds corrupt files, not a startup allocation."""
    size = os.fstat(fd).st_size
    if not 0 <= size <= _MAX_FILE:
        raise ValueError("oversized_draft")
    data = core._read_up_to(fd, size + 1)
    if len(data) != size or os.fstat(fd).st_size != size:
        raise ValueError("draft_changed")
    return data


def _serve(source, sink):
    key = tuple(json.loads(source.readline(8192)))
    anchor, parts = _location(key)
    path = anchor.path(parts)
    try:
        if core._is_link_or_reparse(path.lstat()):
            raise ValueError("unsafe_draft")
    except FileNotFoundError:
        pass
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags, 0o600), "r+b", buffering=0) as f:
        _verify_fd(anchor, parts, f.fileno())
        if not core._try_lock_byte(f):
            raise ValueError("writer_busy")
        f.seek(0)
        raw = _read_existing(f.fileno())
        texts, digest, pos, status = _scan(raw, key)
        if status == "corrupt":
            raise ValueError("corrupt_draft")
        if status == "tail":
            f.truncate(pos)
        if raw:
            os.fsync(f.fileno())  # lost acknowledgement / restart
        f.seek(pos)
        count = len(texts)
        used = sum(len(t.encode()) for t in texts)
        while True:
            sink.write(struct.pack(">I", count) + digest)
            sink.flush()
            header = source.read(4)
            if not header:
                return
            length, = struct.unpack(">I", header)
            if not 0 < length <= _MAX_FILE:
                raise ValueError("invalid_batch")
            batch = source.read(length)
            if len(batch) != length:
                return
            off = 0
            while off < length:
                number, size = _HEADER.unpack_from(batch, off)
                end = off + _HEADER.size + size
                if (number != count + 1 or not 0 < size <= QUEUE_BYTES - used
                        or end + _DIGEST > length or hashlib.sha256(digest + batch[off:end]).digest()
                        != batch[end:end + _DIGEST]):
                    raise ValueError("bad_frame")
                batch[off + _HEADER.size:end].decode("utf8")
                count, used = number, used + size
                digest = batch[end:end + _DIGEST]
                off = end + _DIGEST
            _verify_fd(*_location(key), f.fileno())
            if f.tell() != os.fstat(f.fileno()).st_size or f.write(batch) != length:
                raise OSError("short_write")
            os.fsync(f.fileno())
            _verify_fd(anchor, parts, f.fileno())


class Backlog:
    """Reserve before acceptance. Keep original frame boundaries for disk-only replay.

    The budget counts accepted UTF-8 bytes. One uint32 per nonempty frame
    bounds the extra retained boundary data to four times that budget, even
    for an adversarial one-byte stream. Never evict another attempt.
    """
    def __init__(self, *, capacity=BACKLOG_BYTES, slots=BACKLOG_SLOTS, validate=None):
        self.lock = threading.Condition()
        self.items = {}
        self.capacity, self.slots = capacity, slots
        self.reserved = {}
        self.validate = validate
        self.worker = None
        self.stopped = False
        self.retry_lock = threading.Lock()
        self.evicted = False  # compatibility with the H86 diagnostic

    def _fits(self, amount, ticket=None):
        free = self.capacity - sum(len(v[0]) for v in self.items.values()) - sum(self.reserved.values())
        return (amount <= free + self.reserved.get(ticket, 0)
                and len(self.items) + len(self.reserved) - (ticket in self.reserved) < self.slots)

    @contextlib.contextmanager
    def reserve(self, ticket, amount):
        with self.lock:
            if (self.stopped or ticket in self.reserved or not 0 < amount <= QUEUE_BYTES
                    or not self._fits(amount)):
                raise BufferError("recovery_buffer_full")
            self.reserved[ticket] = amount
        try:
            yield
        finally:
            with self.lock:
                self.reserved.pop(ticket, None)

    def remember(self, draft):
        frames = [part.encode("utf8") for part in draft.parts if part]
        data = b"".join(frames)
        ends = b"".join(struct.pack(">I", len(f)) for f in frames)
        with self.lock:
            current = self.items.get(draft.key)
            if current is not None:
                if current[:2] != (data, ends):
                    raise ValueError("conflicting_draft")
                return
            ticket = draft.key[:4]
            if not self._fits(len(data), ticket):
                raise BufferError("recovery_buffer_full")
            self.reserved.pop(ticket, None)
            self.items[draft.key] = (data, ends, draft.confirmed)
            if self.validate and not self.worker and not self.stopped:
                self.worker = threading.Thread(target=self._work, name="chat-draft-retry", daemon=True)
                try:
                    self.worker.start()
                except RuntimeError:
                    self.worker = None  # The copy remains accessible even at thread exhaustion.

    def _work(self):
        delay = 3
        while True:
            with self.lock:
                if self.stopped or not self.items:
                    self.worker = None
                    return
                self.lock.wait(delay)
                if self.stopped:
                    self.worker = None
                    return
            self.retry()
            delay = min(30, delay * 2)

    def retry(self):
        # Never dispatch a Turn here. Reopen only under the verified immutable
        # identity. A changed or unavailable Workspace retains the unsaved copy.
        with self.retry_lock:
            with self.lock:
                keys = tuple(self.items)
            for key in keys:
                with self.lock:
                    pending = self.items.get(key)
                    if self.stopped:
                        return
                if not pending:
                    continue
                try:
                    if self.validate and not self.validate(key):
                        continue
                    data, lengths, confirmed = pending
                    writer = Draft(key)
                    pos = 0
                    for (n,) in struct.iter_unpack(">I", lengths):
                        writer.publish(data[pos:pos+n].decode("utf8"), defer=True)
                        pos += n
                    writer.finish()
                    writer.thread.start()
                    complete = writer.drain()
                    with self.lock:
                        if self.items.get(key) is pending:
                            if complete and writer.confirmed == pos == len(data):
                                del self.items[key]
                            elif writer.confirmed > confirmed:
                                self.items[key] = (data, lengths, writer.confirmed)
                except (OSError, ValueError, RuntimeError, core.StorageReadError):
                    continue

    def close(self):
        with self.lock:
            self.stopped = True
            self.lock.notify_all()
            worker = self.worker
        if worker:
            worker.join()

    def forget(self, key):
        with self.lock:
            self.items.pop(key, None)

    def read(self, key):
        with self.lock:
            pending = self.items.get(key)
        if pending:
            return dict(draft_answer=pending[0].decode("utf8"), confirmed_bytes=pending[2], recovery_status="unsaved")
        text, state = recover(key)
        if not text and state == "missing":
            return {}
        return dict(draft_answer=text, confirmed_bytes=len(text.encode()),
                    recovery_status="confirmed" if state == "ok" else "unsaved")

    def unsaved(self):
        with self.lock:
            return bool(self.items)


class Draft:
    """One bounded answer buffer shared with the existing GET cursor."""
    def __init__(self, key, *, interval_ms=INTERVAL_MS, capacity=QUEUE_BYTES):
        self.key = key
        self.interval = interval_ms / 1000
        self.capacity = min(capacity, QUEUE_BYTES)
        self.parts = []
        self.pending = []
        self.acked = self.size = self.confirmed = 0
        self.error = self.closing = False
        self.signal = threading.Condition()
        self.process = None
        self.metrics = dict(writes=0, depth=0, lag_bytes=0, age_ms=0, restarts=0)
        self.thread = threading.Thread(target=self._pump, name="chat-draft", daemon=True)

    def publish(self, text, *, defer=False):
        data = text.encode("utf8")
        with self.signal:
            if not data:
                return
            if self.closing or self.size + len(data) > self.capacity:
                self.error = True
                raise BufferError("draft_capacity")
            self.size += len(data)
            self.parts.append(text)
            self.pending.append((time.monotonic(), data))
            self.metrics["depth"] = max(self.metrics["depth"], len(self.pending))
            self.metrics["lag_bytes"] = max(self.metrics["lag_bytes"], self.size - self.confirmed)
            if len(self.parts) == 1 and not defer:
                try:
                    self.thread.start()
                except RuntimeError:
                    self.error = True
            self.signal.notify()

    def status(self):
        with self.signal:
            late = self.pending and time.monotonic() - self.pending[0][0] > max(1, 2*self.interval)
            status = ("unsaved" if late or self.error else
                      "pending" if self.pending else "confirmed")
            return dict(recovery_status=status, confirmed_bytes=self.confirmed)

    def _open(self):
        env = {k:v for k,v in os.environ.items() if k.upper() in {"SYSTEMROOT","WINDIR","TEMP","TMP"}}
        self.process = subprocess.Popen(
            [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve())],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.process.stdin.write(json.dumps(self.key).encode("ascii") + b"\n")
        self.process.stdin.flush()
        return self._receipt()

    def _receipt(self):
        receipt = self.process.stdout.read(4 + _DIGEST)
        if len(receipt) != 4 + _DIGEST:
            raise OSError("writer_exited")
        return int.from_bytes(receipt[:4], "big"), receipt[4:]

    def _close(self):
        p = self.process
        if p:
            with p:
                try:
                    p.stdin.close()
                except OSError:
                    pass
                try:
                    p.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    p.kill()
            self.process = None

    def _ack(self, n, digest):
        with self.signal:
            batch = self.pending[:n-self.acked]
            if batch:
                self.metrics["age_ms"] = max(self.metrics["age_ms"], round((time.monotonic()-batch[0][0])*1000, 2))
                self.confirmed += sum(len(data) for _, data in batch)
                del self.pending[:len(batch)]
            self.acked = n
            self.error = False
            return digest

    def _pump(self):
        digest = _seed(self.key)
        failures = 0
        while True:
            try:
                # A child may die between fsync and reply. Prove its entire
                # surviving prefix against RAM before resuming at the next ID.
                n, proof = self._open()
                if not self.acked <= n <= len(self.parts):
                    raise ValueError("draft_gap")
                check = digest
                for i in range(self.acked, n):
                    check = _frame(i+1, self.parts[i].encode(), check)[-_DIGEST:]
                if proof != check:
                    raise ValueError("foreign_draft")
                digest = self._ack(n, proof)
                while True:
                    with self.signal:
                        while not self.closing:
                            if not self.pending:
                                self.signal.wait()
                                continue
                            delay = self.interval - (time.monotonic() - self.pending[0][0])
                            if delay <= 0 or self.size - self.confirmed >= BATCH_BYTES:
                                break
                            self.signal.wait(delay)
                        if not self.pending:
                            return
                        batch = self.pending.copy()
                    frames, check = bytearray(), digest
                    for i, (_, data) in enumerate(batch, self.acked + 1):
                        frame = _frame(i, data, check)
                        frames.extend(frame)
                        check = frame[-_DIGEST:]
                    self.process.stdin.write(struct.pack(">I", len(frames)) + frames)
                    self.process.stdin.flush()
                    n, proof = self._receipt()
                    if n != self.acked + len(batch) or proof != check:
                        raise ValueError("invalid_ack")
                    self.metrics["writes"] += 1
                    digest = self._ack(n, proof)
                    failures = 0
            except _ERRORS:
                self.error = True
                failures += 1
                if failures >= 3:
                    return
                self.metrics["restarts"] += 1
                time.sleep(.05 * failures)
            finally:
                self._close()

    def finish(self):
        with self.signal:
            self.closing = True
            self.signal.notify()

    def drain(self):
        start = time.monotonic()
        self.finish()
        if self.thread.ident is not None:
            self.thread.join(3)
            if self.thread.is_alive():
                self.error = True
                p = self.process
                if p is not None:
                    p.kill()
                self.thread.join(1)
        self.metrics["drain_ms"] = round((time.monotonic()-start)*1000, 2)
        return not self.error and self.confirmed == self.size


if __name__ == "__main__":
    _serve(sys.stdin.buffer, sys.stdout.buffer)

