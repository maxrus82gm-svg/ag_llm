# Дельта №36.4 и №36.5 для WEB_50

12.12.2026 · ASTRA-WUA-API-CONSTRUCTOR-INTEGRATION-20261212-001. Автор Astra в карточке Codex. Итоговый статус независимой проверки выставляет WEB_50. Технический результат Windows OFFLINE не заменяет проверку установленной Studio. Общий реестр не редактировался.

## Источники и границы

| Стадия | Контрольная сумма инвентаря SHA-256 | Источник |
|---|---|---|
| A, вход №783 по владельцу, байты совпали со снимком WEB_50 №782 | 97c5445107e43d2df276c681dc45f7b23eb29bbb72bca3999eecdc9a8788c9fd | [456 файлов](evidence/integrated/sources.json), [первичные попытки](evidence/input_runs.json) |
| B, локальный итог | 508395f292244fec04847dcafc3cd0bcc514c38cc922eb0cd565a1cf8e9d7ccd | [456 файлов](sources.json), [группы и журналы](evidence/runs.json), [селекторы](evidence/coverage.json) |

Сумма — SHA-256 компактного JSON с отсортированными парами путь и SHA-256 байтов. В инвентарях bytes_sha256 фиксирует оригинал, lf_sha256 фиксирует текст, blob_lf рассчитан локально из байтов с LF. Это не чтение индекса. Транспорт, guard, версии и контрольные суммы зависимостей приведены в [provenance](evidence/provenance.json), версии дочерней .venv и проверка целостности групп — в [groups](evidence/groups.json). Сырые журналы остаются локально. Селектор, командная строка, код выхода, счётчики, raw_sha256 и очищенная копия журнала относятся к конкретному запуску. Старые попытки и выборочные повторы не суммировать с итогом.

## Постоянная база

| Место, blob LF | Риск и наблюдаемое условие | Результат |
|---|---|---|
| test_web_alarm_api_constructor.py, 5730680735dd933f49afef89c975cd43ad39e795 | 9 контрактов из H75 и test_cloud_name_is_a_default_not_a_wire_id_or_a_forced_alias. Переименование не меняет технические ID. Протоколы, разные профили, общие ключи внутри профиля, CAS, миграция, отсутствие раскрытия, переносимость шаблона и отсечение старой версии | B, 10 в [External](evidence/runs/final-external.txt) |
| test_web_alarm_ordinary_application.py, 67b233d072fb87d5347bd9cf8861d6e794c7ae4f | Из 35 в базе получен 41 метод. Сохранены две проверки H75 по имени и каталогу и две H74 по блокировкам. Добавление из интеграции test_extra_cloud_binding_never_inherits_primary_turn_authority проверяет отказ на выборе и отправке | B, [Ordinary](evidence/runs/final-ordinary.txt) |
| Там же, OrdinaryTerminalBindingTests.test_changed_binding_after_sent_keeps_liability_and_reopens_unknown | Новая постоянная проверка поправки. Смена транспорта до фактической отправки после токена даёт контролируемый отказ, ноль POST, одну попытку SENT с обязательством. Повтор новым сервисом сохраняет UNKNOWN и ровно одно исходное сообщение | [RED](evidence/runs/trial-binding-red.txt), [GREEN](evidence/runs/trial-binding-green.txt), [общий набор](evidence/runs/final-ordinary.txt) |
| test_web_alarm_gigachat_transport.py, b729bdc2424b26737d61229c82a882f5a66d0083 | Неизменённый H33. test_post_token_binding_or_client_url_changes_are_zero_http, test_cancel_during_token_wait_zero_http_no_retry. Подмена wire, URL, политики или транспорта, отмена, нулевой HTTP и сохранность обязательства | [A, первый сбой](evidence/runs/run-api-extra.txt), [B](evidence/runs/final-api-extra.txt) |
| test_web_alarm_evm_ui.js, bbb088e168bf3eeec10a20e6b9cc99d9142ed489 | Одна форма, изменения профиля, каталог, ошибки, новый сценарий Adding an existing wire again does not clear stored model metadata проверяет фактические поля POST | [RED](evidence/runs/prior-ui-red.txt), [A, Node](evidence/runs/run-ui.txt). На B переиспользовано |
| test_rt002_s2_budget_policy.py, 93088ca49562dba48ab1d200847c90ce68db0134 | Отказ на устаревшем отпечатке, запрет нерассмотренного доступа к политике и допуск точной реализации | [До замены одного значения](evidence/runs/trial-stale-s2.txt), [B, 73](evidence/runs/final-s2-unittest.txt), [мутации](evidence/runs/final-audit-final.txt) |

**Проверки H74.** Поимённое включение 9 адресных, 10 протокольных и 12 жизненного цикла из исходного списка H74 сверено в coverage.json. Они уже входят в группы. Ещё одна [диагностическая проверка WEB_50](evidence/runs/final-web50.txt) загружена из отдельной копии, SHA-256 `387008fd19aec4f42f68ff6c5ff662fa4ac3e7478b58003a58237c4e71be38ef`. Осталась вне постоянного инвентаря программы. В отчёте H74 сохраняется исходный статус, дополнительные результаты учитываются отдельно.

**REUSED EVIDENCE / NOT RERUN на B.** На A заново выполнены [JS 231/231](evidence/runs/run-ui.txt) и [хранение 108 PASS, 5 SKIP](evidence/runs/run-storage.txt). JS исполняет скрипт из ui.py в Node. Два модуля хранения загружают context_storage.py и стандартную библиотеку. При A → B изменились только turn_service.py, контрольный JSON и test_web_alarm_ordinary_application.py. Код, зависимости, тестовые входы, исполняемые файлы и среда этих двух групп не изменились. Веб-операции с хранением, использующие Turn, проверены повторно на B. Пропущены пять условий создания symlink в Windows. Junction, hardlink и symlink учитываются отдельно.

**Дополнительно.** Авторский [Edge smoke](evidence/runs/prior-edge.txt) прежней сессии проверил 1280 и 460 px, без записи. Он не измерял перекрытие подписи рамкой фокуса и не заменяет оценку пользователя. Отдельная Studio TEST для приёмки не нужна. Исполняемый постоянный тест с изолированным CMD остаётся обязательной проверкой затронутого запуска.

**Для актуализации №36.5.** У E1 реализован единый редактор. Сохранить OPEN ручной проверки STANDARD, UX полей и кнопок, поддержки дополнительных привязок, диагностики исходного таймаута отмены и symlink. Для H74 учесть отдельно защиту от отзыва во время чтения и контролируемый отказ после SENT. Временных реализаций в продукт не добавлялось.
