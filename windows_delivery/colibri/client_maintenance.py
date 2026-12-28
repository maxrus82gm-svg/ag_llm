"""Local Client commit acknowledgment and authenticated maintenance transport."""
import hashlib
import json
import os
import re
import sqlite3
import uuid
from chat_client import manager_open, ChatClientError


def exchange(profile, path, body=None):
    with manager_open(profile,path,body,timeout=5) as response:
        raw=response.read(65537)
    if len(raw)>65536:raise ChatClientError("maintenance_response_too_large")
    data=json.loads(raw)
    if data.get("manager_id")!=profile["manager_id"]:raise ChatClientError("maintenance_identity_mismatch")
    return data


def _receipt_rows(folder, manager_id, *, delivered=None):
    """Read or retire committed receipts only. Never hold SQLite during I/O."""
    if not (folder/'chat_history.sqlite3').is_file():
        return []
    try:
        from chat_store import _connect
        with _connect(folder) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='maintenance_receipts'").fetchone():
                return []
            if delivered is not None:
                db.execute("""DELETE FROM maintenance_receipts
                            WHERE manager_id=? AND request_id=? AND slot_id=? AND reply_sha256=?""",
                           (manager_id, delivered['request_id'], delivered['slot_id'], delivered['reply_sha256']))
                return []
            return db.execute("""SELECT r.request_id, r.slot_id, r.reply_sha256
                               FROM maintenance_receipts AS r JOIN chat_requests AS c USING(request_id)
                               WHERE r.manager_id=? AND c.state='complete' ORDER BY r.rowid LIMIT 32""",
                              (manager_id,)).fetchall()
    except (sqlite3.Error, OSError, ValueError):
        # An old or temporarily unavailable database must not mask delivery
        # of a receipt already written to the file outbox.
        return []


def commit_ack(folder, profile, slot, request_id, reply):
    body={'request_id':request_id,'slot_id':slot,'reply_sha256':hashlib.sha256(reply.encode()).hexdigest()}
    return _queue_ack(folder, profile, body)


def _queue_ack(folder, profile, body):
    request_id=body['request_id']
    if not re.fullmatch(r'[a-f0-9]{32}', request_id):
        return 'storage_error'
    # append_exchange has already returned after SQLite commit. The outbox is
    # durable before network I/O; no retry ever resends chat to the model.
    out=folder/'maintenance-acks'
    path=out/(profile['manager_id']+'-'+request_id+'.json');tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')

    # A failed outbox must never turn an already-committed answer into a
    # failed generation. No ACK is sent if the write was not durable.
    try:
        out.mkdir(exist_ok=True)
        with tmp.open('x',encoding='utf-8') as f:
            json.dump(body,f);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    except OSError:
        try:tmp.unlink(missing_ok=True)
        except OSError:pass
        return 'storage_error'
    try:
        exchange(profile,'/v1/maintenance/ack',body)
    except ChatClientError as e:
        if e.status not in (404,405):return 'pending'
    except (ValueError,OSError):
        return 'pending'
    _receipt_rows(folder, profile['manager_id'], delivered=body)
    try:path.unlink(missing_ok=True)
    except OSError:return 'pending'
    return 'delivered'


def maintenance_status(folder,profile):
    try:
        retried=set()
        for path in (folder/'maintenance-acks').glob(profile['manager_id']+'-*.json'):
            if not re.fullmatch(re.escape(profile['manager_id'])+r'-[a-f0-9]{32}',path.stem):continue
            try:
                body=json.loads(path.read_text(encoding='utf-8'))
                if not isinstance(body,dict) or set(body)!={'request_id','slot_id','reply_sha256'}:
                    continue
                if not all(isinstance(v,str) for v in body.values()) or path.stem != profile['manager_id']+'-'+str(body['request_id']):
                    continue
                retried.add(body['request_id'])
                exchange(profile,'/v1/maintenance/ack',body)
                _receipt_rows(folder, profile['manager_id'], delivered=body)
                path.unlink(missing_ok=True)
            except (ChatClientError,OSError,ValueError):pass
        for rid,slot,digest in _receipt_rows(folder,profile['manager_id']):
            if rid not in retried:
                _queue_ack(folder,profile,dict(request_id=rid,slot_id=slot,reply_sha256=digest))
        return exchange(profile,'/v1/maintenance')
    except (ChatClientError,OSError,ValueError):return {'manager_id':profile['manager_id'],'phase':'unavailable','can_update':False}


def maintenance_request(profile,data):
    operation=data.get('operation'); body={k:v for k,v in data.items() if k not in ('manager_id','operation')}
    if operation not in ('request','cancel'):raise ChatClientError('invalid_maintenance_operation',400)
    return exchange(profile,'/v1/maintenance/'+operation,body)
