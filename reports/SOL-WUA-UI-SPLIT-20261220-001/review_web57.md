# H-CODEX-000093 · независимая проверка WEB_57

20.12.2026 · SOL-WUA-UI-SPLIT-20261220-001 · Сол / Codex 007 · **PARTIAL, CI OPEN**. Изменение интерфейса подтверждено в проверенных границах. Влияния на скорость №02/15 не оценивали. Регрессии UI, требующей нового поручения Солу, не обнаружено.

[Сдача main](https://github.com/maxrus82gm-svg/ag_llm/commit/db7efaf9b67847a315a24615eb6f0ed1bb4555f3) `db7efaf9b67847a315a24615eb6f0ed1bb4555f3` · [Windows GPT №954](https://github.com/maxrus82gm-svg/ag_llm/commit/5dc9a62b49a81a3ad1dc42e9a018ae61fd47902b) `5dc9a62b49a81a3ad1dc42e9a018ae61fd47902b`. Девять различий между ветками относятся к документам, отчётам и счётчикам. Содержимое UI, тестов и workflow совпало. На самом main запусков нет. [Результаты автора](report.md) · [исходный манифест](https://github.com/maxrus82gm-svg/ag_llm/blob/db7efaf9b67847a315a24615eb6f0ed1bb4555f3/reports/SOL-WUA-UI-SPLIT-20261220-001/manifest.json) · [исходная запись](https://github.com/maxrus82gm-svg/ag_llm/blob/db7efaf9b67847a315a24615eb6f0ed1bb4555f3/reports/SOL-WUA-UI-SPLIT-20261220-001/task_record.json). Проверять манифест на сдаче до добавления review в task_record.

## Интерфейс

- Проверено 32/32 файла исходников и 11/11 материалов отчёта по SHA-256 и размеру, 9/9 предыдущих хешей. Для четырёх YAML и трёх JS-тестов манифест использует CRLF. В Git у них LF. Два источника task_record совпали. В карточке WAITING и H93 в предыдущем слоте. Изменение .obsidian/workspace.json не входит в техническую сдачу. PROCESS-01 — автор сообщил об одном git status до чтения запрета.
- У эталона и контрольной точки 2 с Blueprint совпали все 546 949 байт и версия `55b267abbb9d`. На точке 3 собрано 546 870 байт, `d1c86312980b`, SHA-256 `cbb82cd117e1f34128419955de9e3ebc3258162ed017aa41c3230a1d95808967`. WEB_57 собрал обе страницы. В diff три участка. Новая функция, вызов и версия. После возврата тела с прежними отступами и старой версии получен эталон `22fdb4301d7bb70d6e50a760b9ee2dc7140a87d14ccd10320bf6d406fe548f93`.
- При изменении каждого из четырёх файлов CSS по отдельности менялись собранная страница и версия. Восстановление возвращало исходный хеш. По фильтрам YAML одиночный CSS выбирает 666, STANDARD и Web Alarm smoke. Stage3 реагируют на собственные YAML. Загрузчик test_web_alarm_ui_page.js включён в оба Stage3 и STANDARD явно, в 666 как корневой файл при cone mode. Отдельный CSS-push не выполнялся.
- Независимый Linux OFFLINE на файлах №954 — 355/355 Node с тем же набором имён, 98/98 Python UI, без пропусков. В том числе три PageAssemblyTests, другая рабочая папка, версия с Blueprint и отказ при нехватке ресурса. Изменения в трёх JS-наборах ограничены загрузкой реальной страницы.

## Windows Actions · №954

| Проверка | Run / job | Результат |
|---|---|---|
| 666 | [50623147429](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/50623147429/job/156205109284) | PASS. S1 STATIC 18, S2 FULL 73, D8 1, S1/S2 negative 7, D7 13 включая N01–N05, JS 355 без пропусков. |
| STANDARD OFFLINE | [50623147406](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/50623147406/job/156205108838) | PASS. Python 179, JS 278. |
| Stage3 JS | [50623147423](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/50623147423/job/156205109098) | PASS. 355/355, ноль пропусков, отмен и TODO. |
| Stage3 Windows | [50623147441](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/50623147441/job/156205109055) | FAIL. 36 Turn, 29 errors и 9 failures с подслучаями. Следующие шаги не выполнены. |

**CI ENV.** Windows Server 2025, Python 3.12.10, Node 22.24.0. В 29 ошибках и пяти отказах непосредственно виден ModuleNotFoundError. Из turn_service.py:354 импортируется ordinary_chat_service, далее gigachat_transport.py:9 требует httpx. До Turn зависимости не устанавливаются. Без site-packages воспроизведён тот же сбой. В диагностической копии без двух файлов Colibri были три ошибки одного теста. С восстановленным контрактом и пакетами в Linux прошли 34, два Windows junction пропущены. Причины всех отказов на Windows до повтора не подтверждены.

**FOLLOWUP-WUA-H93-CI-001 · OPEN.** Для gpt-s3-independent-windows.yml перед Turn установить в Python 3.12 httpx==0.28.1, jsonschema==4.23.0 для Contract и pywin32==312 для Windows ACL. Проверить pip check, импорты и создание Contract. Повторить неизменённую цепочку Turn, JS, Run Store и расширенной регрессии. Сохранить новый SHA, run ID и первый FAIL. Изменение CI требует решения владельца.

Web Alarm smoke на №954 не зарегистрирован. При слиянии в diff вошли 6 205 снятых с учёта дублей. Ограничение [фильтров по путям](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#git-diff-comparisons) могло повлиять на отбор. Точную причину GitHub не сообщил. В Linux выполнены пять WA4-E, Windows smoke остаётся NOT RUN.

## Доказательства HOME

Сверены SHA-256 десяти финальных журналов браузеров и 13 журналов проверок с [verification.json](verification.json). В Chrome 159.0.8154.108 и Edge 159.0.4402.72 подтверждены по пять сценариев. C1/C2 — смещение якоря 0 px, содержимое видно после подгрузки. Network — один POST и без потерь в измеренных кадрах. Choice — ошибки записи, поздний ответ, две модели и оба черновика. Limits — F5, EVM с датой и Blueprint. Из 32 запусков первые 20 прерваны в среде. В следующей десятке два Limits не нашли индикатор. В cards.js используется connection_id, исправление селектора в локальной проверке соответствует реализации. Итоговый повтор 2/2. WEB проверил журналы, повторно браузеры не запускал.

D7 сначала отказал на reparse и N05, затем прошёл 13/13. Для чата сопоставлены все 22 исходных ERROR с 22 успешными повторами, итог 174/174. В AST 22 отклонения по 21 уникальному контролю. Полный S1 с приватными RAW, WA4-A full, рабочая STANDARD, REAL и платные запросы не запускались. H89/H90 REVISE и H91/H92 PARTIAL сохраняются. LEGACY-LIVE-01 REMOVE PENDING отдельно. Решение о слиянии принимает Сильвер.
