# WEB41 recovery of interrupted Codex task — PARTIAL / OFFLINE candidate

TASK ID: CODEX-WUA-UNIFIED-API-CHAT-20261201-001
Date: 2026-12-01.
Author: Codex (isolated candidate implementation and author test runs). Recovery, exact source transfer, evidence inventory and hosted CI preparation: WEB41 with explicit owner GO after Codex quota exhaustion. This report is coordinator-authored, not a fabricated executor finish or independent acceptance.

## Source and state
Base: owner merge of #716, main c78705a18ff47e7c032c35f2f491f6f903a12c15. GPT #716 40dc6e71078388d8d45eb90416ce319fea60c072 is an ancestor of main. No assistant merge/rebase/force/reset. Owner GUI observed saved credential in #716; no real catalog or chat verified by WEB41.
The local candidate and baseline were found under _ultra_agent_test/CODEX_UNIFIED_API_CHAT_20261201. Main worktree had no tracked source modifications, only owner-assigned Codex card, AI_Info.pur and task-local report directory. Codex stopped after tests, before report/manifest/patch/finish. Local slot check OK: B1 TASK this exact ID; B1.1 H-CODEX-000055 unchanged. No new HISTORY ID assigned, no slot rotation or claim of SUBMITTED/VERIFIED. Local work preserved. LOCAL-PLAN-01 reread: SHA256 5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948, WUA MVP1 IN_PROGRESS / Colibri SUBMITTED, no plan change.
Source_manifest.json records 14 changed/new files: local baseline normalized Git SHA checked against exact main for each of the 13 existing files; 14 candidate Git blobs reproduced from local diff and checked against candidate Git SHA, raw local SHA256 retained. All 25 existing evidence files copied byte-for-byte, with Git SHA and raw SHA256. Unchanged dependencies not comprehensively attested. No source modifications by WEB41 in this recovered candidate. No local production files or credentials read or changed. No actual provider requests.

## Implemented by Codex
- Distinct Add vs Edit UI. Add opens empty with hints; explicit Cloud.ru template; existing profile remains editable without key re-entry. Disable/enable preserves DPAPI file. Cloud.ru card has settings, catalog check, external window. Single fixed profile and approved endpoint/model only; not a generic multi-provider editor.
- Cloud.ru adapter is **synthetic only**. CloudRuFixture requires synthetic key and isolated application factory/TEMP; no real HTTP sender or paid authority. Fixed GET /models and POST /chat/completions wire; SSE parsing, exact body accounting via common ordinary adapter/Turn/RAW/Run Store, model mismatch and redirect refused, truncated/cancelled stream UNKNOWN with no resend. Collected response published after terminal event; not incremental browser streaming. Real standard server refuses catalog check and generation without separate authorization; no live provider call possible via this code. Do not equate synthetic catalog with real account availability.
- Preserve Colibri and existing GigaChat routes; S1/S2 updated exact reviewed AST pins. No change to Client contract or occupancy/grant problem. New actual cloud transport requires a separate server-owned approval and bounded real budget/ledger route, fixed destination and no fallback/redirect/retry. Do not reuse synthetic policy as paid authority.
- User-facing goal remains incomplete: actual Cloud.ru catalog, first real answer, real connection status and full common chat UX, physical GUI and local M1-11. No actual live GO.

## Saved author evidence (not independent tests)
Windows Python 3.12.10:
| Suite | Count | Result |
| --- | ---: | --- |
| cloud-smoke | 3 | PASS |
| cloud-final (5 CloudRuApplicationTests + 11 ExternalApiTests) | 16 | PASS |
| Colibri & connections | 81 | PASS |
| D7/D8 | 13 | PASS |
| DPAPI earlier | 10 | PASS |
| STANDARD application and per-chat | 23 | PASS |
| S1 initial | 16 | 1 FAIL (OrdinaryCoreAdapter AST drift) |
| S1 final STATIC | 16 | PASS |
| S2 FULL | 73 | PASS, no isolation violations |
| safety negatives | 5 | PASS |
| JS | 217 | PASS |
Counts overlap, never sum as distinct tests. All final exit logs zero; initial S1 exit 1 preserved. Author OFFLINE runner strips provider/proxy env, isolates HOME/TEMP and denies external sockets/DNS; saved unittest outputs report OFFLINE_NETWORK_DENIALS=0. Exact complete dependency identity and actual test commands not fully recorded by interrupted executor. No independent execution yet. WEB41 inspected source deltas and log results; not independent runtime acceptance.
Hosted CI: keep existing S1/S2, D7/D8, binding, external API, JS gates, include Cloud.ru source paths as triggers. Run existing HTTP/ordinary suite under existing guarded OFFLINE runner to exercise new cloud tests with network denial, without duplicating tests. CI exact candidate pending at publication. No source/test gate weakened.

## NEXT
Recover candidate as an atomic GPT publication only, not a closeout. Owner decides merge after exact-SHA CI. Preserve active task and previous history; coordinate proper finish with owner when complete. Implement actual Cloud.ru authenticated network adapter under a distinct bounded real approval; separate explicit owner GO for real catalog and exactly authorized paid turn. Then verify physical UI and actual response. Keep H53 reconnect, H55 generation-selection parity and /ui/colibri issues OPEN. LIVE HOLD.
