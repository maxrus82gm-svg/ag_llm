# История задач Codex — последние 10 ID

USER GO 04.11.2026. Это короткий индекс, а не место для полных поручений и отчётов. Новый HISTORY ID выдаёт скрипт при сохранении; TASK ID сохраняется. Координатор после независимой проверки обновляет существующую запись и запускает `task_history.py render --apply`.

Полные источники — в `reports/<TASK-ID>/`; адреса и SHA — в `task_record.json`. По умолчанию читать одну запись: `python -B -X utf8 tools/task_history.py read --id H-CODEX-000001`. Список: `python -B -X utf8 tools/task_history.py list --agent codex --last 10`. Команды чтения имеют общий лимит вывода; подробности и порядок веб-планировщика — №18.

<!-- TASK-HISTORY-INDEX:BEGIN -->
| Дата | ID | Задача | Статус / проверка | Адрес подробностей |
| --- | --- | --- | --- | --- |
| 2026-12-03 | `H-CODEX-000062` / `CODEX-WUA-COLIBRI-M1-11-CHAT-ADMISSION-20261203-001` | Завершение штатного допуска локальных LLM к генерации в Neuropolis Studio. | SUBMITTED / REVIEW PENDING; PASS / exact #745 scoped independent Windows OFFLINE CI 47170858683: 52/52 manifest, 65 Python executions +145 UI PASS; M1-11 PARTIAL / capacity BLOCKED; GUI/LIVE NOT RUN; separate RT002 S1 STATIC FAIL | `reports/CODEX-WUA-COLIBRI-M1-11-CHAT-ADMISSION-20261203-001/task_record.json` |
| 2026-12-03 | `H-CODEX-000061` / `CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001` | Надёжная фиксация состояния подключения Colibri при конкурирующих операциях. | SUBMITTED / REVIEW PENDING; PASS / exact #741 scoped Windows OFFLINE CI 47029950525: manifest 32/32, H59/H60 original oracles, 62 Python, 26 launcher PASS; GUI/loaded build/LIVE NOT RUN; MVP1 OPEN | `reports/CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001/task_record.json` |
| 2026-12-02 | `H-CODEX-000060` / `CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001` | Устранение гонки автоматического восстановления подключения Colibri Bridge. | SUBMITTED / REVIEW PENDING; FAIL / exact H60 CI 46940140478: H59 oracle, 115 Python, 144 UI PASS; launcher 2 FAIL/2 ERROR (environment), trust race FAIL; H61 successor scoped PASS; GUI/LIVE OPEN | `reports/CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001/task_record.json` |
| 2026-12-02 | `H-CODEX-000059` / `CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001` | Восстановление локального каталога чата и автоматического подключения Colibri Bridge — E2/E3 + B1. | SUBMITTED / REVIEW PENDING; FAIL / exact H59 independent CI 46933234477: 109 Python + 144 UI PASS, slow probe race FAIL; successor H60/H61 replay PASS, historical FAIL preserved; GUI/LIVE OPEN | `reports/CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001/task_record.json` |
| 2026-12-01 | `H-CODEX-000058` / `CODEX-WUA-MODEL-PICKER-FILTER-20261201-001` | Завершение E2 — исключение отключённых моделей из всех селекторов чата Neuropolis Studio. | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/CODEX-WUA-MODEL-PICKER-FILTER-20261201-001/task_record.json` |
| 2026-12-01 | `H-CODEX-000057` / `CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001` | Единый реестр моделей Neuropolis Studio — E2/E3. | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001/task_record.json` |
| 2026-12-01 | `H-CODEX-000056` / `CODEX-WUA-UNIFIED-API-CHAT-20261201-001` | Подключение внешних API к единому чату Neuropolis Studio. | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/CODEX-WUA-UNIFIED-API-CHAT-20261201-001/task_record.json` |
| 2026-11-30 | `H-CODEX-000055` / `CODEX-WUA-D7-READONLY-RECOVERY-20261130-001` | Устранение регрессии D7 — сохранение неизменности хранилища при чтении истории чатов Neuropolis Studio | SUBMITTED / REVIEW PENDING; NOT VERIFIED | `reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001/task_record.json` |
| 2026-11-30 | `H-CODEX-000054` / `CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001` | Независимая инженерная проверка оснастки внешних API и восстановление тестового барьера S2 | SUBMITTED / REVIEW PENDING; PARTIAL / Original FAIL; patched bounded independent OFFLINE PASS; hosted CI, GUI, S1 FULL and LIVE HOLD pending | `reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/task_record.json` |
| 2026-11-30 | `H-CODEX-000053` / `CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001` | Комплексная диагностика устойчивости подключения локальных LLM к Студии Нейрополис | SUBMITTED / REVIEW PENDING; PARTIAL / Independent targeted diagnostic PASS; product recovery FAIL; full independent suite and runtime attestation NOT RUN | `reports/CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001/task_record.json` |
<!-- TASK-HISTORY-INDEX:END -->

Старый полный текст сохранён побайтово: `reports/CODEX-TASK-HISTORY-ID-001/preservation/001_История выполненных задач Codex.md`. Снимок не читать целиком на старте. Старые статусы относятся к своим датам; перенос не является новым PASS. Старше десяти — вне рабочего окна, но не удалено из архива.

[[000_Задачи Codex]]

Прежняя связь: [[001_История выполненных задач Codex]].
