"""Owned Manager core entry for the delivery supervisor, using real live_manager.run."""
import json
import msvcrt
import os
from pathlib import Path
import sys
import threading
import time

import live_manager
from maintenance import write


def main():
    config, ctl, nonce, release = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    if not config.is_absolute() or not ctl.is_absolute() or len(nonce)!=32:
        return 2
    c=live_manager.load_config(config)
    native=config.parent.name=='manager-core-v1'
    if native:
        from private_profile import Profile
        profile=Profile(str(config.parent.parent));profile.verify(config)
    if c['bind_host']!='127.0.0.1' or (c.get('vpn_listener') or {}).get('enabled'):
        return 3
    os.environ['NEUROPOLIS_MAINTENANCE_ROOT']=str(config.parent)
    if native:os.environ['NEUROPOLIS_CORE_NONCE']=nonce
    def ready(server):
        if native:
            profile.write('owner.json',dict(phase='running',identity=profile.identity,host=c['bind_host'],port=c['listen_port'],instance=nonce,release=release))
        write(ctl/'ready.json',{'pid':os.getpid(),'nonce':nonce,'release':release,'manager_id':c['manager_id'],'port':c['listen_port'],'started':time.time()})
        def watch():
            while True:
                try:
                    if json.loads((ctl/'stop.json').read_text(encoding='utf-8'))=={'nonce':nonce}:
                        server.shutdown();return
                except (OSError,ValueError):pass
                time.sleep(.1)
        threading.Thread(target=watch,daemon=True).start()
    # Stable lock outside version directories, held by the core itself. If
    # the supervisor exits unexpectedly, a second core does not acquire it.
    with ((config.parent.parent if native else config.parent)/'core-owner.lock').open('a+b') as f:
        if f.tell()==0:f.write(b'0');f.flush()
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return 4
        try:live_manager.run(config,on_listening=ready)
        finally:
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
    return 0


if __name__=='__main__':sys.exit(main())
