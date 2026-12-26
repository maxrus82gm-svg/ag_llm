# SOL-WUA-WINDOWS-DEFER-2CLIENTS-20261224-001 — PARTIAL

Сол Макс / Codex 007 · HOME DESKTOP-SC96D3U · 26.12.2026 · Windows x64 OFFLINE.

**Вердикт автора: PARTIAL. Готовность к публикации в main: НЕТ. Независимая приёмка: PENDING (WEB_61).** Это тестовые сборки, не дистрибутив. Ни Git/GitHub, ни рабочая установка, ни внешний LIVE не использовались. №06.1 оставлен WEB_61.

## Вход и границы

- Согласие Сильвера в чате: WEB_61 подтвердил редакцию 26.12; исходная карточка TASK, название и SHA-256 `2b89b3efcc733656ff2a465a31bfd656e639de7a6dfb8f7b812fd7dec504ea1a` проверены штатным check. Исходная 1.1 — H-CODEX-000099. База №1233 принята по назначению/сверке WEB; Git не использовался, независимый Git readback не заявлен.
- До первой записи сверены четыре нормализованных хешa задания, хеш check_base.py; штатный `.venv\Scripts\python.exe -I -B _ultra_agent_test\W61D\check_base.py` дважды дал PASS (четыре текста, 154 файла Colibri №225, два архива). Каждый из трёх build заново сверил 154 файла и архивы, сборка 151 portable file. Входные файлы I, W61AB, корневые исходники Studio не редактировались. Правки только windows_delivery и экспериментальные output/логи в W61D, reports. S1/S2, web_alarm, pins, references, policy_gates вне scope, их полная отдельная регрессия не запускалась.
- Правила карточки, DOC-WORK-EFFICIENCY-01, относящиеся требования №000/18/37, план обновлений, применимые H58–60/H99 и блокировки использованы; не заявляем исчерпывающий повторный readback всей нормативной базы. На входе и сдаче сверены реестры. BLOCK-READ `e66f3eedcd1f758086906e9740af6e19df8f2261 / 4b66848ec5c9bee1045fc6ff31524d2abc0b173a / NONE`; Colibri `181ac8ff6e7bd8c16c4c92e4767acbb42dd37ac4 / 4c0524ef78029ac439837665d91bc3fe6aca3b2c / LEGACY-LIVE-01, LEGACY-CAPACITY-01 REMOVE PENDING`.

## 01. Один установщик — PARTIAL

- Реализация: `windows_delivery/build.py`, `role_build.py`, `unified.py`, `Wrapper.cs`. Автономный x64 EXE, три роли, отдельные Data и версии, самостоятельные галочки и три пресета, русская последовательность экранов с возвратом, путь/порт/ядро/модели как необязательный черновик. Менеджер A/B, Клиент и Студия упакованы из подтверждённых входов; отдельные подписанные payloads, pinned test RSA, проверка ZIP/size/SHA-256. Установка выбранных ролей не удаляет невыбранные данные. Бинарники не публикуются.
- Реальный запуск Студии из установленного пакета строго `--require-test`: HTTP 200 и штатное завершение. Это не стандартный LIVE запуск. Нативный запуск Клиента остановлен штатной проверкой защищённого каталога. Electron Manager GUI не подтвердил готовность (0x80000003), отдельное ядро live_manager A подтверждено процессом и TLS.
- OPEN: полнофункциональный GUI first-run (реальная настройка ядра/моделей, открытие выбранных программ с подтверждением готовности/прав, точный объём изменений, восстановление повреждённого Manager, отказ ярлыка); UX-клавиатура, 150%, отмена в мастере, Windows с нуля. Настройки черновика не применяются автоматически. Для Studio запрет LIVE соблюдён, рабочая Studio не изменялась. GUI и supervisor пока отдельные режимы, не запускать их одновременно в одном профиле.

## 02. Занятый Менеджер — PARTIAL

