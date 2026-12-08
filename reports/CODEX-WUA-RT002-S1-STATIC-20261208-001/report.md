# CODEX-WUA-RT002-S1-STATIC-20261208-001
**PARTIAL / AUTHOR TESTED — S1 STATIC 18/18 PASS; S2/D7 and additional regressions OPEN.**
Дата: 2026-12-08T20:56:40.493524+05:00. ChatGPT WEB47 в роли Codex (OWNER GO). База main #759 3ece02c6261a139871752b557c4dccff86b8f44d. RT-GATE / WUA. Независимый verifier/CI NOT RUN. LOCAL ONLY / NOT SYNCED.

BLOCK-READ: HEAD 3ece02c6261a139871752b557c4dccff86b8f44d; blob e1e605030e52d30ea808e48356fa2f074d6a2d6f; LEGACY-LIVE-01 REMOVE PENDING; LEGACY-CAPACITY-01 REMOVE PENDING; LEGACY-H62-DIALOG-01 REVIEW / REMOVE PENDING; LEGACY-WAPI-01 REVIEW OPEN. Новых ограничений нет.
PLAN_READ: HOME 08.12.2026 20:38:51 и 20:50:54 +05; SHA256 bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0; MVP1 обоих направлений IN_PROGRESS; no impact.

## RED → GREEN / scope
Hosted 48081441838/job147530273573: 13/16, 3 FAIL. Windows isolated baseline точно воспроизвёл 13 PASS, 3 FAIL, 0 guard violations. Первый кандидат 17/18 (ошибка автора: basename server.py collision); оригиналы сохранены. После исправления 18/18, финальная версия с exact relative-path HTTPX census 18/18, 16 исходных +2 новых теста. Full manifest collection проверен без private RAW; исторический полный S1 NOT RUN.
Изменены только test_rt002_s1_routes.py и rt002_multimodel_reconciliation.json. #729 a034316f изменил launcher help prog, старый AST pin соответствовал #676 1457ba43; #746 af7550c5 изменил guarded OrdinaryCoreAdapter, старый pin соответствовал #717 c84eeeb6; #754 a097a851 добавил API targets metadata. 8 endpoint reads: два host literal, шесть metadata access; _api_targets не отправляет сеть. ordinary_provider.check_cloudru импортирует HTTPX для HTTPError. CloudRuTransport.exchange: один physical client.stream; exact model_registry base; GET /models или POST /chat/completions; TLS verify, retries=0, trust_env=False, follow_redirects=False. Пины точных AST class/WireRequest/base/metadata/Turn binding и reference census, no wildcard/automatic repin; исторические LLM=8, OAUTH_OR_MODELS=1 не менялись. Отдельная категория CLOUDRU_GET_OR_POST. Negative controls: wrong route/base, retries/redirect, additional send, changed launcher AST, metadata/alias escape, unknown HTTPX importer and duplicate basename. Все исходные проверки сохранены; S2 policy pins не менялись.

## Авторские тесты
| Набор | Run | PASS | FAIL | ERROR | SKIP | Exit |
|---|---:|---:|---:|---:|---:|---:|
| s1-final | 18 | 18 | 0 | 0 | 0 | 0 |
| s2-final | 73 | 72 | 1 | 0 | 0 | 1 |
| d8-final | 1 | 1 | 0 | 0 | 0 | 0 |
| negative-gates-final | 5 | 3 | 2 | 0 | 0 | 1 |
| ordinary-http | 47 | 46 | 1 | 0 | 0 | 1 |
| d7 | 13 | 11 | 2 | 0 | 0 | 1 |
| managed-launcher | 61 | 61 | 0 | 0 | 0 | 0 |
| external-api | 83 | 80 | 2 | 1 | 0 | 1 |
| browser-js | 228 | 228 | 0 | 0 | 0 | 0 |

Windows Python 3.12.10, httpx 0.28.1, jsonschema 4.26.0 (hosted pin 4.23.0), mcp 2.2.0, pywin32 312; Node 22.23.4. pip check и import smoke PASS. Guard S1/S2 0 violations; ordinary/D7/managed/external runner 0 external network denials. D8 и gate controls отдельно; не суммировать overlapping sets. 455 tracked source/dependency files hash-checked; only two test files changed. Exact logs/commands/manifest. No REAL/paid, no working Studio/Client/Manager restart, no live storage changes. Auth, identity, idempotency, TEST isolation not changed. Other runtime source, launchers and workflow untouched.

## OPEN / next
S2: 72/73, IsolationTests.test_no_production_module_imports_the_policy_yet. Static graph baseline 37 issues vs candidate 36 (model_cards UNKNOWN_DYNAMIC_IMPORT eliminated); 5 stale gate pins (ordinary_chat_bridge, ordinary_provider, standard_live, turn_service, ultra_chat), 31 PRODUCTION_REACHES_POLICY paths. New cloudru ledger path also requires review. Not proof that all are allowed; no blanket repin. S2 hardcoded overrides after JSON. GateReview 3/5: duplicate hardcoded HTTPX census and S2 policy precondition. test_rt002_s2_budget_policy.py and test_wua_666_gates.py outside write scope; unchanged.
D7: GET/capability created storage/locks in synthetic fixture, ordinary 46/47 and D7 11/13; N01 precondition fails. Production root cause not yet established, no live mutation. External API 80/83: FAIL test_cloud_connection_confers_no_generation (historical oracle must be reviewed against owner Cloud.ru decision), FAIL test_s2_policy_boundary, ERROR test_indication_write_requires_local_origin_and_write_capability; exact traceback retained, root cause OPEN. Managed/launcher 61/61 and JS228/228 PASS. S2 + D7 and other external findings separate scope.
H66 remains PARTIAL, OWNER basic Cloud.ru answer PASS; identity/terminal/history/usage/status, full EVM GUI/card parity, streaming/reasoning and deployment identity OPEN. New paid request only with separate GO if needed. Followup FOLLOWUP-WUA-H62-RT002-S1-STATIC-001 remains OPEN pending remaining gates and independent exact-SHA CI. Suggested next scope: test_rt002_s2_budget_policy.py, test_wua_666_gates.py, rt002_multimodel_reconciliation.json, with precise review/negative controls; D7 and external HTTP errors separately. Production changes only after separate exact authorization. No main merge/push. Coordinator updates №36.4/36.5, history and plan from evidence after publication; author may not claim independent verification. No stage change in №34.1.
