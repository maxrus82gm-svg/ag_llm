# CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002 — фактический отчёт

Дата исполнения: 29.11.2026. Исполнитель: агент 007 (Codex). Координатор: ChatGPT WEB38.

## Результат

**RESULT READY / AUTHOR PASS для фактического пакета M1-10.** Независимая приёмка WEB38 не выполнена и этим отчётом не подменяется. M1-11 остаётся **HOLD** до отдельного решения координатора.

В пределах точного OWNER GO проверено существующее, уже работавшее подключение Studio → Client/Bridge и Qwen в слоте №2 HOME Manager. Генерация не запускалась, POST/управляющие запросы не выполнялись, модели/Client/Manager/Studio не перезапускались, disconnect/rebind и изменение настроек не выполнялись.

## Фактические HOME-доказательства

- OWNER-окно: начало `2026-11-29T19:02:47+05:00`, окончание HOME-проверок `2026-11-29T19:03:34+05:00`; лимит 10 минут соблюдён.
- Один HOME-профиль однозначно выбран из трёх настроенных профилей. Binding Studio указывает на тот же защищённый профиль Client.
- Найден ровно один работающий Client, запущенный `2026-11-29T16:37:17+05:00` из ожидаемого `web_client.py`; проверенные исходники старше процесса. Четыре ключевых файла Studio/Client побайтно совпали с SHA-256 из H48.
- Bridge identity и launch identity подтверждены штатным transport guard; протокол `1.0.0`, состояние `READY`, разрешения `read` и `chat`.
- Штатные Bridge GET `/health` и GET `/models` прошли до и после обновления Studio. В каталоге ровно один target, соответствующий выбранным HOME Manager / slot2 / Qwen / instance; статус `READY`, streaming `supported`, allowed operation `chat`.
- Отдельное producer-side evidence получено только через существующий Client transport: авторизованный TLS Manager GET `/v1/snapshot`, schema `ultra.manager.live.v1`, source `LIVE_HOST`, manager/viewer identities совпали, `admission_enabled=false`, `reservation_granted=false`.
- До и после обновления: `active=0`, `queued=0`, `capacity=1`, availability `ready_unreserved`. READY не использовался как замена occupancy-доказательству.
- Страница `Студия Нейрополис` обновлена штатным browser reload в `2026-11-29T19:03:23+05:00`; после загрузки EVM показал доступный сервер, подключённый каталог и тот же HOME Qwen/slot2.
- Полные SHA-256, размеры и времена изменения настроек Manager, Bridge identity/discovery, opt-in, binding, chat history и Bridge request history совпали до/после. Target и instance fingerprints также совпали.

## ACL и безопасность

- Каталог профиля Client имеет защищённый ACL; manager token/CA/config и Bridge discovery/identity/token прошли owner/DACL/hardlink/reparse проверки.
- Studio binding принадлежит текущему владельцу и не имеет write/delete/DACL/owner прав для недоверенных principals. Его штатный наследуемый read-only ACE локальной sandbox-группе не трактовался как credential ACL: binding не содержит token, а Client transport отдельно fail-closed проверяет защищённые discovery/token перед каждым GET.
- Секреты, endpoints и исходные runtime IDs в отчёты не записывались; использованы только односторонние fingerprints. Запрещённых запросов: 0.
- Git/GitHub не использовались. REAL inference/API generation не выполнялись. Пользовательские настройки, модели и история не изменены.

## OFFLINE-регрессия

Адресная регрессия выполнена после HOME-проверки в изолированных roots с audit guard против внешней сети и Git/GitHub:

- 62 pytest tests + 124 subtests — PASS: M1-10 producer/contract, Bridge transport, binding/connections, launcher;
- 4 pytest tests — PASS: единый EVM route;
- 54 Node EVM UI tests — PASS;
- diagnostic script compile/offline admission — PASS.

Полный повтор H48/S1 не выполнялся: production-код не менялся, четыре ключевых SHA совпали с H48, а текущая задача требовала адресной HOME-фактики. Этот выбор не снимает независимую проверку WEB38.

## Изменения и границы

- Production Studio и Colibri: **без изменений**.
- Пользовательские STANDARD/Client/Manager/модели/история: **без изменений**.
- Добавлены только task-local диагностические сценарии и отчётные материалы.
- M1-11, локальная генерация, inference correctness, disconnect/rebind/recovery, restart и model control: **NOT RUN / HOLD**, поскольку не разрешены постановкой.

## OPEN / NEXT

OPEN: только независимая проверка полноты/достоверности пакета WEB38 и его решение по M1-10. Технического препятствия, обнаруженного исполнителем в разрешённом объёме M1-10, нет.

NEXT: WEB38 сверяет manifest и доказательства, при необходимости повторяет безопасные проверки и отдельно решает, открыт ли gate M1-11. Этот AUTHOR PASS сам по себе не является OWNER GO на M1-11 или первую генерацию.

DOC IMPACT: постоянные регламенты и исторические постановки не изменялись; создан штатный отчёт текущей задачи.
