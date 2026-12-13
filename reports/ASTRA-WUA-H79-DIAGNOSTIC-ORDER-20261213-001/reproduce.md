# Повторная проверка WEB_51

Выполнять в корне интегрированного проекта на Windows через Python 3.12 с pywin32. Нужны существующие локальные зависимости, Node 22 и установленный Edge для браузерного испытания. [Версии](evidence/environment.json), [SHA оригинальных сценариев](evidence/fixture_pins.json), [точные argv, код возврата, время и SHA по каждому прогону](evidence/runs.json). Сырые stdout/stderr остаются в локальном каталоге. В обмен входят очищенные UTF-8 логи, где машинные пути заменены метками, и хеши исходных потоков.

Каждый вызов создаёт новую копию или новый каталог результата. Если указанные ниже имена уже заняты, взять новые имена внутри `reports/_local`. Исходные деревья и файлы данных приложения не использовать как каталог вывода. Пакет предполагает канонический путь `reports/<TASK-ID>` в проекте и сохранённые пакеты предшественников.

```powershell
$python = ".venv/Scripts/python.exe"
$package = "reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001"
$runner = "reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py"
$guard = "reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py"
& $python -B -X utf8 "$package/audit.py"
& $python -B -X utf8 "$package/replay.py" reports/_local/accept80_delta
& $python -B -X utf8 "$package/oracles.py" reports/_local/accept80_red red reports/_local/accept80_delta/restored
& $python -B -X utf8 "$package/oracles.py" reports/_local/accept80_green green
& $python -B -X utf8 "$package/oracles.py" reports/_local/accept80_prior prior
& $python -B -X utf8 $runner reports/_local/accept80_green restart dev direct $guard script "../../../$package/restart.py"
& $python -B -X utf8 $runner reports/_local/accept80_green late dev direct $guard script "../../../$package/late.py"
```

- [replay.py](replay.py) проверяет кандидата, восстанавливает H79 в `restored`, проверяет байты 459 файлов и прямое применение двух файлов. Контроль проведён [из исходной копии](evidence/replay.json) и [из одного кандидата и дельты](evidence/replay-verify.json). Откат рабочей копии не выполняется.
- [oracles.py](oracles.py) копирует оригиналы WEB_51 с проверкой SHA по LF. При RED три дочерних сценария должны вернуть 1 с тремя доказанными расхождениями. Последовательный контроль возвращает 0. Итог самого сценария-обёртки равен 0 только при ожидаемой матрице. У исходного ordering79 лимит 6 секунд до барьера. Прерванный до него случай не засчитывать. На GREEN проверяются 5 серий по 3, дополнительно проекция, повторное открытие и контроль. Режим prior воспроизводит H78 и H77.
- В [тесте с остановкой сервера](restart.py) новый интерпретатор выполняет GET на тех же временных файлах. [Дополнительные перестановки](late.py) удерживают непосредственно вызов записи. Новых отправок при повторе ID быть не должно.
- Для точного повторения раннего RED постоянного теста использовать отдельную копию restored в `reports/_local/<новый каталог>/dev`. Вставить [два исходных метода](evidence/initial-test-methods.txt) перед `test_registered_secondary_ordinary_chat_and_recovery` в классе ModelDiagnostics с сохранением исходных переводов строк. Сверить [SHA теста](evidence/early-tests.json). Запустить команду red-tests из [runs.json](evidence/runs.json), подставив путь к копии. Метод с задержкой даёт три расхождения. Метод с параллельным транспортом проходит.

## Регрессии на кандидате

```powershell
$box = "reports/_local/accept80_suites"
& $python -B -X utf8 "$package/verify.py" $box providers profiles-constructor-diagnostics external
& $python -B -X utf8 "$package/verify.py" $box app web50 managed-launcher api-extra
& $python -B -X utf8 "$package/verify.py" $box ordinary
& $python -B -X utf8 "$package/verify.py" $box d7
& $python -B -X utf8 "$package/verify.py" $box gates
& $python -B -X utf8 "$package/verify.py" $box boundary
& $python -B -X utf8 "$package/verify.py" $box visual
```

[verify.py](verify.py) проверяет только сопоставленные исходники, заводит отдельное дерево на группу, поднимает только тестовые экземпляры и сверяет исходники до и после. Исключение boundary задокументировано в [квитанции](evidence/groups/boundary.json). Фикстура H33 меняет один тест транспорта **только внутри одноразовой копии**. Защищённые модули прежние. Для рабочей проверки нового SHA нужен отдельный Windows CI.

В [браузерном испытании](browser.py) используются [драйвер](edge.cjs), [изолированное окружение](run_edge.py), временный профиль Edge и loopback. Установки, рабочие браузерные профили, реальные секреты, обращения к провайдерам и рабочая Studio не нужны. В [визуальном протоколе](visual.md) отдельно показаны первая версия фикстуры и окончательная. Поле visual в первичной квитанции относится к edge2, окончательный вызов edge3 выполнен отдельно в том же проверенном дереве. Обычный повтор через verify.py visual запускает уже edge3.
