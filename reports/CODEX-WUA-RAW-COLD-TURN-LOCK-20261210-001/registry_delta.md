# Дельта накопительного реестра №36.4

Для WEB_49. Дополнение к H72. Повтор из восстановленного пакета на HDD дал [12/12](evidence/rebuilt-hdd/target.txt). Сохранены существующие методы, фикстуры, исторические отказы и отрицательные контроли. Общий реестр остаётся на стороне координатора. Применять вместе с профилями №36.1–36.5 при изменении границ Workspace, RAW, заголовка, подготовки контекста и жизненного цикла Turn. Все новые проверки постоянные, Windows OFFLINE. Среда и точные команды приведены в [инструкции](commands.md). Не требуются ключи, платные запросы и данные владельца.

## Новые проверки

| Полный selector | Что должно наблюдаться |
|---|---|
| `test_ultra_chat_storage.PublicationOrderTests.test_directory_replacement_then_second_change_retries_preparation_only_once` | Подмена каталога и следующий импорт. Только одна повторная подготовка, проверен итоговый максимум. |
| `test_ultra_chat_storage.PublicationOrderTests.test_duplicate_import_after_preparation_refuses_before_reserving` | Дубль после подготовки, отказ до резервирования. |
| `test_web_alarm_ultra_chat_turn_service.TurnTests.test_assistant_recovery_prepares_again_without_dispatch_after_reserve` | Сбой после резерва ответа. Новый сервис получает 1 и 3, без второго исполнения. |
| `test_web_alarm_ultra_chat_turn_service.TurnTests.test_authority_and_workspace_identity_rechecked_after_preparation` | Смена workspace_id и запрет корня. Чтение и публикация ограничены правами. |
| `test_web_alarm_ultra_chat_turn_service.TurnTests.test_cold_turn_allows_other_process_to_publish_before_read_resumes` | События на настоящем чтении. Процесс-сосед захватывает байт и проверяет запись до продолжения. |
| `test_web_alarm_ultra_chat_turn_service.TurnTests.test_eviction_and_changed_raw_between_preparation_and_acceptance` | Вытеснение, смена RAW при том же размере и mtime, переименование, повтор и GET. |
| `test_web_alarm_ultra_chat_turn_service.TurnTests.test_other_writer_enters_same_chat_during_preparation_and_result_is_revalidated` | Второй поток пишет в другой Workspace и тот же чат. Номера 1…4. |
| `test_web_alarm_ultra_chat_turn_http.PublicationRecoveryTests.test_colibri_pending_answer_reconciles_cancels_or_replays_without_resend` | Сохранённый Colibri-ответ завершается через reconcile, cancel и replay с одним POST. |
| `test_web_alarm_ordinary_application.ApplicationTests.test_freeze_checks_new_history_after_preparation_and_before_dispatch` | Изменившаяся история запрещает устаревший freeze до токена и транспорта. |
| `test_web_alarm_ordinary_application.PublicationRecoveryTests.test_ordinary_stored_result_recovery_prepares_without_new_transport` | Восстановление уже полученного Ordinary-ответа без повторной отправки. |
| `test_web_alarm_agent_chat.AgentChatTests.test_agent_terminal_recovers_after_raw_publication_without_reexecution` | Agent после потери подтверждения опубликованного RAW, без повторного исполнения. |
| `test_web_alarm_ultra_chat_s5_recovery.RecoveryTests.test_cancel_settles_already_durable_answer_after_publication_failure` | Cancel после ошибки публикации завершает уже сохранённый результат. |

[Первый RED](evidence/development/red.txt) подтверждает занятый байт. [Полный RED](evidence/after-ssd/red-full.txt) на исходном production с итоговыми тестами дал 11 FAIL и 1 ERROR WorkspaceBusyError в одновременной записи. [GREEN](evidence/after-ssd/target.txt) 12/12. Отдельно проверять обе трассы stall, обычную большую нагрузку и горячий путь по [методике](performance.md). Тайминги стенда не использовать как жёсткий порог CI.

## Фактический сбор на итоговых исходниках

Строки пересекаются. В частности, target входит в более широкие профили, оба JS используют общие тесты. В таблице приведены количества проверок и код процесса. JSON рядом с каждым логом содержит фактическую команду и отпечатки. Полный учёт разработки, измерений и отрицательных опытов дан в [матрице](evidence/matrix.json).

