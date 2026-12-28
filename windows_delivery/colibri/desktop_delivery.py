"""Adapter from the existing private desktop worker to the stable delivery owner.

Only installed loopback profiles use this adapter. No renderer-controlled executable,
profile, token or URL is accepted. Native ownership and TLS remain mandatory.
"""
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import time
import urllib.request
import urllib.error
import uuid


def bind(host):
    root = Path(sys.executable).resolve().parents[4]
    if os.environ.get('NEUROPOLIS_GUI_DELIVERY') != str(root):
        return
    if not Path(host.__file__).resolve().is_relative_to(root / 'releases'):
        raise RuntimeError('invalid_delivery_root')
    sys.path.insert(0, str(root / 'support'))
    from delivery import Delivery, owner_lock, Rejected as DeliveryRejected, read_json
    from core_supervisor import offer
    d = Delivery(root)
    setup = host.setup
    Rejected = host.Rejected
    original_dispatch = host.dispatch
    original_status = host.status
    def available(name):
        try:
            with owner_lock(d.profile / name):
                return True
        except DeliveryRejected:
            return False
    def observe(p, cfg):
        if available('core-owner.lock'):
            return ('stopped' if available('supervisor-owner.lock') else 'unknown'), None
        if not cfg or not (p.root / 'owner.json').exists():
            return 'unknown', None
        record = p.json('owner.json')
        identity = record['identity']
        n = p.native
        with n.process(identity['pid']) as h:
            expected = root / 'releases' / record['release'] / 'resources' / 'python' / 'python.exe'
            if not (record['release'] in ('A','B') and n.alive(h) and n.same(identity,n.identity(h))
                    and identity['owner_sid'] == p.sid and Path(identity['exe']) == expected
                    and record['host'] == cfg['bind_host'] and record['port'] == cfg['listen_port']):
                raise Rejected('identity_mismatch')
            try:
                owners = [x['pid'] for x in n.listeners(addresses=True)
                          if x['port']==record['port'] and x['address']==record['host']]
            except (OSError, RuntimeError) as error:
                # Kernel access denial is not a successful port-ownership proof.
                raise Rejected('listener_inventory_unavailable') from error
            if owners != [identity['pid']]:raise Rejected('listener_mismatch')
        try:
            if p.json('manual-stop.json')=={'nonce':record['instance']}:return 'draining',record
        except FileNotFoundError:pass
        return 'running', record
    def start(p, cfg):
        if not available('supervisor-owner.lock') or not available('core-owner.lock'):
            raise Rejected('action_busy')
        cfg_before = cfg
        if d.state()['pending']:
            # Recover the interrupted delivery using the last active config,
            # before applying any unrelated staged configuration.
            setup.desktop_tls.verify(cfg)
            setup.port_check(cfg)
        else:
            cfg = setup.activate(p,cfg)
        log = d.control / ('gui-supervisor-' + uuid.uuid4().hex + '.log')
        with log.open('wb') as out:
            child = subprocess.Popen([str(d.support/'python.exe'),'-I','-B',str(d.support/'core_supervisor.py'),
                                      '--root',str(root),'--gui'],cwd=d.support,stdin=subprocess.DEVNULL,
                                     stdout=out,stderr=out,close_fds=True,
                                     creationflags=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP)
        until=time.monotonic()+35
        last_reason=None
        while time.monotonic()<until:
            if child.poll() is not None:
                if cfg != cfg_before and available('core-owner.lock'):
                    p.write(setup.CONFIG,cfg_before)
                raise Rejected('startup_failed')
            try:
                state, record = observe(p,cfg)
                if state == 'running':
                    # The listener appears before the supervisor finishes its
                    # TLS check. Only probe after observing our live core, or
                    # we could take the lock before startup itself.
                    try:
                        with d.lock():
                            if child.poll() is None and observe(p,cfg) == ('running',record):
                                return
                    except DeliveryRejected as error:
                        if str(error) != 'delivery_busy':
                            raise Rejected(str(error)) from None
            except Rejected as error:last_reason=str(error)
            except (OSError,ValueError,RuntimeError):pass
            time.sleep(.12)
        raise Rejected(last_reason if last_reason in ('listener_inventory_unavailable','identity_mismatch','listener_mismatch') else 'startup_unconfirmed')
    def stop(p, record):
        if observe(p,setup.load(p))[1] != record:raise Rejected('identity_mismatch')
        gate=read_json(p.root/'maintenance.json')
        if gate['request']:raise Rejected('drain_pending')
        p.write('manual-stop.json',{'nonce':record['instance']})
        until=time.monotonic()+35
        while time.monotonic()<until:
            if available('supervisor-owner.lock') and available('core-owner.lock'):return
            time.sleep(.12)
        raise Rejected('drain_pending')
    def exchange(p,cfg,endpoint,body=None):
        context=ssl.create_default_context(cafile=cfg['cert_file'])
        context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
        req=urllib.request.Request('https://127.0.0.1:'+str(cfg['listen_port'])+endpoint,
            data=None if body is None else json.dumps(body).encode(),headers={
                'Authorization':'Bearer '+setup.viewer_token(p),'Content-Type':'application/json'})
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=context))
        try:
            with opener.open(req,timeout=4) as response:return json.loads(response.read(65536))
        except urllib.error.HTTPError as error:
            raise Rejected('maintenance_http_'+str(error.code)) from None
        except (OSError,ValueError):raise Rejected('maintenance_unavailable') from None
    def delivery_status(p,cfg):
        state=d.state();out={'installed':state['active'],'available':'B' if state.get('candidate') else None,
                           'last_success':state['last_success'],'result':state['result'],'pending':bool(state.get('pending')),
                           'kit_version':d.status()['kit_version'],'restarts':state['restarts']}
        try:running=cfg and observe(p,cfg)[0]=='running'
        except Rejected as error:
            out['phase']=str(error);running=False
        if running:
            try:
                g=exchange(p,cfg,'/v1/maintenance')
                req=g.get('request') or {};out.update(phase=g['phase'],pending_results=g['pending_results'],
                     can_update=g['can_update'],can_cancel=g['can_update'] and req.get('initiator')==setup.VIEWER,
                     request_id=req.get('id'),expires=req.get('expires'),
                     offer={k:g['offer'][k] for k in ('release','manifest_sha256')} if g.get('offer') else None)
            except Rejected as ex:out['phase']=str(ex)
        return out
    def status(p,**kwargs):
        try:result=original_status(p,**kwargs)
        except Rejected as error:
            if str(error) not in ('listener_inventory_unavailable','listener_mismatch','identity_mismatch'):raise
            cfg=setup.load(p)
            result=dict(state='unknown',configured=bool(cfg),revision=setup.revision(cfg),instance='',pid=None,
                        pending=bool(cfg and cfg['desktop'].get('pending')),transportError=str(error))
            if kwargs.get('settings') and cfg:result.update(fields=setup.public(cfg),certificate=cfg['cert_file'])
        try:result['delivery']=delivery_status(p,setup.load(p))
        except Exception:result['delivery']={'result':'unknown'}
        return result
    def dispatch(p,req):
        op=req.get('op') if isinstance(req,dict) else None
        if op in ('update-check','update-approve','update-cancel'):
            if set(req)!=( {'v','op','source'} if op=='update-check' else {'v','op','request_id'} if op=='update-cancel' else {'v','op','release','manifest_sha256'}) or req.get('v')!=1:
                raise Rejected('protocol')
            with host.lock(p,'action.lock') as free:
                if not free:raise Rejected('action_busy')
                cfg=setup.load(p)
                if not cfg or observe(p,cfg)[0]!='running':raise Rejected('maintenance_unavailable')
                g=exchange(p,cfg,'/v1/maintenance')
                if not g['can_update']:raise Rejected('update_permission_required')
                if op=='update-check':
                    source=req['source']
                    if not isinstance(source,str) or not Path(source).is_absolute() or source.startswith(('\\\\','//')):raise Rejected('invalid_local_path')
                    if g.get('request'):raise Rejected('action_busy')
                    try:offer(d,p.root/setup.CONFIG,Path(source))
                    except DeliveryRejected as e:raise Rejected(str(e)) from None
                else:
                    if op=='update-approve':
                        current=g.get('offer') or {}
                        if any(req[k]!=current.get(k) for k in ('release','manifest_sha256')):raise Rejected('offer_changed')
                        exchange(p,cfg,'/v1/maintenance/request',{'id':uuid.uuid4().hex,'release':req['release'],'manifest_sha256':req['manifest_sha256']})
                    else:exchange(p,cfg,'/v1/maintenance/cancel',{'id':req['request_id']})
                return status(p,settings=True)
        return original_dispatch(p,req)
    # Existing desktop worker dispatch and protected setup remain the authority.
    host.observe,host.start,host.stop,host.status,host.dispatch=observe,start,stop,status,dispatch
