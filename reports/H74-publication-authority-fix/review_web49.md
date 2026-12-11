# WEB49 — независимая проверка H74 и дополнения H74
Дата: 11.12.2026. H-CODEX-000074 / CODEX-WUA-H73-AST-RECONCILIATION-20261211-001.
Предшественник: H-CODEX-000073 / CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001.

## Вердикт
Исходная сдача H74: FAIL подтвержден, два RED воспроизведены. Дополнение H74-publication-authority-fix: VERIFIED PASS в ограниченном независимом Windows OFFLINE scope. Не заменять исторический FAIL новым исходом. Это не полная продуктовая/релизная приемка H73, H74 или MVP1.

Проверенный программный коммит main №777: e3a9be0603fef7749af043c00d5299458eb73d06.
RED база №776: 2427257a98c3eff9e2e677682490cc7b340f5194, с пятью неизмененными тестами из оригинального снимка H74.
Документальный GPT №777: 222b78fd5e071b251d26bdb254862a592080864c.
Обе ветки имеют общего родителя №776, ahead/behind 1/1. Пересечений измененных путей нет. Самовольный merge/rebase/force-push запрещен; публикация closeout ожидает owner merge. Дублированный человеческий номер 777 сохранить в истории, различать SHA.

## Проверка источников
HOME, Python 3.12.10, точный чистый HEAD при старте. 455/455 нормализованных LF SHA256 проверены по манифесту H74 с четырьмя ожидаемыми заменами из дополнения.
Оба пакетных manifest: 61 + 32 payload entries, SHA256 и размеры совпали; копии в _transfer, включая manifest.json и manifest.sha256, совпали для проверенных путей. Служебные дополнительные файлы вне manifest отдельно не аттестованы.
AST web_alarm.turn_service: d689fab663cdc070c680f88aec888d95060e513abfa3eddd212afb7cf32654d5. Совпадает с текущим pin.
Источник: reports/CODEX-WUA-H73-AST-RECONCILIATION-20261211-001/report.md и security_review.md; reports/H74-publication-authority-fix/report.md, fix.patch, evidence/sources.json.
Сессия теперь проверяется перед каждым проходом подготовки и после захвата writer; для зарегистрированного Workspace согласованно удерживаются writer целевого и authority Workspace, при конфликте захвата удерживаемые этой попыткой locks освобождаются, cold I/O вне writer. Отдельные операции чтения, уже допущенные к выполнению, не заявляются как непрерывно защищенные от любого последующего отзыва. Scope: два исходных RED и соответствующие проверки, а не доказательство всех возможных конкурентных расписаний.

## Независимые проверки
HOME: reports/_local/h74-web49-777-e3a9, изолированные b/r/s/d, отдельные TEMP/HOME, штатный OFFLINE runner H73.
RED 3 PASS, 2 FAIL (test_revocation_between_preparation_attempts_stops_before_next_raw_scan и test_scope_closed_while_waiting_for_final_writer_refuses_entry), exit 1 ожидаемый.
GREEN 7/7; S1 STATIC 18/18; S2 FULL standalone 73/73; Safety 7/7; External API + N08 2/2; lifecycle H73 12/12; protocol 6/6. Всего 125/125, 0 FAIL/ERROR/SKIP в candidate suites. N08 сохранил отрицательный oracle PRODUCTION_REACHES_POLICY:planner_runtime; network denials 0 в guarded unittest runs. 
Cold turn n=1024: SUCCEEDED, 6902.491 ms; peer committed 124.115 ms, writer wait 0.3299 ms; 7 из 1032 payload reads под writer. Replay и 2 warm turns SUCCEEDED; peer committed во всех. Один локальный замер не является общей гарантией скорости или полноценным сравнением производительности.
Первичные логи и JSON квитанции: logs/; raw evidence локально, без публикации private storage. Сводка результатов review_web49.json.
Hosted CI точного main SHA: push runs отсутствовали при проверке. Полный STANDARD, Ordinary, все External, все negative, REAL, GUI, loaded-build, полный набор H73 performance повторно NOT RUN. Открытые context fixture, M16, Origin loopback, TEST GET mkdir, symlink/POSIX coverage и legacy blocks сохранены; не вводить новые ограничения.

## Документационный follow-through
PLAN_READ HOME при входе SHA e153cd3519b6f52619485fb08d354f328903baf399337b25b64a22844ccb8954: оба MVP1 IN_PROGRESS, план не изменен. BLOCK-READ main/GPT: прежние 4 записи, новые блокировки не добавлены.
После пользовательского согласования веток: перенести этот bounded verdict в review H74, существующую task_record (не создавать повторный HISTORY ID), №05/06/001/34/36.4/36.5/40 и БЛОК 4 по регламенту №18; дополнить H73 связью с H74; сохранить исходный FAIL и открытые проверки, сверить №37. Документационную задачу №777 GPT не потерять. Перед новым коммитом проверить актуальные main/GPT, номер и SLOT/readback, провести независимые hosted gates, если применимо. В этой проверке исходники, канонические документы, ветки, карточки, общий план и production не изменялись; локальный черновик review не является опубликованным closeout.

## 11.12.2026 — readback после owner merge
Merged main e886224a9001d5c60269e3133a9bbacdad861a0d; оба #777 входят в ancestry. Все 455 файлов проверяемого source closure имеют те же Git blobs, что программный #777 e3a9be0603fef7749af043c00d5299458eb73d06; ранее независимо проверены normalized LF SHA256 455/455. Прежнее описание diverged относится к моменту прогона. Hosted push CI merge не обнаружен на момент сверки; повтор идентичных 125 тестов NOT RUN / REUSED EVIDENCE. Остальные gates не закрыты.
PLAN_READ HOME 11.12.2026 после merge: e153cd3519b6f52619485fb08d354f328903baf399337b25b64a22844ccb8954, оба MVP1 IN_PROGRESS; без изменения плана.
BLOCK-READ: e886224a9001d5c60269e3133a9bbacdad861a0d / e1e605030e52d30ea808e48356fa2f074d6a2d6f / LEGACY-LIVE-01 REMOVE PENDING; LEGACY-CAPACITY-01 REMOVE PENDING; LEGACY-H62-DIALOG-01 REVIEW/REMOVE PENDING; LEGACY-WAPI-01 REVIEW OPEN.
Отдельные sanitized stdout/JSON квитанции независимой проверки: evidence/web49_h74/. RAW stdout hashes и локальный комплект: reports/_local/h74-web49-777-e3a9. Авторские отчёты, manifests и _transfer неизменны; канонические task_record H73/H74 обновляются как координаторская проекция. Для исходной побайтовой проверки авторских manifest используйте точный программный #777 либо исходный _transfer, не позднейшие review records. Прежние records сохранены в previous и Git. Сведения о непубликации выше относятся к первоначальной проверке; данный addendum готовит документальный closeout, не новый технический PASS.
