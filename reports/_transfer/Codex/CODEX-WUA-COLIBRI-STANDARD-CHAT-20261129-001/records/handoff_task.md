# Снимок постановки `CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001` — перенос БЛОК 1 → БЛОК 1.1

| Поле | Значение |
|---|---|
| TASK ID | `CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001` |
| Карточка | `Документация/000_Задачи Codex.md` |
| Дата переноса | 2026-11-29 |
| Статус | `SUBMITTED / REVIEW PENDING` — сдано исполнителем; независимая приёмка не выполнена |
| SHA-256 постановки (UTF-8, концы строк LF) | `418bc768d5bc5ed38b28d6658b3e45fdad39d1d9c61fe7c6eca2c263235ac720` |
| Строк постановки | 27 |
| CHAT-ONLY AMENDMENT | 1, ниже |
| Отчёт | `reports/CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001/report.md` |
| Инструмент | `tools/task_slot_rotate.py` — побайтовое копирование без пересказа |

Текст между строками-маркерами ниже — побайтовая копия содержимого БЛОКА 1 (концы строк приведены к LF).

<!-- TASK-SNAPSHOT:BEGIN -->
Уважаемый агент 007 (Codex), исполнитель ChatGPT 5.6 Sol!

# Подключение локальных LLM к чату Нейрополис STANDARD и динамическим карточкам EVM

**TASK ID:** `CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001`
**Дата:** 29.11.2026. **Координатор / независимый verifier:** ChatGPT WEB38.
**ARCH CLASS:** WUA / Studio, WUA-COLIBRI-BRIDGE-001/MVP1, M1-10 → M1-11.
**Baseline:** Studio main/GPT #695 `9ea44e937698379641fec8444fb4191bfc2530fa`, HOME checkout confirmed. Colibri main #183 `cdc98cf9f507198beb14d62f7e97a60a69493017`, offline CI SUCCESS; actual runtime not independently certified. Canonical Bridge v1.0.0, Colibri #107, vendored contract unchanged.
**PLAN_READ:** HOME locked helper 29.11.2026 17:31:22 +05:00, SHA256 2d65fc8e04af0de91b03c7ff939b00c8059419ad8271e005b888782429ab89a3; archive 1071b531a3985ecb08d474651f73cedaf5aeb73cec1108b19daf764848fb4102. WUA IN_PROGRESS / Colibri SUBMITTED, M1-10 PARTIAL, M1-11 HOLD. No stage advancement or LIVE GO by assignment.

## 1. Context and goal
Owner GUI: Bridge activated, EVM shows catalogue from three Manager, GigaChat works; local models absent from chat selector by design (READ_ONLY). Do not treat catalogue or READY as idle or proven inference. Goal: one ordinary Studio chat mechanism supporting a selected eligible local target alongside existing API; dynamic discovery, no hardcoded model/host/slot list and no new per-model connection UI. Client/Manager belong to Colibri; do not duplicate their configuration, transport, statistics or runtime management.

