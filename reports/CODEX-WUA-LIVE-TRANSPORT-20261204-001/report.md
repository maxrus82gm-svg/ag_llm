# LIVE transport through STANDARD

TASK `CODEX-WUA-LIVE-TRANSPORT-20261204-001` · 04.12.2026 (+05:00)

**PARTIAL. Локальная генерация REAL PASS, Cloud.ru REAL FAIL по идентичности ответа.** Настроенный Cloud.ru профиль подключён к обычному Turn. Синтетическая передача через реальную ветвь транспорта прошла. В реальной проверке каталог подтвердил точный запрошенный ID, но поток вернул отличную идентичность модели. Публикация ответа в истории остановлена.

База по постановке. Studio main №745 `67c4eb4195b14076dd2121a43f1b9379fb8e7177`, координационная редакция №747 `a3565a369c6baaecfa48eb9f70986ca894f28916`. Локальные байты и зависимости идентифицированы SHA256. Fresh LOCAL-PLAN-01 прочитан до реализации, SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`. [Manifest](manifest.json).

## Изменения

- Обычный Send в зарегистрированном STANDARD использует сохранённое доверие Client. Для нового Turn сервер сверяет выбранную модель, Workspace, аудит, актуальные Bridge/launch/target/instance и поколение доверия. Убран постоянный отказ при отсутствии CAPACITY и обязательное Windows подтверждение H62. Studio передаёт адресный запрос через прежний Bridge v1, а фактическое решение о занятости остаётся за Client/Manager. BUSY и UNKNOWN сохраняют прежнюю семантику. Disconnect с последующим reconnect не возвращает право уже подготовленному Turn. История, выбор и Turn replay используют прежние структуры.
- Cloud.ru использует действующий сохранённый профиль, Windows DPAPI, включённость и тот же `CloudRuTransport`, `OrdinaryCoreAdapter` и durable reserve/SENT/terminal. В зарегистрированном STANDARD поток идёт на фиксированный HTTPS endpoint с проверкой TLS, без proxy, redirects и retries. Каждая отправка повторно проверяет профиль, credential и точный wire. Исторический `CLOUDRU_OFFLINE` и новая метка `CLOUDRU_REAL` различаются в истории. Ограничения размеров ответа и одного Turn сохранены, квота на количество сообщений не добавлена.
- Cloud.ru открывает общий диалог настроек EVM с полями своего профиля. Его bearer ключ остаётся отдельным от Sber OAuth. Причина старого внешнего вида подтверждена в исходнике: карточка Cloud.ru открывала отдельную форму в колонке EVM. Полная унификация схем профилей выходит за рамки этого исправления.
- Для изменения потребовались два файла за списком основных. `cloudru_transport.py` содержал обязательный fixture и фактическую реализацию сетевой границы. `turn_service.py` содержал типовой guard и метки durable provenance. Изменения там ограничены допуском и проверкой REAL Cloud.ru через существующий Turn. Native GigaChat сохраняет реальные условия `ordinary_real_hold` при отсутствующем или отозванном согласии, неподходящих credentials и состоянии аккаунта. При read-only проверке штатное сохранённое согласие было доступно. Отдельная модель Sber с ID `GigaChat-4` отсутствует в текущем реестре. Предыдущее задание называет «GigaChat 4 через Cloud.ru» тот же wire ID `GigaChat/GigaChat-4-708B-A41`, что и карточка GigaChat 4 Ultra.

Cloud.ru документирует используемые методы `GET /v1/models` и `POST /v1/chat/completions`, включая bearer и потоковый режим. [Спецификация Cloud.ru](https://cloud.ru/docs/foundation-models/ug/topics/api-ref__specs).

## OFFLINE

| Набор | Результат |
| --- | --- |
| RED обычного STANDARD Send | Exit 1, ожидался 200, получен 403 `local_permission_required`. [RED](evidence/red-local.log) |
| Итоговый Bridge/Cloud.ru/Turn | 76 PASS, exit 0. Новый обычный Send без grant, второй обычный Send, замена доверия при dispatch, DEGRADED, BUSY, UNKNOWN, отмена, loss, reopen и H59–H61. Синтетическая REAL ветвь Cloud.ru, запрет TEST, точный HTTPS wire, каталог крупнее прежнего лимита, usage и повтор ключа. [Итоговый Python](evidence/release.log) |
| Ordinary admission, native GigaChat, Turn audit и launcher gates | 61 PASS, exit 0. [Core](evidence/core.log) |
| Cloud.ru и External API | 20 PASS, exit 0. [API](evidence/api-final.log) |
| STANDARD/TEST и UI | 2 self-tests launcher PASS, 144 Node PASS, exit 0. [Launcher](evidence/cmd.log), [UI](evidence/ui-final.log) |

Итоговые прогоны дали 0 FAIL/ERROR/SKIP. Python audit guard сообщил 0 внешних socket/DNS отказов. Группы пересекаются. В промежуточном наборе был 1 ERROR файловой очистки TEMP Windows WinError 32 при конкурентном запуске. Исходный лог сохранён. Тот же тест прошёл в двух последующих группах. Причина удержания файла не установлена. [Первый ERROR](evidence/affected.log).

## REAL through STANDARD

Запуск проведён штатным `web_alarm.launcher --standard --no-browser` на выделенном loopback порту и с отдельным хранилищем. Проверялись зарегистрированный профиль, путь кандидата и точный sandbox. Скопированы только действующее доверие Client и защищённый профиль Cloud.ru для новых тестовых чатов. Копии credential удалены после прогона. Evidence содержит только статусы и счётчики.

| Проверка | Результат |
| --- | --- |
| Уже работавшая локальная CPU модель | Два новых Turn SUCCEEDED, оба ответа прочитаны из истории. TTFT 5.61 и 4.42 с. Usage 22 и 47 total, источник `provider_and_derived_total`, статус partial. [REAL local](evidence/real.log) |
| Каталог Cloud.ru | Первый запрос был отклонён старой границей размера. После установки конечных 1 MiB / 2048 строк точный wire ID подтвердился. [Initial catalog](evidence/real-final.log), [REAL catalog](evidence/real-recheck.log) |
| GigaChat 4 Ultra / Cloud.ru | Два отдельных, явно начатых коротких Turn. Оба завершились FAILED. Во втором сохранён `cloudru_model_mismatch`. Повторных отправок по тому же ключу не было, ответ не опубликован. Usage отсутствует. [REAL diagnostic](evidence/real-cloud-diagnostic.log) |
| Отдельный native GigaChat 4 | NOT RUN. Нет отдельной точной регистрации, другая модель вместо неё не вызывалась. |
| Реальная отмена | NOT RUN. На двух последующих запусках ранее выбранный Client был `UNAVAILABLE / discovery_unavailable`. Отмена проверена OFFLINE, процессы Client и Manager не перезапускались. |

## DOC IMPACT, OPEN и NEXT

Дельта №36.4 передана отдельным файлом. Общая документация и хранилище пользовательских чатов остались в read-only scope. Открыты независимый Windows CI и подтверждение Cloud.ru соответствия запрошенного ID идентичности в ответе. Согласованный alias можно добавить после подтверждения провайдера. Разрешение на принятие произвольного ответа не следует из совпадения каталога. Публикация владельцем, независимая проверка WEB44. Механический finish и readback в evidence.
