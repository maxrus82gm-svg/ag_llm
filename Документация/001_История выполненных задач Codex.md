# История задач Codex — последние 10 ID

USER GO 04.11.2026. Это короткий индекс, а не место для полных поручений и отчётов. Новый HISTORY ID выдаёт скрипт при сохранении; TASK ID сохраняется. Координатор после независимой проверки обновляет существующую запись и запускает `task_history.py render --apply`.

Полные источники — в `reports/<TASK-ID>/`; адреса и SHA — в `task_record.json`. По умолчанию читать одну запись: `python -B -X utf8 tools/task_history.py read --id H-CODEX-000001`. Список: `python -B -X utf8 tools/task_history.py list --agent codex --last 10`. Команды чтения имеют общий лимит вывода; подробности и порядок веб-планировщика — №18.

<!-- TASK-HISTORY-INDEX:BEGIN -->
| Дата | ID | Задача | Статус / проверка | Адрес подробностей |
| --- | --- | --- | --- | --- |
| 2026-12-14 | `H-CODEX-000083` / `ASTRA-WUA-CHAT-HISTORY-LOOKUP-20261214-001` | ASTRA-WUA-CHAT-HISTORY-LOOKUP-20261214-001 | SUBMITTED / REVIEW PENDING; REVISE / Пункты 06 и 08 прошли. При обрыве до ответа статуса после F5 видны 0/50 без ↻, пункт 09. Node и Edge, №806 CI 3/3. STANDARD открыт. | `reports/ASTRA-WUA-CHAT-HISTORY-LOOKUP-20261214-001/task_record.json` |
| 2026-12-14 | `H-CODEX-000082` / `ASTRA-WUA-CHAT-ECHO-PAGINATION-20261214-001` | ASTRA-WUA-CHAT-ECHO-PAGINATION-20261214-001 | SUBMITTED / REVIEW PENDING; REVISE / Пункт 06 прошёл в Node и Edge. После F5 при 503 скрываются 50 загруженных сообщений, пункт 08. №804 CI 3/3. Исправление H83. | `reports/ASTRA-WUA-CHAT-ECHO-PAGINATION-20261214-001/task_record.json` |
| 2026-12-13 | `H-CODEX-000081` / `ASTRA-WUA-CHAT-ECHO-CLOUD-STREAM-20261213-001` | CHAT-ONLY AMENDMENT 1 — SHA-256 `8572781c541c02ec0b0bf47b0182f00ce6bafade9737b68ff72185eb5f30bc5d` | SUBMITTED / REVIEW PENDING; REVISE / №801 CI 3/3. При загрузке истории до подтверждения пропадает реплика. Node и Edge, №06.1 п. 06. STANDARD открыт. | `reports/ASTRA-WUA-CHAT-ECHO-CLOUD-STREAM-20261213-001/task_record.json` |
| 2026-12-13 | `H-CODEX-000080` / `ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001` | Порядок завершения параллельных проверок модели в EVM | SUBMITTED / REVIEW PENDING; PASS / WEB_51 №795 · порядок диагностики EVM OFFLINE, Windows CI 3/3 и Edge. Ручная приёмка STANDARD открыта. | `reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/task_record.json` |
| 2026-12-13 | `H-CODEX-000079` / `ASTRA-WUA-H78-CHECK-RESULT-20261213-001` | Исправление отказа Colibri READ_ONLY и отображения последнего результата диагностики EVM. | SUBMITTED / REVIEW PENDING; REVISE / WEB_51 №793 · CI 3/3. H78 OFFLINE исправлено. Поздняя запись A вытесняет B в 15/15. STANDARD UX открыт. | `reports/ASTRA-WUA-H78-CHECK-RESULT-20261213-001/task_record.json` |
| 2026-12-13 | `H-CODEX-000078` / `ASTRA-WUA-EVM-PROFILE-TREE-CHECK-20261213-001` | Нейрополис / EVM — дерево провайдеров, профили API, управление видимостью моделей, роли и единая диагностика генерации. | SUBMITTED / REVIEW PENDING; REVISE / WEB_51 №791. H77 OFFLINE исправлено. Windows CI 2/3. Colibri READ_ONLY вернул 200 вместо 409. После отказа и тайм-аута окно повторяет старый ответ. STANDARD UX OPEN. | `reports/ASTRA-WUA-EVM-PROFILE-TREE-CHECK-20261213-001/task_record.json` |
| 2026-12-12 | `H-CODEX-000077` / `ASTRA-WUA-API-PROFILES-UX-20261212-001` | Нейрополис / EVM — общий профиль API, проверка подключения и выбор моделей для чата и блюпринтов | SUBMITTED / REVIEW PENDING; REVISE / WEB_50 №788. Windows CI 3/3, HTTP 7/7. Расходятся профили двух окон при сохранении, шаблон сбрасывает отказ ключа. STANDARD UX OPEN. | `reports/ASTRA-WUA-API-PROFILES-UX-20261212-001/task_record.json` |
| 2026-12-12 | `H-CODEX-000076` / `ASTRA-WUA-API-CONSTRUCTOR-INTEGRATION-20261212-001` | ASTRA — Интеграция универсального конструктора API и исправлений безопасности TurnService | SUBMITTED / REVIEW PENDING; PASS / WEB_50 №784 OFFLINE E1/H33/H74, Windows CI 3/3. STANDARD UX, дополнительные Cloud.ru, отмена и symlink OPEN. REAL NOT RUN | `reports/ASTRA-WUA-API-CONSTRUCTOR-INTEGRATION-20261212-001/task_record.json` |
| 2026-12-11 | `H-CODEX-000075` / `ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001` | ASTRA — Универсальный конструктор API Neuropolis Studio | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/task_record.json` |
| 2026-12-11 | `H-CODEX-000074` / `CODEX-WUA-H73-AST-RECONCILIATION-20261211-001` | Завершение технической приёмки оптимизации RAW/Turn и восстановление защитных проверок S2. | SUBMITTED / REVIEW PENDING; PARTIAL / Original H74 VERIFIED FAIL (3 PASS/2 RED); supplement #777 e3a9be06 scoped independent HOME OFFLINE 125/125 PASS; S1 18/18, S2 73/73, Safety 7/7, N08 expected RED, cold1024 peer 124 ms; hosted/full release, GUI/REAL and residual gates OPEN. | `reports/CODEX-WUA-H73-AST-RECONCILIATION-20261211-001/task_record.json` |
<!-- TASK-HISTORY-INDEX:END -->

Старый полный текст сохранён побайтово: `reports/CODEX-TASK-HISTORY-ID-001/preservation/001_История выполненных задач Codex.md`. Снимок не читать целиком на старте. Старые статусы относятся к своим датам; перенос не является новым PASS. Старше десяти — вне рабочего окна, но не удалено из архива.

[[000_Задачи Codex]]

Прежняя связь: [[001_История выполненных задач Codex]].