Read targeted materials: 08_Старт, own Codex card, relevant 34/40, existing document «Локальные LLM — подключение и статистика» (WEB37/38, including approved selector #695), reports/CHATGPT-WUA-COLIBRI-M1-10-READINESS-20261124-001/read_only_preflight.md, web_alarm/colibri_contract_v1. No broad archival research. Coordinator provides GitHub source facts: ordinary_provider.py only enables Colibri for isolated fixture, ultra_connections.py READ_ONLY clears allowed_operations and returns empty enabled_local_targets, colibri_bridge_transport.py has ReadOnlyColibriTransport and OfflineColibriTransport, colibri_binding.py manages durable binding, colibri_turn.py implements existing Turn adapter. Reuse them, not a second chat sender.

## 2. Mandatory sequence
A. Start with source-level review and isolated synthetic preflight/tests; prepare concrete M1-10 evidence checklist and identify exact safe read-only producer occupancy source. Current GUI evidence is bounded only. Real HOME checks (installed SHA/ACL/owner/launch identity/read grant, authenticated GET health/models, chosen target/instance, active=0 and queued=0 separately from READY, refresh/reconnect and unchanged state) require separate precise OWNER GO; coordinator independently accepts evidence. No real HTTP before that GO. Do not expose credentials/IDs in public reports. Do not disconnect/restart Client, models or Manager to simulate recovery. If missing proof, report blocker; continue only nondependent offline preparation.
B. M1-11 implementation proceeds after coordinator confirms M1-10 gate; until then preserve production READ_ONLY, only isolated offline design/test preparation, no dependent production wiring. Implement explicit production STANDARD local-chat admission distinct from read-only binding and TEMP/TEST: authenticated current bridge/launch/target/instance, chat grant, READY and supported capabilities, safe server-owned consent/selection, revalidate before dispatch and reject unknown/stale/busy/unauthorised targets. No automatic enable on mere catalogue discovery. Use existing Colibri Turn, transport, SSE, history/RAW/Run, usage/reasoning (unknown not zero), idempotency/status/cancel and owner guards; no second sender, no paid API fallback, no retries on UNKNOWN. Preserve existing GigaChat and chat history. No unilateral Bridge contract extension or TEMP transport promoted by removing its guards. First live request is separate OWNER GO after independent CI, not part of executor run.

## 3. UI requirements (owner approved)
One adaptive, compact model selector per chat, visually grouped «Локальные LLM» and «API». Only available and chat-admitted launched local targets; busy/unknown must not be dispatchable. Show actual model name + Manager/computer + slot + CPU/CUDA; AVG decode tok/s for that machine/model/current mode when actually available, otherwise «—». Menu grows with content within viewport, long names remain distinguishable, allow a second line; compact closed selected model + node/mode. Last explicit selection persists per chat, not globally; no silent model switch or API fallback, no mutation of in-flight Turn. New eligible targets appear dynamically, removed/stopped targets cannot be sent to; preserve existing selection/history with explicit unavailable state.
EVM displays all catalogued models/slots (filter of inactive slots may be provided, default visibility of errors), not just chat-admitted ones. Local cards differ from API cards: show runtime status, mode, Manager/slot, CPU and CUDA AVG separately, LIVE separately if supported. Distinguish runtime status, occupancy, availability and actual verified answer. Use authentic fields only; missing data is unknown/«—», not fake statistics. Studio initiates bounded authenticated read-only polling through saved Client binding, no duplicate database, no direct Manager calls, no inference triggered by refresh, show STALE/UNKNOWN on disconnect; explicit disconnect disables refresh. Do not silently accept changed identity or weaken security. No start/stop/restart/settings controls in this task; those require later agreed producer capabilities and contract. No new tools/agents/Blueprint.

## 4. Scope and tests
Read scope: relevant Studio sources and existing tests/docs above, contract fixtures, existing launcher; read-only shared storage. Write scope after gate: web_alarm/colibri_binding.py, colibri_bridge_transport.py, colibri_turn.py, ultra_connections.py, ordinary_provider.py, ordinary_chat_bridge.py, turn_service.py, model_cards.py, launcher.py, ui.py only as needed; existing related root tests: test_web_alarm_colibri_bridge_transport.py, test_web_alarm_ultra_connections.py, test_web_alarm_model_cards.py, test_web_alarm_ordinary_admission.py, test_web_alarm_ordinary_application.py, test_web_alarm_ordinary_core_bridge.py, test_web_alarm_ultra_chat_turn_service.py, test_web_alarm_ultra_chat_turn_http.py, test_web_alarm_evm_ui.js, test_web_alarm_evm_unified.py, test_web_alarm_ultra_chat_ui.js, test_web_alarm_launcher.py; new focused test_web_alarm_colibri_standard.py only if justified. Before gate, only isolated test preparation and report, no production wiring. Outside scope ask coordinator before write. Claude active Run Store task: do NOT modify run_store.py, context_storage.py, web_alarm/store_lock.py, test_run_store_v2.py or shared storage. No Colibri repo changes, no shared runner/CI modifications, no new user documents, no live storage. Own report/evidence/manifest at reports/CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001/; own card only through script finish.
Test in disposable roots/mock Bridge, no real LLM or cloud calls. Demonstrate dynamic addition/removal, duplicate names, CPU/CUDA, per-chat persisted selection, unavailable/busy/unauthorised/stale/mismatched target rejected, READ_ONLY cannot dispatch, explicit admission, streaming/terminal/history/usage, no auto-retry/fallback, GigaChat regression, polling/no request generation and no secrets. Test responsive selector/EVM and actual model route, not merely DOM labels. TEST-ENG-01 and 36.1/36.3: review triggers/oracles, negative controls, tests beyond happy path; record commands/results/counts and NOT RUN. Existing STANDARD launcher preserved; TEST isolation; no live paid calls, rollout, model restart or Git/GitHub operations by executor without separate permission. User publishes; WEB38 runs independent GitHub CI.
If gate remains open, report PARTIAL / WAITING GATE, do not claim M1-11 accepted. If temporarily waiting for approval, do not rotate ongoing TASK. At final factual handoff, use штатный finish (check→dry-run→apply→readback) for own card, with exact TASK ID and evidence; no manual rotation. Return single factual result with scope, evidence, open gates, risks, DOC IMPACT, NEXT. No new standalone documentation or broad refactor.
<!-- TASK-SNAPSHOT:END -->

## CHAT-ONLY AMENDMENT 1 — SHA-256 `dda6ff692d5b6faaac9a22f53a717f9f580b48fef24241aa9f54b00a95aa148c`

<!-- TASK-SNAPSHOT:AMENDMENT-1:BEGIN -->
Но по-хорошему знаешь что? Тебе бы лучше воспользоваться скриптом, который сам всё это сделает, да, и перенесёт задачу в блок 1.1, и она уже сохранится. А вот этот блок 1 нужно будет очищен, даже если будут какие-то корректировки, то мы опять отправим тебе задачу в блок 1.
<!-- TASK-SNAPSHOT:AMENDMENT-1:END -->
