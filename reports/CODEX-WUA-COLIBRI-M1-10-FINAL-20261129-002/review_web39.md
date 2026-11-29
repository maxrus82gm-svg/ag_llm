# WEB39 — H48 / H49: независимый аудит доказательств и улучшение тестовой базы

29.11.2026. EVENT: EVT-WUA-WEB39-H48-H49-AUDIT-20261129. Это промежуточный по техническому состоянию, завершённый по объёму фактологического аудита и подготовке тестов результат, не приёмка M1-10 и не новый LIVE GO. H48/H49 исходные авторские записи сохраняются; новый HISTORY ID не выдумывается.

## Pinned sources / LOCAL-PLAN-01

Studio main №700 aa3b05b50d60e35eca126aaf9e3ee6cacea105a4; Colibri №184 52595b63a9d7efae74a4efa30ab785fe932751b9. Повторное штатное HOME чтение общего плана после восстановления связи 29.11.2026, около 19:50 +05:00: SHA256 2d65fc8e04af0de91b03c7ff939b00c8059419ad8271e005b888782429ab89a3. WUA MVP1 IN_PROGRESS; COLIBRI SUBMITTED. План и архив не публикуются, не изменялись. Предшествующая попытка DC завершилась timeout при Offline. Источники и тестирование — GitHub First.

## Проверка H48 и H49

- H-CODEX-000048 / CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001: 35/35 manifest payload files + manifest, каждый размер и SHA256 пересчитан из GitHub. Manifest SHA256 5273ff26f6b7456186f901f6065a9417b76be3d5552b192c648df583f70d106d. Author 169 Python PASS + 275 subtests; JS 134 PASS, S1 69, S2 73; launcher isolated STANDARD/TEST PASS. Пересекающиеся наборы не складывать.
- H-CODEX-000049 / CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002: 17/17 payload files + manifest; manifest SHA256 7b30be86050e2586fe33607032ae55cee90ff9f3409868e344a85d89ca75b73a. XML: 62 Python + 124 subtests, EVM 4 Python, 54 JS — всего 120 основных; zero failure/error/skip в представленных XML. Это подтверждение авторских логов, НЕ самостоятельный полный повтор.
- HOME author window 19:02:47–19:03:34 +05:00 (47 seconds). Before/after: 11 catalog targets; ровно один соответствующий Qwen/slot2/Manager/instance; совпадают target/instance/revision fingerprints. active=0, queued=0, capacity=1, ready_unreserved, admission_enabled=false, reservation_granted=false. Bridge READY/read/chat/protocol 1.0.0; reported ACL/identity PASS; семь tracked state files совпадают по bytes/SHA/mtime. Это снимки, не reservation/lease. Другие модели не считать независимо проверенными.
- Семь исходных файлов в HOME evidence совпадают с GitHub после явного преобразования LF в CRLF без изменения исходного evidence. Studio colibri_bridge_transport.py, colibri_binding.py, ultra_connections.py; Client bridge_runtime.py, chat_client.py, live_client.py, web_client.py. Доказаны байты файлов на диске, не полный in-memory loaded source. Временные evidence пакеты оставить до закрытия всех относящихся вопросов.
- Browser reload записан Codex как наблюдение с временем; отдельного автоматического browser trace/readback нет. Проверка отсутствия nonterminal requests в журнале и invariants соседних slots/PID не исчерпывающая: сравнение хеша основной SQLite БД и selected target не доказывает отсутствие уже активных или WAL-состояний. Не утверждать наличие неисправности или чужого запроса. Остаток требует адресного evidence, без повторной генерации.

Pinned packages: https://github.com/maxrus82gm-svg/ag_llm/tree/aa3b05b50d60e35eca126aaf9e3ee6cacea105a4/reports/_transfer/Codex/CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001 и https://github.com/maxrus82gm-svg/ag_llm/tree/aa3b05b50d60e35eca126aaf9e3ee6cacea105a4/reports/_transfer/Codex/CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002.

## Независимый диагностический результат (scratch Linux, source excerpts, mocks)

8 case executions: 7 PASS, 1 FAIL. Источниковые фрагменты catalog, _health, _manager_snapshot, manager_open проверены на exact SHA256:
b4589a7b0e5267620d47bb9d6e5036b556e3d036e842316b039b9792e83cf7c8;
0207928b251ea58338e3f7c8e40817b1c8865942c89bc33608aec4415bb92052;
8ea9bdde0a4e72f9bd29634634f353f72bb078fd2a3b1f2637a3be3f688bc380;
cc2010b6705575939734062f98c5baf3b9da42394a4d3f33acc7cf41126f85b9.
Source extract runner diagnostic.py SHA256 91acf69b29cf0f027186134958a3b69f7d17a531dfed078439b2c81984db013b; corrected log SHA256 39e5068427d96192d74f0b9800ea71353e559edbeb359a88c50f02e701655e5f; initial log SHA256 e5a02ad10cc76859965b215cc0d6a21247810e3a9c3cb9cb4c46e5434769fdb0. Оригиналы сохранены в рабочем audit-пакете диалога; в этом отчёте сохранены их хеши и существенный вывод, не заявлена публикация оригинальных файлов.

