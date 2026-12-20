# H94 · Независимая приёмка инструментов CI и архивов

20.12.2026 · WEB_57 · SOL-WUA-CI-ARCHIVE-20261220-001 · H-CODEX-000094 · **PARTIAL**. [Авторская сдача](report.md) · [манифест исходной версии](https://github.com/maxrus82gm-svg/ag_llm/blob/645acd596e21909ae0d50bbe890e53331c019a30/reports/SOL-WUA-CI-ARCHIVE-20261220-001/manifest.json). Частичная приёмка не разрешает очистку или выпуск.

## Windows и перенос

Сильвер разрешил продвинуть GPT с №962 прямо на [№963](https://github.com/maxrus82gm-svg/ag_llm/commit/645acd596e21909ae0d50bbe890e53331c019a30) `645acd596e21909ae0d50bbe890e53331c019a30`. Код приложения не менялся. Проверены сданные исходники 6/6 и 9 записей report_files. В пяти рабочих файлах разница между Git и манифестом HOME воспроизводится заменой LF на CRLF. Четыре инструмента совпадают с исходными Git blob. В S1 изменена только глубина поиска корня. Откат переноса — восстановить YAML Safety из №962 и убрать пять новых файлов, предварительно сверив потребителей. Исходные инструменты сохранены.

[Windows Safety 666](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/50652908154/job/156298270602) · run 50652908154, job 156298270602 · SUCCESS на GPT. Windows Server 2025, Python 3.12.10, Node 22.24.0, mcp 2.2.0, pywin32 312, pytest 8.4.2. По журналу checkout и git rev-parse HEAD совпали с №963. PASS · 20/20 шагов. S1 STATIC 18/18, S2 FULL 73/73, D8 1/1, отрицательные контроли S1/S2 7/7, HTTP 91/91, D7 13/13 с N01–N05 EXPECTED RED, Client 61/61, внешний API 89/89, JS 355/355, восстановление и выбор модели 86/86, Run Store 53/53. Пропусков нет.

Оба сценария из [CI-LOOPBACK-01](issues/CI-LOOPBACK-01/evidence.md) — `ReadOnlyCatalogTests.test_managed_http_requires_registered_standard_origin_and_write_token` и `CloudRuApplicationTests.test_constructor_catalog_is_read_only_scoped_and_filtered` — прошли в этом запуске. Причина первых двух обрывов на HOME не установлена. STANDARD и Web Alarm smoke не были запущены на №963 по их фильтрам paths. Исторический S1 с приватными RAW не запускался.

**WA4-O · OPEN.** В отдельной копии опубликованного кода в Linux воспроизведён отказ DemoLauncherTests.test_launcher_starts_local_fixture_and_serves_ui_without_browser. Оба HTTP-ответа 200, /ui совпал с полной сборкой `d1c86312980b` (546 870 байт). В `wa4o_ui_launcher.py` проверка verify_response требует Web Alarm Workspace. Заголовок Студии давно изменён. Ложноположительный контроль — ответ только со старым title при верном /status принят. Нужна отдельная проверка подписи службы, версии сборки и обязательной разметки, в том числе на неполном ответе. На Linux замечена отдельная проблема учёта dir_fd в изоляции WA4-A при удалении временных файлов. Одна ошибка и отказ в одном сценарии дали невозможное passed=-1. Полный пакет Linux не принят. [Первоначальный отказ WA4-O](issues/CI-WA4O-01/evidence.md) · FOLLOWUP-WUA-WA4O-TITLE-001.

## Какие копии можно снять с учёта

**A · 34 пути, 102 883 байта на HOME.** Все файлы [зеркала H74](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/H74-publication-authority-fix) имеют идентичные [оригиналы](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/H74-publication-authority-fix). Среди них патч, исходный RED, манифест и его контрольная сумма. В основной папке есть и более поздние материалы проверки. Ссылки из реестра и кода ведут в неё. В манифесте поле transfer указывает старое место передачи. Для восстановления доступен снимок №963. Это единственный целиком дублированный пакет. Готов к адресному исключению после решения Сильвера.

**B · 1 036 путей, 18 727 700 байт.** Восстановление из оригиналов и пяти старых файлов проверено в памяти. Перед исключением сохранить эти пять версий с привязкой к №963, описать восстановление и проверить его на чистой копии. Иначе при чтении одной папки получится неполный пакет. Состав исключений приведён ниже.

- **B1 · 705.** В H71, H72 и H73 сохраняются исходные `task_record.json`. В основной папке записи обновлены после приёмки. Старые манифесты проверяют прежние байты.
- **B2 · 331.** H84 и H85 содержат уникальные `manifest.json` до finish. Постоянный манифест включает ещё четыре файла. В обоих случаях поле original_manifest_sha256 совпало с исходным манифестом.

**C · 201 путь, 1 837 492 байта.** Оставить вместе с соответствующими пакетами. В каждом есть от 4 до 36 файлов, отсутствующих по соответствующему пути в основной папке Git. В числе зависимостей есть снимки, журналы, скрипты повторной проверки и старые карточки. При разборе H59 отдельно учесть prepare_h59_replay.py из H60. Для H74 различать исходный пакет и отдельное исправление в группе A.

| Пакет внутри reports/_transfer/Codex/ на №963 | Дубли | Группа |
|---|---:|---|
| [H74-publication-authority-fix](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/H74-publication-authority-fix) | 34 | A |
| [ASTRA-WUA-LEGACY-HISTORY-ORDER-20261210-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/ASTRA-WUA-LEGACY-HISTORY-ORDER-20261210-001) | 44 | B1 |
| [CODEX-WUA-RAW-PUBLICATION-ORDER-20261210-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-RAW-PUBLICATION-ORDER-20261210-001) | 319 | B1 |
| [CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001) | 342 | B1 |
| [ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001) | 116 | B2 |
| [ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001) | 215 | B2 |
| [CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001) | 16 | C |
| [CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001) | 25 | C |
| [CODEX-WUA-D7-READONLY-RECOVERY-20261130-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001) | 40 | C |
| [CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001) | 9 | C |
| [CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001) | 13 | C |
| [CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001) | 13 | C |
| [CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001) | 15 | C |
| [CODEX-WUA-CHAT-STORAGE-REGRESSION-20261204-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-CHAT-STORAGE-REGRESSION-20261204-001) | 14 | C |
| [CODEX-WUA-H73-AST-RECONCILIATION-20261211-001](https://github.com/maxrus82gm-svg/ag_llm/tree/645acd596e21909ae0d50bbe890e53331c019a30/reports/_transfer/Codex/CODEX-WUA-H73-AST-RECONCILIATION-20261211-001) | 56 | C |

### Пять исключений для восстановления B

Группа B включает все пути указанных пяти зеркал на №963, кроме одного файла на пакет. Ниже приведены Git blob исходных версий. При восстановлении брать их с №963 по полному пути в зеркале. Остальные относительные пути воспроизводятся из одноимённых оригиналов на том же SHA. Для проверки нужны и старые правила .gitattributes.

| Пакет | Сохранить | Blob |
|---|---|---|
| H71 | task_record.json | `ba55e14c993064377a6dddec30254de0820c0c7b` |
| H72 | task_record.json | `9191c5b51d67e2495aba4dfa6e26ee7ee077c22e` |
| H73 | task_record.json | `9e8469fdffe3ad5567bfcc86e0820246853156fd` |
| H84 | manifest.json | `47f8ea247e70d73163e4b4b3718ed18c66246303` |
| H85 | manifest.json | `88ca3330336e4b54842b598835190b6aeb52a0dc` |

## Как воспроизвести отбор и проверку

1. В дереве №963 для каждого `reports/_transfer/Codex/<пакет>/<путь>` сравнить режим и Git blob с `reports/<пакет>/<путь>`. Сверить индекс, реальные файлы и SHA-256 на HOME. Из 1 716 путей совпали 1 271, различаются 25, без пары в Git 420. В числе последних все 23 локальных дубля Сола. Их сохранить. Из 1 271 оригинала 1 047 тоже подпадают под .gitignore, включая 28 в группе A. Оригиналы должны остаться в Git. Не применять массовую очистку по .gitignore.
2. При моделировании исключённые пути заменены содержимым соответствующих Git-объектов оригиналов, прочие файлы взяты из исходного дерева. По относительным путям и режимам в памяти построены деревья всех 15 пакетов. Все 15 Git tree SHA совпали. Проверены 1 420 строк files с размерами и SHA-256. У 1 228 совпали байты Git, у 191 потребовался CRLF. Для d7-readonly.patch из H55 воспроизведён смешанный формат unified diff с LF в заголовках и CRLF в строках изменений и контекста. Получено 22 492 байта, SHA-256 совпал. Исходники не перезаписывались.
3. Поиск по текущему дереву, статическим и составным путям, скриптам и workflow. Все пять workflow с обращениями к _transfer используют закреплённые версии. Исторические checkout не зависят от последующей очистки HEAD. Проверка восстановления не доказывает работу неизвестных внешних потребителей.
4. Перед будущей операцией повторно сверить индекс, незаписанные изменения, точные пути и резервные копии на каждой машине. Сохранить локальные данные за пределами дерева обновления. На другой машине получение коммита со снятием с учёта может удалить ранее отслеживаемые копии. Проверить восстановление по исходному дереву и хешам. Здесь выполнена только проверка. 20 668 075 байт на HOME — сумма размеров файлов. При одинаковых Git blob объём репозитория не уменьшится на эту величину.

Контрольные SHA-256 списков путей. Пути от корня, разделитель /, сортировка Python sorted, UTF-8, LF после каждой строки. Дерево A — `9e726a98320c75b42a35904d9fba9eac50a26fe4`.

| Список | SHA-256 |
|---|---|
| Все 1 271 | `0b172ad709a1cea9d9b0677f5abb3a93fa359332e10ff5f331f72b36e68ad85f` |
| A | `184edeef35ad2e60cfa9e48095d0d6235aaadccedb4a75e7cf355ec4a65747f7` |
| B | `0e149a3e529ef4701740def61a14d2451c04cf85f06e80cf740ac7c7fdc8d977` |
| C | `f0fb0106d1175aba0f62629313d8f29742010595ff4a06bddfb3671823182f7c` |

Отдельные 15 успешных журналов Сола не входят в эти 1 271. На 12 указывают четыре старых манифеста. Остальные три требуют самостоятельного решения. Индекс сохранён.

## Итог

FOLLOWUP-WUA-CI-ARCHIVE-001 остаётся открыт. Восстановление проверено по деревьям в памяти, фактического снятия с учёта и прогона CI после него не было. Со старых источников повторно проверены H36 и наличие runner H59, манифесты H60, H61, H62, H64, H65 по их закреплённым SHA. Сверена 271 строка. Возврат H62 в текущий HEAD не нужен. H89–H92 сохранены.

PLAN_READ · HOME 20.12.2026 22:02:18 +05 · e153cd3519b6f52619485fb08d354f328903baf399337b25b64a22844ccb8954 · WUA-COLIBRI-BRIDGE-001/MVP1 без влияния. BLOCK-READ · 645acd596e21909ae0d50bbe890e53331c019a30 / 7a56ed9328ce54e931336ae12140600d4f61f7d4 / LEGACY-LIVE-01 REMOVE PENDING. Новых ограничений нет.

## 🔴 В ОЖИДАНИИ — НЕ МЕРЖИТЬ

Приёмка H94 остаётся частичной. №963 уже опубликован Сильвером в main.

## 🟡 БЛОКИРОВКИ: ПРОВЕРКА / СНЯТИЕ НЕ ЗАВЕРШЕНЫ

LEGACY-LIVE-01 · WEB_56 · FOLLOWUP-WUA-H89-WINDOW-001.
