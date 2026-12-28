# SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001 — PARTIAL

28.12.2026 · HOME · Сол Макс / Codex 007 · WEB_62: независимая приёмка PENDING.

**Публикация приостановлена:** обязательный штатный GUI Менеджера и доказательство владельца TCP-порта ядра недоступны на текущей среде HOME; сквозной сценарий с двумя Клиентами не подтверждён. Это реальный технический отказ, не новый искусственный запрет. Готовность к main не объявляется.

## Вход и возобновление

Входная карточка B1 проверена штатным check до правок; исходный SHA-256 `7dc1984c1bfaff2ce4495f4a5ca7ffde79152dac050809a1607180001ca57879`. Назначение, TITLE, №37.001–007 и пять нормализованных контрольных хешей совпали. WEB_62 подтвердил базу №1235; Git не читался и не запускался. 154 файла I/Colibri №225 и оба архива W61AB сверены, I/source.json `301de9f7b9e379c39587a7a9a4c62012745155e88279b04c98c1e293de418d09`; старый check_base.py не менялся. Повторный check после PAUSED BY OWNER подтвердил тот же занятый слот. Сохранены исходники, сборки и файлы прогресса; возобновление только после явного GO 28.12.

BLOCK-READ: 6f392d67761b44dfbdafb6784d63aa1cadf2a824 (assigned base; no Git HEAD readback) / 4b66848ec5c9bee1045fc6ff31524d2abc0b173a (normalized local bytes) / NONE. Реестр перечитан; в scope задачи новых искусственных временных блокировок не добавлено. Полная инвентаризация чужих компонентов не проводилась.

Colibri BLOCK-READ: 181ac8ff6e7bd8c16c4c92e4767acbb42dd37ac4 / 4c0524ef78029ac439837665d91bc3fe6aca3b2c / LEGACY-LIVE-01 and LEGACY-CAPACITY-01 REMOVE PENDING (входной снимок).

Среда: DESKTOP-SC96D3U, Windows-11-10.0.26300-SP0, x64, Python сборки 3.12.10, embedded Python 3.13, .NET Framework64 csc, закреплённый Electron из W61AB. Реальные модели, LIVE и внешние сети не использовались; Studio --require-test. Все релизы и профили изолированы, loopback, отдельные тестовые подписи и TLS.

## 01 — установка и настройки · PARTIAL

- Setup.exe: три пресета, независимый выбор ролей, возможность отложить настройку. Для конфигурации Менеджера — существующий защищённый worker, не второй формат настроек. Сохранение не означает запуск, соединение или готовность модели. Показ фактического авто-порта; ошибка не объявляется успехом. Доступно открытие выбранных программ.
- Реальная проверка мастера сохранения: сначала build-03 `invalid_fields` (redirected stdin и Unicode), затем ASCII-escaped JSON и повторный build-04 PASS. В финальном build-05 сохранение конфигурации, авто-порт 65296 и кнопка открытия PASS; запуск ядра отдельно не объявлен. Отмена мастера, пресеты, неверный порт, клавиатура и имитация 1.5x также проверены отдельно.
- Client: прежний PowerShell /setowner получил access denied. Новый CreateDirectoryW с owner + protected DACL, проверка owner/inheritance и независимая исходная ACL-проверка; существующий небезопасный каталог не меняется. Build-03 адресная проверка PASS, build-05 REAL PASS (HTTP 200). Не ослаблялись права доступа.
- Сохранение настроек и K1/K2 grants проверялось через установленный worker; реальное открытие штатного окна, старт ядра и модельная готовность остаются BLOCKED. Полный состав ролей, повторная установка, сохранение данных — см. единую финальную матрицу.

## 02 — GUI и одна цепочка управления ядром · PARTIAL

- `desktop_delivery.py` соединяет штатный desktop_host/setup с ранее существующим стабильным core_supervisor и Delivery; общий защищённый Data/manager-core-v1. Нет второго механизма обмена A/B. Нативная принадлежность PID, TCP и TLS обязательны. Состояние неизвестно при невозможности доказательства.
- Статус, установленная/доступная редакция, дата проверки, причина ожидания, подтверждение, отмена и результат в добавленной UI-панели. Авторизация локального наблюдателя и Клиентов проходит существующий maintenance Gate. Проверки подписи, актуальных полномочий, срока, request_id, квитанций и конфигурации сохранены.
- `open-gui` открывает/переоткрывает только готовую принадлежащую оболочку; конфигурированный профиль не использует старые CLI check/approve/cancel/tick. При pending ядро восстанавливает только supervisor, мастер не активирует посторонние отложенные параметры до восстановления. При конкуренции delivery lock supervisor ждёт без остановки ядра.
- Ручной stop закрывает приём новых задач и ждёт подтверждения сохранённых ответов и idle scheduler, привязка nonce. Права не восстанавливаются из устаревшей staged-конфигурации. Четыре новых SIM regression-проверки отделены от REAL.
- Electron до ready падает 0x80000003 (обычный launcher, отдельный open-gui, прямой изолированный запуск). Трей, сворачивание/закрытие/явный выход при работающей генерации не подтверждены. Windows TCP inventory возвращает ERROR_ACCESS_DENIED (5) даже на собственном синтетическом loopback; защищённый worker не может объявить ядро running. В финальном установленном профиле PID 24472 выдал start/ready, но native-start.log вернул listener_inventory_unavailable; при завершении собственного испытания зарегистрирован exit_confirmed code 0. Причина Electron UNKNOWN, диагностика без отключения sandbox и без обхода native ownership.

