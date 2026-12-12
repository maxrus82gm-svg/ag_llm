# Дельта для WEB_51 · №36.4 и №36.5

TASK `ASTRA-WUA-EVM-PROFILE-TREE-CHECK-20261213-001`. Windows, локальные исходники H77 → кандидат `c41f91699217b09b9585a07bb0f4aea328c15eedfb60c91c920cf3b445684cbb`. Авторская проверка. В общие реестры изменения не вносились.

## Постоянное покрытие

| Файл | Дельта и риск | Доказательства |
|---|---|---|
| test_web_alarm_evm_ui.js | +7 к 70. Два H77, дерево/избранное/оценки, фон/отмена/валидаторы, конфликт двух окон и запасной storage, RESTORE_REQUIRED и повторное нажатие, 2 051 строка с выбором последнего ID | [RED](evidence/runs/red.txt), [первый GREEN](evidence/runs/green.txt), [итог](evidence/runs/ui3.txt) |
| test_web_alarm_api_profiles.py | +2 к 12. Восемь масок с повторным открытием, старый формат записи, оценки и некорректные поля, длина и защита ключа | [все 14](evidence/runs/fix-external.txt) |
| test_web_alarm_api_model_diagnostics.py | +7. Точная отправка и бюджет, подмены, чужой SSE/401/timeout, каталог без отсечения, второй ID в обычном чате с повтором, восстановление GigaChat, отказ при недействительном доступе | [все 7](evidence/runs/final-diagnostics.txt) |
| test_rt002_s1_routes.py | Усилен имеющийся тест мутаций, число методов не менялось. Убраны возможности пропустить подмену профиля, выбора и ответа в контрольном примере | [S1](evidence/runs/s1.txt), [изменения AST](security_review.md) |

## Счёт по выполненным проверкам

В [coverage.json](evidence/coverage.json) перечислены методы, группы и адресные повторы. В [runs.json](evidence/runs.json) приведены команды, exit codes, время, SHA исходных и очищенных логов. Это 807 проверок по штатным группам, без суммирования промежуточных прогонов. Это не число уникальных строк исходного кода или число запусков процессов.

| Набор | Зачтено | Ссылка и особенности |
|---|---:|---|
| RT002 S1, S2, 666, отрицательные | 108 | [18](evidence/runs/s1.txt) + [73](evidence/runs/s2.txt) + [7](evidence/runs/safety.txt) + [10](evidence/runs/neg2.txt). Первичный сбой отрицательного контроля разобран в security_review.md |
| JS EVM, Chat, Operator | 244 | [244/244](evidence/runs/ui3.txt). Первоначально 242/243, затем 243/243 после совместимости со старой capability, затем добавлен большой каталог |
| External | 111 | [14 профилей, 10 конструктора, 39 карточек, 18 External API, 15 подключений, 15 независимых](evidence/runs/fix-external.txt) |
| Play обеих платформ | 7 | [HTTPX, синтетические SSE/OAuth, DPAPI, Turn, восстановление](evidence/runs/final-diagnostics.txt) |
| Ordinary, восстановление Turn, HTTP, D7 | 110 | [68 из 69](evidence/runs/ordinary.txt) + [36 из 41](evidence/runs/http.txt) + [4](evidence/runs/ntfs.txt) + [2](evidence/runs/ntfs2.txt). NTFS junction в изоляции вне ограничений песочницы. Оба исходных exit 1 сохранены |
| Запуск и авторизация, дополнительный API | 119 | [83](evidence/runs/auth-launch.txt) + [36](evidence/runs/api-extra.txt) |
| Blueprint, Turn/Agent/Storage, Core, физический TEST CMD | 101 | [16](evidence/runs/blueprints.txt) + [42](evidence/runs/turn-http-agent.txt) + [42](evidence/runs/core-bridge.txt) + [1](evidence/runs/cmd-recheck.txt) |
| H74 и контроли H33/WEB_50 | 7 | [1](evidence/runs/web50.txt) + [1](evidence/runs/after-reply.txt) + [1](evidence/runs/h33-http.txt) + [4](evidence/runs/web50-controls.txt) |

**Отдельно от 807.** Два исходных отказа H77 воспроизведены и затем прошли в каждом из пяти последовательных прогонов по 76 тестов. [1](evidence/runs/repeat1.txt), [2](evidence/runs/repeat2.txt), [3](evidence/runs/repeat3.txt), [4](evidence/runs/repeat4.txt), [5](evidence/runs/repeat5.txt). [31 состояние Edge](evidence/measurements.json), узкое окно и три масштаба. Отдельная репетиция штатной отправки перед REAL и контроль очищенного воспроизводителя. Одна REAL по решению владельца вне CI.

**Выбор повторов.** Зафиксированы [срезы исходников](evidence/stages.json) и [квитанции](evidence/layouts). Storage, boundary и первая app захватывали промежуточную редакцию. После неё изменены ответ на пустую команду проверки, изъятие прямого чтения серверного ключа в карточке, снятие численного ограничения списка предпочтений, отдельные подписи/стили, совместимость фильтра для старого OFFLINE и тесты. Полный External, затронутые UI, диагностика и CMD перепроверены по риску. Изменения не затрагивали ранее подтверждённые операции RAW, бюджет и механизм разрешений. Расхождение в boundary для теста HTTP намеренное и воспроизводится verify.py. Счёт не означает один сквозной прогон опубликованной ревизии.

**REUSED EVIDENCE / NOT RERUN.** У H74 повторены затронутые сценарии доступа, жизненного цикла, протокола и независимая контрпроба WEB_50. Две дисковые проверки PublicationOrderTests замены каталога и дубликата до резервирования переиспользованы по [проверенным отпечаткам](evidence/reuse.json). Их код, context_storage и версия Python совпали. В исходном журнале H76 обе строки ok. Пять прежних пропусков symlink к результату не добавлялись. Полный бенчмарк большого RAW и не затронутые движки Client/Manager не запускались.

**Для CI.** Сохранить явный запуск двух полных модулей test_web_alarm_api_profiles и test_web_alarm_api_constructor, включить test_web_alarm_api_model_diagnostics и весь EVM JS. Автоматический выбор старого профиля не считать доказательством их охвата. Новые тесты не должны получать реальные credentials. Windows-проверки DPAPI, ACL и junction требуют поддерживающей среды. Для №36.5 оставить независимую проверку H77-SYNC, H77-KEY и H76-CI-COVERAGE открытой до WEB_51 и точного CI.
