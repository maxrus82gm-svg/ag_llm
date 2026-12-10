# Дельта №36.4 для WEB_48

10.12.2026 +05. Автор Codex. Кандидат локальный, независимый verdict ожидается. Перенести адресные записи после проверки. Действующие записи и исторические FAIL сохранить. Центральный реестр в этом scope ведёт координатор.

Исходный pin №770 `6dc6dd541247b094cfe336659246c56e373cf9e1`. Для каждой строки ниже [LF blob теста, ядра и зависимостей по пути](source_manifest.json), [исходные pins](baseline.json), [ОС, библиотеки, launchers и YAML](evidence/environment.json), [точные аргументы и числа](evidence/matrix.json), [команды](commands.md). Эта привязка действует только для данного содержимого. Новый SHA присвоит уполномоченный издатель. При изменении кода, зависимостей, прав, runner, guard, fixtures или контракта оценить затронутые строки заново.

## Постоянная база

Добавлено 15 методов, уточнено 5, удалено 0. [Имена по классам и проверка исходного текста](evidence/selectors.json). Старый ApplicationTests.test_standard_legacy_history_without_test_turn_is_readable_and_unchanged сохранён целиком. Его прежний неуправляемый запуск зависел от часов. Адресные детерминированные условия H71 оставить в приёмке наряду со штатным методом. Форматные ожидания явно проверяют новые поля. Старый случай копии файла под другим именем сохранён для ненумерованной истории, неоднозначные номера теперь проверяются отдельно.

| Область | Проверяемый результат |
|---|---|
| test_ultra_chat_storage | Точный формат, сохранение чужих полей и старых байтов, пропуски, ENOSPC, смерть процесса, счётчик, параллельный след фактических публикаций, холодная и повторная сверка, импорт с сохранением mtime, отказ при порче |
| test_ultra_chat_read | Одинаковая последовательность обеих проекций и рабочего контекста, legacy до новых, исключение всей группы повторов, отсутствие изменений на чтении |
| test_web_alarm_ordinary_application | Старое ожидание Q/A/FAILED, настоящая рукописная legacy-история, запрет TEST, три Turn с обратными ID при равном времени, повтор, порядок следующего mock wire и HTTP после открытия |
| test_web_alarm_ultra_chat | Добавление между страницами при малом limit. Сохранены D3–D10, ограничения байтов, курсор и проверки чтения |
| test_web_alarm_ultra_chat_turn_service | Восстановление процесса и идентичность RAW дополнены строгой проверкой порядка user/assistant |

Сопоставление через существующие Workspace, web_alarm/turn_service, ordinary_provider, ordinary_chat_bridge, run_store, ultra_chat, сервер, S5 fixture и UI. Изменилось общее ядро. Поэтому обязательные профили пересчитаны на итоговых хешах. Старые PASS не перенесены. Повтор промежуточных серий обусловлен обнаруженными дефектами импорта, удержания lock и обработки повреждения. Пересекающиеся выборки не складывать.

## RED, GREEN и чувствительность

- При ID 1,3,2 и времени 0,1,1 [исходный STANDARD](evidence/initial/red-original.txt) и [guard](evidence/initial/red-guard.txt) поменяли местами ответ и FAILED. Аналогичны [все равные](evidence/initial/red-all.txt) и [откат](evidence/initial/red-rollback.txt). Все четыре дали exit 1 по исходному assertion. На кандидате по одному PASS, exit 0 в [STANDARD](evidence/final/green-original.txt), [guard](evidence/final/green-guard.txt), [равных](evidence/final/green-all.txt), [откате](evidence/final/green-rollback.txt).
- [Старое ядро и окончательные тесты](evidence/final/red-final.txt) дали exit 1, 16 методов, 13 failure и 6 error с учётом подслучаев. В частности на проводе Q2, Q1, Q3. Ошибки отсутствующего raw_seq ожидаемы на старом формате. [Итог](evidence/final/green-final.txt) 16/16, Q1, Q2, Q3 с ответами между вопросами и ровно три отправки несмотря на повторы.
- [Девять мутаций](diagnostics/mutations.py) только в одноразовых копиях. Каждая дала exit 1 на целевом assertion. Для каждого файла сохранены исходный, изменённый и восстановленный хеши в neg-*.mutation.json. Контроль без мутации входит в green-final или turn.

