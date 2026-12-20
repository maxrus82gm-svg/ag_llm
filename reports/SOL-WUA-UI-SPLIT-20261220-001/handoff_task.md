# Снимок постановки `SOL-WUA-UI-SPLIT-20261220-001` — перенос БЛОК 1 → БЛОК 1.1

| Поле | Значение |
|---|---|
| TASK ID | `SOL-WUA-UI-SPLIT-20261220-001` |
| Карточка | `Документация/000_Задачи Codex.md` |
| Дата переноса | 2026-12-20 |
| Статус | `SUBMITTED / REVIEW PENDING` — сдано исполнителем; независимая приёмка не выполнена |
| SHA-256 постановки (UTF-8, концы строк LF) | `98c0473f2238b28a4de8004c3c35688d73583ec00989ca7c7992ce134b7606a7` |
| Строк постановки | 32 |
| CHAT-ONLY AMENDMENT | 1, ниже |
| Отчёт | `reports/SOL-WUA-UI-SPLIT-20261220-001/report.md` |
| Инструмент | `tools/task_slot_rotate.py` — побайтовое копирование без пересказа |

Текст между строками-маркерами ниже — побайтовая копия содержимого БЛОКА 1 (концы строк приведены к LF).

<!-- TASK-SNAPSHOT:BEGIN -->
Уважаемый агент 007 (Сол / Codex), предлагаю выполнить следующую задачу.
**TASK ID:** `SOL-WUA-UI-SPLIT-20261220-001`
**Название:** Разделить интерфейс Студии на модули без изменения поведения и внешнего вида

Сильвер · 20.12.2026 · HOME M:\GitHub\ag_llm. Сверь ID в БЛОКЕ 1 файла Документация/000_Задачи Codex.md. Цель — править список моделей отдельно от сохранения, истории и потока. Сохрани исправления H91/H92. Скорость HDD №02/CASE-04 и записи модели №15/CASE-10 отложена.

TASK_PREP_READ: WEB_57, GPT №949 514c444579b83af1278c8c933107af8bb21bf0c9, №08/000/07, №06.1, HOME Codex WAITING до назначения.
PLAN_READ: HOME 20.12.2026 15:43:12 +05 e153cd3519b6f52619485fb08d354f328903baf399337b25b64a22844ccb8954 WUA-COLIBRI-BRIDGE-001/MVP1 IN_PROGRESS, без влияния.
BLOCK-READ: 514c444579b83af1278c8c933107af8bb21bf0c9 / 7a56ed9328ce54e931336ae12140600d4f61f7d4 / LEGACY-LIVE-01 REMOVE PENDING
На входе и при сдаче перечитай №000 «Сигналы владельцу» и Блокировка.md, запиши BLOCK-READ. Читай адресно. Карточка → Правила, Рабочий порядок, 1/4. №08 → роль и STANDARD. №000 → DOC-WORK-EFFICIENCY-01. №18 → изоляция, откат, finish. №23 → UI. №36.1 → цикл и AST. №36.4/36.5 → реестр и чек-лист. PRIMARY WA-CHAT/EVM №36.2, SECONDARY №36.3 только стык Ultra.

1. ЭТАЛОН ДО ПРАВОК

Исходный код main 1fede69cc95ec11dfcc0bacad77ac3685af5b0d0. Сохрани локально копии для отката. Импортируй web_alarm.ui и сохрани INDEX_HTML.encode('utf-8') с Blueprint. Эталон — 546949 байт, UI_VERSION=55b267abbb9d, SHA-256 22fdb4301d7bb70d6e50a760b9ee2dc7140a87d14ccd10320bf6d406fe548f93. При необъяснённом отличии остановись до правок и сообщи расхождение.

2. ПОБАЙТОВОЕ СОВПАДЕНИЕ

В web_alarm/ui.py оставь сборку, INDEX_HTML и UI_VERSION. По образцу blueprint_ui.py читай UTF-8 от __file__ один раз в явном порядке. В web_alarm/ui_assets/ вынеси index.html, styles/{base,evm,chat,responsive}.css, operator.js, navigation.js, evm/{cards,profiles,api}.js, chat/{state,composer,limits,send,stream,recovery,history,viewport,dialogs,model_picker}.js и startup.js. Переноси целые функции. Сохрани порядок CSS и JS, общий основной script и область видимости. Без сборщика, новых HTTP-запросов и запасной копии страницы в коде.