- `windows_delivery/colibri/prepare.py` применяет воспроизводимый overlay к закреплённой копии Colibri. `maintenance.py` сохраняет request ID, узел, инициатора, версии, candidate hash, expiry и config revision вне сменяемого релиза, независимо от окна Клиента. Разделены update_programs и model control. Учитываются per-slot locks actual live_manager, все слоты, scheduler active/queued/capacity. Неизвестность не разрешает остановку. Admission и переход в ready согласованы под одной RLock. `client_maintenance.py` создаёт durable ACK outbox после `chat_store.append_exchange`, отдельно от HTTP доставки; никакой повторной генерации для ACK. `maintenance-ui.js` показывает статусы и право обновления, отмену узла. Пакеты A/B подписаны; локальное HTTPS на тестовом pinned CA, без изменения Windows trust store.
- `core_supervisor.py` и `core_process.py`: проверка signed candidate, управление принадлежащим ему реальным процессом из установленного выпуска, nonce/PID/release/manager_id/TLS readiness; требует подтверждения выхода A перед B, rollback на A при неготовности B. На третьей сборке добавлены bounded retry атомарной замены при временном Windows sharing violation и два lifetime locks. Пакеты и исходники, использованные до исправления, сохранены отдельно. Окончательная применимость к desktop host и динамическим слотам не доказана.
- Фактические препятствия HOME: native `GetExtendedTcpTable` даже для собственного loopback-сокета вернул неизвестный инвентарь (`WindowsError: TCP listener inventory unknown`), создание private Client directory — `Failed to set private directory owner` / Access denied. Эти проверки в подписанном коде не отключались. Диагностический источник-chain стенд отдельно использует настоящие установленные handlers, SQLite и supervisor, только синтетические credentials, native identity заменена исключительно в явном test runner. Ни рабочие credentials, ни права рабочей установки не менялись. Успех такого стенда, если получен, не равен REAL Client+Manager acceptance.
- OPEN: штатный GUI Manager не подключён к supervisor; скрытие прав/дата/реальный check feed для каждого узла не прошли UX-приёмку; полноценный end-to-end из двух защищённых Client процессов, закрытие окна K1, реальный native scheduler identity, все fault/cancel/expiry/revoke/race и многоузловые сценарии обязательны. Доверие к ACK как событию настоящего Client остаётся отдельной границей доверия; проверка хеша ответа между Client и Manager по независимому серверному источнику OPEN. Старые несовместимые Client без request_id/ACK и потерянные события оставляют неизвестное состояние (fail closed); безопасная процедура восстановления/lifecycle и компактное хранение журнала требуют дополнительной разработки, не заявлены как готовые.

## 03. Матрица и доказательства

Первоначальная сборка (r1): регрессия 33/38 PASS, 5 FAIL. После исправления кодировки русских строк и TEST profile Studio (r2) пересборка и повтор прежних 38: 33/38 PASS, 5 FAIL (15 REAL PASS, 3 REAL FAIL, 18 SIM PASS, 2 MIXED FAIL). Отказы: GUI Stop panel, реальное окно A, retained process handle после отсутствия A, прерывание после B, A→B с mock saved state. Повторный Electron exit `2147483651 = 0x80000003`, причина на уровне ОС не установлена. Нельзя засчитать desktop start/rollback. Успешные прежние тесты включают file/HTTPS verification, expiry, revoked, corruption/signature, simulation rollback, retained data и replay ledger. Новые тесты добавлены без удаления 38 прежних; стандартный `run_checks.cmd` запускает обе группы, адресные `--legacy-only` / `--deferred-only` сохранены.

Ранняя ошибка нового harness `AttributeError: 'function' object has no attribute 'server'` исправлена отдельно, повтор с защищённым Client выявил отказ ACL до запуска. Повтор через явный source-chain fixture с настоящей выдачей loopback TLS выявил недоступность native listener inventory; следующий диагностический прогон с имитированным identity дошёл до реального сохранения, но выявил `maintenance_storage_unavailable` при гонке атомарной записи (в ядре A). Это наблюдение стало основанием для r3. Не ставим PASS испытанию, где были изменены условия после ошибки.

Подробные результаты и точные хеши ниже генерируются по локальным протоколам. REAL — запуск/установка фактического компонента, SIM — контролируемая имитация, MIXED — цепочка с явно ограниченным стендом; NOT RUN — не выполнено. Отсутствие доказательств считается OPEN, а не PASS.

## OPEN / NEXT / DOC IMPACT

