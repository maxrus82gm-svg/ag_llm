"""Local Client commit acknowledgment and authenticated maintenance transport."""
import hashlib
import json
import os
import re
import uuid
from chat_client import manager_open, ChatClientError


def exchange(profile, path, body=None):
    with manager_open(profile,path,body,timeout=5) as response:
        raw=response.read(65537)
    if len(raw)>65536:raise ChatClientError("maintenance_response_too_large")
    data=json.loads(raw)
    if data.get("manager_id")!=profile["manager_id"]:raise ChatClientError("maintenance_identity_mismatch")
    return data


def commit_ack(folder, profile, slot, request_id, reply):
    # append_exchange has already returned after SQLite commit. The outbox is
    # durable before network I/O; no retry ever resends chat to the model.
    out=folder/'maintenance-acks'
    path=out/(profile['manager_id']+'-'+request_id+'.json');tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    body={'request_id':request_id,'slot_id':slot,'reply_sha256':hashlib.sha256(reply.encode()).hexdigest()}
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
    try:path.unlink(missing_ok=True)
    except OSError:return 'pending'
    return 'delivered'


def maintenance_status(folder,profile):
    try:
        for path in (folder/'maintenance-acks').glob(profile['manager_id']+'-*.json'):
            if not re.fullmatch(re.escape(profile['manager_id'])+r'-[a-f0-9]{32}',path.stem):continue
            try:exchange(profile,'/v1/maintenance/ack',json.loads(path.read_text(encoding='utf-8')));path.unlink(missing_ok=True)
            except (ChatClientError,OSError,ValueError):pass
        return exchange(profile,'/v1/maintenance')
    except (ChatClientError,OSError,ValueError):return {'manager_id':profile['manager_id'],'phase':'unavailable','can_update':False}


def maintenance_request(profile,data):
    operation=data.get('operation'); body={k:v for k,v in data.items() if k not in ('manager_id','operation')}
    if operation not in ('request','cancel'):raise ChatClientError('invalid_maintenance_operation',400)
    return exchange(profile,'/v1/maintenance/'+operation,body)
