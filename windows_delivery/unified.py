"""Install the signed Client/Studio roles independently of the Manager ledger."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import uuid
import zipfile
from delivery import atomic,read_json,verify,signature,sha,safe_rel,stream,Rejected


def install(root,stage,role):
    source=stage/'roles'/role;trust=read_json(stage/'support'/'trust.json');raw=(source/'manifest.json').read_bytes()
    signature(hashlib.sha256(raw).digest(),(source/'manifest.sig').read_bytes(),trust)
    m=json.loads(raw);pkg=source/'package.zip'
    if m['role']!=role or m['architecture']!='win-x64' or pkg.stat().st_size!=m['size'] or sha(pkg)!=m['sha256']:raise Rejected('role_package')
    signature(bytes.fromhex(m['sha256']),(source/'package.sig').read_bytes(),trust)
    path=root/role;path.mkdir(exist_ok=True);(path/'Data').mkdir(exist_ok=True)
    if shutil.disk_usage(root).free<sum(v['size'] for v in m['files'].values())+64*1024*1024:raise Rejected('insufficient_space')
    dest=path/'Program';tmp=path/('.incoming-'+uuid.uuid4().hex);tmp.mkdir()
    try:
        with zipfile.ZipFile(pkg) as z:
            seen=set()
            for member in z.infolist():
                name=member.filename;parts=safe_rel(name).parts;meta=m['files'].get(name)
                if not meta or name.casefold() in seen or member.is_dir() or meta['size']!=member.file_size:raise Rejected('role_inventory')
                seen.add(name.casefold());p=tmp.joinpath(*parts);p.parent.mkdir(parents=True,exist_ok=True)
                with z.open(member) as f:stream(f,p,member.file_size)
                if sha(p)!=meta['sha256']:raise Rejected('role_digest')
            if len(seen)!=len(m['files']):raise Rejected('role_inventory')
        old=path/('.previous-'+uuid.uuid4().hex)
        if dest.exists():dest.rename(old)
        try:
            tmp.rename(dest)
            atomic(path/'version.json',{'role':role,'version':m['version'],'manifest_sha256':hashlib.sha256(raw).hexdigest()})
        except Exception:
            if not tmp.exists():dest.rename(tmp)
            if old.exists():old.rename(dest)
            raise
        if old.exists():shutil.rmtree(old)
        return m['version']
    finally:
        if tmp.exists():shutil.rmtree(tmp)


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--stage',required=True);p.add_argument('--roles',required=True);a=p.parse_args()
    root=Path(a.root).resolve();stage=Path(a.stage).resolve();roles=a.roles.split(',');result={}
    if not roles or any(x not in ('Client','Studio') for x in roles) or len(roles)!=len(set(roles)):return 2
    try:
        for role in roles:result[role]=install(root,stage,role)
    except Exception as e:print(json.dumps({'result':'rejected','reason':str(e)},ensure_ascii=True));return 1
    print(json.dumps({'result':'installed','roles':result},ensure_ascii=True));return 0


if __name__=='__main__':sys.exit(main())