- Повторить полный цикл на HOME с допустимым штатным защищённым Client profile и доступным native TCP inventory, устранить Electron crash без ослабления защит, связать supervisor с штатным GUI; выполнить весь §03 по final build. Отдельно fault injection после B, обрыв HTTP/stream, обе очередности commit, повтор и утрата ACK, отмена/отозванное право/expiry, сбой SQLite и замены, drafts/settings/rights, 2 и 5 узлов с недоступным и недостатком RAM, клавиатура и 150%, отказ записи и порт, архивирование. Чистая Windows и распространение остаются OPEN.
- DOC IMPACT: №37.007/план обновления/№05/06 требуют авторского PARTIAL, результатов 01–03 и независимой проверки WEB_61; не вносились новые изменения в общие документы. Не менять существующие строки блокировок. WEB_61 ведёт 06.1, review и дальнейшие решения. Публикация main не готова до указанных проверок. Никакого сигнала слияния, следующая TASK не запущена.
- Эффективность: build/run checks пакетами, отдельные журналы первоначальных ошибок и целевых повторов, проверка источников до сборки, локальная автоматизация inventory, hash и assertions; повторы обоснованы дефектом кодировки, offline profile, harness, ACL/native API и гонкой записи. Длительность установки Studio на HDD/текущем диске значительно выше Manager/Client (отдельный замер в JSON); оптимизация упаковки stdlib OPEN. Токены: нет данных.

## 🟡 БЛОКИРОВКИ: ПРОВЕРКА / СНЯТИЕ НЕ ЗАВЕРШЕНЫ

В `Документация/Блокировка.md` активных записей нет. В закреплённом Colibri №27: `LEGACY-LIVE-01`, `LEGACY-CAPACITY-01` — REMOVE PENDING, Colibri + WEB44, соответствующие проверки и снятие в отдельном scope. Новых временных запретов не вносилось. Admission gate обновления — прямо требуемая логика задачи, не общий LIVE HOLD. Полная независимая инвентаризация вне scope не завершена.

## Final evidence inventory

| Build / test group | PASS | FAIL | Classification |
|---|---:|---:|---|
| r1_legacy | 33 | 5 | MIXED:FAIL=2, REAL:FAIL=3, REAL:PASS=15, SIM:PASS=18 |
| r2_legacy | 33 | 5 | MIXED:FAIL=2, REAL:FAIL=3, REAL:PASS=15, SIM:PASS=18 |
| r2_matrix | 9 | 3 | MIXED:FAIL=1, REAL:FAIL=2, REAL:PASS=8, SIM:PASS=1 |
| run-02 | 0 | 1 | MIXED:FAIL=1 |
| run-03 | 0 | 1 | MIXED:FAIL=1 |
| run-04 | 0 | 1 | MIXED:FAIL=1 |
| run-05 | 3 | 0 | MIXED:PASS=1, REAL:PASS=1, SIM:PASS=1 |
| run-06 | 2 | 0 | MIXED:PASS=1, REAL:PASS=1 |
| run-07 | 1 | 0 | REAL:PASS=1 |
| run-08 | 2 | 0 | REAL:PASS=2 |
| run-09_legacy | 33 | 5 | MIXED:FAIL=2, REAL:FAIL=3, REAL:PASS=15, SIM:PASS=18 |
| run-10 | 2 | 0 | REAL:PASS=2 |

Role installation r2: 6/7 actual EXE combinations; all-three exceeded the 180 s harness timeout. Targeted all-three r3 repeat: PASS. Repeat add/retain and Studio HTTP launch passed on r2; protected Client start failed. Full r3 new-role matrix NOT RUN. The full baseline regression was executed on r1 and r2; r3 final baseline is listed separately in run-09_legacy if available.

### r3 focused process/transaction evidence

- run-05: **PASS (MIXED)** — rebuild03 real scheduler, SQLite and core A/B; synthetic Client startup and listener identity.
  - Actual PID 43860 (A) -> 12560 (B), Manager ID qa-node; old process exit before new ready. Counts before saves / after 1 / after 2: 0/0/1; generation counts [1, 1]; duplicate supervisor denied=True.
  - Reply SHA-256: `91cd89993c7d5b418e4b3d59f7eb6ad3179323a5437f1d9777b70cd613aafa41`, `1044447ffc7d77dd4bfcb45804eb93c717b17cdf96b6f0a2a864692122a8b292`. SQLite SHA-256: `346d5082addf9200a0146b423484f3581b169c3e1acae06897ee47c6153c5a55`, `b266864afac066f770e32dbf5f0e7e6585a3a01af59d4698f014d9cc35d2822e`.
  - Native listener identity and protected Client startup were explicitly simulated. Real scheduler locks/commit, signed switch and child process events were exercised. No REAL end-to-end pass.