Corrected diagnostic result:
```text
test_degraded_health_can_include_ready_target ... ok
test_duplicate ... ok
test_good (CatalogTests) ... ok
test_no_chat_grant ... ok
test_revision_drift_must_not_publish_ready ... FAIL
test_good (ProducerTests) ... ok
test_negative_snapshot_identity_and_authority ... ok
test_tls_get_and_no_proxy ... ok
AssertionError: BridgeFault not raised
Ran 8 tests in 0.005s
FAILED (failures=1)
```

Initial run 6 PASS / 2 FAIL: invalid synthetic Health UNKNOWN fixture (not a contract Health status) and revision-drift hypothesis. Corrected fixture to legal DEGRADED and verified positive behavior. Не скрывать initial RED; первая ошибка была ошибкой oracle. Mock of manager_open verifies request GET, empty payload, bearer, TLS minimum version and proxy-handler configuration; not real TLS handshake or redirect execution.

## Risk / new FOLLOWUP

Current _ColibriCatalog.catalog does health then models, checks identity/grants/targets but does not compare catalog_revision. Producer GET /models performs refresh; GET /health reads cached current revision. Producer UI check already models then health + equality. Legitimate dynamic refresh can change revision, therefore unconditional rejection of every change is not a justified production fix. Need agree coherent observation protocol (bounded, fail closed on ambiguous target/instance/grants; no hidden inference or retry) with Colibri. Diagnostic RED is a hypothesis/probe of M1-10 coherence, NOT established LIVE failure, not inserted as permanent failing test or xfail. Observed HOME revisions matched. FOLLOWUP-WUA-M1-10-CATALOG-COHERENCE-001 OPEN. Other missing evidence in FOLLOWUP-WUA-COLIBRI-M1-10-OWNER-GO-001.

## Shared test improvement candidate

Only test_web_alarm_colibri_bridge_transport.py changed (existing ReadOnlyCatalogTests, 6 new tests, no deletion or modified existing methods). Existing TEMP/ACL/httpx.MockTransport fixture and real schema/consumer methods; no hardcoded HOME checkout. Source snippet syntax parsed independently before publication, exact snippet SHA256 5bfdf22b20d920dece37297d98e910f1a1f73e68409ba9b64f91239767229faf. Test file candidate Git blob f016bad5d64a6d68a2c2c695175bc7772b34f409, SHA256 a6923d207cc45d02e8f97ec52071efd3a8afc453ade8025e8e6e327a7a3f26de; prior blob 27995fae795e72e620a9d52485d0e98fc94a97b7. Source baseline aa3b05b50d60e35eca126aaf9e3ee6cacea105a4; consumer blob 83b6ecdfff7e58ec22e192cc196f793c00ec8bac; contract OpenAPI e578c496aee64ccd0dba1279000e7e0ab12a764a, events e39b255f539ce69d21e263f0e7943bd7d9fa112a.
- ReadOnlyCatalogTests.test_bridge_v1_rejects_injected_occupancy_at_wire_boundary
- ReadOnlyCatalogTests.test_catalog_refuses_missing_read_grant_before_models
- ReadOnlyCatalogTests.test_catalog_refuses_chat_without_chat_grant
- ReadOnlyCatalogTests.test_catalog_refuses_duplicate_target
- ReadOnlyCatalogTests.test_catalog_refuses_target_key_not_bound_to_identity
- ReadOnlyCatalogTests.test_degraded_health_may_include_ready_targets
Selector: python -B -X utf8 -m unittest -v test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests
Regression: existing gpt-wua-666-safety-gates.yml targeted H46/binding/launcher and S1 STATIC/S2/D8/HTTP/UI checks, path-filter includes this test file. Expected reject codes anchored; HTTP trace checked, positive DEGRADED preserved. Full repository execution and Windows CI on candidate NOT RUN at submission; candidate awaits CI and independent review. No test count claimed for candidate. No production/CI files changed, no changes to Colibri repository, no paid or LIVE calls. Colibri producer-side behavioral tests recommended separately: _manager_snapshot identity/schema/authority negative matrix; manager_open real request objects and actual redirect handling, isolated fake network boundary. No new assignment.

## Verdict

H48/H49 evidence-integrity PASS, bounded author evidence corroborated; independent excerpt diagnostics PARTIAL. H48/H49 remain REVIEW PARTIAL. New tests AUTHOR CANDIDATE / NOT RUN in full repository / independent review pending. New hosted Windows CI NOT RUN at publication; native history validate/render NOT RUN; targeted record/index update (existing IDs only). M1-10 PARTIAL; M1-11 HOLD; overall MVP1 IN_PROGRESS. User GUI historical owner catalogue evidence retained, no new USER UX ACCEPTED. Preserve both transfer packages while OPEN. Next: observe exact candidate CI run and results, address candidate issues if any, resolve coherence protocol and remaining minimum actual evidence with explicit OWNER GO if LIVE required; then review/accept M1-10 separately, persist evidence, cleanup processed transfer folders, prepare M1-11. No new model generation authorization.
