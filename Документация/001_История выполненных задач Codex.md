# История задач Codex — последние 10 ID

USER GO 04.11.2026. Это короткий индекс, а не место для полных поручений и отчётов. Новый HISTORY ID выдаёт скрипт при сохранении; TASK ID сохраняется. Координатор после независимой проверки обновляет существующую запись и запускает `task_history.py render --apply`.

Полные источники — в `reports/<TASK-ID>/`; адреса и SHA — в `task_record.json`. По умолчанию читать одну запись: `python -B -X utf8 tools/task_history.py read --id H-CODEX-000001`. Список: `python -B -X utf8 tools/task_history.py list --agent codex --last 10`. Команды чтения имеют общий лимит вывода; подробности и порядок веб-планировщика — №18.

<!-- TASK-HISTORY-INDEX:BEGIN -->
| Дата | ID | Задача | Статус / проверка | Адрес подробностей |
| --- | --- | --- | --- | --- |
| 2026-12-20 | `H-CODEX-000093` / `SOL-WUA-UI-SPLIT-20261220-001` | Разделить интерфейс Студии на модули без изменения поведения и внешнего вида | SUBMITTED / REVIEW PENDING; PARTIAL / WEB_57 · №954 UI и 355 JS, 98 Python UI, 10 журналов браузеров подтверждены. Stage3 Windows 50623147441 FAIL при импорте httpx. FOLLOWUP-WUA-H93-CI-001 OPEN. | `reports/SOL-WUA-UI-SPLIT-20261220-001/task_record.json` |
| 2026-12-20 | `H-CODEX-000092` / `ASTRA-WUA-CHAT-EVM-FOLLOWUP-20261220-001` | Продолжение H91 — видимость и производительность обычного чата | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/ASTRA-WUA-CHAT-EVM-FOLLOWUP-20261220-001/task_record.json` |
| 2026-12-20 | `H-CODEX-000091` / `ASTRA-WUA-CHAT-EVM-REGRESSION-20261217-001` | Исправить ограничения контекста, смену и проверку моделей, восстановление и прокрутку чата и закрепить все случаи WEB_56 в автотестах | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/ASTRA-WUA-CHAT-EVM-REGRESSION-20261217-001/task_record.json` |
| 2026-12-17 | `H-CODEX-000090` / `ASTRA-WUA-CHAT-HDD-LATENCY-20261217-001` | Задержки чата и выбора модели на HDD, продолжение H-CODEX-000089 | SUBMITTED / REVIEW PENDING; REVISE / №15. При отказе чтения учёта видимый выбор расходится с записью. Enter во время сохранения передаёт старый ID. CASE-10 частичный, CASE-04 улучшена медиана. | `reports/ASTRA-WUA-CHAT-HDD-LATENCY-20261217-001/task_record.json` |
| 2026-12-17 | `H-CODEX-000089` / `ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001` | Снять искусственные лимиты длинного диалога и закрыть 31 проверку чата, EVM и локальных моделей Студии Нейрополис | SUBMITTED / REVIEW PENDING; REVISE / №13. Отказ по резервному окну без данных каталога. Замечания №06.1 сведены отдельно. Новый №32 после сдачи. Windows OFFLINE 3/3, приёмка открыта. | `reports/ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001/task_record.json` |
| 2026-12-16 | `H-CODEX-000088` / `ASTRA-WUA-STUDIO-RELEASE-20261216-001` | Реестр реализованных возможностей Студии и перенос принятых пунктов из планов №37 и №24 | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/ASTRA-WUA-STUDIO-RELEASE-20261216-001/task_record.json` |
| 2026-12-16 | `H-CODEX-000087` / `ASTRA-WUA-CHAT-RECOVERY-LATENCY-20261216-001` | Надёжное восстановление ответа и ускорение открытия длинного чата, отправки и полной выдачи в Студии | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/ASTRA-WUA-CHAT-RECOVERY-LATENCY-20261216-001/task_record.json` |
| 2026-12-15 | `H-CODEX-000086` / `ASTRA-WUA-CHAT-RAM-RECOVERY-20261215-001` | Комплексная оптимизация обычного чата Студии, ускорение отправки и потоковых ответов, работа истории в оперативной памяти и фоновое сохранение | SUBMITTED / REVIEW PENDING; REVISE / Пункты 10 и 11. После RAW возможен UNKNOWN с черновиком, на 17-м ключе вытесняется остаток. Windows CI 3/3, STANDARD с владельцем открыт. | `reports/ASTRA-WUA-CHAT-RAM-RECOVERY-20261215-001/task_record.json` |
| 2026-12-15 | `H-CODEX-000085` / `ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001` | Ускорить появление первого текста в обычном чате и проверить поток, смену модели и ошибки отправки | SUBMITTED / REVIEW PENDING; PARTIAL / 192 отправки пересчитаны. Начало раньше, весь длинный ответ позже. В CI 8 UI-тестов H85. Проверки в Chrome и REAL открыты. | `reports/ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001/task_record.json` |
| 2026-12-15 | `H-CODEX-000084` / `ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001` | Нейрополис — устойчивость отображения истории обычного чата при обрыве сетевого соединения во время проверки состояния | SUBMITTED / REVIEW PENDING; PARTIAL / История после F5 при обрыве. Edge по данным Астры, 23 теста H84 в CI. Повторить сравнение ID в Chrome и Edge. | `reports/ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001/task_record.json` |
<!-- TASK-HISTORY-INDEX:END -->

Старый полный текст сохранён побайтово: `reports/CODEX-TASK-HISTORY-ID-001/preservation/001_История выполненных задач Codex.md`. Снимок не читать целиком на старте. Старые статусы относятся к своим датам; перенос не является новым PASS. Старше десяти — вне рабочего окна, но не удалено из архива.

[[000_Задачи Codex]]

Прежняя связь: [[001_История выполненных задач Codex]].