- run-06: **PASS (MIXED)** — rebuild03 injected B refusal, actual A recovery and SQLite; synthetic startup and identity.
  - Actual PID 18556 (A) -> 42156 (A), Manager ID qa-node; old process exit before new ready. Counts before saves / after 1 / after 2: 0/0/1; generation counts [1, 1]; duplicate supervisor denied=False.
  - Reply SHA-256: `91cd89993c7d5b418e4b3d59f7eb6ad3179323a5437f1d9777b70cd613aafa41`, `1044447ffc7d77dd4bfcb45804eb93c717b17cdf96b6f0a2a864692122a8b292`. SQLite SHA-256: `d25b174f411c5f23a295ce156492e7f7915432b1680afd1952dc97c6328030f9`, `1e9d43935530a455dfe53b0693d7c9a82877ddb602e139bed2f0f4e86eeebafd`.
  - Native listener identity and protected Client startup were explicitly simulated. Real scheduler locks/commit, signed switch and child process events were exercised. No REAL end-to-end pass.

### Local artifacts (do not publish binaries or keys)

| Path | Bytes | SHA-256 |
|---|---:|---|
| `_ultra_agent_test/W61D/run/rebuild-03/Setup.exe` | 247126528 | `41d37be07361a4bb75e5e5683adbee8f80e666a1ed3f2e4e21628456075cf6d8` |
| `_ultra_agent_test/W61D/run/rebuild-03/NeuropolisDelivery.exe` | 11776 | `2c816aba8d4b7cdcb0c4349f96ff8344207688040390cac572142469192c48c2` |
| `_ultra_agent_test/W61D/run/rebuild-03/packages/A/package.zip` | 186894624 | `823fa0b6d655197b0b7c7864f67d48cd248d91afe25bd112d6a58e7b257df2a1` |
| `_ultra_agent_test/W61D/run/rebuild-03/packages/A/manifest.json` | 18255 | `4d8749f8d9a22238b0e7aa9b90b2bdd124204faee8e99d9bbd3f987518bdc936` |
| `_ultra_agent_test/W61D/run/rebuild-03/packages/A/manifest.sig` | 384 | `6bb8954428c1a1ae116d3eacad65b0ddb3a51712f6f96a078373eb1b882654f7` |
| `_ultra_agent_test/W61D/run/rebuild-03/packages/A/package.sig` | 384 | `d7e2c89319017c555930ceb12ad93e52de2a7055cb75e8b98b7a007e7d4b05be` |
| `_ultra_agent_test/W61D/run/rebuild-03/packages/B/package.zip` | 186894625 | `67de74d6df2ef6151be59c352bded4818e9e5eef20296d767b5290fca1f89616` |
| `_ultra_agent_test/W61D/run/rebuild-03/packages/B/manifest.json` | 18254 | `cf9b8d306cbb9ea45995b2fbe92cbdf932a65cf053a81f3a6def49ee26602c8e` |
| `_ultra_agent_test/W61D/run/rebuild-03/packages/B/manifest.sig` | 384 | `47b643647fdf17eace6c04a06a451cf806acffc282c8e8b9fa64595d821ecc88` |
| `_ultra_agent_test/W61D/run/rebuild-03/packages/B/package.sig` | 384 | `ea0ceef88e57ede363e150c6f7c9d7fe70457f604904a83f9660b1883697da30` |
| `_ultra_agent_test/W61D/run/rebuild-03/role-packages/Client/package.zip` | 12161756 | `e04db0ba4057be0635458045a03b5e156a324fb871495f98615b5f2a180dc79a` |
| `_ultra_agent_test/W61D/run/rebuild-03/role-packages/Client/manifest.json` | 5774 | `1b928c15636c23da51dfc8c504c9d014ebe81f8263b43c9b369221602dc4a5a7` |
| `_ultra_agent_test/W61D/run/rebuild-03/role-packages/Client/manifest.sig` | 384 | `38c14bc39455e6a3fabef85fae82c39c37dd507a45fb634659a875f490de41ef` |
| `_ultra_agent_test/W61D/run/rebuild-03/role-packages/Client/package.sig` | 384 | `5079e04f1208292ce46fd0ddb9e3294b54cbf845159dd3c1693bd1b9bc3d2c85` |
| `_ultra_agent_test/W61D/run/rebuild-03/role-packages/Studio/package.zip` | 25063714 | `8f9fbcd48d1d430080db8250598bc466476815ccd15894a3711b392dc2e618f2` |
| `_ultra_agent_test/W61D/run/rebuild-03/role-packages/Studio/manifest.json` | 255729 | `8e5fc2241adb05e9dff5e830e3da5857d90799b0e81a39455dd1ec2bfdf04914` |
| `_ultra_agent_test/W61D/run/rebuild-03/role-packages/Studio/manifest.sig` | 384 | `3b87d288e8458bec9b2e87a28abd8155ab1ced16f55a240291774e87a4ebf481` |
| `_ultra_agent_test/W61D/run/rebuild-03/role-packages/Studio/package.sig` | 384 | `1c3527305c2ea3c83deb1d2f0c6d73e5b051780ee53e30d25bea7231e30088e4` |
| `_ultra_agent_test/W61D/run/Setup.exe` | 247125504 | `f5f19618112f41a7ccb55b8017547f01a72e73ddd6916aa601497f429d0632c6` |
| `_ultra_agent_test/W61D/run/packages/A/package.zip` | 186894147 | `a944ba7e466086fe75b3bf1abba477e43405810931efbd21ccc013a2e4065e84` |
| `_ultra_agent_test/W61D/run/packages/B/package.zip` | 186894148 | `36a5eb4c99dc9315809a766450aa6693c8e581d15d58bf7089ddc01ed8c0e289` |