| Профиль | PASS | FAIL | ERROR | SKIP | Exit |
|---|---:|---:|---:|---:|---:|
| [activation](evidence/after-ssd/activation.txt) | 3 | 0 | 0 | 0 | 0 |
| [agent](evidence/after-ssd/agent.txt) | 105 | 0 | 0 | 1 | 0 |
| [bridge](evidence/after-ssd/bridge.txt) | 31 | 0 | 0 | 0 | 0 |
| [colibri](evidence/after-ssd/colibri.txt) | 14 | 0 | 0 | 0 | 0 |
| [context](evidence/after-ssd/context.txt) | 28 | 0 | 1 | 0 | 1 |
| [d7d8](evidence/after-ssd/d7d8.txt) | 18 | 0 | 0 | 0 | 0 |
| [external-controls](evidence/after-ssd/external-controls.txt) | 7 | 1 | 0 | 0 | 1 |
| [external-serial](evidence/after-ssd/external-serial.txt) | 86 | 1 | 0 | 0 | 1 |
| [green-all](evidence/after-ssd/green-all.txt) | 1 | 0 | 0 | 0 | 0 |
| [green-final](evidence/after-ssd/green-final.txt) | 18 | 0 | 0 | 0 | 0 |
| [green-guard](evidence/after-ssd/green-guard.txt) | 1 | 0 | 0 | 0 | 0 |
| [green-original](evidence/after-ssd/green-original.txt) | 1 | 0 | 0 | 0 | 0 |
| [green-rollback](evidence/after-ssd/green-rollback.txt) | 1 | 0 | 0 | 0 | 0 |
| [h70-controls](evidence/after-ssd/h70-controls.txt) | 2 | 0 | 0 | 0 | 0 |
| [js-standard](evidence/after-ssd/js-standard.txt) | 151 | 0 | 0 | 0 | 0 |
| [js](evidence/after-ssd/js.txt) | 228 | 0 | 0 | 0 | 0 |
| [launcher](evidence/after-ssd/launcher.txt) | 61 | 0 | 0 | 0 | 0 |
| [ordinary](evidence/after-ssd/ordinary.txt) | 56 | 0 | 0 | 0 | 0 |
| [raw](evidence/after-ssd/raw.txt) | 108 | 0 | 0 | 5 | 0 |
| [s1](evidence/after-ssd/s1.txt) | 18 | 0 | 0 | 0 | 0 |
| [s2](evidence/after-ssd/s2.txt) | 72 | 1 | 0 | 0 | 1 |
| [s4-s5](evidence/after-ssd/s4-s5.txt) | 30 | 0 | 0 | 0 | 0 |
| [s5-normal](evidence/after-ssd/s5-normal.txt) | 1 | 0 | 0 | 0 | 0 |
| [safety](evidence/after-ssd/safety.txt) | 6 | 1 | 0 | 0 | 1 |
| [smoke](evidence/after-ssd/smoke.txt) | 5 | 0 | 0 | 0 | 0 |
| [standard](evidence/after-ssd/standard.txt) | 142 | 0 | 0 | 0 | 0 |
| [target](evidence/after-ssd/target.txt) | 12 | 0 | 0 | 0 | 0 |
| [turn](evidence/after-ssd/turn.txt) | 36 | 0 | 0 | 0 | 0 |
| [web-storage](evidence/after-ssd/web-storage.txt) | 21 | 0 | 0 | 0 | 0 |

- green-original, green-all и green-rollback повторяют H71 в STANDARD, включая равные часы и откат. green-guard использует защищённую полную раскладку. green-final повторяет выбранные H72 и новые проверки storage. RAW и Web покрывают legacy, пагинацию, последовательность, чужие identity, повреждения, no-follow и межпроцессные аварии. S4b/S5 включает recovery, проверки физической защиты с [шестью ожидаемыми отказами](evidence/after-ssd/s4-s5.guard) и независимую проверку capability. GET и отказ доступа проверяются в существующих группах и target.
- S1 — STATIC. S2 — все 73 core без фильтра, приватный provenance не запускался. Четыре строки FAIL связаны с одним новым расхождением утверждённого AST. В N08 исходная проверка не проходит до инъекции. Повторить все четыре после независимого решения по границе. Нельзя считать наблюдение графа зелёным S2. На базе пройдены [S2](evidence/before-ssd/base-s2.txt), [safety](evidence/before-ssd/base-safety.txt), проверка External и N08 в [контрольной группе](evidence/before-ssd/base-boundary.txt). В той же группе сохранён исходный ERROR допуска контекста.
- SKIP перечислены по именам в матрице. Пять Windows symlink требуют недоступной привилегии, один Agent legacy предназначен для POSIX. Junction проверен. Не менять права для снятия SKIP. Приватные данные, реальный запуск оператора, полный discovery, внешняя сеть, CI и независимая приёмка остаются NOT RUN.
- Start_WebAlarm_Standard.cmd и Start_WebAlarm_Test.cmd неизменны побайтно. Launcher проверяет штатный STANDARD self-test, target/root, профиль, отказ, маркировку, границы TEST. activation выполняет настоящий TEST CMD в одноразовой копии с синтетическим чатом, проверяет отказ при отсутствии конфигурации и очистку тестовой среды. Действующий STANDARD владельца не переключался.

## Чувствительность и история разработки

В одноразовой x все пять мутаций дали адресный FAIL с exit 1 и проверкой возврата исходных байтов. Сосед обнаружил [занятый lock](evidence/after-ssd/neg-lock.txt). Доверие одной подсказке скрыло [дубль](evidence/after-ssd/neg-stale.txt). Отключение удержания подсказок вернуло [холодное чтение под lock](evidence/after-ssd/neg-evict.txt). [Повтор исполнения](evidence/after-ssd/neg-dispatch.txt) пойман по счётчику. [Пропуск подготовки Agent](evidence/after-ssd/neg-agent.txt) обнаружен по фазе. Одноимённые *.mutation.json содержат selector, причину и три хеша.

Первый вариант [Ordinary-теста](evidence/first-ordinary-test.txt) использовал неподходящую фикстуру. [recovery-new](evidence/development/recovery-new.txt) дал KeyError provider_mode. В [recovery-check](evidence/development/recovery-check.txt) и [focus](evidence/development/focus.txt) поздний импорт протокола под временным mock приводил к ошибке проверки OAuth. Тест использует существующий синтетический протокол в отдельном классе, импорт при сборе. [Порядок](evidence/development/protocol-order.txt), Ordinary, STANDARD и итоговый target прошли. Сетевая защита не ослаблялась. Промежуточный [патч](evidence/pilot.patch) и замеры development предназначены только для истории. Для переноса применять исключительно [итоговую дельту](raw-cold.patch).
