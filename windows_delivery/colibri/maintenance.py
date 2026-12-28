"""Durable Manager maintenance admission, used only by an explicitly provisioned node.

All methods called by live_manager share its streams_guard. Client acknowledgments
are separate from socket delivery; a missing commit stays unknown, not idle.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import time
import uuid


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, data):
    path = Path(path)
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with tmp.open("x", encoding="utf-8") as f:
            json.dump(data, f, sort_keys=True, ensure_ascii=True)
            f.flush(); os.fsync(f.fileno())
        # On Windows another process briefly reading a journal can prevent
        # rename (sharing violation). Retry the same fsynced bytes, never
        # truncate the live file. A persistent failure remains fail-closed.
        for attempt in range(40):
            try:os.replace(tmp, path);break
            except PermissionError:
                if attempt==39:raise
                time.sleep(.025)
    finally:
        tmp.unlink(missing_ok=True)


def static_revision(config):
    fields = ("manager_id", "bind_host", "listen_port", "cert_file", "key_file", "slots",
              "colibri_root", "models_root", "control", "vpn_listener")
    return hashlib.sha256(json.dumps({k:config.get(k) for k in fields}, sort_keys=True).encode()).hexdigest()


def permission(config, req):
    return any(c.get("client_id") == req["initiator"] and c.get("sha256") == req["credential"]
               and c.get("update_programs") is True for c in config.get("clients", []))


class GateError(Exception):
    def __init__(self, reason, status=409):
        self.reason, self.status = reason, status


class Gate:
    def __init__(self, root, config_file, config, idle):
        self.root = Path(root).resolve()
        if not self.root.is_dir() or Path(config_file).resolve().parent != self.root:
            raise ValueError("maintenance_root_mismatch")
        self.config_file, self.config, self.idle = Path(config_file), config, idle
        self.path = self.root / "maintenance.json"
        self.offer = self.root / "maintenance-offer.json"
        self.outcome = self.root / "maintenance-outcome.json"
        self.uncertain = False
        self.local_stop = False
        self.local_nonce = os.environ.get("NEUROPOLIS_CORE_NONCE")
        if self.path.is_file():
            self.s = read(self.path)
            if self.s.get("node") != config["manager_id"]:
                raise ValueError("maintenance_node_mismatch")
        else:
            self.s = {"node": config["manager_id"], "request": None, "records": {}, "jobs": {}, "phase": "idle"}
            self.save()

    def require_known(self):
        if self.uncertain:
            raise GateError("maintenance_state_unknown", 503)

    def save(self):
        self.require_known()
        try:
            write(self.path, self.s)
        except OSError:
            self.uncertain = True
            raise GateError("maintenance_storage_unavailable", 503) from None

    def finish_request(self, phase):
        req = self.s["request"]
        if req:
            self.s["records"][req["id"]]["phase"] = phase
        self.s.update(request=None, phase=phase)
        self.save()

    def refresh(self):
        req = self.s["request"]
        if not req:
            return
        if self.outcome.is_file():
            result = read(self.outcome)
            if result.get("id") == req["id"] and result.get("phase") in ("updated", "rolled_back", "rejected", "cancelled"):
                self.finish_request(result["phase"]); return
        try:
            current = read(self.config_file)
            if not permission(current, req):
                self.finish_request("revoked"); return
            if time.time() >= req["expires"]:
                self.finish_request("expired"); return
            if static_revision(current) != req["configuration"]:
                self.finish_request("configuration_changed"); return
        except (OSError, ValueError, KeyError):
            self.uncertain = True

    def advance(self):
        if self.uncertain:
            return
        self.refresh()
        req = self.s["request"]
        if not req and self.local_nonce:
            try:
                request=read(self.root/'manual-stop.json')
                if request=={'nonce':self.local_nonce}:
                    self.local_stop=True
                    if all(committed(j) for j in self.s['jobs'].values()) and self.idle() is True:
                        write(self.root/'manual-stop-ready.json',request)
            except FileNotFoundError:pass
            except (OSError,ValueError,TypeError):self.local_stop=True
        if not req or self.uncertain:
            return
        if any(not committed(job) for job in self.s["jobs"].values()):
            phase = "waiting_saved_results"
        else:
            # Idle is a sample, not a lease. Keep admission closed once
            # draining starts even if the scheduler becomes unknown again.
            try:
                idle = self.idle() is True
            except Exception:
                idle = False
            phase = "ready" if idle else "waiting_scheduler"
            if idle or self.s["phase"] == "ready":
                req["draining"] = True
        if self.s["phase"] != phase:
            self.s["phase"] = phase
            self.s["records"][req["id"]]["phase"] = phase
            self.save()

    def admission(self):
        self.refresh()
        if self.uncertain:
            raise GateError("maintenance_state_unknown", 503)
        if self.local_stop:raise GateError("manual_stop_draining",409)
        if self.s["phase"] == "ready" or (self.s["request"] or {}).get("draining"):
            raise GateError("maintenance_waiting_restart", 409)

    def begin(self, principal, slot, request_id):
        self.admission()
        key = principal["client_id"] + ":" + request_id
        if key in self.s["jobs"]:
            raise GateError("request_already_admitted")
        self.s["jobs"][key] = {"slot":slot, "finished":False, "saved":False, "reply_sha256":None}
        self.save()
        return key

    def expect_reply(self, key, digest):
        # Persist before sending the terminal event to avoid an ACK race.
        job = self.s["jobs"][key]
        if not re.fullmatch(r"[a-f0-9]{64}", digest) or job.get("expected") not in (None, digest):
            raise GateError("reply_conflict")
        job["expected"] = digest
        self.save()

    def complete(self, key, issued):
        if key is not None:
            if issued:
                self.s["jobs"][key]["finished"] = True
            else:
                self.s["jobs"].pop(key, None)
            self.save()
        self.advance()

    def ack(self, principal, body):
        if set(body) != {"request_id", "slot_id", "reply_sha256"} or not re.fullmatch(r"[a-f0-9]{32}", str(body.get("request_id"))) or not re.fullmatch(r"[a-f0-9]{64}", str(body.get("reply_sha256"))):
            raise GateError("invalid_ack", 400)
        key = principal["client_id"] + ":" + body["request_id"]
        job = self.s["jobs"].get(key)
        if job is None or job["slot"] != body["slot_id"] or body["slot_id"] not in principal["allowed_slots"]:
            raise GateError("ack_not_authorized", 403)
        if job.get("expected") != body["reply_sha256"]:
            raise GateError("reply_not_confirmed")
        if job["saved"] and job["reply_sha256"] != body["reply_sha256"]:
            raise GateError("ack_conflict")
        job.update(saved=True, reply_sha256=body["reply_sha256"])
        self.save(); self.advance()
        return {"accepted":True, "request_id":body["request_id"], "manager_id":self.s["node"]}

    def current_offer(self):
        try:
            offer = read(self.offer)
        except (OSError, ValueError):
            return None
        if not isinstance(offer, dict) or offer.get("node") != self.s["node"]:
            return None
        if any(old["phase"] == "updated" and old["manifest_sha256"] == offer.get("manifest_sha256")
               for old in self.s["records"].values()):
            return None
        return offer

    def request(self, principal, body):
        self.require_known()
        self.refresh()
        self.require_known()
        if self.local_stop:raise GateError("manual_stop_draining",409)
        try:
            current = read(self.config_file)
            granted = permission(current, {"initiator":principal["client_id"], "credential":principal["sha256"]})
        except (OSError, ValueError, KeyError, TypeError):
            raise GateError("maintenance_configuration_unavailable", 503) from None
        if principal.get("update_programs") is not True or not granted:
            raise GateError("update_permission_required", 403)
        if set(body) != {"id", "release", "manifest_sha256"} or not re.fullmatch(r"[a-f0-9]{32}", str(body.get("id"))) or body.get("release") not in ("A", "B") or not re.fullmatch(r"[a-f0-9]{64}", str(body.get("manifest_sha256"))):
            raise GateError("invalid_maintenance_request", 400)
        previous = self.s["records"].get(body["id"])
        if previous:
            if previous["initiator"] != principal["client_id"] or any(previous[k]!=body[k] for k in body):
                raise GateError("request_id_conflict")
            return self.public(principal, previous)
        if self.s["request"] or self.uncertain:
            raise GateError("maintenance_busy")
        offer = self.current_offer()
        if not offer:
            raise GateError("no_verified_offer") from None
        if offer.get("node") != self.s["node"] or any(offer.get(k)!=body[k] for k in ("release","manifest_sha256")):
            raise GateError("offer_changed")
        req = {**body, "node":self.s["node"], "initiator":principal["client_id"], "credential":principal["sha256"],
               "from":offer["from"], "candidate":offer["candidate"], "expires":time.time()+3600,
               "configuration":static_revision(current), "phase":"accepted"}
        self.s["request"] = dict(req)
        self.s["records"][req["id"]] = dict(req)
        self.s["phase"] = "accepted"
        self.save()  # acceptance is durable before reply
        self.advance()
        return self.public(principal, self.s["records"][req["id"]])

    def cancel(self, principal, body):
        req=self.s["request"]
        if set(body)!={"id"} or not req or body["id"]!=req["id"] or req["initiator"]!=principal["client_id"] or principal.get("update_programs") is not True:
            raise GateError("cancel_not_authorized",403)
        self.finish_request("cancelled")
        return self.public(principal)

    def public(self, principal, req=None):
        self.require_known()
        self.refresh()
        self.require_known()
        if req is None: req=self.s["request"]
        offer = self.current_offer()
        return {"manager_id":self.s["node"],"phase":self.s["phase"],"can_update":principal.get("update_programs") is True,
                "offer":offer if principal.get("update_programs") is True else None,
                "request":{k:v for k,v in req.items() if k not in ("credential","configuration","candidate","draining")} if req else None,
                "pending_results":sum(not committed(j) for j in self.s["jobs"].values())}


def committed(job):
    return bool(job.get("finished") is True and job.get("saved") is True and
                job.get("expected") and job["expected"] == job.get("reply_sha256"))
