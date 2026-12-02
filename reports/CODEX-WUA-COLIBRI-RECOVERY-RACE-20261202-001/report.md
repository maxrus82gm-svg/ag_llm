# Colibri recovery race — author submission

TASK ID: `CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001`  
Date: 2026-12-02 (+05:00)  
Status: IMPLEMENTED / AUTHOR OFFLINE PASS / INDEPENDENT REVIEW PENDING / LIVE HOLD  
Assigned source according to the task card and WEB43 review: Studio main `abda2e1b6c20b7e4a33507a503b079c808bbc040`. Local Git/GitHub operations, including HEAD reads, were prohibited for this task and were not performed; this report hashes local raw file bytes rather than claiming a Git pin.

## Cause and change

WEB43 independently observed `H59_OVERLAP True FIRST_RESULT UNAVAILABLE PROBES 2` on Windows: an ordinary status read after the one-second interval incremented `_generation` while the first protected catalog read was still running. That second read invalidated the first successful result without any trust change. The original independent test is present in the locally supplied `.github/workflows/gpt-web43-h59-independent.yml`; its exact extracted Python body is preserved as `evidence/web43_original_probe.py`. The equivalent first-result oracle, with an additional one-flight assertion, is now a permanent method in `test_web_alarm_colibri_bridge_transport.py`.

For a local exact RED, the unmodified WEB43 probe was also run in a disposable `runtime/` tree with the prior H59 `colibri_binding.py` copied from its existing transfer snapshot (raw SHA256 `743f39db48d633ec62cf3a0f685dff33ee0f961446ff2acc07f63c35d7a2f49f`). It reproduced the same `H59_OVERLAP True FIRST_RESULT UNAVAILABLE PROBES 2`, exit 1. This is a raw local snapshot replay; no Git blob or current HEAD claim is inferred from it.

In `ManagedClient.reconcile()`, a unique in-flight token now coalesces ordinary and forced reads of the same durable trust. `_generation` changes only for explicit trust actions, not for each catalog poll. An overlapping caller returns the current bounded status promptly; it does not wait behind network I/O or enqueue a probe. A forced refresh starts a new probe immediately when no probe is running; while one is running it joins that flight. `finally` releases the flight after success, known Bridge fault, store error or unexpected exception, and only if the token still owns the slot. Explicit Connect/Disconnect/Delete invalidate older results; a late old result cannot clear a newer flight or republish after revocation.

Manual source review found a neighboring stale-launch window: Client could change `launch_identity` after `/models` but before the catalog was published. A new deterministic RED proved the old launch was incorrectly marked AVAILABLE. The candidate now rechecks protected Discovery outside the catalog and store locks before publication. This preserves current origin, Bridge ID, launch identity, ACL and token checks; the STANDARD send path still performs its own fresh exact-target check. A Client restart between discovery and the final check fails closed as UNAVAILABLE, then a later refresh restores the new launch.

The production edit is confined to `web_alarm/colibri_binding.py`. BindingStore, ModelRegistryView, transports, TurnService, API routes, UI, external model storage and launcher code are unchanged. No real generation, provider request, Client/Manager stop, user data edit or Git operation was performed.

## RED/GREEN and OFFLINE regression

Exact commands and runner environment: [commands.md](commands.md). SHA256 transfer inventory: [manifest.json](manifest.json). Python tests ran with isolated HOME/TEMP/APPDATA, removed provider/proxy environment variables, synthetic `httpx.MockTransport`, and an external socket/DNS audit guard. The negative control proved the guard itself rejects external DNS.

| Check | Author result | Evidence |
| --- | --- | --- |
| Initial reconstructed H59 overlap against unchanged production method | Expected RED: 1 FAIL, two probes instead of one; 0 network denials | [red_overlap.log](evidence/red_overlap.log) |
| Original WEB43 test against isolated local H59 source snapshot | Expected exact RED: `H59_OVERLAP True FIRST_RESULT UNAVAILABLE PROBES 2`, exit 1 | [red_web43_original_replay.log](evidence/red_web43_original_replay.log), [replay source receipt](evidence/h59_replay_prepare.log) |
| Original WEB43 test, extracted unchanged from local workflow, after fix | PASS: `H59_OVERLAP False FIRST_RESULT AVAILABLE PROBES 1` | [green_web43_original.log](evidence/green_web43_original.log), [original probe](evidence/web43_original_probe.py) |
| Launch identity changes during a blocked successful probe | Expected RED AVAILABLE instead of UNAVAILABLE, then GREEN after protected Discovery recheck | [red_launch_change.log](evidence/red_launch_change.log), [green_launch_change.log](evidence/green_launch_change.log) |
| Permanent overlap, repeated/forced reads, error recovery, Disconnect/Delete, explicit reconnect, launch change and catalog neighbors | 26 PASS, 0 network denials | [green_catalog_targeted.log](evidence/green_catalog_targeted.log) |
| Original H59 Python selector groups plus six permanent race cases | 115 PASS, 0 FAIL, 0 external network denials | [python_final_regression.log](evidence/python_final_regression.log) |
| EVM and Ultra Chat UI | 144 PASS, 0 FAIL | [ui_final_regression.log](evidence/ui_final_regression.log) |
| STANDARD/TEST launcher and isolated storage synthetic suite | 26 PASS, 0 external network denials; physical CMD launch NOT RUN | [launcher_offline_regression.log](evidence/launcher_offline_regression.log), [read-only entry receipt](evidence/launcher_readonly.json) |
| External DNS guard negative control | DENIED before DNS | [guard_negative_control.log](evidence/guard_negative_control.log) |

Counts overlap and are not additive. The permanent tests use controlled clocks and event barriers. The 1-of-10 DEGRADED address grant, BUSY, stale instance, 409, UNKNOWN without replay, per-chat grant revocation, external API settings and history regression remain in the repeated H59 selector groups. A fresh read may begin after the prior flight completes and the one-second interval has elapsed; there is never more than one normal probe for the current trust at a time.

## Scope, OPEN and next

PASS: bounded author OFFLINE implementation and final suite. PARTIAL/FAIL: no final addressed failure. NOT RUN: physical Windows Studio/Client startup in both orders, live Client/Manager, real inference, hosted CI on this candidate, independent WEB43 acceptance. The prior WEB43 verified H59 FAIL remains historical evidence and is not relabeled by this author result. LIVE / REAL / paid remain HOLD.

OPEN: WEB43 independent exact-source and Windows CI review; physical launcher/Client acceptance remains a separate gate. NEXT: owner publishes the prepared package, WEB43 repeats the original probe and required regressions on the published pin, then coordinates physical acceptance under its own authorization. DOC IMPACT: only №36.4 receives an author test-result delta. LOCAL-PLAN-01 was read locally with SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`; MVP1 remains IN_PROGRESS and the plan was not edited.

The required Block 1 finish/readback and resulting HISTORY ID are recorded in `evidence/finish_*.json` after package preparation. Independent review is not a condition of the slot handoff.
