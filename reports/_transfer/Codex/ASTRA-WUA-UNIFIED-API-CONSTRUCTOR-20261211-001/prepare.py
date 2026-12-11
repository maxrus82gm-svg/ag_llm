"""Verify the offline source inventory and apply the reviewed patch in a NEW reports/_local child."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

HERE=Path(__file__).resolve().parent
def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))
def digest(data):
    return hashlib.sha256(data).hexdigest()
def normalized(data):
    return data.replace(b"\r\n",b"\n")
def child(root,name):
    path=(root/name).resolve()
    if not path.is_relative_to(root) or path==root:
        raise ValueError("Invalid relative source path")
    return path

def apply_patch(base, candidate, changes):
    lines=(HERE/"diff.patch").read_bytes().splitlines(keepends=True)
    order=set()
    i=0
    while i<len(lines):
        old,new=lines[i:i+2]
        if not old.startswith(b"--- ") or not new.startswith(b"+++ b/"):
            raise ValueError("Invalid file header")
        rel=new[6:].rstrip(b"\n").decode()
        if rel not in changes or rel in order:
            raise ValueError("Unmanifested or duplicate path")
        order.add(rel)
        info=changes[rel]
        if info["baseline_lf"] is None:
            if old!=b"--- /dev/null\n" or child(candidate,rel).exists():
                raise ValueError("Expected new path")
            before=[]
        else:
            if old!=("--- a/"+rel+"\n").encode():
                raise ValueError("Path mismatch")
            data=normalized(child(base,rel).read_bytes())
            assert digest(data)==info["baseline_lf"],rel
            before=data.splitlines(keepends=True)
        i+=2
        after=[]
        pos=0
        while i<len(lines) and lines[i].startswith(b"@@ "):
            m=re.fullmatch(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n",lines[i])
            if not m:
                raise ValueError("Malformed patch hunk")
            old_line,old_count,new_line,new_count=m.groups()
            start=int(old_line)-int(int(old_line)>0)
            if not pos<=start<=len(before):
                raise ValueError("Hunks overlap or exceed file")
            after.extend(before[pos:start])
            if len(after)!=int(new_line)-int(int(new_line)>0):
                raise ValueError("New hunk offset mismatch")
            pos=start
            consumed=added=0
            i+=1
            while consumed<int(old_count or 1) or added<int(new_count or 1):
                line=lines[i]
                mark,value=line[:1],line[1:]
                if mark not in (b" ",b"+",b"-"):
                    raise ValueError("Invalid patch line")
                if mark!=b"+":
                    if pos>=len(before) or before[pos]!=value:
                        raise ValueError("Patch context mismatch: "+rel)
                    pos+=1
                    consumed+=1
                if mark!=b"-":
                    after.append(value)
                    added+=1
                i+=1
            assert consumed==int(old_count or 1) and added==int(new_count or 1)
        result=b"".join(after+before[pos:])
        assert digest(result)==info["candidate_lf"],rel
        data=result.replace(b"\n",b"\r\n") if info["eol"]=="CRLF" else result
        assert digest(data)==info["candidate_bytes"],rel
        target=child(candidate,rel)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
    if order!=set(changes):
        raise ValueError("Incomplete patch")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo",type=Path)
    parser.add_argument("scratch",type=Path)
    args=parser.parse_args()
    root=args.repo.resolve(strict=True)
    dest=args.scratch.resolve()
    if dest.parent!=(root/"reports/_local").resolve() or dest.exists():
        raise ValueError("Choose a new immediate child of reports/_local")
    base,candidate=dest/"g",dest/"r"
    inventory=read("baseline.json")["files"]
    for rel,info in inventory.items():
        data=child(root,rel).read_bytes()
        if digest(normalized(data))!=info["lf_sha256"]:
            raise ValueError("Source base mismatch: "+rel)
    base.mkdir(parents=True)
    for rel in inventory:
        source=child(root,rel)
        target=child(base,rel)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
    shutil.copytree(base,candidate)
    apply_patch(base,candidate,read("changes.json"))
    shutil.copyfile(HERE/"constructor_red.py",base/"test_web_alarm_api_constructor.py")
    for tree in (base,candidate):
        shutil.copyfile(HERE/"probe_read.py",tree/"constructor_read_probe.py")
    shutil.copyfile(HERE/"edge_smoke.py",candidate/"constructor_edge_smoke.py")
    shutil.copyfile(HERE/"capture_ui.py",candidate/"constructor_capture.py")
    shutil.copyfile(HERE/"repro_helpers/test_cloudru_oracle_controls.py",
                    candidate/"test_cloudru_oracle_controls.py")
    print(json.dumps({"baseline":len(inventory),"changed":len(read("changes.json")),
                      "patch_sha256":digest((HERE/"diff.patch").read_bytes()),"verified":True}))
if __name__=="__main__":
    main()
