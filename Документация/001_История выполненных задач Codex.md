# История задач Codex — последние 10 ID

USER GO 04.11.2026. Это короткий индекс, а не место для полных поручений и отчётов. Новый HISTORY ID выдаёт скрипт при сохранении; TASK ID сохраняется. Координатор после независимой проверки обновляет существующую запись и запускает `task_history.py render --apply`.

Полные источники — в `reports/<TASK-ID>/`; адреса и SHA — в `task_record.json`. По умолчанию читать одну запись: `python -B -X utf8 tools/task_history.py read --id H-CODEX-000001`. Список: `python -B -X utf8 tools/task_history.py list --agent codex --last 10`. Команды чтения имеют общий лимит вывода; подробности и порядок веб-планировщика — №18.

<!-- TASK-HISTORY-INDEX:BEGIN -->
| Дата | ID | Задача | Статус / проверка | Адрес подробностей |
| --- | --- | --- | --- | --- |
| 2026-12-23 | `H-CODEX-000098` / `SOL-WUA-GET-DISCONNECT-20261222-001` | Независимо проверить исправление WinError 10053 при обрыве трёх GET и устранить только подтверждённые дефекты этой обработки | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/SOL-WUA-GET-DISCONNECT-20261222-001/task_record.json` |
| 2026-12-22 | `H-CODEX-000097` / `SOL-WUA-OPTIMIZATION-FINAL-20261221-001` | Устранить остаточные замечания и провести итоговую проверку трёх этапов оптимизации WUA | SUBMITTED / REVIEW PENDING; PASS / WEB_59 · №1203 Windows OFFLINE 637/637, SKIP 0. WA4-O, Safety, RealCards и DPAPI подтверждены. Причина прежнего 10053 открыта отдельно. | `reports/SOL-WUA-OPTIMIZATION-FINAL-20261221-001/task_record.json` |
| 2026-12-21 | `H-CODEX-000096` / `SOL-WUA-SERVER-MODEL-ROUTES-20261221-001` | Выделить маршруты подключений и карточек моделей из web_alarm/server.py с сохранением HTTP-контрактов | SUBMITTED / REVIEW PENDING; PASS / WEB_58 · №1175, перенос маршрутов OFFLINE. Три Windows workflow успешны, 115/148 ID проверены независимо, 4 080 пар dispatch и 81 пара HTTP совпали. ROUTES-LOOPBACK-01 открыт. | `reports/SOL-WUA-SERVER-MODEL-ROUTES-20261221-001/task_record.json` |
| 2026-12-21 | `H-CODEX-000095` / `SOL-WUA-ARCHIVE-OPTIMIZATION-AUDIT-20261220-001` | Анализ необходимости хранения архивов тестирования и проверка безопасной оптимизации репозитория | SUBMITTED / REVIEW PENDING; PARTIAL / WEB_57 · Анализ закрыт. 12 008 проверены, три журнала сохранены локально. B/C и UNKNOWN оставлены в Git. 88 оригиналов в C требуют защиты. | `reports/SOL-WUA-ARCHIVE-OPTIMIZATION-AUDIT-20261220-001/task_record.json` |
| 2026-12-20 | `H-CODEX-000094` / `SOL-WUA-CI-ARCHIVE-20261220-001` | Перенести постоянные проверки Windows CI в tools/ci и подготовить безопасную очистку архивов | SUBMITTED / REVIEW PENDING; PARTIAL / WEB_57 · №963 645acd596e21, Safety 50652908154 PASS. Перенос пяти инструментов подтверждён. WA4-O OPEN, из 1 271 пары готовы 34. Индекс сохранён. | `reports/SOL-WUA-CI-ARCHIVE-20261220-001/task_record.json` |
| 2026-12-20 | `H-CODEX-000093` / `SOL-WUA-UI-SPLIT-20261220-001` | Разделить интерфейс Студии на модули без изменения поведения и внешнего вида | SUBMITTED / REVIEW PENDING; PARTIAL / WEB_57 · H93 UI проверен. Stage3 Windows PASS на №961, run 50625550834. Настройка CI ожидает независимой проверки. Web Alarm smoke NOT RUN. | `reports/SOL-WUA-UI-SPLIT-20261220-001/task_record.json` |
| 2026-12-20 | `H-CODEX-000092` / `ASTRA-WUA-CHAT-EVM-FOLLOWUP-20261220-001` | Продолжение H91 — видимость и производительность обычного чата | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/ASTRA-WUA-CHAT-EVM-FOLLOWUP-20261220-001/task_record.json` |
| 2026-12-20 | `H-CODEX-000091` / `ASTRA-WUA-CHAT-EVM-REGRESSION-20261217-001` | Исправить ограничения контекста, смену и проверку моделей, восстановление и прокрутку чата и закрепить все случаи WEB_56 в автотестах | SUBMITTED / REVIEW PENDING; PASS / Только №37.306 на №1203 в STANDARD OFFLINE и ранее принятый №13. Сдача H91 в целом PARTIAL, замечания по времени отдельно. | `reports/ASTRA-WUA-CHAT-EVM-REGRESSION-20261217-001/task_record.json` |
| 2026-12-17 | `H-CODEX-000090` / `ASTRA-WUA-CHAT-HDD-LATENCY-20261217-001` | Задержки чата и выбора модели на HDD, продолжение H-CODEX-000089 | SUBMITTED / REVIEW PENDING; REVISE / №15. При отказе чтения учёта видимый выбор расходится с записью. Enter во время сохранения передаёт старый ID. CASE-10 частичный, CASE-04 улучшена медиана. | `reports/ASTRA-WUA-CHAT-HDD-LATENCY-20261217-001/task_record.json` |
| 2026-12-17 | `H-CODEX-000089` / `ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001` | Снять искусственные лимиты длинного диалога и закрыть 31 проверку чата, EVM и локальных моделей Студии Нейрополис | SUBMITTED / REVIEW PENDING; REVISE / №13. Отказ по резервному окну без данных каталога. Замечания №06.1 сведены отдельно. Новый №32 после сдачи. Windows OFFLINE 3/3, приёмка открыта. | `reports/ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001/task_record.json` |
<!-- TASK-HISTORY-INDEX:END -->

Старый полный текст сохранён побайтово: `reports/CODEX-TASK-HISTORY-ID-001/preservation/001_История выполненных задач Codex.md`. Снимок не читать целиком на старте. Старые статусы относятся к своим датам; перенос не является новым PASS. Старше десяти — вне рабочего окна, но не удалено из архива.

[[000_Задачи Codex]]

Прежняя связь: [[001_История выполненных задач Codex]].