Сборка → install_blueprint_ui один раз → прежний расчёт версии → подстановка. Переходи дальше только при совпадении байтов и версии с п. 1. Исправляй сборку, эталон не меняй.

3. ОТДЕЛЕНИЕ СОХРАНЕНИЯ И ПРОВЕРКА

В chat/model_picker.js оставь renderModelOptions и вызов. Тело onclick вынеси в chat/model_selection.js как async selectChatModelOption(button,m). Верни Promise. Сохрани busy/saving, scope, epoch, revision, model_ref, persisted, ошибки и finally. В итоговой странице допустимы лишь этот перенос, вызов и пересчитанная версия. Проверь diff.

В test_web_alarm_{ultra_chat,evm,operator}_ui.js замени чтение ui.py общим test_web_alarm_ui_page.js. Получай настоящий INDEX_HTML через Python без shell, UTF-8, cwd от __dirname. В test_web_alarm_ui.py проверь сборку из другой папки, версию, Blueprint и отсутствие ресурса в изолированной копии. В .github/workflows/gpt-wua-666-safety-gates.yml дополни paths для web_alarm/ui_assets/** и затронутых тестов. В .github/workflows/wua-standard-live-offline.yml добавь загрузчик в paths и sparse-checkout. Проверь срабатывание на отдельную правку CSS.

Windows OFFLINE, Python 3.12, Node. Используй штатные offline_runner.py и ci_s1_source.py. Запусти node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js. Все исходные 355 без пропусков плюс новые проверки. Python test_web_alarm_{ui,ui_ux,operator_ui,instance_control,model_cards,ultra_connections}, S1 static, S2 full, D7/D8 и отрицательные контроли по №36.1. Chrome и Edge во временных профилях на синтетических данных. Проверь Blueprint, EVM, №13/15/32, отказ и позднее подтверждение после смены чата, двойной Enter, обрыв, F5, историю, прокрутку и видимость своей реплики.

Меняй только перечисленные UI, тесты, настройки путей CI и свою сдачу. В test_rt002_s1_routes.py, test_rt002_s2_budget_policy.py и rt002_multimodel_reconciliation.json для web_alarm.ui нет прямых pins/references и policy_gates. Эталоны не менять. Новое пересечение → AMENDMENT. Не трогай сервер, Blueprint, API, fsync, лимиты и общие документы. Без Git/GitHub, рабочей Студии, платных запросов и других агентов.

Одна сдача. В reports/SOL-WUA-UI-SPLIT-20261220-001/report.md укажи итоги 1–3, хеши, карту файлов, команды, числа, первые ошибки с ID, NOT RUN, откат, DOC IMPACT и NEXT. Рядом manifest и очищенные доказательства проблем в issues/<ID>/. Полные логи и эталон только в reports/_local/SOL-WUA-UI-SPLIT-20261220-001/, без _transfer. Любой исход → штатный tools/task_slot_rotate.py finish с readback и HISTORY ID. RESULT READY только после трёх точек. WEB_57 проверит опубликованный SHA и Windows CI, запишет и перечитает каждый результат в №06.1, обновит №01/05/06/34/36. Вторую задачу не начинай.
<!-- TASK-SNAPSHOT:END -->

## CHAT-ONLY AMENDMENT 1 — SHA-256 `ff97e089968bf32ded40431392afc444a014b33f6dcc443c8a34d3024fcb3bf2`

<!-- TASK-SNAPSHOT:AMENDMENT-1:BEGIN -->
# AMENDMENT к SOL-WUA-UI-SPLIT-20261220-001

Запрос в чате: «Разрешаете AMENDMENT к SOL-WUA-UI-SPLIT-20261220-001 для двух дополнительных CI-сценариев Stage3? `gpt-s3-js-independent.yml` и `gpt-s3-independent-windows.yml` запускают те же JS-тесты, но их sparse-checkout не включает новый загрузчик. Предлагаю добавить загрузчик в оба и подключить Python 3.12 в JS-сценарии.»

Ответ владельца: «Да, разрешаю эти две правки CI».
<!-- TASK-SNAPSHOT:AMENDMENT-1:END -->
