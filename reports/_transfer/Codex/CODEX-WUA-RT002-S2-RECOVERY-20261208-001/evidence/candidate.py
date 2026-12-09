import pathlib, os, re, subprocess, sys, json, shutil, concurrent.futures, time
s=pathlib.Path(__file__).resolve().parent; src=s/'src'
runner='reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
groups={
 's1-green':['reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py'],
 's2-green':['test_rt002_s2_budget_policy.py'],
 'gates-green':[runner,'tests','test_wua_666_gates'],
 'd8':[runner,'tests','test_web_alarm_ultra_chat.DataTests.test_d8_adapter_imports_no_transport_and_core_errors_never_reach_the_browser'],
 'ordinary-http':[runner,'tests','test_web_alarm_ultra_chat','test_web_alarm_ordinary_application'],
 'd7':[runner,'tests','test_readonly_recovery.ReadOnlyRecoveryTests','test_d7_negative_controls.D7NegativeControls'],
 'managed-launcher':[runner,'tests','test_web_alarm_colibri_bridge_transport','test_web_alarm_launcher'],
 'external-api':[runner,'tests','test_web_alarm_external_api','test_web_alarm_model_cards','test_web_alarm_ultra_connections','test_independent_external_api.IndependentExternalApiTests'],
 'browser-js':['node','--test','test_web_alarm_ultra_chat_ui.js','test_web_alarm_evm_ui.js','test_web_alarm_operator_ui.js'],
}
# Separate exact source copy and environment for each suite. The candidate source is immutable.
def run(item):
    name,args=item; base=s/'runs'/name; base.mkdir(parents=True,exist_ok=False)
    tree=base/'src'; shutil.copytree(src,tree)
    env=os.environ.copy()
    for k in list(env):
        if re.search('TOKEN|SECRET|CREDENTIAL|API_KEY|PASSWORD|PROXY|GIGACHAT|CLOUDRU',k,re.I):env.pop(k)
    for k in ('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','HOME','USERPROFILE'):
        p=base/'env'/k;p.mkdir(parents=True);env[k]=str(p)
    env['PYTHONDONTWRITEBYTECODE']='1';env['PYTHONIOENCODING']='utf-8';env.pop('PYTHONPATH',None)
    env['CODEX_REVIEW_SANDBOX']=str(base/'sandbox')
    if name=='d7':
        env['PYTHONPATH']=str(tree)+os.pathsep+str(tree/'reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001')
    command=([shutil.which('node')]+args[1:] if name=='browser-js' else [sys.executable,'-B','-X','utf8',*args])
    start=time.monotonic()
    try:
        p=subprocess.run(command,cwd=tree,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
        log=p.stdout; rc=p.returncode
    except subprocess.TimeoutExpired as e:
        log=(e.stdout or b'')+b'\nTIMEOUT\n';rc=124
    (s/(name+'.log')).write_bytes(log)
    lines=log.decode('utf-8',errors='replace').splitlines()
    result={'name':name,'args':args,'exit':rc,'seconds':round(time.monotonic()-start,2),
            'summary':[x[:1000] for x in lines if re.search(r'(^Ran |^FAIL:|^ERROR:|^FAILED|^OK|isolation_violations|^OFFLINE_NETWORK_DENIALS|^# (tests|pass|fail|skipped|cancelled))',x)]}
    (base/'outcome.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return result
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(run,groups.items()))
(s/'candidate_outcomes.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print('CANDIDATE_RUNS_COMPLETE',flush=True)
