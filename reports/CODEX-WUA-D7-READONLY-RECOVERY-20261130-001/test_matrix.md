# D7-01–D7-20

| ID | Вердикт | Свидетельство |
|---|---|---|
| D7-01 | FAIL baseline | `d7-713.log`, исходный D7. |
| D7-02 | FAIL baseline | `d7-714.log`, исходный D7. |
| D7-03 | PASS диагностика | Оба `trace-*.json`, первый capability GET создаёт storage/locks; затем writer в usage. |
| D7-04 | PASS | Трасса GET списка Workspace, неизменный снимок. |
| D7-05 | PASS | Трасса GET списка Chat, включая bare Workspace. |
| D7-06 | PASS | Исходный D7, целевой RAW тест с совпадением текста и SHA. |
| D7-07 | PASS | `turn-agent.log`, perchat usage, cached/missing и точные message metrics. |
| D7-08 | PASS | `trace-fixed.json`, первый и повторный Chat capability GET без записи. |
| D7-09 | PASS | Трасса bare Workspace, модель истории недоступна, служебные файлы отсутствуют. |
| D7-10 | PASS | `test_missing_writer_lock_stays_absent`; legacy RAW читается, usage unavailable. |
| D7-11 | PASS | Lock отсутствует до и после messages/latest/model/settings. |
| D7-12 | PASS | Malformed и несовместимая schema, RAW читается, индекс и mtime прежние. |
| D7-13 | PASS | Foreign Chat в исходном D7 и отдельный fixture с чужим workspace_id, N04 RED. |
| D7-14 | PASS | Junction на Chat и на lock directory; локальный отрицательный контроль N05. |
| D7-15 | PASS | Existing lock удерживает фактического writer; появление первого lock даёт 503 в optimistic path. |
| D7-16 | PASS | 10/10 исходного D7 в отдельных процессах, повторная per-route трасса. |
| D7-17 | PASS | Per-message и chat totals, token counts, отсутствие двойного учёта и отсутствие генерации при чтении. |
| D7-18 | PASS | UNKNOWN, потеря владельца, повреждённый RAW/event, без автоматического ремонта. |
| D7-19 | PASS | `standard.log`, `turn-agent.log`, `bindings.log`, mode/launcher/access isolation. |
| D7-20 | PASS | ExternalApiTests в bindings, 217 JS, исходные H54 файлы неизменны. |

Дополнительная ручка `GET /ui/colibri` в зарегистрированном STANDARD остаётся OPEN вне исходного D7 и write scope. См. `evidence/outside-colibri.json`.

| Контроль | Мутация в отдельном процессе | Oracle |
|---|---|---|
| N01 | Capability создаёт каталог | Expected RED, изменился снимок. |
| N02 | History изменяет существующий синтетический индекс | Expected RED, изменились bytes/mtime. |
| N03 | Usage возвращён на writer | Expected RED, появился lock. |
| N04 | Снят предикат принадлежности metadata | Expected RED, чужой Chat принят fixture. |
| N05 | Снят отказ от reparse lock dir | Expected RED, junction в служебной структуре принят fixture. |

Каждый oracle сначала зелёный на исходном поведении кандидата, затем проверен на новой фикстуре с мутацией. `evidence/d7-negative-final.log` содержит точные ожидаемые причины.
