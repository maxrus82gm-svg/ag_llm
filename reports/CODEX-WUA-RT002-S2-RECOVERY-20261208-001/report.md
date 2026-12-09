# CODEX-WUA-RT002-S2-RECOVERY-20261208-001
**PARTIAL / AUTHOR TESTED — S1 STATIC 18/18, S2 FULL 73/73, negative gates 7/7, D8 1/1 PASS; downstream OPEN.**
Date: 2026-12-08T23:25:46.510264+05:00. ChatGPT WEB47 as Codex, OWNER GO. Baseline main #762 d5491aadd157348570ab0c63d39cad819b1e3a0a; predecessor H-CODEX-000067. LOCAL ONLY / NOT SYNCED; independent hosted CI of candidate NOT RUN.

BLOCK-READ: HEAD d5491aadd157348570ab0c63d39cad819b1e3a0a; blob e1e605030e52d30ea808e48356fa2f074d6a2d6f; LEGACY-LIVE-01 REMOVE PENDING; LEGACY-CAPACITY-01 REMOVE PENDING; LEGACY-H62-DIALOG-01 REVIEW / REMOVE PENDING; LEGACY-WAPI-01 REVIEW OPEN. Re-read before closeout. No new runtime restriction.
PLAN_READ: HOME 2026-12-08T23:25:26.2410906+05:00, SHA256 bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0; MVP1 IN_PROGRESS both sides, no plan change.

## RED / GREEN and reuse
Hosted #760 run 48114943344 job 147649701038: S1 STATIC 18 PASS, S2 72/73, later stages skipped. STANDARD run 48114943287 134 Python + 151 JS PASS. Exact local baseline #762 source closure verified 455/455 against H67; S2 RED 72/73, negative gates RED 3/5 (HTTPX duplicate basename and policy precondition), no S2 isolation violations. pip check + dependency imports PASS; Python 3.12.10 / httpx .28.1 / jsonschema 4.26.0 / mcp 2.2.0 / pywin32 312. Hosted jsonschema pin 4.23.0 is a different environment, not independent proof. Used existing S1/S2 runners, existing S2 graph analyzer and capsule, existing S1 exact HTTPX inventory, existing offline_runner; no duplicate runtime core or analyzer. GitHub-first source review; HOME was needed for Python AST/history computation, isolated author candidate tests before single atomic handoff, and the mandatory finish/LOCAL-PLAN gate. No new GitHub workflow.

## Exact reviewed changes
Five stale effective AST pins: prior ordinary_provider/ordinary_chat_bridge/turn_service pinned to #717; ultra_chat prior 0146d94; standard_live prior b7fb60c. Full source diff files retained. ordinary_provider: H62 trusted Colibri admission remains tied to binding, generation, exact target/instance; Cloud.ru readiness, credential pin, registered root, replay identity, explicit model selection; ledger init/recover and existing admission remain. No new direct budget policy import. ordinary_chat_bridge: actual wire hash, model validation, profile revision, REAL mode; frozen request excludes credentials, same existing Turn guard. turn_service: precise Cloud.ru workspace and provider mode, identity/terminal, reserve/SENT/recheck/terminal unchanged except provider error classification; no additional ledger writer. ultra_chat: bounded usage projection/read-session, provenance and telemetry, no new ledger operation. standard_live: configurable personal root, canonical path/reparse checks, explicit enrollment as before. Prior source hashes and exact current reviewed module AST:
- web_alarm.ordinary_provider: cb8d7ad67cf2056eb6ef9d6f09244d1a01a9378c8b288e33be2e253ee4f9ff1d -> 1d073733b0ee0f73d0d7afcd3af23a64c6bdef1053950bdb85491e903430071e; prior source c84eeeb6a9be6d5aecda7bd9e72973b96a0862d2; current blob 634bcf99f17bdbf51e4d4a81de990a06a4eb4df1.
- web_alarm.ordinary_chat_bridge: 207ee052a58b1103497004748f8a04861909dbb8a5cabc7bf4fdc4075baba533 -> 70fcc9e451281763edfbbb91f3b630d277c458cd21e35631305c7c0b2b82f3e3; prior source c84eeeb6a9be6d5aecda7bd9e72973b96a0862d2; current blob 3ed38b24e5ecedd83020179ac56c5b4514dbf236.
- web_alarm.turn_service: c97c0e4a447d1501d6d4561a9ab37ff3baaacffedb616940d1c48e31720361c8 -> 4dd412b5bdb80a870b1f26f075d73323ec0de86d75c33272cfc188dada350f96; prior source c84eeeb6a9be6d5aecda7bd9e72973b96a0862d2; current blob 31667ee1c67c239be72a9c4fe38b7dfcfeea2d3b.
- web_alarm.ultra_chat: 88cceba33c74d51e4914a1d8b2971f2b13cf0b553e8bd1af01d2ce1620f4478c -> 2697e9ac36010cb3a075606620f046f1673bba43d6081d7cf06cd25d217b73e2; prior source 0146d94ca219043af7a1b94ae2c6794b2f53f545; current blob 18cc49f434da436978a8f29c1cbdde5b94706631.
- web_alarm.standard_live: 447274d81ef9ca8644fe9170a733a40d230408595ca9ee6a147c42e777cd3cfd -> 7b51890a1c81b1261b08f43133313f191059f22591c0f8afc5d3695fb73d8b7c; prior source b7fb60c71f4454ad15d082dea80be2246bab9ea5; current blob 1466b87bdd3bb17aa042d0e8b59a869108c8852b.
- web_alarm.cloudru_transport: NEW -> 7a5f5e4c76b90968cfec170f0c2fb59d7ddd75b4a17dc85a4cb3cedd6e866042; prior source new exact ingress; current blob a481b99fc282e10bcea687e267c8c4a0645071f6.
- web_alarm.chat_sidebar: NEW -> 3682365fffeadc749242ec503350476f40ccb6dc6f726b73585ed1ee30306380; prior source new exact ingress; current blob 4f8f5f7659991897a999e293ea154664ea7ff3e5.

