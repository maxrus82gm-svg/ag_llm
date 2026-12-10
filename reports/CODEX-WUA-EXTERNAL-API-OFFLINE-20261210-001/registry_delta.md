# Дельта №36.4 и №36.5

09.12.2026 — H69 остаётся точкой привязки D7. 10.12.2026 — авторская проверка External API на H68 + D7 из пакета H69. Независимая приёмка WEB_48 ожидается.

| Selector | Что доказывает |
|---|---|
| `test_independent_external_api.IndependentExternalApiTests.test_cloud_connection_confers_no_generation` | Создание и чтение профиля и каталога без сетевого эффекта. Включённость EVM, недоступность без STANDARD и отсутствие обхода через общий каталог. N06 по-прежнему ловит ложную включённость |
| `test_web_alarm_external_api.CloudRuAuthorityTests.test_catalog_probe_does_not_authorize_a_turn` | Единственный GET моделей. Отказ без HTTP-авторизации и без сохранённого выбора. История и бюджет пусты |
| `test_web_alarm_external_api.CloudRuAuthorityTests.test_registered_standard_sends_selected_cloudru_without_catalog_preflight` | Точный POST только с разрешённым Turn. Приход в синтетический транспорт после SENT для совпадающих байтов. Usage, RAW и отсутствие повторной отправки |
| `test_web_alarm_external_api.CloudRuAuthorityTests.test_credential_revocation_after_sent_record_prevents_dispatch` | Ротация во время допуска останавливает POST. UNKNOWN сохраняет обязательство и возвращается при повторе |
| `test_web_alarm_external_api.CloudRuAuthorityTests.test_cloudru_budget_denial_stops_before_provider_post` | Настоящий BudgetLedger отказывает на синтетическом лимите. Резерв, POST и учтённая попытка не появляются |

RED 82/83 и GREEN 87/87. Временные контроли CATALOG_NO_POST и STANDARD_NOT_HELD ловят лишний вызов и запрет штатного пути. Действующие H54 N01–N08 прошли. Соседние D7/D8, S1/S2, negative gates, Ordinary, STANDARD, launcher и JS проверены повторно.

Отпечатки тестов и транзитивный комплект исходников привязаны к [source manifest](source_manifest.json). Среда, авторские прогоны, объём и адреса журналов в [commands.md](commands.md). Изменения общего реестра выполняет координатор. По №36.5 остаются сверка GPT №769, независимый OFFLINE и отдельно согласованные REAL-критерии Cloud.ru.
