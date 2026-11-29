# M1-11 — offline design map после gate

Это подготовка, не production implementation. До `M1-10 ACCEPTED` текущий `READ_ONLY` сохраняется без изменений.

## Существующая единая цепочка

`Client/Manager producer state → saved Colibri binding → Bridge transport/catalog → UltraConnections + ModelCards → OrdinaryProvider per-chat selection → TurnService → ColibriTurnAdapter → existing SSE/history/RAW/Run/UI`

Новый sender, новая база targets/statistics, прямой Manager transport из Studio и отдельная модель чата не нужны.

## Точки изменения после gate

1. **Binding/transport admission.** Добавить явное server-owned состояние production STANDARD local-chat admission, отдельное от `READ_ONLY` и `OfflineColibriTransport`. Не снимать guards с TEMP/TEST transport. Binding обязан связать текущие bridge/launch/target/instance/chat grant и fail closed при drift.
2. **Dynamic catalog/EVM.** Сохранять один источник targets из managed Client binding. Bounded polling выполняет только существующие read-only Bridge calls; он не запускает inference. Catalogued targets остаются видимыми в EVM, а chat selector получает только admitted + currently eligible targets.
3. **Ordinary chat.** Переиспользовать `ordinary_chat_model` и существующий `chatModelPick`; группировать `Локальные LLM`/`API`, сохранять выбор per-chat. Не менять in-flight Turn, не выполнять silent switch или API fallback.
4. **Dispatch.** Перед prepare/run повторно проверить EVM enabled, current identity/revision/target/instance, chat capability и status. BUSY/UNKNOWN/STALE/denied/mismatch/removed target не dispatchable. Любой UNKNOWN терминален для этой попытки: без auto-retry/fallback.
5. **Turn path.** Использовать существующие `TurnService` и `ColibriTurnAdapter` для idempotency, SSE, status/cancel, terminal state, history/RAW/Run. Usage/reasoning отсутствующие значения сохранять unknown, не ноль.
6. **UI/EVM truthfulness.** Показывать authentic Manager/slot/mode, CPU и CUDA AVG отдельно, LIVE только если producer его поддерживает. Missing data — `—`; runtime status, occupancy, availability и verified answer — разные признаки.

## Обязательные post-gate tests

- Dynamic add/remove, duplicate names, CPU/CUDA and missing statistics.
- Explicit admission; mere catalogue discovery never enables dispatch.
- Per-chat persisted selection and unavailable saved selection after refresh/F5.
- BUSY/UNKNOWN/STALE/unauthorised/mismatched/removed target rejection before request generation.
- READ_ONLY cannot dispatch; TEST/OFFLINE cannot be promoted to REAL.
- Streaming, terminal, cancel/status, history/RAW/Run, usage/reasoning unknown semantics and idempotent replay.
- No auto-retry, no paid/API fallback, no mutation of in-flight Turn.
- GigaChat and existing history regression; polling creates no requests and exposes no secrets.
- Responsive selector and EVM actual route/oracles, not only DOM labels.

Первый LIVE request остаётся отдельным этапом после independent CI и нового OWNER GO.
