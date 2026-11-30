# WEB40 — external API configuration stage / combined candidate

TASK ID: CHATGPT-WUA-EXTERNAL-API-UI-20261130-001
Date: 2026-11-30
Owner direction: implement the Add API button in parallel without interfering with Codex; subsequently combine both results in one branch.
Status: AUTHOR OFFLINE PASS (configuration stage) / INDEPENDENT NOT VERIFIED / LIVE HOLD.
Baseline: main 33244ba6a2322c8094d7a690777a8c5793b4a1b2 (#712), which already contains the completed H-CODEX-000053 diagnostic report. Original code base 05496e32c5f18c80290240f080cddb6363f8cf1d. No production code overlap in the intervening commit.
LOCAL-PLAN-01 read: 5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948, MVP1 unchanged.

## Implementation
Existing EVM API button opens a Cloud.ru configuration form. Fixed provider endpoint/model identifier are supplied by the server. Server-side validation, revision CAS, protected local DPAPI key storage, replacement and deletion. Registry overlay exposes one configuration-only GigaChat 4 card, disabled for generation. Existing six built-in GigaChat models preserved. No second chat/history, no new provider execution permission, no network calls from the new configuration path. User-entered secrets are not returned in responses or stored in plaintext JSON. DPAPI is user-bound protection, not protection from code running under the same Windows identity.

## Combined verification
On Windows HOME, exact eight-file overlay of archived base source, isolated TEMP/APPDATA/LOCALAPPDATA, Python audit hook blocks non-loopback sockets/DNS. No real keys intentionally used. Combined Python selectors: test_web_alarm_external_api, test_web_alarm_model_cards, test_web_alarm_ultra_connections, test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests, test_web_alarm_colibri_standard_wiring.StandardWiringTests, test_web_alarm_ordinary_application, test_web_alarm_agent_chat.AgentChatTests. 110 PASS, exit 0, 142.428 s. Node selectors: test_web_alarm_evm_ui.js, test_web_alarm_ultra_chat_ui.js, test_web_alarm_operator_ui.js. 215 PASS, exit 0, 1.786 s. Previous baseline author 58+215 PASS. Test manifests/logs retained in the local ignored work area. The combined result is author testing, not independent review. Exact tested raw file SHA256 manifest supplied. No real provider generation, production restart, deployment, independent CI, physical GUI, full security audit, or full suite run. Initial UI regression (hardcoded model ID) was corrected by server template; final guard explicitly refuses external generation enable/check.

## H53 integration
#712 already in main; fast-forward of the isolated branch preserved all H53 artifacts, task record and WAITING card. No diagnostic production fix included. H53 source/evidence review: 43/43 matched, independent targeted reproductions RC1 and RC2 confirmed; full independent suite and loaded runtime attestation NOT RUN. Separate local H53 review retained; permanent closeout/registration pending. Bridge PRODUCT RECOVERY FAIL, LIVE HOLD unchanged.

## Next / DOC IMPACT
Independent review of the configuration stage, Windows CI and physical GUI before production merge; verify configuration-only status and actual API authorization separately. Next scope: protected catalog retrieval, provider transport and shared Chat/Turn integration, explicit cost and LIVE gates. H53 followups: Studio intent/lease reconcile and Client nonblocking health separately. Update existing 05/34/36.4/40 and history indexes via normal atomic coordinator publication after verification; no new documentation graph nodes. This is a local integration candidate, not a completed canonical closeout. Owner alone accepts and publishes main. No changes to Codex task slot, production runtime, local_LLM, local integration plan or secret files.

## Аудит покрытия WEB40 — 30.11.2026

Добавлены три теста: конфликт устаревшей ревизии (замена и удаление), rollback при ошибке записи ротации, сохранность внешнего профиля при изменении встроенной модели. Production-код прежний. Windows HOME, OFFLINE guard: 7/7 PASS, 2.938 s, exit 0. Совместный авторский прогон 110 Python + 215 Node = 325/325 сохраняется, не повторялся. По двум прогонам покрыто 113 различных Python + 215 Node, не единый прогон 328. Новые тесты: адресный GitHub CI и независимая оценка oracle OPEN. Физический GUI, каталог и транспорт провайдера, реальная авторизация/генерация, negative mutation controls и full suite OPEN. Прежний широкий CI S1/S2/D8 на 05496e32 — FAIL (46305856800), причина не проверена; STANDARD OFFLINE и smoke на том же SHA — SUCCESS. LIVE HOLD. Хеши в manifest.json.

## H54 successor / superseding review

Original candidate independent FAIL; corrected snapshot accepted in bounded independent OFFLINE scope. See reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/review_web40.md. Hosted CI and all LIVE gates pending. Historical author results and manifest above refer to original staged candidate, not final patched files.
