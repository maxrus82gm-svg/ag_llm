"""Local stable supervisor: signed release switching driven by the live Manager gate.

No remote command/address is accepted. Owns only child processes it creates.
"""
import argparse
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import time
import uuid

from delivery import Delivery, Rejected, atomic, read_json, verify, sha, owner_lock


def rev(config):
    import hashlib
    keys=("manager_id","bind_host","listen_port","cert_file","key_file","slots","colibri_root","models_root","control","vpn_listener")
    return hashlib.sha256(json.dumps({k:config.get(k) for k in keys},sort_keys=True).encode()).hexdigest()


class Core:
    def __init__(self,d,config,fail=None):
        self.d,self.config,self.fail=d,config,fail
        self.proc=None;self.release=None;self.ctl=None;self.nonce=None
        self.history=d.profile/'core-events.jsonl'

    def log(self,**data):
        with self.history.open('a',encoding='utf-8') as f:f.write(json.dumps({'time':time.time(),**data})+'\n');f.flush();os.fsync(f.fileno())

    def ready(self,release):
        return bool(self.proc and self.proc.poll() is None and self.release==release and self.ctl and (self.ctl/'ready.json').is_file())

    def start(self,release):
        if self.proc and self.proc.poll() is None:return False
        if self.fail==release:
            self.log(event='injected_start_failure',release=release);return False
        s=self.d.state(); key='A' if release=='A' else ((s.get('approval') or {}).get('candidate') or s.get('active_package'))
        try:
            m=verify(self.d.cache/key,self.d.support)
            if m['release']!=release:return False
            base=self.d.releases/release;self.d.check_installed(base,m)
            runtime=base/'resources'/'python';exe=runtime/'python.exe'
            self.nonce=uuid.uuid4().hex;self.ctl=self.d.control/('core-'+self.nonce);self.ctl.mkdir()
            self.release=release
            env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
            for name in ('TEMP','TMP','APPDATA','LOCALAPPDATA'):
                p=self.d.temps/name;p.mkdir(exist_ok=True);env[name]=str(p)
            with (self.ctl/'core.log').open('wb') as log:
                self.proc=subprocess.Popen([str(exe),'-I','-B',str(runtime/'core'/'core_process.py'),str(self.config),str(self.ctl),self.nonce,release],cwd=runtime,env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
            self.log(event='start',release=release,pid=self.proc.pid)
            end=time.monotonic()+25
            while time.monotonic()<end:
                if self.proc.poll() is not None:self.log(event='exit',release=release,code=self.proc.returncode);return False
                if (self.ctl/'ready.json').is_file():
                    r=read_json(self.ctl/'ready.json');c=read_json(self.config)
                    if r['pid']==self.proc.pid and r['nonce']==self.nonce and r['manager_id']==c['manager_id'] and r['release']==release:
                        ctx=ssl.create_default_context(cafile=c['cert_file']);ctx.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
                        with socket.create_connection(('127.0.0.1',r['port']),timeout=2) as raw:
                            with ctx.wrap_socket(raw,server_hostname='127.0.0.1'):pass
                        self.log(event='ready',**r);return True
                time.sleep(.1)
        except Exception as e:self.log(event='start_error',release=release,error=type(e).__name__)
        return False

    def stop(self):
        if not self.proc:return True
        if self.proc.poll() is None:
            atomic(self.ctl/'stop.json',{'nonce':self.nonce})
            try:self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:return False
        self.log(event='exit_confirmed',pid=self.proc.pid,release=self.release,code=self.proc.returncode)
        self.proc=None;return True


def offer(d,config,feed):
    with d.lock():
        s=d.check(str(feed))
        if not s.get('candidate'):
            (config.parent/'maintenance-offer.json').unlink(missing_ok=True)
            return None
        m=verify(d.cache/s['candidate'],d.support)
        result={'node':read_json(config)['manager_id'],'from':s['active'],'release':m['release'],'candidate':s['candidate'],'manifest_sha256':sha(d.cache/s['candidate']/'manifest.json'),'last_success':s['last_success']}
        atomic(config.parent/'maintenance-offer.json',result)
        return result


def evidence(config,req):
    try:
        c=read_json(config);g=read_json(config.parent/'maintenance.json')
        current=g['request']
        if not current or current['id']!=req['id']:return {'permission':False}
        granted=any(x.get('client_id')==req['initiator'] and x.get('sha256')==req['credential'] and x.get('update_programs') is True for x in c['clients'])
        if not granted or time.time()>=req['expires'] or rev(c)!=req['configuration']:return {'permission':False}
        idle=g['phase']=='ready' and all(
            j.get('finished') is True and j.get('saved') is True and j.get('expected')
            and j['expected']==j.get('reply_sha256') for j in g['jobs'].values())
        return {'permission':True,'id':req['id'],'candidate':req['candidate'],'quiescent':idle}
    except (OSError,ValueError,KeyError,TypeError):return None


def run(d,config,feed=None,fail=None):
    with owner_lock(d.profile/'supervisor-owner.lock'):
        if (d.control/'session.json').exists() and not read_json(d.control/'session.json').get('gui'):
            raise Rejected('standalone_session_present')
        return run_owned(d,config,feed,fail)


def run_owned(d,config,feed=None,fail=None):
    if config not in (d.profile/'manager.json',d.profile/'manager-core-v1'/'manager.json') or read_json(config)['bind_host']!='127.0.0.1':raise Rejected('isolated_profile_required')
    core=Core(d,config,fail)
    marker=d.profile/'supervisor-stop.json'
    marker.unlink(missing_ok=True)
    if feed:offer(d,config,feed)
    try:
        with d.lock():
            s=d.state()
            if s['pending']:
                d.recover(core)
            elif not core.start(s['active']):raise Rejected('core_start_failed')
        while not marker.exists():
            if not core.proc or core.proc.poll() is not None:raise Rejected('core_exited')
            if config.parent.name=='manager-core-v1':
                try:
                    stop_request=read_json(config.parent/'manual-stop.json')
                    stop_ready=read_json(config.parent/'manual-stop-ready.json')
                    if stop_request==stop_ready=={'nonce':core.nonce}:break
                except (OSError,ValueError):pass
            try:
                g=read_json(config.parent/'maintenance.json');req=g['request']
            except (OSError,ValueError,KeyError):req=None
            if req and g['phase']=='ready':
                # The new core may not have consumed the durable outcome yet.
                # Replaying READY in that interval would replace a successful
                # update or rollback with "rejected" because the ID is used.
                try:
                    outcome=read_json(config.parent/'maintenance-outcome.json')
                except FileNotFoundError:
                    outcome=None
                except (OSError,ValueError):
                    time.sleep(.12)
                    continue
                if (isinstance(outcome,dict) and outcome.get('id')==req['id']
                        and outcome.get('phase') in ('updated','rolled_back','cancelled','rejected')):
                    time.sleep(.12)
                    continue
                try:
                    with d.lock():
                        s=d.state();id_=req['id'];p=config.parent/'maintenance-outcome.json'
                        if (evidence(config,req) or {}).get('permission') is not True:
                            time.sleep(.12);continue
                        try:
                            if id_ not in s['used']:
                                if s['candidate']!=req['candidate'] or s['active']!=req['from']:raise Rejected('offer_changed')
                                d.approve(id_,max(1,int(req['expires']-time.time())))
                                s=d.state();s['approval']['expires']=req['expires'];d.save(s)
                            elif not s['approval'] or s['approval']['id']!=id_:
                                atomic(p,{'id':id_,'phase':'rejected'});continue
                            result=d.tick(lambda:evidence(config,req),core)
                            terminal={'updated':'updated','rolled_back_interrupted':'rolled_back','permission_changed':'cancelled','revoked':'cancelled','expired':'cancelled'}.get(result['result'])
                            if terminal:atomic(p,{'id':id_,'phase':terminal,'active':result['active']})
                        except Exception as e:
                            core.log(event='update_error',error=type(e).__name__,reason=str(e))
                            if d.state()['pending']:
                                try:d.recover(core)
                                except Exception:raise
                            atomic(p,{'id':id_,'phase':'rejected'})
                except Rejected as error:
                    if str(error)!="delivery_busy":raise
                    # A concurrent GUI check or reopen may hold the delivery lock.
                    # Waiting for the same owner is not a reason to stop the core.
                    core.log(event="delivery_busy_wait")
            time.sleep(.12)
    finally:
        if not core.stop():raise Rejected('owned_core_stop_unconfirmed')


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--feed');p.add_argument('--gui',action='store_true');p.add_argument('--fail-release',choices=('B',));a=p.parse_args()
    d=Delivery(a.root);run(d,d.profile/('manager-core-v1/manager.json' if a.gui else 'manager.json'),a.feed,a.fail_release)


if __name__=='__main__':main()