## 03 — сборка и итоговые испытания · PARTIAL

Собраны пять отдельных редакций; только build-05 используется для итоговых чисел. H100 не перезаписывался; 01–04 сохранены как первичная диагностика и адресные повторы. Полный `run_checks.cmd` запущен на build-05; exit=1. Не суммируем успехи разных сборок.

### Прежние проверки (checks.py, включая panel_check): 33/38 PASS; FAIL=5, ERROR=0, NOT RUN=0

| Сценарий | Kind | Результат |
|---|---|---|
| Setup.exe x64, Unicode/spaces, embedded runtime | REAL | PASS |
| repeat Setup | REAL | PASS |
| installed launcher status and date | REAL | PASS |
| standalone A reports no update check when a source is absent | REAL | PASS |
| Stop Manager updates the panel on success and rejection | REAL | FAIL |
| real Manager A window, isolated NEUROPOLIS_DEV_PROFILE | REAL | FAIL |
| A exits while an observer retains its process handle | REAL | FAIL |
| current release replaces previous offer and approval | REAL | PASS |
| file source check does not install | REAL | PASS |
| real test HTTPS loopback with private CA | REAL | PASS |
| HTTPS response interrupted, no candidate change | REAL | PASS |
| two work streams, persisted waiting | SIM | PASS |
| cancel and repeated approval ID | SIM | PASS |
| permission revoked | SIM | PASS |
| approval expired | SIM | PASS |
| unknown activity fails closed | SIM | PASS |
| lost confirmation | SIM | PASS |
| insufficient disk space fault injection | SIM | PASS |
| interruption during extraction | SIM | PASS |
| truncated/damaged local package | REAL | PASS |
| untrusted manifest signature | REAL | PASS |
| same-size package corruption | REAL | PASS |
| wrong package signature with correct digest | REAL | PASS |
| interruption after durable journal | SIM | PASS |
| B startup failure, automatic rollback A | SIM | PASS |
| interruption after B starts: no B replay | SIM | PASS |
| permission recheck immediately before replacement | SIM | PASS |
| new work during preparation keeps approval until saved | SIM | PASS |
| missing work evidence during preparation keeps approval without stopping A | SIM | PASS |
| recovery journal exists before stopping A | SIM | PASS |
| revoked after stop, failed A restore remains recoverable | SIM | PASS |
| real A and B, interrupted after B opens, recover once | MIXED | FAIL |
| real A to B restart using simulated saved-work authorization | MIXED | FAIL |
| durable two-stream save event triggers exactly one simulated A to B | SIM | PASS |
| profile/history/settings/rights/generation fixture unchanged | SIM | PASS |
| uninstall releases, preserve profile | REAL | PASS |
| reinstall retains data and replay ledger | REAL | PASS |
| final remove releases | REAL | PASS |
### Gate (review_checks.py): 7/7 PASS; FAIL=0, ERROR=0, NOT RUN=0

| Сценарий | Kind | Результат |
|---|---|---|
| test_cancel_then_new_work | SIM | PASS |
| test_expiry_and_retry | SIM | PASS |
| test_failed_write_not_reported_as_accepted | SIM | PASS |
| test_offer_does_not_survive_success | SIM | PASS |
| test_ready_is_rechecked | SIM | PASS |
| test_revoke_before_acceptance | SIM | PASS |
| test_unverified_ack_cannot_release | SIM | PASS |
### Поставка (deferred_checks.py): 13/14 PASS; FAIL=1, ERROR=0, NOT RUN=0

| Сценарий | Kind | Результат |
|---|---|---|
| durable gate early, duplicate, revoke and monitor | SIM | PASS |
| install Manager,Client | REAL | PASS |
| install Client | REAL | PASS |
| install Studio | REAL | PASS |
| two real Client commits, no early/double core launch | MIXED | FAIL |
| repeat restore/add and retention | REAL | PASS |
| installed Client launch | REAL | PASS |
| installed Studio --require-test | REAL | PASS |
| install Manager | REAL | PASS |
| install Manager,Studio | REAL | PASS |
| install Client,Studio | REAL | PASS |
| install Manager,Client,Studio | REAL | PASS |
| nonempty path and duplicate role refused | REAL | PASS |
| occupied port preserves A | REAL | PASS |
### Дополнительные проверки

