# Предлагаемые адресные документальные дельты

Документы в рамках READ_ONLY диагностической задачи не изменялись. Ниже — вход для отдельного согласованного обновления после независимой проверки WEB40.

## №05 — Реестр задач

- Закрыть диагностическую задачу как `AUTHOR PASS / PRODUCT RECOVERY FAIL / LIVE HOLD`, сослаться на HISTORY ID и данный пакет.
- Зарегистрировать подтверждённые дефекты: отсутствие lifecycle reconcile, ephemeral lease в persistent binding, health/catalog lock contention, разные catalog projections EVM/Chat.
- Реализацию разбить минимум на Studio recovery и Colibri health/catalog concurrency; не снимать LIVE HOLD.

## №34 — TACTICAL_CONTEXT

- Зафиксировать текущее состояние: persistent trusted intent существует только формально; сохранённая привязка содержит ephemeral origin/launch identity и не восстанавливается после нового launch.
- Указать, что F5/EVM polling читают cache и не являются reconnect.
- Разделить `trusted persistent Bridge identity` и `observed ephemeral launch lease`.

## №36.4 — Реестр тестов

- Добавить отдельную recovery-группу T01–T25 со startup ordering, delayed Client, restart, stale/conflicting Discovery, Manager partial outage, retry/backoff, explicit disconnect, identity continuity, concurrency и shared catalog revision.
- Текущие restart/F5 tests пометить как доказательство прежнего manual-only поведения, не как покрытие автоматического recovery.
- Affected selectors этой задачи оставить `AUTHOR PASS / INDEPENDENT NOT VERIFIED`; два desired tests — expected RED до реализации.

## №40 — Оперативная координация

- Передать WEB40 root-cause review и решение по trust continuity.
- После согласования выдать отдельную Studio implementation task и, при необходимости, самостоятельную Colibri Ultra task.
- Сохранить LIVE HOLD; REAL generation и rollout требуют нового OWNER GO.
