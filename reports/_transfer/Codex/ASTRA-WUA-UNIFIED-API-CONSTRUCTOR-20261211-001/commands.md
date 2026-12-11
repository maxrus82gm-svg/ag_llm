# Воспроизведение на Windows

Рабочий каталог для команд ниже — корень репозитория. База и адреса всех 455 файлов указаны в [baseline.json](baseline.json). Входящие изменённые файлы и отпечатки проверенного результата находятся в [changes.json](changes.json). Нужны штатная .venv, Node и для браузерной проверки локальный Edge. Версии и SHA инструментов приведены в [dependencies.json](evidence/dependencies.json).

Приготовьте новое имя каталога под reports/_local. prepare.py сверяет исходники, создаёт два дерева, накладывает контекстные фрагменты патча и сверяет байты результата. Скрипт отказывается писать в существующий каталог. Для исходного RED он добавляет только тест из constructor_red.py. Авторские инструменты лежат в пакете, стандартный запускающий скрипт и два прежних независимых тестовых комплекта сверяются по адресам и SHA из манифеста. Точные копии запускающего скрипта и дополнительного отрицательного контроля H70 включены в repro_helpers.

~~~powershell
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$pkg = 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001'
$scratch = 'reports/_local/u75-repeat'
$runner = "$pkg/repro_helpers/run.py"
& $py -B -X utf8 "$pkg/prepare.py" . $scratch
if ($LASTEXITCODE -ne 0) { throw 'Проверка базы или патча завершилась ошибкой' }
function Invoke-Offline($label, $tree, $kind, [string[]]$selectors) {
    & $py -B -X utf8 $runner $scratch $label $tree $kind @selectors
}
Invoke-Offline initial-red g tests @('test_web_alarm_api_constructor')
Invoke-Offline read-red g direct @('constructor_read_probe.py')
Invoke-Offline external r tests @('test_web_alarm_model_cards','test_web_alarm_external_api','test_web_alarm_ultra_connections','test_independent_external_api','test_web_alarm_api_constructor')
Invoke-Offline ordinary r tests @('test_web_alarm_ordinary_application','test_web_alarm_ultra_chat_turn_service','test_web_alarm_ultra_chat_s5_recovery')
Invoke-Offline http r tests @('test_web_alarm_ultra_chat','test_readonly_recovery.ReadOnlyRecoveryTests','test_d7_negative_controls.D7NegativeControls')
Invoke-Offline auth-launch r tests @('test_web_alarm_standard_live','test_web_alarm_live_bootstrap','test_web_alarm_gigachat_multimodel','test_web_alarm_gigachat_live_control','test_web_alarm_launcher')
Invoke-Offline negative r tests @('test_negative_controls.NegativeControls','test_cloudru_oracle_controls.CloudRuOracleControls','test_wua_666_gates')
Invoke-Offline s1 r direct @('reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py')
Invoke-Offline s2 r direct @('test_rt002_s2_budget_policy.py')
Invoke-Offline ui r js @('test_web_alarm_evm_ui.js','test_web_alarm_ultra_chat_ui.js','test_web_alarm_operator_ui.js')
Invoke-Offline read-green r direct @('constructor_read_probe.py')
Invoke-Offline edge r direct @('constructor_edge_smoke.py')
& $py -B -X utf8 "$pkg/review_ast.py" "$scratch/g" "$scratch/r"
~~~

Первые два вызова тестов ожидаемо завершаются кодом 1. Для остальных ожидается 0. Каждый label уникален в пределах scratch. Launcher регрессии запускают временные конфигурации и мокированные обмены. Реальные рабочие CMD из корня проекта запускать для воспроизведения не требуется. Python-наборы используют штатный offline_runner с ограничением сети до loopback, временными HOME, APPDATA и TEMP. В тестах браузера Edge открывает локальную страницу через отдельный профиль с CSP connect-src 'none'. Для повторных снимков создайте пустой каталог в scratch и передайте его абсолютный путь в Invoke-Offline как второй аргумент после constructor_capture.py.

Репетиции изменений, первоначальные RED и приёмочные прогоны перечислены ниже. Точные аргументы дочернего процесса, дерево, время, код выхода, число тестов и SHA исходного журнала доступны для каждого запуска. Запись об ошибке соединения WinError 10053 сохранена наряду с тремя адресными повторами и полным последовательным запуском. [Машиночитаемые команды и результаты](evidence/runs.json)

## Все выполненные прогоны

