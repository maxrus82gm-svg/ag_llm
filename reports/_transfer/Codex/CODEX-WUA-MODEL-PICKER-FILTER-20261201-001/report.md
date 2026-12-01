# Model picker filtering — author submission

TASK ID: `CODEX-WUA-MODEL-PICKER-FILTER-20261201-001`  
Date: 2026-12-01 (+05:00)  
Status: IMPLEMENTED / AUTHOR OFFLINE PASS / INDEPENDENT REVIEW PENDING / LIVE HOLD  
Assigned source version: Studio №726 `a9ad86e1492cbe227cc66dda9cf746c5beed18a8` (from the task card).

## Change

The legacy chat picker in `web_alarm/ui.py` now omits connection records with the existing EVM status `DISABLED`. It retains `REGISTERED` models that are temporarily unavailable or lack execution approval, including the configured Cloud.ru model whose registry spec has `enabled=False`; those entries stay visible and nonselectable. The predicate does not use `registry_enabled` or `selectable`, because they describe different restrictions.

When every entry is disabled, that picker explains that no enabled models remain. The existing STANDARD picker already receives a server-filtered capability list. It now shows a visible empty state if that list becomes empty while the menu is open, and the composer explains the empty list for a new chat. A saved reference to a disabled model remains visible as a historical choice, with send blocked. Reenabling refreshes the same item once. No model selection, EVM card, settings, credential, history, registry, server permission or transport logic was changed.

## RED/GREEN and regression evidence

Exact commands: [commands.md](commands.md). Raw-byte SHA256 values and the sanitized transfer inventory: [manifest.json](manifest.json). The Node UI harness runs the shipped page script with deterministic fixtures, no network or data writes. Python uses the existing guarded OFFLINE runner in an isolated HOME/TEMP/APPDATA, with external socket/DNS attempts denied.

| Check | Result | Evidence |
| --- | --- | --- |
| Initial EVM picker expectations against unchanged UI | 2 expected FAIL: disabled `Gamma` and the disabled saved `Alpha` remain in the menu | [red_ui.log](evidence/red_ui.log) |
| STANDARD empty menu against unchanged empty-state code | 1 expected FAIL: no empty-state element after capability refresh | [red_standard_empty.log](evidence/red_standard_empty.log) |
| EVM picker after status filter | 58 PASS | [green_evm_ui.log](evidence/green_evm_ui.log) |
| STANDARD empty state after fix | 1 PASS | [green_standard_empty.log](evidence/green_standard_empty.log) |
| Final EVM + Ultra Chat UI regression | 143 PASS, 0 FAIL | [green_ui_combined.log](evidence/green_ui_combined.log) |
| Final addressed Python regression | 104 PASS; zero external network denials | [green_python.log](evidence/green_python.log) |

The UI tests cover disabling and reenabling without duplicates, `REGISTERED` but unselectable Cloud.ru, page recreation/F5, reopen, all-disabled empty state, a saved disabled choice, no preference POST from hidden choices, and STANDARD local/API grouping. The Python suite covers EVM model state, Cloud.ru settings/DPAPI, local Bridge catalog, saved references, server selection/send refusal and Turn handoff. Counts overlap; do not sum them as distinct tests.

## Scope, OPEN and next

Production change is confined to `web_alarm/ui.py`; only the existing `test_web_alarm_evm_ui.js` and `test_web_alarm_ultra_chat_ui.js` were extended. The accumulating test registry №36.4 is updated. B1, E1, Bridge v1.0.0, model registry architecture and safety mechanisms are untouched. No real API request, paid generation, physical browser or GitHub publication was performed.

Read-only launcher check found exactly one `Start_WebAlarm.bat`, but the local file is 0 bytes ([receipt](evidence/launcher_readonly.json)). This is outside the task's narrow scope; launcher execution and STANDARD startup verification were not attempted. The initial local `git status` and `git rev-parse HEAD` reads occurred before the task card's Git prohibition was seen; there were no Git writes, remote operations or further Git commands.

OPEN: independent WEB42 review, hosted Windows CI, physical GUI acceptance and the launcher finding. LIVE remains HOLD. NEXT: WEB42 checks this exact source and evidence; the owner handles publication and any separately scoped launcher follow-up.

DOC IMPACT: only №36.4 test registry delta. The shared integration plan was read through LOCAL-PLAN-01 (SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`) and not changed.