### Reproduction

From R with the existing verified input and venv; default output W61D/run; final r3 kept in separate W61D/run/rebuild-03 to continue the r2 role matrix without mixing releases:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:TEMP=Join-Path $PWD '_ultra_agent_test\W61D\run\temp'
$env:TMP=$env:TEMP
$env:W61D_BUILD_DIR=Join-Path $PWD '_ultra_agent_test\W61D\run\rebuild-03'
.venv\Scripts\python.exe -B windows_delivery\build.py
$env:W61D_TEST_REPORT_DIR=Join-Path $PWD 'reports\_local\SOL-WUA-WINDOWS-DEFER-2CLIENTS-20261224-001\run-final-recheck'
windows_delivery\run_checks.cmd
```

Build commands use pinned local archives and local test signing keys; exact byte reproduction across different signing keys/timestamps is not asserted. `run_checks.cmd` is the canonical combined suite. The focused r3 reruns are in run-05/run-06/run-07/run-10. No keys or raw logs in this published report directory.

### Local evidence / changed files

`reports/_local/SOL-WUA-WINDOWS-DEFER-2CLIENTS-20261224-001/run-01/` — initial and r2 build, full 38 old scenarios twice, 7-role matrix and initial failure. `run-02/` — private profile failure, actual A TLS/exit and ACL probe. `run-03/` — source-chain fixture failure and native listener probe. `run-04/` — initial identity-fixture failure, third build, targeted rerun. `run-05/` — corrected A→B trace and SQLite hashes. `run-06/` — rollback diagnostic. `run-07/` — all-three final-build repeat. `run-08/` — negative install target and actual port collision. `run-09/` — final baseline regression; `run-10/` — final Studio launch and port collision. `manifest.json` enumerates all delivery source paths and exact SHA-256.

A later independent Windows pass is required. No merge signal.

## Штатная сдача — BLOCKED (механическая), технический вердикт PARTIAL

`check_report_scope.py --task ...` PASS, только два стандартных файла. `finish` dry-run OK: 108 строк, `copied_exact=true`, `outside_slots_unchanged=true`, 1 chat amendment, плановый HISTORY ID `H-CODEX-000100`. `finish --apply` отказался с exit 3: `ARCHIVE_CREATE_FAILED / handoff_task.md: PermissionError`, `card_unchanged=true`. Повторный check подтвердил БЛОК 1 TASK, исходный SHA-256 карточки неизменен, БЛОК 1.1 остаётся H-CODEX-000099. H-CODEX-000100 **не присвоен**, WAITING не достигнут. Слот сохранён, обход штатной сдачи не предпринимался. WEB_61/Сильверу требуется повтор штатного finish в разрешённой среде с тем же TASK и сохранённым amendment. Протоколы: `reports/_local/SOL-WUA-WINDOWS-DEFER-2CLIENTS-20261224-001/run-09/finish-dry-run.json`, `finish-apply.json`, `post-finish-check.json`; `run-01/chat-amendment.md`.