| Журнал | Дерево | exit | PASS | FAIL | ERROR | SKIP |
|---|---|---:|---:|---:|---:|---:|
| [initial-red](evidence/runs/initial-red.txt) | u75/g | 1 | 0 | 0 | 5 | 0 |
| [constructor-first](evidence/runs/constructor-first.txt) | u75/r | 1 | 74 | 3 | 0 | 0 |
| [ui-first](evidence/runs/ui-first.txt) | u75/r | 1 | 141 | 10 | 0 | 0 |
| [python-functional](evidence/runs/python-functional.txt) | u75/r | 0 | 97 | 0 | 0 | 0 |
| [s1-before](evidence/runs/s1-before.txt) | u75/r | 1 | 15 | 3 | 0 | 0 |
| [s2-before](evidence/runs/s2-before.txt) | u75/r | 1 | 72 | 1 | 0 | 0 |
| [ui-second](evidence/runs/ui-second.txt) | u75/r | 1 | 151 | 2 | 0 | 0 |
| [ui-green](evidence/runs/ui-green.txt) | u75/r | 1 | 152 | 1 | 0 | 0 |
| [ui-green2](evidence/runs/ui-green2.txt) | u75/r | 0 | 153 | 0 | 0 | 0 |
| [constructor-integration](evidence/runs/constructor-integration.txt) | u75/r | 1 | 9 | 1 | 0 | 0 |
| [constructor-integration-fixed](evidence/runs/constructor-integration-fixed.txt) | u75/r | 1 | 9 | 1 | 0 | 0 |
| [catalog-http-green](evidence/runs/catalog-http-green.txt) | u75/r | 0 | 1 | 0 | 0 | 0 |
| [s1-reviewed](evidence/runs/s1-reviewed.txt) | u75/r | 0 | 18 | 0 | 0 | 0 |
| [s2-reviewed](evidence/runs/s2-reviewed.txt) | u75/r | 0 | 73 | 0 | 0 | 0 |
| [negative-final](evidence/runs/negative-final.txt) | u75/r | 0 | 17 | 0 | 0 | 0 |
| [external-final](evidence/runs/external-final.txt) | u75/r | 1 | 94 | 1 | 0 | 0 |
| [template-fix](evidence/runs/template-fix.txt) | u75/r | 0 | 2 | 0 | 0 | 0 |
| [ui-final](evidence/runs/ui-final.txt) | u75/r | 0 | 230 | 0 | 0 | 0 |
| [edge-real-dom](evidence/runs/edge-real-dom.txt) | u75/r | 0 | 2 | 0 | 0 | 0 |
| [read-error-g](evidence/runs/read-error-g.txt) | u75/g | 1 | 0 | 1 | 0 | 0 |
| [read-error-r](evidence/runs/read-error-r.txt) | u75/r | 0 | 1 | 0 | 0 | 0 |
| [http-recovery](evidence/runs/http-recovery.txt) | u75/r | 0 | 41 | 0 | 0 | 0 |
| [ordinary-final](evidence/runs/ordinary-final.txt) | u75/r | 0 | 65 | 0 | 0 | 0 |
| [windows-auth-launch](evidence/runs/windows-auth-launch.txt) | u75/r | 0 | 83 | 0 | 0 | 0 |
| [ui-delivery](evidence/runs/ui-delivery.txt) | u75/r | 0 | 230 | 0 | 0 | 0 |
| [edge-delivery](evidence/runs/edge-delivery.txt) | u75/r | 0 | 2 | 0 | 0 | 0 |
| [ui-previews](evidence/runs/ui-previews.txt) | u75/r | 0 | 2 | 0 | 0 | 0 |
| [external-green](evidence/runs/external-green.txt) | u75/r | 1 | 95 | 1 | 0 | 0 |
| [fixed-s1](evidence/runs/fixed-s1.txt) | u75/r | 0 | 18 | 0 | 0 | 0 |
| [fixed-s2](evidence/runs/fixed-s2.txt) | u75/r | 0 | 73 | 0 | 0 | 0 |
| [protected-final](evidence/runs/protected-final.txt) | u75/r | 0 | 8 | 0 | 0 | 0 |
| [public-patch-external](evidence/runs/public-patch-external.txt) | u75-delivery/r | 1 | 95 | 0 | 1 | 0 |
| [patch-http-recheck](evidence/runs/patch-http-recheck.txt) | u75-delivery/r | 0 | 3 | 0 | 0 | 0 |
| [patch-external-serial](evidence/runs/patch-external-serial.txt) | u75-delivery/r | 0 | 96 | 0 | 0 | 0 |
| [final-read-error](evidence/runs/final-read-error.txt) | u75-final/r | 0 | 1 | 0 | 0 | 0 |
| [final-ui](evidence/runs/final-ui.txt) | u75-final/r | 0 | 230 | 0 | 0 | 0 |
| [final-edge](evidence/runs/final-edge.txt) | u75-final/r | 0 | 2 | 0 | 0 | 0 |
| [final-previews](evidence/runs/final-previews.txt) | u75-final/r | 0 | 2 | 0 | 0 | 0 |

Для S1 исходный unittest выдал пять событий FAIL в трёх методах, включая subTest. Таблица считает методы. Для Edge и снимков единица учёта — один браузерный сценарий. Перекрывающиеся прогоны не складываются в число уникальных тестов.
