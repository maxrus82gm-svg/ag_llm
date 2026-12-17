# История задач Codex — последние 10 ID

USER GO 04.11.2026. Это короткий индекс, а не место для полных поручений и отчётов. Новый HISTORY ID выдаёт скрипт при сохранении; TASK ID сохраняется. Координатор после независимой проверки обновляет существующую запись и запускает `task_history.py render --apply`.

Полные источники — в `reports/<TASK-ID>/`; адреса и SHA — в `task_record.json`. По умолчанию читать одну запись: `python -B -X utf8 tools/task_history.py read --id H-CODEX-000001`. Список: `python -B -X utf8 tools/task_history.py list --agent codex --last 10`. Команды чтения имеют общий лимит вывода; подробности и порядок веб-планировщика — №18.

<!-- TASK-HISTORY-INDEX:BEGIN -->
| Дата | ID | Задача | Статус / проверка | Адрес подробностей |
| --- | --- | --- | --- | --- |
| 2026-12-17 | `H-CODEX-000090` / `ASTRA-WUA-CHAT-HDD-LATENCY-20261217-001` | Задержки чата и выбора модели на HDD, продолжение H-CODEX-000089 | SUBMITTED / REVIEW PENDING; REVISE / №15. При отказе чтения учёта видимый выбор расходится с записью. Enter во время сохранения передаёт старый ID. CASE-10 частичный, CASE-04 улучшена медиана. | `reports/ASTRA-WUA-CHAT-HDD-LATENCY-20261217-001/task_record.json` |
| 2026-12-17 | `H-CODEX-000089` / `ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001` | Снять искусственные лимиты длинного диалога и закрыть 31 проверку чата, EVM и локальных моделей Студии Нейрополис | SUBMITTED / REVIEW PENDING; REVISE / №13. Отказ по резервному окну без данных каталога. Замечания №06.1 сведены отдельно. Новый №32 после сдачи. Windows OFFLINE 3/3, приёмка открыта. | `reports/ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001/task_record.json` |
| 2026-12-16 | `H-CODEX-000088` / `ASTRA-WUA-STUDIO-RELEASE-20261216-001` | Реестр реализованных возможностей Студии и перенос принятых пунктов из планов №37 и №24 | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/ASTRA-WUA-STUDIO-RELEASE-20261216-001/task_record.json` |
| 2026-12-16 | `H-CODEX-000087` / `ASTRA-WUA-CHAT-RECOVERY-LATENCY-20261216-001` | Надёжное восстановление ответа и ускорение открытия длинного чата, отправки и полной выдачи в Студии | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/ASTRA-WUA-CHAT-RECOVERY-LATENCY-20261216-001/task_record.json` |
| 2026-12-15 | `H-CODEX-000086` / `ASTRA-WUA-CHAT-RAM-RECOVERY-20261215-001` | Комплексная оптимизация обычного чата Студии, ускорение отправки и потоковых ответов, работа истории в оперативной памяти и фоновое сохранение | SUBMITTED / REVIEW PENDING; REVISE / Пункты 10 и 11. После RAW возможен UNKNOWN с черновиком, на 17-м ключе вытесняется остаток. Windows CI 3/3, STANDARD с владельцем открыт. | `reports/ASTRA-WUA-CHAT-RAM-RECOVERY-20261215-001/task_record.json` |
| 2026-12-15 | `H-CODEX-000085` / `ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001` | Ускорить появление первого текста в обычном чате и проверить поток, смену модели и ошибки отправки | SUBMITTED / REVIEW PENDING; PARTIAL / 192 отправки пересчитаны. Начало раньше, весь длинный ответ позже. В CI 8 UI-тестов H85. Проверки в Chrome и REAL открыты. | `reports/ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001/task_record.json` |
| 2026-12-15 | `H-CODEX-000084` / `ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001` | Нейрополис — устойчивость отображения истории обычного чата при обрыве сетевого соединения во время проверки состояния | SUBMITTED / REVIEW PENDING; PARTIAL / История после F5 при обрыве. Edge по данным Астры, 23 теста H84 в CI. Повторить сравнение ID в Chrome и Edge. | `reports/ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001/task_record.json` |
| 2026-12-14 | `H-CODEX-000083` / `ASTRA-WUA-CHAT-HISTORY-LOOKUP-20261214-001` | ASTRA-WUA-CHAT-HISTORY-LOOKUP-20261214-001 | SUBMITTED / REVIEW PENDING; REVISE / Пункты 06 и 08 прошли. При обрыве до ответа статуса после F5 видны 0/50 без ↻, пункт 09. Node и Edge, №806 CI 3/3. STANDARD открыт. | `reports/ASTRA-WUA-CHAT-HISTORY-LOOKUP-20261214-001/task_record.json` |
| 2026-12-14 | `H-CODEX-000082` / `ASTRA-WUA-CHAT-ECHO-PAGINATION-20261214-001` | ASTRA-WUA-CHAT-ECHO-PAGINATION-20261214-001 | SUBMITTED / REVIEW PENDING; REVISE / Пункт 06 прошёл в Node и Edge. После F5 при 503 скрываются 50 загруженных сообщений, пункт 08. №804 CI 3/3. Исправление H83. | `reports/ASTRA-WUA-CHAT-ECHO-PAGINATION-20261214-001/task_record.json` |
| 2026-12-13 | `H-CODEX-000081` / `ASTRA-WUA-CHAT-ECHO-CLOUD-STREAM-20261213-001` | CHAT-ONLY AMENDMENT 1 — SHA-256 `8572781c541c02ec0b0bf47b0182f00ce6bafade9737b68ff72185eb5f30bc5d` | SUBMITTED / REVIEW PENDING; REVISE / №801 CI 3/3. При загрузке истории до подтверждения пропадает реплика. Node и Edge, №06.1 п. 06. STANDARD открыт. | `reports/ASTRA-WUA-CHAT-ECHO-CLOUD-STREAM-20261213-001/task_record.json` |
<!-- TASK-HISTORY-INDEX:END -->

Старый полный текст сохранён побайтово: `reports/CODEX-TASK-HISTORY-ID-001/preservation/001_История выполненных задач Codex.md`. Снимок не читать целиком на старте. Старые статусы относятся к своим датам; перенос не является новым PASS. Старше десяти — вне рабочего окна, но не удалено из архива.

[[000_Задачи Codex]]

Прежняя связь: [[001_История выполненных задач Codex]].
