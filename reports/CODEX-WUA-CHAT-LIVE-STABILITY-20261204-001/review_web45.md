# WEB45 — независимая приёмка H-CODEX-000064

04.12.2026 · CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001 · **TECHNICAL VERIFIED FAIL (два новых адресных оракула); scoped regression PASS; общий результат PARTIAL / OPEN.**

## Источник и границы

- Исходник: main №747 [56a00d4cdafb2a68408008d2dcb7f428575ac769](https://github.com/maxrus82gm-svg/ag_llm/commit/56a00d4cdafb2a68408008d2dcb7f428575ac769), база по карточке 871c3fe5dc0487c4fe8c6cd836233e2a060334aa.
- Независимый workflow GPT №749 [a63daa99e8e2dbfb38223f0dfd2f872cbf85be16](https://github.com/maxrus82gm-svg/ag_llm/commit/a63daa99e8e2dbfb38223f0dfd2f872cbf85be16), checkout точного source SHA, не HEAD GPT.
- [Run 47395384027 — FAILURE](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/47395384027), [job 145259420292](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/47395384027/job/145259420292), [artifact 15871303743](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/47395384027/artifacts/15871303743). Windows hosted, Python 3.12, Node 22, pip check/imports PASS. Параметры и точные команды — [workflow](https://github.com/maxrus82gm-svg/ag_llm/blob/a63daa99e8e2dbfb38223f0dfd2f872cbf85be16/.github/workflows/gpt-web45-h64-independent.yml).
- [Авторский отчёт](https://github.com/maxrus82gm-svg/ag_llm/blob/56a00d4cdafb2a68408008d2dcb7f428575ac769/reports/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/report.md), [manifest](https://github.com/maxrus82gm-svg/ag_llm/blob/56a00d4cdafb2a68408008d2dcb7f428575ac769/reports/_transfer/Codex/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/manifest.json). Readback finish H64, slot WAITING по авторскому протоколу. Слоты не изменялись.
- Независимая сверка Git tree: 49/49 transfer blobs, 13/13 production/test blobs и их snapshots, 30/30 заявленных dependency blobs. Windows CI независимо подтвердил SHA256 raw/LF/CRLF и нормализованные blob hashes всех 92 записей (13 snapshots дополнительно). Это заявленный состав, не доказательство исчерпывающего dependency closure всей программы.

## Инженерная проверка / результаты

Дифф относительно базы: 8 source + 5 test files, карточка Codex, reports/runtime; удалений в дереве нет. Адресно рассмотрены chat_sidebar, standard_live, UI draft/poll/scroll, ordinary_provider capability/consent, colibri_turn snapshot/telemetry, turn_service metadata, ultra_chat usage. Не утверждать полный аудит всего продукта.

| Проверка | Результат |
|---|---|
| Guard DNS negative control | 1 ожидаемый запрет, тест OK, runner exit 1 ожидаем, шаг PASS |
| STANDARD wiring + sidebar + S5 recovery | 22 PASS, 0 FAIL, 0 внешних отказов guard, 37.668 s |
| Новые независимые HTTP-оракулы | 2 FAIL, 0 внешних отказов guard, 1.323 s |
| Ultra Chat UI + EVM Node | 149 PASS, 0 FAIL/SKIP/CANCEL |
| Независимый REAL / физическая остановка / GigaChat Send | NOT RUN |
| OWNER UX | PENDING |

Штатный long/truncated SSE и cancel mock, сохранность старых RAW и смена папки в существующем тесте прошли. UI timeout 15 s снят адресно для ordinary POST; polling, draft, scroll и маркировка подтверждены scoped regression. Авторские 125 Python PASS + 1 SKIP (отдельный guard PASS), 10 provider PASS и REAL CPU/CUDA — AUTHOR evidence, не новый independent PASS; группы пересекаются. Авторский длинный CUDA Turn 1896 SSE, 1891 выходной токен, ~192 s; исходный обрыв на 257 не объяснён; stop_confirmed=false, GigaChat Send NOT RUN. Повторять неизменённые авторские наборы без причины не требуется. Новые тесты не заменяют физическую остановку.

## Два воспроизведённых дефекта / общая причина

WEB45-H64-STORAGE-01 — после смены корня старый личный чат остаётся на диске, но сервер отдаёт для прежнего personal workspace personal=false (H64_OLD_PERSONAL_FLAG False). UI помещает его в Workspace вместо личных чатов. Независимый HTTP selector _h64_independent.IndependentPersonalStorage.test_old_personal_stays_personal_after_path_change: FAIL; ожидается сохранение классификации, старый chat_id присутствует до assert. Источник chat_sidebar.py:39–44,176–203; ui.py:3134. Авторский тест проверял путь и RAW, но не категорию.

WEB45-H64-STORAGE-02 — прежний личный контейнер после смены корня можно архивировать целиком: HTTP 200 вместо прежнего 409 (H64_OLD_PERSONAL_ARCHIVE_STATUS 200). Независимый selector _h64_independent.IndependentPersonalStorage.test_old_personal_archive_protection_survives_path_change: FAIL. Источник chat_sidebar.py:264–277 (защищается только текущий personal_id). Воспроизведено на disposable fixture; не доказано удаление данных, риск скрытия всего прежнего раздела. Оба теста в pinned workflow, сохранить первичный FAIL и перенести полезные оракулы в постоянный test_web_alarm_chat_sidebar.py при исправлении, не ослаблять assertions.

NEXT: Codex после назначения владельцем — отделить текущий root для создания новых чатов от стабильной классификации зарегистрированных личных контейнеров; сохранять старые личные чаты в соответствующем разделе, запрет архива всего личного контейнера независимо от выбранного пути, не переносить/удалять историю и не расширять consent/authority. Проверить несколько смен пути, возврат на старый путь, недоступность нового, прежние Workspace и individual archive, отсутствие дублей; повторить оба original RED и затронутую регрессию. Не менять архитектуру хранилища без необходимости. Отдельно Client/Manager cancellation trace, реальные CPU/CUDA decode metrics, штатный GigaChat 4 Send — OPEN. LOCAL-PLAN-01 локальный read автором заявлен; координатор лично не читал в этом цикле (Desktop Commander не использован), перед новым назначением применимый gate отдельно.

## Обмен тестовыми материалами

TEST-REGISTRY-01 и №36.4 §«Как пользоваться» п.6: постоянные тесты сохранять; временный transfer — читать, сверять, удалять обработанный пакет только после фиксации и закрытия нужного evidence. Сейчас H64 OPEN, пакет не удалён. Отдельно tree содержит 905 runtime-файлов вне transfer; авторские commands.md прямо исключают runtime из пакета. Это не 905 постоянных тестов. Обнаружены disposable Edge profile/caches и две копии существующего binding, сделанные real_standard.py:30–34. Содержимое бинарных БД и наличие действующих секретов не аттестованы. Не объявлять утечку или критический дефект только по числу файлов; не включать runtime в CI sparse-checkout; адресная проверка публикационной безопасности остаётся OPEN, никакой очистки/удаления сейчас. Постоянный manifest содержит sanitized transfer fingerprints; raw originals и все 905 runtime не проверялись побайтно.

## Статусы

BLOCK-READ: GPT a63daa99e8e2dbfb38223f0dfd2f872cbf85be16 / Блокировка.md blob e1e605030e52d30ea808e48356fa2f074d6a2d6f / LEGACY-LIVE-01 REMOVE PENDING; LEGACY-CAPACITY-01 REMOVE PENDING; LEGACY-H62-DIALOG-01 REVIEW / REMOVE PENDING; LEGACY-WAPI-01 REVIEW OPEN. Новых временных ограничений нет; прежний общий LIVE HOLD отменён OWNER 04.12, не вводится повторно. Полная инвентаризация и снятие не подтверждены, статусы не изменены.

**TECHNICAL VERIFIED FAIL / PARTIAL**; Windows scoped existing regression PASS, независимые дополнительные 2 FAIL; REAL AUTHOR PASS ограниченно, independent NOT RUN; OWNER UX PENDING; RELEASE NOT READY. Не откатывать автоматически. Main №747 уже опубликован владельцем. Никакой production code/test modification, merge, REAL dispatch, Desktop Commander или slot rotation; новый workflow содержит только временные независимые диагностические тесты. GPT является отдельной веткой отчёта; новый merge не рекомендован до исправления и сверки веток.

## 🔴 В ОЖИДАНИИ — НЕ МЕРЖИТЬ

## 🟡 БЛОКИРОВКИ: ПРОВЕРКА / СНЯТИЕ НЕ ЗАВЕРШЕНЫ
