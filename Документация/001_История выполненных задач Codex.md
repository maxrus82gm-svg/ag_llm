# История задач Codex — последние 10 ID

USER GO 04.11.2026. Это короткий индекс, а не место для полных поручений и отчётов. Новый HISTORY ID выдаёт скрипт при сохранении; TASK ID сохраняется. Координатор после независимой проверки обновляет существующую запись и запускает `task_history.py render --apply`.

Полные источники — в `reports/<TASK-ID>/`; адреса и SHA — в `task_record.json`. По умолчанию читать одну запись: `python -B -X utf8 tools/task_history.py read --id H-CODEX-000001`. Список: `python -B -X utf8 tools/task_history.py list --agent codex --last 10`. Команды чтения имеют общий лимит вывода; подробности и порядок веб-планировщика — №18.

<!-- TASK-HISTORY-INDEX:BEGIN -->
| Дата | ID | Задача | Статус / проверка | Адрес подробностей |
| --- | --- | --- | --- | --- |
| 2026-12-11 | `H-CODEX-000073` / `CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001` | Оптимизация холодной подготовки больших диалогов и устранение длительного удержания общей блокировки Workspace. | SUBMITTED / AUTHOR PARTIAL / NOT VERIFIED; independent OPEN | `reports/CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001/task_record.json` |
| 2026-12-10 | `H-CODEX-000072` / `CODEX-WUA-RAW-PUBLICATION-ORDER-20261210-001` | Надёжное сохранение последовательности сообщений и восстановление правильной хронологии истории диалога без миграции. | SUBMITTED / REVIEW PENDING; PARTIAL / #774 RAW order independent RED→GREEN, 16/16 focus, RAW/Tk 106 PASS+5 SKIP, storage 21/21, Turn 30/30; 3 hosted workflows SUCCESS; nested cold lock risk confirmed, baseline context ERROR and loopback/TEST followups OPEN; product not accepted | `reports/CODEX-WUA-RAW-PUBLICATION-ORDER-20261210-001/task_record.json` |
| 2026-12-10 | `H-CODEX-000071` / `ASTRA-WUA-LEGACY-HISTORY-ORDER-20261210-001` | Исследование нестабильной хронологии сообщений Studio и разработка безопасного решения для порядка истории. | SUBMITTED / REVIEW PENDING; PARTIAL / ANALYSIS ONLY; #770 source + 7 key evidence hashes independently reviewed; deterministic defect and context impact supported by Astra evidence; independent Windows replay NOT RUN; owner agreed repair plan, product defect OPEN; M16 and TEST fixture separate OPEN | `reports/ASTRA-WUA-LEGACY-HISTORY-ORDER-20261210-001/task_record.json` |
| 2026-12-10 | `H-CODEX-000070` / `CODEX-WUA-EXTERNAL-API-OFFLINE-20261210-001` | Восстановление External API OFFLINE проверок и корректного допуска облачных моделей к генерации. | SUBMITTED / REVIEW PENDING; PARTIAL / #770 External API scoped VERIFIED PASS 87/87, independent HOME and hosted WUA 666; full STANDARD 137/138 FAIL legacy order; code #770 subsequently included in main #772, not release acceptance; REAL/GUI/private RAW NOT RUN; followups OPEN | `reports/CODEX-WUA-EXTERNAL-API-OFFLINE-20261210-001/task_record.json` |
| 2026-12-09 | `H-CODEX-000069` / `ASTRA-WUA-D7-READONLY-REPAIR-20261209-001` | Восстановление D7 и устранение побочных записей при чтении данных через GET запросы. | SUBMITTED / REVIEW PENDING; PASS / D7 patch scope VERIFIED on #764; 13/13 D7, 51/51 HTTP, S1 18/18, S2 73/73, negative 7/7, D8 1/1; full CI FAIL External API 82/83; author PARTIAL retained | `reports/ASTRA-WUA-D7-READONLY-REPAIR-20261209-001/task_record.json` |
| 2026-12-08 | `H-CODEX-000068` / `CODEX-WUA-RT002-S2-RECOVERY-20261208-001` | Восстановление полного набора RT002 S2 и отрицательных контрольных проверок защитного контура Studio. | SUBMITTED / REVIEW PENDING; AUTHOR PARTIAL / NOT VERIFIED as original submission; successor #764 S2 73/73, negative 7/7 PASS | `reports/CODEX-WUA-RT002-S2-RECOVERY-20261208-001/task_record.json` |
| 2026-12-08 | `H-CODEX-000067` / `CODEX-WUA-RT002-S1-STATIC-20261208-001` | Восстановление статических проверок маршрутов RT002 S1 и дальнейших защитных OFFLINE проверок Studio. | SUBMITTED / REVIEW PENDING; AUTHOR PARTIAL / NOT VERIFIED as original submission; successor #764 S1 18/18 PASS | `reports/CODEX-WUA-RT002-S1-STATIC-20261208-001/task_record.json` |
| 2026-12-08 | `H-CODEX-000066` / `WUA-UNIFIED-API-REAL-20261205-001` | Восстановление внешних API и унификация их подключения через общий редактор моделей Studio. | SUBMITTED / REVIEW PENDING; PARTIAL / #754 independent SSE 11/11, fields 10/10, grouping 6/6; manifest 34+43 payloads, 9 source/257 deps; hosted 134 Python+151 JS PASS, S1 STATIC 13/16 FAIL; REAL/OWNER GUI NOT RUN | `reports/WUA-UNIFIED-API-REAL-20261205-001/task_record.json` |
| 2026-12-04 | `H-CODEX-000065` / `CODEX-WUA-CHAT-STORAGE-REGRESSION-20261204-001` | Исправление регрессии хранения чатов, классификации личных контейнеров и защиты от ошибочной архивации. | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/CODEX-WUA-CHAT-STORAGE-REGRESSION-20261204-001/task_record.json` |
| 2026-12-04 | `H-CODEX-000064` / `CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001` | Стабилизация обычного чата при работе с локальными и облачными моделями и историей. | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/task_record.json` |

<!-- TASK-HISTORY-INDEX:END -->

Старый полный текст сохранён побайтово: `reports/CODEX-TASK-HISTORY-ID-001/preservation/001_История выполненных задач Codex.md`. Снимок не читать целиком на старте. Старые статусы относятся к своим датам; перенос не является новым PASS. Старше десяти — вне рабочего окна, но не удалено из архива.

[[000_Задачи Codex]]

Прежняя связь: [[001_История выполненных задач Codex]].