| Run | Сценарий | Kind | Итог |
|---|---|---|---|
| gui-manual-05 | local manual drain and nonce binding | SIM | PASS |
| gui-manual-05 | delivery lock contention retains same supervisor | SIM | PASS |
| gui-manual-05 | reopen requires a ready owned GUI | SIM | PASS |
| gui-manual-05 | configured shell cannot recover core transaction | SIM | PASS |
| gui-client-05 | installed Client native protected creation, rejection and startup | REAL | PASS |
| gui-installed-05 | installed Electron shell minimize/close/reopen | REAL | FAIL |
| gui-installed-05 | protected native installed Manager setup/start/check | REAL | FAIL |
| wizard-cancel-05 | setup wizard before installation | REAL | PASS |
| wizard-apply-05 | setup wizard installs and saves Manager configuration | REAL | PASS |
| review-faults-05 | faults | MIXED | PASS |
| review-rollback-05 | rollback | MIXED | FAIL |
| review-reverse-05 | reverse | MIXED | FAIL |
| review-stream-05 | closing K1 stream preserves both transactions | MIXED | FAIL |
| review-nodes-05 | nodes | MIXED | FAIL |
| wizard-keys-retry-05 | Enter, Escape, port, simulated 1.5x layout | MIXED | PASS |

### Сквозной сценарий, отсутствие доказательства

Наличие двух установленных процессов Клиента не означает успешное подключение. Нативные проверки ядра и окно Менеджера не прошли; фактическая цепочка 0/0/1 по двум сохранённым ответам, обратный порядок, SQLite-хеши, отсутствие повторной генерации, выход старого PID до готовности нового, восстановление прав и независимый соседний узел не заявляются как REAL PASS. Все недостигнутые шаги основного сценария — BLOCKED/NOT RUN. Результаты симуляций Gate, восстановления квитанций и контроллера относятся только к их собственному scope. Оригинальные H100 доказательства не заменяют новую сквозную проверку.

Адресный readback после `review-rollback-05`: два реальных Client HTTP процесса были готовы, A зарегистрировал start/ready (PID 13172) и чистый exit_confirmed (code 0). Обе SQLite содержат по одному `failed` request, Gate jobs=0, phase=idle; ответов для хеширования и фактического переключения нет. Core.log: два `Chat failed: WindowsError`. Это наблюдение, не доказательство конкретной причины ошибки запроса. Подтверждён отдельно Win32 5 для TCP inventory и `listener_inventory_unavailable` при штатном запуске. Полный readback в `review-rollback-05/failure-readback.json`.

`review-nodes-05`: пять установленных узлов зарегистрировали ready (локальные PID 17972, 27780, 26136, 41420, 24400), но сценарий закончен FAIL / TimeoutError('False'). Это только readiness-события процессов, не доказательство ownership или независимого адресного обновления. `review-stream-05` и `review-reverse-05` также FAIL до подтверждённого сохранения ответов. `review-faults-05` — MIXED PASS, включая отказ записи квитанции до отправки, последующий retry и изоляцию чужого node prefix; не заменяет REAL end-to-end.

## Финальные артефакты (локально, не публиковать бинарники)

| Путь относительно R | SHA-256 | Байт |
|---|---|---:|
| `_ultra_agent_test/W61D/run/w62gui/build-05/Setup.exe` | `1c3548cf2be5e33fb7bc63362a07b87de3472a4145d8ad59aeee124c6122a6f1` | 247153152 |
| `_ultra_agent_test/W61D/run/w62gui/build-05/NeuropolisDelivery.exe` | `b51deafcca21a2b3845c152b49ad7363a8f4d2cda869da43561821995c99d364` | 11776 |
| `_ultra_agent_test/W61D/run/w62gui/build-05/packages/A/package.zip` | `b198081ddab8cc40de6f57b9190ac88a6144dc1655628501fbf2ed30dc77fe27` | 186901800 |
| `_ultra_agent_test/W61D/run/w62gui/build-05/packages/B/package.zip` | `48da208e0c284b6dda00c39f70cab52ee98f68e84e56b81e218ef49e55de23e4` | 186901801 |
| `_ultra_agent_test/W61D/run/w62gui/build-05/role-packages/Client/package.zip` | `621e2ffda5f5f97e591799e2b57b579cd0cb52073637e828793d51f4711f53ae` | 12170786 |
| `_ultra_agent_test/W61D/run/w62gui/build-05/role-packages/Studio/package.zip` | `a2b5b56b009da4b824b45438ac182b2884a7622336ccf82c639e4c848b7e7f6f` | 25063714 |

