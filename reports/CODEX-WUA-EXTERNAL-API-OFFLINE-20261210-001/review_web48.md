# WEB48 — H70: независимая сверка External API и hosted CI

Дата: 10.12.2026. TASK CODEX-WUA-EXTERNAL-API-OFFLINE-20261210-001, H-CODEX-000070. Авторский PARTIAL сохранён; [record на main](https://github.com/maxrus82gm-svg/ag_llm/blob/0f4b461492c8f03399ee9b3994badc0a049a185f/reports/CODEX-WUA-EXTERNAL-API-OFFLINE-20261210-001/task_record.json). Проверенный candidate GPT #770 `6dc6dd541247b094cfe336659246c56e373cf9e1`, предок #769 `760fc1ecbe4d3e7c9eab8afc69b7d4f0f8d304d7`. Main `0f4b461492c8f03399ee9b3994badc0a049a185f` принял #769, не #770.

## Вердикт
External API — scoped VERIFIED PASS; полный OFFLINE-цикл — FAIL на отдельном STANDARD legacy history order. Product/REAL/GUI, full S1 private RAW — NOT RUN. Merge HOLD. Никаких изменений production-кода: только два теста, blobs `3cab09470e82b85ffd8eb37451730e127f20518f`, `aa6210335c7f48d5fc68242e67fdd767389578af`. На HOME сверены 455/455 источников, 49/49 файлов пакета, candidate round-trip LF; после независимых прогонов 455/455 источников неизменны. Старый oracle ошибочно смешивал EVM enabled и допуск конкретного Turn; сохранены metadata no transport, отключение, N06, TEST refusal, добавлены разрешённый synthetic STANDARD, auth, budget denial, rotation/idempotency. CATALOG_NO_POST — synthetic observation control, не реальная несанкционированная отправка.

| Независимый HOME suite | Результат | SHA256 журнала |
| --- | --- | --- |
| RED original | 82/83, 1 expected FAIL | 936ac558bb72f64684dd44c5f9e69fec25ed78dd111719250548e27455d3e7a9 |
| GREEN External API | 87/87 | 45f7181faf2b811357e9b96af1e2c17abfe4c20cbee2bafb33d5dbed63259964 |
| Negative controls | 10/10 | ed1890564d27b0fd675d2edc40757d6207da257177ee23f6f05b21eb76db5092 |
| D7/HTTP | 51/51 | b976c4d7b1392386ed14a8c03827b8b20ed661eb8b0578ba7396adc10ca2ee92 |
| D7 focused + controls | 17/17 (overlap with HTTP) | 3fd12daefbca5bf223e772278939d2f1bc9ff863440fcb6d3001126d020d1b0f |

HOME guard network denials 0 in all five. Local independent review JSON SHA256 `5ebaa8218d3c5634bf6ef5973de134e6d21d47b8908846c749b4aaa868c15b78`; raw local logs retained, not republished here.

## Hosted Windows exact #770
- [Main WUA 666](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/48585723364), job 149291468652 SUCCESS: S1 STATIC 18/18, S2 FULL 73/73, D8 1/1, negative 7/7, Ordinary HTTP 51/51, D7 focused 13/13 (4 additional within HTTP), managed/launcher 61/61, External API 87/87, JS 228/228; OFFLINE_NETWORK_DENIALS=0 in HTTP and External API. No private RAW S1 claim.
- [STANDARD](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/48585730350), job 149291497505 FAILURE: setup, checkout, Python 3.12.10, httpx 0.28.1, pywin32 312, pip check/imports and source preflight PASS. 138 tests in 73.530s, 137 PASS, 1 FAIL. STANDARD JS skipped; not a failure of JS itself.
- [Smoke](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/48585723029) SUCCESS: 4 executed jobs PASS, full focused+full job SKIPPED (not full regression).

## New confirmed failure (2026-12-10T15:54:52Z)
`test_web_alarm_ordinary_application.ApplicationTests.test_standard_legacy_history_without_test_turn_is_readable_and_unchanged`, line 496. Expected text order: old question → old answer → RUN STATUS: FAILED / Legacy failure. Actual: old question → RUN STATUS: FAILED / Legacy failure → old answer. Same selector passed in main guarded CI and independent HOME suite. Root cause UNKNOWN; timestamp tie/order key is a hypothesis, not proved. Setup evidence rules out the known missing pywin32 class of errors, not all environmental factors. Compare STANDARD vs guarded runner; inspect producer timestamps/precision, UUID/filename and enumeration/sort keys, legacy RAW metadata, pagination and repeat read, same-second/concurrent writes; preserve original RED and source. No random rerun to mask failure.

NEXT: FOLLOWUP-WUA-LEGACY-HISTORY-ORDER-001; proposed ASTRA-WUA-LEGACY-HISTORY-ORDER-20261210-001, Astra via Codex slot, ANALYSIS ONLY, no source edits, owner assign. Exact source closure 455/455 prepared on HOME ignored reports/_local/ASTRA-HIST-ORDER/src; input_manifest SHA256 `ced0710bdfdefd3132356a983421aa367a179bcf107bb95b98766895d7d2bcff`. No Git/GitHub to executor; no live/raw user data, paid/provider calls, production changes or new temporary blocks. After research separately authorized repair and independent full CI; owner merge then canonical task record/index and final test registry closeout.

PLAN_READ HOME 21:08+05 SHA256 bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0; both MVP1 IN_PROGRESS. BLOCK-READ #770 / blob e1e605030e52d30ea808e48356fa2f074d6a2d6f / LEGACY-LIVE-01 REMOVE PENDING; LEGACY-CAPACITY-01 REMOVE PENDING; LEGACY-H62-DIALOG-01 REVIEW/REMOVE PENDING; LEGACY-WAPI-01 REVIEW OPEN. No new artificial limits.

Document reconciliation records facts (not successful full closeout). H70 canonical record already exists on main; do not duplicate/alter it on divergent GPT to avoid add/add. №001/36.4 final update after owner acceptance. Prior unchanged operative docs at [#770](https://github.com/maxrus82gm-svg/ag_llm/tree/6dc6dd541247b094cfe336659246c56e373cf9e1/Документация); all prior facts remain addressable. No slot/production change, no merge. Full history validator not run; prior registry/EOL OPEN retained.
