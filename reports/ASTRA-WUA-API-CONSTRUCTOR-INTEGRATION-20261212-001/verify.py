"""Run from the root of the integrated checkout with .venv Python 3.12.
The test tools stay outside the production module inventory. No git, install or live launch.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
repo = Path.cwd().resolve()
original = repo / 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001'
runner = original / 'repro_helpers/run.py'
guard = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
probe = 'test_web50_probe.IndependentColdRevoke.test_close_contends_on_first_physical_read_and_denies_second'
groups = {
    'gates': [
        ('s1', 'direct', 'reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py'),
        ('s2', 'direct', 'test_rt002_s2_budget_policy.py'),
        ('safety', 'tests', 'test_wua_666_gates'),
        ('negative', 'tests', 'test_negative_controls.NegativeControls test_cloudru_oracle_controls.CloudRuOracleControls'),
        ('ui', 'js', 'test_web_alarm_evm_ui.js test_web_alarm_ultra_chat_ui.js test_web_alarm_operator_ui.js'),
        ('read-error', 'direct', guard + ' script ../../../' + original.name + '/probe_read.py'),
    ],
    'app': [
        ('web50', 'tests', probe),
        ('external', 'tests', 'test_web_alarm_model_cards test_web_alarm_external_api test_web_alarm_ultra_connections test_independent_external_api test_web_alarm_api_constructor'),
        ('ordinary', 'tests', 'test_web_alarm_ordinary_application test_web_alarm_ultra_chat_turn_service test_web_alarm_ultra_chat_s5_recovery'),
        ('http', 'tests', 'test_web_alarm_ultra_chat test_readonly_recovery.ReadOnlyRecoveryTests test_d7_negative_controls.D7NegativeControls'),
        ('auth-launch', 'tests', 'test_web_alarm_standard_live test_web_alarm_live_bootstrap test_web_alarm_gigachat_multimodel test_web_alarm_gigachat_live_control test_web_alarm_launcher'),
        ('api-extra', 'tests', 'test_web_alarm_evm_unified test_web_alarm_standard_credential_env test_web_alarm_gigachat_transport test_web_alarm_gigachat_ultra_preflight'),
    ],
    'storage': [
        ('storage', 'tests', 'test_ultra_chat_storage test_ultra_chat_read'),
        ('turn-http-agent', 'tests', 'test_web_alarm_ultra_chat_turn_http test_web_alarm_agent_chat test_web_alarm_ultra_chat_storage'),
        ('core-bridge', 'tests', 'test_web_alarm_ordinary_core_bridge test_web_alarm_ordinary_admission test_web_alarm_ordinary_test_activation test_web_alarm_test_model_persist'),
        ('colibri', 'tests', 'test_web_alarm_colibri_bridge_transport test_web_alarm_colibri_standard_wiring'),
    ],
    'edge': [('edge', 'direct', '../../../' + original.name + '/edge_smoke.py')],
    'cold': [('cold-1024', 'direct', guard + ' script ../../../CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001/diagnostics/detail.py turn 1024')],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory():
    manifest = json.loads((original / 'baseline.json').read_bytes())['files']
    files = sorted(set(manifest) | {'test_web_alarm_api_constructor.py'})
    return {f: sha((repo / f).read_bytes()) for f in files}


def main():
    scratch = Path(sys.argv[1]).resolve()
    assert __debug__ and scratch.parent == (repo / 'reports/_local').resolve()
    scratch.mkdir(exist_ok=True)
    label = sys.argv[2]
    selected = sys.argv[3:]
    rows = groups[label]
    src = inventory()
    pin = here / 'sources.json'
    if pin.exists():
        refs = json.loads(pin.read_bytes())['files']
        assert set(src) == set(refs)
        for f, digest in src.items():
            if digest != refs[f]['bytes_sha256']:
                assert sha((repo / f).read_bytes().replace(b'\r\n', b'\n')) == refs[f]['lf_sha256'], f
    root = scratch / label
    root.mkdir(exist_ok=False)
    for name in src:
        dst = root / name
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(repo / name, dst)
    extra = {}
    if label == 'app':
        extra['test_web50_probe.py'] = here / 'web50_probe.py'
    if label == 'gates':
        extra['test_cloudru_oracle_controls.py'] = original / 'repro_helpers/test_cloudru_oracle_controls.py'
    for name, path in extra.items():
        assert name not in src
        shutil.copyfile(path, root / name)
    def verify():
        assert all(sha((root / n).read_bytes()) == s for n, s in src.items())
        assert all((root / n).read_bytes() == p.read_bytes() for n, p in extra.items())
    verify()
    identity = sha(json.dumps(src, sort_keys=True, separators=(',', ':')).encode())
    print('verified', len(src), 'source_sha256', identity, flush=True)
    results = {}
    for test, kind, args in rows:
        if selected and test not in selected:
            continue
        command = [sys.executable, '-B', '-X', 'utf8', str(runner), str(scratch), test, label, kind] + args.split()
        results[test] = subprocess.run(command).returncode
    verify()
    assert results and (not selected or set(results) == set(selected))
    receipt = dict(source_sha256=identity, before_and_after=len(src), results=results,
                   extras={n: sha(p.read_bytes()) for n, p in extra.items()})
    (scratch / (label + '.json')).write_text(json.dumps(receipt, indent=2), encoding='utf8')
    print(json.dumps(receipt), flush=True)
    sys.exit(int(any(results.values())))


if __name__ == '__main__':
    main()
