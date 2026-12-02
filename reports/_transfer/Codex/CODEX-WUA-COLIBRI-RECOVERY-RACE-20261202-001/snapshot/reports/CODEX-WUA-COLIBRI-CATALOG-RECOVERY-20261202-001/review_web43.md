# WEB43 — H-CODEX-000059 independent review (02.12.2026)

**Verdict: VERIFIED FAIL / OPEN.** Author submission CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001 is not accepted. The original author evidence and manifest are unchanged.

## Provenance and evidence

- Source SHA: `abda2e1b6c20b7e4a33507a503b079c808bbc040` (main). CI workflow SHA: `fe01f0d4eb0f86648c882c7a9e0e07ac56f428d3` (GPT #732); workflow `.github/workflows/gpt-web43-h59-independent.yml`.
- Hosted Windows job [143647708446](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/46933234477/job/143647708446), [run 46933234477](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/46933234477), start 17:25:30Z, finish 17:27:46Z, overall failure. GitHub check-suite 126925695265. Initial list-by-SHA and list-by-branch endpoints omitted the run; direct commit check-runs exposed its details_url. Logs, job steps, exact SHA, and artifact listing independently read.
- Artifact [15635106230](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/46933234477/artifacts/15635106230), four logs, 12467 bytes; ZIP SHA256 **as reported by upload log** `93672d58cdd1b3ce21e86819ced1553695e769b0746c54d56891fe4b857236e1`. ZIP bytes not independently downloaded/rehashed in this review.
- Source/evidence package previously independently checked: 33/33 manifest hashes (23 payload + 10 source/test/registry), 10/10 source blobs; canonical report missing 14 relative log files which are preserved in transfer copy.
- LOCAL-PLAN-01 post-result read 02.12.2026, SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`, stage MVP1 IN_PROGRESS; no physical plan mutation or stage change.

## Test results

Setup/PIP check/import smoke PASS; Python 3.12.10, Node v22.23.5; Windows runner. Actual checkout attested exact main source SHA, colibri_binding.py blob `f42fb2998befa2ff15d89b6b0e63f9b571a41222`. Test-only dependency installation separate from runtime guard.

| Case | Expected | Observed | Verdict |
| --- | --- | --- | --- |
| H59 Python author regression replay, exact selectors in workflow | 109 PASS | 109 PASS, 67.504 s, OFFLINE_NETWORK_DENIALS=0 | VERIFIED PASS bounded |
| EVM + Ultra Chat deterministic Node tests | 144 PASS | 144 PASS; fail/skip/cancel 0 | VERIFIED PASS bounded |
| _web43_h59_probe.IndependentRecovery.test_slow_success_not_discarded_by_overlapping_status | Successful catalog read publishes AVAILABLE absent trust change | H59_OVERLAP True FIRST_RESULT UNAVAILABLE PROBES 2; 1 test, 0.106 s, 1 failure, exit 1, OFFLINE_NETWORK_DENIALS=0 | VERIFIED FAIL |

The independent test code is embedded in the pinned workflow, generated into the disposable checkout only. It uses a synthetic Bridge fixture with httpx.MockTransport, fresh manager over saved trusted binding, fake monotonic clock advancing 1.1 s, two threads and event barriers. First read completes while second is held. Assertion at generated file line 48 expected AVAILABLE and got UNAVAILABLE. Guard counters are from the Python audit hook; not an OS-level network trace. No dedicated guard negative control was executed in this run. No physical GUI, user HOME, live Client/Manager, paid provider, or real inference was tested.

## Causal source review

`web_alarm/colibri_binding.py`, ManagedClient.reconcile, source lines approximately 157–207: the 1 s throttle sets _next_probe and increments _generation **before** the out-of-lock catalog I/O. A concurrent ordinary poll after 1 s also increments generation. The first successful result is rejected by the later generation check even if current stable binding and consent remain identical. Two overlapping probes and lost first publication are reproduced. Sustained starvation under repeated polling is a plausible consequence, not independently established by this one test; eventual recovery after the second probe was not asserted because first assertion failed.

## NEXT / proposed remedy (not assigned or implemented)

- Separate trust invalidation (disconnect/delete/rebind) from ordinary refresh sequencing. Bounded single-flight per current trusted binding/epoch; do not hold catalog/store lock across network I/O; no stale publication after revocation or changed launch.
- Preserve forced refresh semantics, address-specific DEGRADED admission, stable model identity, grants, ACL/token, external API independence, history and BUSY/409/UNKNOWN no retry.
- Retain the reproduced RED as a normal reusable regression test. Add late disconnect/delete, rebind, failure then retry, concurrent ordinary/forced refresh, no unbounded wait, and guard negative controls; verify exact source with 109 + 144 original regressions and new cases. Do not weaken the existing oracle or security gates.
- Physical Studio/Client startup in both orders, F5, reconnect and history: NOT RUN. LIVE / REAL / paid HOLD. H59 and related gates remain OPEN. No executor assignment, no closeout, no modification of author package, no merge.
