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
previous = here.parent / 'ASTRA-WUA-API-CONSTRUCTOR-INTEGRATION-20261212-001'
guard = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
probe = 'test_web50_probe.IndependentColdRevoke.test_close_contends_on_first_physical_read_and_denies_second'
groups = {
    'gates': [
        ('s1', 'direct', 'reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py'),
        ('s2', 'direct', 'test_rt002_s2_budget_policy.py'),
        ('d8', 'tests', 'test_web_alarm_ultra_chat.DataTests.test_d8_adapter_imports_no_transport_and_core_errors_never_reach_the_browser'),
        ('safety', 'tests', 'test_wua_666_gates'),
        ('negative', 'tests', 'test_negative_controls.NegativeControls test_cloudru_oracle_controls.CloudRuOracleControls'),
        ('ui', 'js', 'test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js'),

    ],
    'app': [
        ('web50', 'tests', probe),
        ('managed-launcher', 'tests', 'test_web_alarm_colibri_bridge_transport test_web_alarm_launcher'),
        ('standard-wiring', 'tests', 'test_web_alarm_colibri_standard_wiring'),
        ('api-extra', 'tests', 'test_web_alarm_evm_unified test_web_alarm_standard_credential_env'),
    ],
    'providers': [
        ('profiles-constructor-diagnostics', 'tests', 'test_web_alarm_api_profiles test_web_alarm_api_constructor test_web_alarm_api_model_diagnostics'),
        ('external', 'tests', 'test_web_alarm_external_api test_web_alarm_model_cards test_web_alarm_ultra_connections test_independent_external_api.IndependentExternalApiTests'),
        ('auth', 'tests', 'test_web_alarm_standard_live test_web_alarm_live_bootstrap test_web_alarm_gigachat_multimodel test_web_alarm_gigachat_live_control'),
    ],
    'ordinary': [
        ('ordinary-http', 'tests', 'test_web_alarm_ultra_chat test_web_alarm_ordinary_application'),
    ],
    'd7': [
        ('d7-recovery', 'tests', 'test_readonly_recovery.ReadOnlyRecoveryTests test_d7_negative_controls.D7NegativeControls'),
    ],
    'boundary': [
        ('after-reply', 'tests', 'test_web_alarm_gigachat_transport.HTTPTransportTests.test_binding_change_after_http_reply_preserves_sent_on_reopen'),
        ('h33-http', 'tests', 'check_http.BrowserBoundary.test_policy_change_on_loopback'),
        ('web50-controls', 'tests', ' '.join('review_h76.CommitBoundary.test_' + name for name in (
            'not_started_skips_terminal', 'reserved_is_not_sent', 'synthetic_reply_received_before_binding_change', 'unrelated_refusal_keeps_identity'))),
    ],
    'turn': [
        ('turns','tests','test_web_alarm_ultra_chat_turn test_web_alarm_ultra_chat_turn_http test_web_alarm_ultra_chat_turn_service test_web_alarm_ultra_chat_turn_s4b'),
        ('stage5','tests','test_web_alarm_ultra_chat_s5 test_web_alarm_ultra_chat_s5_recovery'),
        ('core-bridge','tests','test_ordinary_chat_service test_web_alarm_ordinary_admission test_web_alarm_ordinary_core_bridge test_web_alarm_ordinary_test_activation'),
    ],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory():
    baseline = here.parent / 'ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/sources.json'
    files = sorted(json.loads(baseline.read_bytes())['files'])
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
        extra['test_web50_probe.py'] = previous / 'web50_probe.py'
    if label == 'gates':
        extra['test_cloudru_oracle_controls.py'] = original / 'repro_helpers/test_cloudru_oracle_controls.py'
    for name, path in extra.items():
        assert name not in src
        shutil.copyfile(path, root / name)
    if label == "boundary":
        # Reproduce WEB_50's exact additional checks only in this throwaway copy.
        evidence = previous / "evidence/web50"
        for name in ("review_h76.py", "check_http.py"):
            code = (evidence / "probes.md").read_text("utf8").split("## " + name, 1)[1]
            code = code.split("~~~python\n", 1)[1].split("~~~", 1)[0]
            assert not (root / name).exists()
            (root / name).write_text(code, encoding="utf8", newline="\n")
        name = "test_web_alarm_gigachat_transport.py"
        base = (root / name).read_text("utf8").splitlines(keepends=True)
        patch = (evidence / "h33_after_reply.patch").read_text("utf8").splitlines(keepends=True)[3:]
        before = [s[1:] for s in patch if s.startswith((" ", "-"))]
        after = [s[1:] for s in patch if s.startswith((" ", "+"))]
        assert len(before) == 6 and len(after) == 33 and base[249:255] == before
        base[249:255] = after
        (root / name).write_text("".join(base), encoding="utf8", newline="\n")
        src[name] = sha((root / name).read_bytes())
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
        if kind == 'edge':
            command = [sys.executable, '-B', '-X', 'utf8', str(here/'run_edge.py'), str(scratch), test]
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