| Внесённая неисправность | Обнаружение |
|---|---|
| Старая сортировка Tk | [инверсия ID](evidence/final/neg-tk.txt) |
| Старая сортировка Web | [неверная страница](evidence/final/neg-bounded.txt) |
| Потеря резерва в автозаголовке | [0 вместо 1](evidence/final/neg-title.txt) |
| Пропуск проверки дубля | [лишние записи](evidence/final/neg-duplicate.txt) |
| Доверие только карточке | [3 вместо 4](evidence/final/neg-rollback.txt) |
| Счётчик процесса | [повтор при параллельной записи](evidence/final/neg-local.txt) |
| Резерв после публикации | [файл виден слишком рано](evidence/final/neg-late.txt) |
| Доверие устаревшей отметке | [пропущена повторная сверка](evidence/final/neg-stale.txt) |
| Вторая синтетическая отправка | [два исполнения вместо одного](evidence/final/neg-resend.txt) |

## Матрица автора

В строках с одним числом все проверки PASS, exit 0, FAIL/ERROR/SKIP равны нулю. Для неоднородных результатов нули и exit отдельно хранятся в matrix.json. Имена собранных случаев и причины пропусков находятся в журналах.

| Профиль | Итог |
|---|---|
| [RAW/Tk](evidence/final/raw.txt) | 106 PASS, 5 SKIP, exit 0. Windows отверг создание symlink. Junction выполнены. Повторить пять с доступной привилегией на независимом стенде |
| [Web storage/root](evidence/final/web-storage.txt), [Ordinary HTTP](evidence/final/ordinary.txt) | 21 и 54 |
| [Turn/service/HTTP](evidence/final/turn.txt), [S4b/S5/recovery](evidence/final/s4-s5.txt), [один S5 HTTP отдельно](evidence/final/s5-normal.txt) | 30, 29 и 1. Разделение guards и первоначальный ERROR объяснены в commands.md |
| [Bridge/admission](evidence/final/bridge.txt), [дополнительные опыты](evidence/final/extra.txt) | 31 и 4 |
| [Контекст и создание чата](evidence/final/context.txt) | 28 PASS, 1 ERROR, exit 1. [Тот же ERROR на чистой базе](evidence/prefetch-ssd/context-baseline.txt). OPEN |
| [STANDARD OFFLINE](evidence/final/standard.txt) | 140, все семь модулей |
| [S1 STATIC](evidence/final/s1.txt), [S2 FULL](evidence/final/s2.txt), [отрицательные gates](evidence/final/safety.txt) | 18, 73 и 7 |
| [D7/D8](evidence/final/d7d8.txt) | 18, включая пять ожидаемых RED внутри проверок |
| [External API первый](evidence/final/external.txt), [последовательный](evidence/final/external-serial.txt) | 86 PASS и ERROR WinError 10053, exit 1. Затем 87 PASS, exit 0. OPEN нестабильность loopback |
| [Контроли допуска](evidence/final/external-controls.txt), [Cloud.ru](evidence/final/h70-controls.txt) | 8 и 2 |
| [Managed Client и launcher](evidence/final/launcher.txt) | 61 |
| [Основной JS](evidence/final/js.txt), [STANDARD JS](evidence/final/js-standard.txt), [WA4-E Smoke](evidence/final/smoke.txt) | 228, 151 и 5 |

## OPEN и следующий контроль

- test_message_context.MessageContextStorageTests.test_server_request_uses_working_context_without_network подменяет server.get_access_token. Текущий server вызывает offline_access_token, который требует активного владельца допуска. На обеих версиях real_oauth_disabled возникает до проверки тела запроса. Отдельно привести fixture к действующему синтетическому пути авторизации. Сохранить проверки рабочего контекста и отказов, исключить подмену допуска. Остальные проверки контекста и настоящий Ordinary mock wire прошли.
- test_web_alarm_external_api.ExternalApiTests.test_http_requires_origin_and_write_token потерял локальное соединение при чтении ожидаемого 403. В STANDARD и последовательном профиле тот же selector PASS. Причина обрыва не установлена. Сопоставить трассы с отдельным M16, не объединять первопричины по коду Windows. Сам M16 прошёл в текущих группах. Отдельный OPEN по mkdir в TEST также сохраняется.
- UNKNOWN / NOT RUN для независимой приёмки, hosted jobs, приватного полного S1, REAL, полного набора репозитория и ручной GUI-приёмки. Независимо повторить на опубликованном pin, сохранить каждый исход. Включить адресные RAW/Tk в существующую Windows job отдельным решением, если фильтры их не собирают. Не закрывать OPEN только по локальному PASS.