Манифест содержит также хеши подписей, метаданных пакетов и исходников. Не смешивать тестовую trust разных сборок, не публиковать ключи.

## Воспроизведение

Из R, на подтверждённой базе №1235 и с тем же закреплённым входом, создать свежий прямой дочерний путь `_ultra_agent_test/W61D/run/w62gui/build-NEW`, выставить `W61D_BUILD_DIR`, `TEMP/TMP` внутри теста и `PYTHONDONTWRITEBYTECODE=1`. Запустить `.venv\Scripts\python.exe -B windows_delivery/build.py`. Для каждой проверки свой новый `W61D_TEST_REPORT_DIR` внутри `reports/_local/SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001`. Затем `windows_delivery/run_checks.cmd`; `gui_checks.py manual|client|installed`; `review_windows.py faults|rollback|reverse|nodes`; `review_stream.py`; `wizard_check.py` и `wizard_check.py --apply-config`; `WizardKeys.cs` через Framework64 csc (абсолютный путь исходника, System.Windows.Forms и System.Drawing), аргумент — build dir. Пин входа перепроверяется каждой сборкой. См. `windows_delivery/README.md`.

## Первичные отказы, эффективность и DOC IMPACT

- build-02: legacy 33/38 PASS, gate 7/7, deferred 7 PASS/2 FAIL/5 NOT RUN к паузе. Падение Electron, отказ старого Client ACL. build-03: исправление Client и профильных путей; мастер invalid_fields; повторный запуск для отличения ошибки ACL от native TCP. Его завершившаяся диагностическая матрица: legacy 33/38, Gate 7/7, deferred 13/14 (двухклиентский сценарий FAIL). build-04: адресное исправление сериализации и реальный мастер PASS; build-05: устранение ошибочного маршрута recovery через оболочку, окончательные результаты см. выше. В первой попытке компиляции WizardKeys неверное разрешение относительного пути (CS1504); повтор по абсолютному пути сохранён отдельно.
- При возобновлении переиспользовано подтверждённое чтение входных документов и восстановлена контрольная точка. Адресные проверки после исправлений, один штатный итоговый runner, независимые дополнительные сценарии; параллельность только изолированных профилей, не бенчмарк. Реальные задержки диска и недоступность native API не маскировались. Не выполнялась дополнительная очистка; тестовые каталоги оставлены.
- DOC IMPACT: локальный `windows_delivery/README.md` обновлён; общие документы, контракты, pins, references, CI, старые отчёты, исходная Studio, main Git/GitHub, рабочие установки и системные настройки не менялись. WEB_62 ведёт №06.1 и независимую приёмку после согласованной публикации. Изменения воспроизводимы через список `source_files` манифеста.

## NEXT для приёмки

1. Повторить запуск неизменённого Electron на согласованной Windows-среде с доступной штатной нативной диагностикой; собрать Chromium/Windows crash evidence и установить причину, а не угадывать (UNKNOWN).
2. Повторить нативное доказательство владельца TCP на HOME в разрешённой среде без изменения DACL, sandbox и системных функций; затем реальные два Клиента, с сохранением обоих ответов, GUI, A/B и откат, пять узлов, reverse и disconnect. Никаких обходов.
3. До подтверждения — публикация приостановлена. Отдельно остаются чистые Windows 10/11, реальные модели, фактическое давление памяти, реальный системный масштаб 150%, внешние сети и распространение.

Полные локальные доказательства: `reports/_local/SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001/` (build-01…05, full-02/03/05, wizard-apply-03/04/05, gui-client-03/05, gui-installed-05, resume-28, electron-diagnosis, review-*). Минимальные очищенные улики: `issues/E-ELECTRON/evidence.md`, `issues/E-TCP-OWNER/evidence.md`. Штатный finish выполняется после завершения доступного объёма и check_report_scope; протокол отдельно в local. До подтверждения регистрации нельзя считать слот освобождённым.

## Штатная сдача — BLOCKED

`check_report_scope.py --task` PASS (2 standard, 2 очищенных issue). `finish --apply --headless` с тремя исходными chat amendments: check OK, dry-run OK, планируемый HISTORY ID H-CODEX-000101; apply REFUSED, код 3, `ARCHIVE_CREATE_FAILED: handoff_task.md: PermissionError`. Это не присвоенный HISTORY ID. Повторный check OK: БЛОК 1 TASK, исходный SHA карточки совпадает, БЛОК 1.1 H-CODEX-000100, task_record.json и handoff_task.md отсутствуют. Карточка не изменена. Протоколы и дословные уточнения: `reports/_local/SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001/resume-28/`. Ручной перенос, изменение прав/защиты и Git не выполнялись. Пакет для диагностики собран. Штатная сдача не завершена. NEXT: штатный finish в разрешённой среде после устранения отказа создания архивного файла, с повторной сверкой ID, SHA и отсутствия зарегистрированной сдачи.
