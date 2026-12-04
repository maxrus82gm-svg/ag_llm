# Дельта №36.4 и Блокировка.md для WEB44

04.12.2026 · Codex 007 · независимый verifier PENDING. Pinned source по карточке и вычисленные локальные хеши тестов/зависимостей, команды и сведения об окружении приведены в [manifest](manifest.json) и [командах](commands.md). Итоговые счётчики и адреса RED/GREEN приведены в [отчёте](report.md).

## №36.4 · кандидаты для штатного реестра

| Сценарий | Постоянный селектор и оракул |
|---|---|
| Обычный UI · приём, переключение, прокрутка | `test_web_alarm_ultra_chat_ui.js`, сценарии `ordinary accepted turn`, `ordinary Turn POST`, `ordinary progress and final messages`. Ассерт на удаление только принятого текста, отключённый Send при UNKNOWN, отсутствие 15-секундного таймера у обычного POST, отдельную занятость нового чата, общий viewport и сохранение позиции. |
| Эвиденс потока и подлинность режима | `test_web_alarm_colibri_standard_wiring.StandardWiringTests.test_long_standard_stream_and_truncated_prefix_reopen_with_one_dispatch_each` проверяет 322 события с итогом SUCCEEDED, 321 с оборванным SSE и UNKNOWN, сохранение полного префикса, reopen/latest и отсутствие второго POST. `test_one_standard_turn_one_post_one_history_and_reopen` закрепляет TEST для явного синтетического STANDARD и доверенные отображаемые имена цели. |
| Папка и безопасность | `test_web_alarm_chat_sidebar.CompactSidebarTests.test_chat_storage_setting_reopens_and_keeps_old_history_and_authority`, `Studio chat folder settings use the existing picker`. Кириллица, пробелы, write token, повторное открытие, старая история, прежняя authority и отказ в TEST. |
| GigaChat · точный отказ | `test_web_alarm_persistent_connection.py::test_crash_owner_fencing_outage_and_unfinished_turn`, `ordinary GigaChat presents the exact safe admission reason`. Проверяются точные `account_owner_live`, `provider_control_request_failed`, сохранение текста и отсутствие нового Send до подтверждения. |
| Usage · пустая история | `test_web_alarm_persistent_connection.py::test_first_workspace_turn_preserves_selection_usage_and_activity`. Пустой валидный Workspace содержит 0 попыток. Для исполненных Turn учитываются только известные счётчики. RED `KeyError: attempts`, затем PASS на исправлении. |
| REAL · локальные модели | Протоколы `real-standard.log` и `real-browser-final.log`. Прямая сверка реального SSE, защиты неполного ответа, маркировки и прокрутки. Нативный GigaChat Send и физическая остановка CUDA остаются OPEN. |

## Блокировка.md · изменения для рассмотрения

- LEGACY-LIVE-01 и LEGACY-CAPACITY-01 · REMOVE PENDING по опубликованному реестру. H63 и H64 подтверждают штатный локальный Send без прежнего общего HOLD и без зависимости от полноты телеметрии. NEXT WEB44 · сверить опубликованный кандидат, независимый gate и затем обновить записи.
- LEGACY-H62-DIALOG-01 · REVIEW / REMOVE PENDING. REAL локальные прогоны этого задания использовали уже доверенный Client без отдельного старого диалога. NEXT WEB44 · принять доказательство только для этого штатного пути.
- LEGACY-WAPI-01 · REVIEW OPEN. Старое имя `ordinary_real_hold` сохранено как совместимый код HTTP, уточнённый фактическим reason. ACTIVE capability нативного GigaChat подтверждена отдельно. NEXT WEB44/OWNER · довести реальный нативный Send в изолированном Workspace. Нативная специальная карточка GigaChat 4 осталась вне scope.

Исходный 15-секундный дедлайн UI — общий технический таймер, ошибочно применённый к долгому запросу. Он снят только для обычного Turn POST. Новых временных запретов не введено.