New chat_sidebar._is_personal imports only MARKER_NAME for bounded registered identity marker read; no budget operation. CloudRuTransport.check_workspace imports only BudgetLedger and LedgerDenied, verifies registry/root/workspace identity and calls existing recover (locked validation, not reserve/initialize/repair); not a claim that lock creation is read-only. Completion path keeps exact wire guard.authorize, key recheck, physical guard.check, cancellation and bounded fixed POST; TLS and route census retained. Both new gates use exact whole-module AST plus explicit member restrictions, ledger-only edge; direct policy import fails even after simulated bad repin. All other roots, graph, capsule SHA, dynamic-loader/unknown-import checks unchanged. Existing policy_gates JSON holds effective pins; removed obsolete later overriding block. No automatic repin.
31 original paths, five stale pins = 36 issues. Same complete source graph; final zero issues. First reviewed boundary per original path:
- web_alarm.turn_service -> ultra_budget_policy: 16 paths.
- web_alarm.ultra_chat -> ultra_budget_ledger: 4 paths.
- web_alarm.ordinary_provider -> ultra_budget_ledger: 7 paths.
- web_alarm.chat_sidebar -> ultra_budget_ledger: 1 paths.
- web_alarm.cloudru_transport -> ultra_budget_ledger: 1 paths.
- web_alarm.ordinary_chat_bridge -> ultra_budget_policy: 1 paths.
- web_alarm.standard_live -> ultra_budget_ledger: 1 paths.
Full list and graph in evidence/path_classification.json. Negative controls test direct/transitive unauthorized imports, unknown dynamic loader, both changed gates and extra ledger member even if falsely repinned; existing five tests retained, two new separate tests. Exact S1 relative-path HTTPX census reused, extra aliases/duplicate basename detected. All 455 source/dependency bytes verified in each of 9 isolated source copies after testing.

## Author test results
| Test | Run | PASS | FAIL | ERROR | SKIP | Exit |
|---|---:|---:|---:|---:|---:|---:|
| s1-green | 18 | 18 | 0 | 0 | 0 | 0 |
| s2-green | 73 | 73 | 0 | 0 | 0 | 0 |
| gates-green | 7 | 7 | 0 | 0 | 0 | 0 |
| d8 | 1 | 1 | 0 | 0 | 0 | 0 |
| ordinary-http | 47 | 46 | 1 | 0 | 0 | 1 |
| d7 | 13 | 11 | 2 | 0 | 0 | 1 |
| managed-launcher | 61 | 61 | 0 | 0 | 0 | 0 |
| external-api | 83 | 82 | 1 | 0 | 0 | 1 |
| browser-js | 228 | 228 | 0 | 0 | 0 | 0 |

S1 and S2 report zero guard violations. All offline_runner groups report zero external network denials; this is not an OS-wide isolation proof. JS deterministic isolated environment. Source files, production launcher CMDs, CI and all old tests except 3 authorized test/reconciliation files unchanged. STANDARD and TEST static/launcher regression 61/61 (combined with managed transport); no physical CMD or user storage launch, GUI/REAL/paid NOT RUN. S1 FULL private RAW and S2 optional provenance NOT RUN. No live storage/keys/history/Studio/Manager restart or real requests.

## Residual issues / DOC IMPACT / NEXT
- D7 capability GET creates storage/locks in synthetic fixture; test_capability_creates_no_store_lock FAIL and N01 baseline precondition FAIL; ordinary HTTP test_d7_every_get_leaves_storage_and_workspaces_unchanged FAIL. Same H67 pattern; actual root cause not yet established. Separate D7 repair with exact storage/lock before-after and negative oracle; no production changes in H68.
- External API: test_s2_policy_boundary now PASS (H67 FAIL). test_indication_write_requires_local_origin_and_write_capability no error in this isolated rerun (previous H67 ERROR preserved; no root cause claim). test_cloud_connection_confers_no_generation still FAIL, historical fixture/no-generation oracle must be reconciled with H66 OWNER-authorized REAL Cloud.ru design; not weakened in this task. H66 REAL identity/terminal/history/usage/deployment/GUI/reasoning remain OPEN.
- Source finding, separate authorized runtime scope: ordinary_chat_bridge.py admission_snapshot constructs offline_policy for Cloud.ru REAL and changes only revision_label. Synthetic 8192/8320/one-attempt caps remain in source; assess whether production constraints are intended/configured, do not blindly remove or legitimise them. Runtime trigger and impact on owner workloads NOT RUN, no new restriction introduced.
- H67 original report and negative evidence preserved. Registry delta for #36.4/#36.5: update S2 blob+dependency pins, 73/73, S1 18/18, negatives 5 original+2 new, D8 1/1; downstream remaining failures above, separate review, next hosted exact-SHA CI required. #05/06/34/40 and #08 entry reminder for coordinator after publication; not modified in author write-scope. #34.1 unchanged.
- Author outcome PARTIAL because downstream failed; bounded test repair author PASS, no independent verdict. No release/merge authorization. Candidate not yet published; owner publishes, WEB uses GitHub Actions via GPT fast-forward per #22; independent review separate.
