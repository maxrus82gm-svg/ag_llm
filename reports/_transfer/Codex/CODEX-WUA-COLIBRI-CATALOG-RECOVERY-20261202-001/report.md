# Colibri catalog recovery — author submission

TASK ID: `CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001`  
Date: 2026-12-02 (+05:00)  
Status: IMPLEMENTED / AUTHOR OFFLINE PASS / INDEPENDENT REVIEW PENDING / LIVE HOLD  
Assigned source: Studio main №728, `3e2976f2b8e7a08f2b4d5f02203cb45784daba8d`. The owner separately authorized only local read-only `git status --short --untracked-files=normal`, `git rev-parse HEAD`, and `git branch --show-current`; these established the exact base and no source changes before work. No Git write, merge, or publication was performed.

## Result

The existing `ModelRegistryView` is the single catalog for EVM and ordinary chat. Local cards stay in chat capability when STANDARD execution is unavailable, with `UNAVAILABLE` and technical status; EVM keeps user enabled separate from technical readiness. A user's disabled model stays out of active selectors. External model composition and saved model references remain independent of Bridge status.

The existing `BindingStore` now saves stable trust (`profile`, `bridge_id`, `auto_connect`) as schema 2. Schema 1 reads validate and migrate the old launch pin out of authority. The live origin and launch identity come only from current protected Discovery. `ManagedClient` restores on normal catalog/status reads, checks protected Discovery/ACL/token/Bridge ID via the existing read transport, retries at most once per second, preserves known cards as unavailable during a temporary outage, and rejects late results after a disconnect or binding change. A Studio restart and a Client restart on a different port and launch identity restore the catalog without a second Connect. No catalog read grants generation.

`StandardColibriTransport` admits a globally `DEGRADED` Client only when `chat` permission is present, then checks the exact READY target, Manager, slot, instance, current catalog and permission immediately before its one physical POST. Existing BUSY, 409, UNKNOWN, stale instance and no-replay behavior remains in the same transport and TurnService. The synthetic 1-of-10 case produced exactly one POST to the READY target; nine NOT_READY targets were visible but unselectable.

Disconnect requires the literal server confirmation, retains the profile and Bridge ID with `auto_connect=false`, clears runtime transport and all unspent per-chat grants, and blocks automatic reconnection. Connect is the new explicit consent. Delete has a separate literal confirmation and removes only binding settings. Both UI confirmations cancel by default. Existing chat messages, model cards, EVM settings and usage/history storage are not deleted.

## RED/GREEN and regression

Exact commands: [commands.md](commands.md). Raw-byte SHA256 and transfer inventory: [manifest.json](manifest.json). The Python runner isolates HOME/TEMP/APPDATA, removes provider/proxy variables and rejects external socket/DNS attempts. Generation uses synthetic Bridge and HTTP fixtures only.

| Check | Author result | Evidence |
| --- | --- | --- |
| New launch restore and DEGRADED addressability before fix | Expected RED: 1 FAIL, 1 ERROR; 0 external network denials | [red_recovery.log](evidence/red_recovery.log) |
| New launch/DEGRADED after fix | 2 PASS, 0 denials | [green_recovery_targeted.log](evidence/green_recovery_targeted.log) |
| Late result after Disconnect and temporary outage recovery | 2 PASS; one-test final gray-state/automatic recovery PASS | [recovery_race.log](evidence/recovery_race.log), [temporary_recovery_final.log](evidence/temporary_recovery_final.log) |
| DEGRADED with 1 READY Manager of 10, one authorized POST, history retained, stale grant revoked | PASS | [degraded_one_of_ten.log](evidence/degraded_one_of_ten.log), [python_final_regression.log](evidence/python_final_regression.log) |
| Full affected Python regression, including external API, Cloud.ru, EVM cards, H57/H58 neighbors, STANDARD | 109 PASS, 0 FAIL, 0 external network denials | [python_final_regression.log](evidence/python_final_regression.log) |
| EVM and Ultra Chat UI selectors and confirmation cancellation | 144 PASS, 0 FAIL | [ui_final_regression.log](evidence/ui_final_regression.log) |

Counts overlap and are not additive. An intermediate 47-test run failed because the new test expected a fresh process to display cached targets before its first catalog read. The fixture was corrected to load the catalog first; the one-test result and final full suite supersede that diagnostic log. Earlier integration regressions during implementation are retained in `evidence/`, not presented as final passes.

## Scope and remaining work

Changed existing modules: `web_alarm/colibri_binding.py`, `web_alarm/colibri_bridge_transport.py`, `web_alarm/ultra_connections.py`, `web_alarm/ordinary_provider.py`, `web_alarm/server.py`, `web_alarm/ui.py`; extended existing Python and Node tests and test registry №36.4. No duplicate registry/component or local_LLM/Bridge v1 modification. The standard launchers, external API constructor E1, preset clients, GPU/CPU statistics and long request recovery were outside this task.

PASS: bounded author OFFLINE implementation and regression above. PARTIAL/FAIL: none on the final addressed suite. NOT RUN: physical Windows Studio/Client startup in both orders, real local inference, hosted CI and independent WEB42 acceptance. OPEN: independent exact-source review and physical UI/launcher acceptance; Client producer #187 should be checked jointly. NEXT: WEB42 checks this package and runs Windows CI, then the owner performs publication/merge and separately assigns E1. LIVE / REAL / paid remain HOLD.

DOC IMPACT: only №36.4 was updated as an author result. The shared LOCAL-PLAN-01 was read (SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`) and not changed. The required Block 1 finish/readback is recorded in `evidence/finish_*.json` after package preparation; independent acceptance is separate.
