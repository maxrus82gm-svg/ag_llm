import ast, hashlib, json, pathlib, subprocess
root=pathlib.Path.cwd(); scratch=root/'_ultra_agent_test/S2-20261208-001'; src=scratch/'src'; src.mkdir()
prior=root/'reports/CODEX-WUA-RT002-S1-STATIC-20261208-001/source_fingerprints.json'
m=json.loads(prior.read_text(encoding='utf-8'))
def git(*a): return subprocess.check_output(['git',*a],cwd=root)
def ah(b): return hashlib.sha256(ast.dump(ast.parse(b),include_attributes=False).encode()).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
for name,item in m.items():
    b=(root/name).read_bytes()
    if blob(b)!=item['tested']['computed_blob_sha1_lf'] and blob(b.replace(b'\r\n',b'\n'))!=item['tested']['computed_blob_sha1_lf']:
        raise SystemExit('source mismatch: '+name)
    dest=src/name; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(b)
for n in ['Start_WebAlarm_Standard.cmd','Start_WebAlarm_Test.cmd','test_rt002_s2_budget_policy.py','test_wua_666_gates.py','rt002_multimodel_reconciliation.json','web_alarm/chat_sidebar.py','web_alarm/cloudru_transport.py']:
    assert (src/n).is_file(),n
    assert git('rev-parse','HEAD:'+n).decode().strip() in (blob((src/n).read_bytes()),blob((src/n).read_bytes().replace(b'\r\n',b'\n')))
print('verified prior dependency closure',len(m),flush=True)
prev=json.loads((root/'reports/_transfer/Codex/CODEX-WUA-RT002-S1-STATIC-20261208-001/evidence/policy-candidate.json').read_text(encoding='utf-8'))
names=['web_alarm.ordinary_provider','web_alarm.ordinary_chat_bridge','web_alarm.turn_service','web_alarm.ultra_chat','web_alarm.standard_live','web_alarm.cloudru_transport','web_alarm.chat_sidebar']
history={}
for name in names:
    path=name.replace('.','/')+'.py'; new=(src/path).read_bytes(); wanted=prev['expected_gates'].get(name)
    matches=[]
    if wanted:
        for sha in git('log','-60','--format=%H','HEAD','--',path).decode().splitlines():
            old=git('show',sha+':'+path)
            if ah(old)==wanted:
                matches.append(sha)
                target=scratch/'historical'/path; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(old)
                break
    history[name]={'current_ast':ah(new),'expected_ast':wanted,'historical_source':matches,'current_blob':git('rev-parse','HEAD:'+path).decode().strip()}
(scratch/'pin_history.json').write_text(json.dumps(history,indent=2),encoding='utf-8')
print(json.dumps(history,indent=2),flush=True)
