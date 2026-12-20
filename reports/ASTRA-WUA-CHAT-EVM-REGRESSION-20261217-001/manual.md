# Воспроизведение и откат

Работать в отдельной копии на Windows с точными исходниками из [списка файлов](sources.json). Штатное окружение проекта по №22 §4.0, Python 3.12.10, pywin32 312, httpx 0.28.1, Node.js v22.20.0. Браузеры в выполненной серии — Chrome 159.0.8154.108 и Edge 159.0.4402.72. Адресные тесты вызывают только синтетические API и локальный имитатор Client. Не подставлять рабочий профиль, ключи или каталог Студии. Сценарии с правами Windows требуют доступных файловых проверок и временных профилей.

## Подготовка

Все команды выполняются из корня проекта в PowerShell. Каталог для воспроизведения должен быть новым в отдельной проверочной копии. При совпадении имён остановиться, чтобы сохранить прежние доказательства. Команды для M применимы и к иному разрешённому рабочему корню. Для S согласование относилось только к данному исполнению. Нужен изолированный каталог конкретной задачи.

```powershell
$id = 'ASTRA-WUA-CHAT-EVM-REGRESSION-20261217-001'
$r = "reports/$id"
$work = "reports/_local/$id"
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$guard = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
$s1 = 'reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py'
$run = "$r/evidence/tests/run.py"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
if (Test-Path -LiteralPath $work) {throw 'Use a fresh project copy'}
& $py -B -X utf8 "$r/evidence/tests/replay.py" "$work/base"
if ($LASTEXITCODE) {throw 'Baseline differs'}
Copy-Item -LiteralPath "$r/evidence/before.json" -Destination "$work/base.json"
& $py -B -X utf8 "$r/evidence/tests/layout.py" final
if ($LASTEXITCODE) {throw 'Layout failure'}
New-Item -ItemType Directory -Path "$work/final/.venv/Scripts","$work/final/.venv/Lib/site-packages" | Out-Null
Copy-Item -LiteralPath .venv/Scripts/python.exe -Destination "$work/final/.venv/Scripts/python.exe"
Copy-Item -LiteralPath .venv/pyvenv.cfg -Destination "$work/final/.venv/pyvenv.cfg"
(Resolve-Path .venv/Lib/site-packages).Path | Set-Content -LiteralPath "$work/final/.venv/Lib/site-packages/project.pth" -Encoding ASCII
```

Сверить напечатанный SHA с sources.json. Для CMD активатор проверяет именно локальный .venv внутри копии. В испытаниях используется тестовый перехват открытия браузера. Любая работа с внешними моделями исключена.

## Тестовые команды

Здесь приведены запуск штатных групп и выборка повтора. По каждой строке [реестра](checks.md) ссылка «команда» ведёт к квитанции, где указаны аргументы. Для штатных групп используйте run.py с kind и args из этой квитанции. Обозначение <repo> соответствует корню тестовой копии, <scratch> или <sandbox> — корню временных данных. Для ранних отрицательных контролей обязательно использовать early. Этот режим загружает штатный sitecustomize до импорта тестов. Стандартные группы tests проходят через offline_runner.py. Для тестов сборки S1 и S2 запускаются указанные самостоятельные точки входа. У всех запусков новые имена и изолированные домашние каталоги.

```powershell
& $py -B -X utf8 $run $work finalS1 final direct $s1
& $py -B -X utf8 $run $work finalS2 final direct test_rt002_s2_budget_policy.py
& $py -B -X utf8 $run $work finalControls final direct $guard script (Resolve-Path "$r/evidence/ast/audit.py").Path
& $py -B -X utf8 $run $work finalNode final js test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js
& $py -B -X utf8 $run $work finalio final direct $guard script (Resolve-Path "$r/evidence/tests/scan_only.py").Path
$sel=(Get-Content -LiteralPath "$r/evidence/runs/M/finalweb56.json" -Raw -Encoding UTF8 | ConvertFrom-Json).args
& $py -B -X utf8 $run $work finalweb56 final tests @sel
& $py -B -X utf8 $run $work finalSSD403 final tests test_web_alarm_ordinary_application.CloudRuApplicationTests.test_constructor_catalog_is_read_only_scoped_and_filtered
& $py -B -X utf8 $run $work finalSSDrun final direct $guard script (Resolve-Path "$r/evidence/tests/run_store_tests.py").Path
& $py -B -X utf8 $run $work finalSSDcore final tests test_web_alarm_ordinary_admission test_web_alarm_ordinary_core_bridge test_web_alarm_ultra_chat_s5 test_web_alarm_ultra_chat_s5_recovery test_web_alarm_ultra_chat_storage test_web_alarm_agent_chat test_web_alarm_agent_provider_codec test_web_alarm_ui
& $py -B -X utf8 $run $work finalSSDapp final tests test_web_alarm_ordinary_application test_web_alarm_perchat_usage_settings
& $py -B -X utf8 $run $work finalSSDclient final tests test_web_alarm_colibri_bridge_transport test_web_alarm_colibri_standard_wiring
& $py -B -X utf8 $run $work finalSSDrecovery final tests test_web_alarm_chat_recovery test_web_alarm_graceful_exit
& $py -B -X utf8 $run $work finalSSDdiag final tests test_web_alarm_api_constructor test_web_alarm_api_profiles test_web_alarm_api_model_diagnostics test_web_alarm_evm_unified test_web_alarm_external_api test_web_alarm_model_cards test_web_alarm_ultra_connections
& $py -B -X utf8 $run $work finalSSDcontext final tests test_web_alarm_chat_context_limits
& $py -B -X utf8 $run $work finalSSDstorage final tests test_web_alarm_chat_sidebar test_web_alarm_chat_history_cache test_web_alarm_chat_performance test_web_alarm_ultra_chat test_readonly_recovery test_web_alarm_persistent_connection test_web_alarm_workspace_registry
& $py -B -X utf8 $run $work finalSSDturns final tests test_web_alarm_ultra_chat_turn test_web_alarm_ultra_chat_turn_http test_web_alarm_ultra_chat_turn_service test_web_alarm_ultra_chat_turn_s4b
& $py -B -X utf8 $run $work finalSSDguard final early test_web_alarm_ultra_chat_turn_s4b.OfflineTurnTests.test_no_oauth_http_or_credentials_and_guard_controls test_web_alarm_ultra_chat_s5.HttpAndTkTests.test_guard_and_provider_controls test_ordinary_chat_service.OfflineBoundary.test_early_process_guard_negative_controls
& $py -B -X utf8 $run $work finalSSDchecks final tests test_wua_666_gates test_negative_controls.NegativeControls test_cloudru_oracle_controls
& $py -B -X utf8 $run $work finalSSDdirect final tests test_web_alarm_gigachat_multimodel.ProtocolTests.test_real_route_six_models_history_cached_reasoning_reopen_and_no_replay test_web_alarm_gigachat_multimodel.ProtocolTests.test_catalog_unavailable_and_caps_are_not_preferences test_web_alarm_gigachat_multimodel.ProtocolTests.test_errors_one_physical_post_no_auto_refresh_retry test_web_alarm_gigachat_multimodel.ProtocolTests.test_approval_reuse_expiry_tls_and_default_authority_denied test_web_alarm_gigachat_multimodel.ProtocolTests.test_version_mismatch_missing_usage_and_budget_limit
& $py -B -X utf8 $run $work finalSSDlauncher final tests test_web_alarm_ordinary_test_activation test_web_alarm_launcher
& $py -B -X utf8 $run $work finalSSDextended final direct $guard script (Resolve-Path "$r/evidence/tests/extended.py").Path
& $py -B -X utf8 $run $work finalSSDdraintrace final direct $guard script (Resolve-Path "$r/evidence/tests/drain_trace.py").Path
& $py -B -X utf8 $run $work finalSSDloopback final direct $guard script (Resolve-Path "$r/evidence/tests/loopback.py").Path
& $py -B -X utf8 $run $work finalSSDloopbackfin final direct $guard script (Resolve-Path "$r/evidence/tests/loopback_fin.py").Path
& $py -B -X utf8 $run $work finalSSDstd86c final direct $guard script (Resolve-Path "$r/evidence/recovery/std86c.py").Path
& $py -B -X utf8 $run $work finalSSDbuffer final direct $guard script (Resolve-Path "$r/evidence/recovery/buffer.py").Path
& $py -B -X utf8 $run $work finalexactjson final direct $guard script (Resolve-Path "$r/evidence/tests/exact_json.py").Path
& $py -B -X utf8 $run $work finallimitsprobe final direct $guard script (Resolve-Path "$r/evidence/tests/limits_probe.py").Path
& $py -B -X utf8 $run $work finalvisibility final direct $guard script (Resolve-Path "$r/evidence/tests/visibility.py").Path
& $py -B -X utf8 $run $work finalconsent final direct $guard script (Resolve-Path "$r/evidence/tests/consent.py").Path
& $py -B -X utf8 $run $work finalSmallModels final direct $guard script (Resolve-Path "$r/evidence/tests/smaller.py").Path
& $py -B -X utf8 $run $work finalmodelCrash final direct $guard script (Resolve-Path "$r/evidence/tests/model_crash.py").Path
```

В приведённой последовательности метка SSD служит идентификатором прошлой квитанции. Накопитель задаётся физическим местоположением $work. Для второй копии применялась та же layout.py с третьим аргументом, полным путём на S для base и final, и отдельным окружением .venv. Не выполнять очистку корня чужого стенда. Сценарии `finalSSDstd86c` и `finalmodelCrash` завершают только свои дочерние процессы.

## Как повторить отрицательный контроль

Те же файлы тестов запускаются поверх исходной реализации. Ожидается ненулевой exit всех трёх групп, указанных ниже. Сопоставьте отдельные методы с [реестром RED → GREEN](regressions.md). Сохраняйте журналы перед следующим запуском. Для сравнения контекста с 19 парами дополнительно запустить test_web_alarm_chat_context_limits.StandardWindow.test_web56_nineteen_pairs_and_restart.

```powershell
$tests=(Get-Content -LiteralPath "$r/evidence/detected-tests.json" -Raw -Encoding UTF8 | ConvertFrom-Json).PSObject.Properties.Name
& $py -B -X utf8 "$r/evidence/tests/layout.py" corpusRed @tests
if ($LASTEXITCODE) {throw 'Snapshot error'}
$sel=(Get-Content -LiteralPath "$r/evidence/runs/M/finalweb56.json" -Raw -Encoding UTF8 | ConvertFrom-Json).args
& $py -B -X utf8 $run $work corpusHandlers corpusRed js --test-name-pattern WEB56 test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js
& $py -B -X utf8 $run $work corpusIndex corpusRed direct $guard script (Resolve-Path "$r/evidence/tests/scan_only.py").Path
& $py -B -X utf8 $run $work corpusWeb corpusRed tests @sel
```

## Браузер и накопитель

Основные браузерные запуски на M приведены ниже. Цикл обрывов из network-plan.json запускается один раз, отдельно от нагрузочных тестов. Каждое имя обозначает новый профиль. При ошибке сохраняется первичный результат. Имена браузеров и порядок являются частью сценария. Для повторения физических замеров выполнить сначала базовые строки и затем итоговые на каждом физическом накопителе отдельно. Снять значения программой summarize.py, а после двух серий с обращённым порядком — quiet.py. При пересчёте скрипты используют обезличенные квитанции из evidence/runs/M и evidence/runs/S. Для сохранения фактического результата работайте с копией пакета. В свежей копии без прежних квитанций запуск evidence/tests/collect.py M либо S снимает копию показаний, проверяет совпадение исходников по каждой квитанции и сопоставляет уже существующие записи. На оригинале старые записи не перезаписываются. Для S дополнительно проверяется метка владельца стенда. Команда пересчёта перезаписывает производную таблицу.

```powershell
& $py -B -X utf8 "$r/evidence/browser/launch_reopen.py" $work final virtualfinalReopenChrome chrome
& $py -B -X utf8 "$r/evidence/performance/launch_small.py" $work edgefinalBenchSingleChrome
& $py -B -X utf8 "$r/evidence/performance/launch_small.py" $work edgefinalBenchMixedChrome
& $py -B -X utf8 "$r/evidence/performance/launch_accept.py" $work edgefinalBenchLongSingleChrome
& $py -B -X utf8 "$r/evidence/performance/launch_accept.py" $work edgefinalBenchLongMixedChrome
& $py -B -X utf8 "$r/evidence/performance/launch_thumb.py" $work edgefinalBenchThumbChromeTest
& $py -B -X utf8 "$r/evidence/performance/launch_anchor.py" $work edgefinalBenchAnchorChromeTest
& $py -B -X utf8 "$r/evidence/browser/launch_stop.py" $work edgefinalBenchStopChrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchC1Chrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchC2Chrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchRecoveryChrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchLookupChrome
& $py -B -X utf8 "$r/evidence/browser/launch_reopen.py" $work final virtualfinalReopenEdge edge
& $py -B -X utf8 "$r/evidence/performance/launch_small.py" $work edgefinalBenchSingleEdge
& $py -B -X utf8 "$r/evidence/performance/launch_small.py" $work edgefinalBenchMixedEdge
& $py -B -X utf8 "$r/evidence/performance/launch_accept.py" $work edgefinalBenchLongSingleEdge
& $py -B -X utf8 "$r/evidence/performance/launch_accept.py" $work edgefinalBenchLongMixedEdge
& $py -B -X utf8 "$r/evidence/performance/launch_thumb.py" $work edgefinalBenchThumbEdgeTest
& $py -B -X utf8 "$r/evidence/performance/launch_anchor.py" $work edgefinalBenchAnchorEdgeTest
& $py -B -X utf8 "$r/evidence/browser/launch_stop.py" $work edgefinalBenchStopEdge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchC1Edge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchC2Edge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchRecoveryEdge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchLookupEdge
foreach($app in @('Chrome','Edge')){
 & $py -B -X utf8 "$r/evidence/browser/launch_choice.py" $work "edgefinalBenchChoice$app"
 & $py -B -X utf8 "$r/evidence/browser/limits/launch.py" $work final "virtualfinalLimits$app" ($app.ToLowerInvariant())
}
$plan=Get-Content -LiteralPath "$r/evidence/network-plan.json" -Raw -Encoding UTF8 | ConvertFrom-Json
foreach($label in $plan.labels){
 & $py -B -X utf8 "$r/evidence/browser/launch.py" $work $label
}
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromeSolo
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromePeer
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProEdgeSolo
& $py -B -X utf8 "$r/evidence/performance/launch_open.py" $work edgebaseBenchOpenChrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgebaseBenchSwitchChromeLongDraft
& $py -B -X utf8 "$r/evidence/browser/flow/launch.py" $work base virtualbaseFlowLongDraftChrome chrome
& $py -B -X utf8 "$r/evidence/performance/launch_open.py" $work edgebaseBenchOpenEdge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgebaseBenchSwitchEdgeLongDraft
& $py -B -X utf8 "$r/evidence/browser/flow/launch.py" $work base virtualbaseFlowLongDraftEdge edge
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgefinalBenchProChromeSolo
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgefinalBenchProChromePeer
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgefinalBenchProEdgeSolo
& $py -B -X utf8 "$r/evidence/performance/launch_open.py" $work edgefinalBenchOpenChrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchSwitchChromeLongDraft
& $py -B -X utf8 "$r/evidence/browser/flow/launch.py" $work final virtualfinalFlowLongDraftChrome chrome
& $py -B -X utf8 "$r/evidence/performance/launch_open.py" $work edgefinalBenchOpenEdge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgefinalBenchSwitchEdgeLongDraft
& $py -B -X utf8 "$r/evidence/browser/flow/launch.py" $work final virtualfinalFlowLongDraftEdge edge
& $py -B -X utf8 "$r/evidence/performance/interleave.py" $work Final | Set-Content -LiteralPath "$r/evidence/alternate-M-Final.txt" -Encoding UTF8
Write-Output "INTERLEAVED_EXIT=$LASTEXITCODE"
& $py -B -X utf8 $run $work timedFinalHistory final direct $guard script (Resolve-Path "$r/evidence/performance/history.py").Path 3 base final
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgefinalBenchProChromeSoloQuietA
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromeSoloQuietA
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromePeerQuietA
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgefinalBenchProChromePeerQuietA
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgefinalBenchProEdgeSoloQuietA
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProEdgeSoloQuietA
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromeSoloQuietB
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgefinalBenchProChromeSoloQuietB
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgefinalBenchProChromePeerQuietB
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromePeerQuietB
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProEdgeSoloQuietB
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgefinalBenchProEdgeSoloQuietB
& $py -B -X utf8 "$r/evidence/performance/interleave.py" $work Quiet | Set-Content -LiteralPath "$r/evidence/alternate-M-Quiet.txt" -Encoding UTF8
Write-Output "INTERLEAVED_EXIT=$LASTEXITCODE"
```

Дополнительная серия Edge запускается после основной серии отдельно. В режиме Trace и Foreground работают копии драйвера с регистрацией состояния окна. Дополнительная серия сохраняется отдельно в [разборе Edge](edge.md).

```powershell
$ErrorActionPreference='Stop'
& node --check "$r/evidence/browser/network_trace.cjs"
if($LASTEXITCODE){throw 'Diagnostic source error'}
foreach ($trial in @('Repeat05','Repeat08','Trace01','Trace02','Trace03','Trace04','Trace05','Foreground01','Foreground02','Foreground03')){
 $label="edgefinalBenchNetworkEdge$trial"
 if ($trial.StartsWith('Repeat')) {
  & $py -B -X utf8 "$r/evidence/browser/launch.py" $work $label
 } else {
  & $py -B -X utf8 "$r/evidence/browser/launch_trace.py" $work $label
 }
}
```

Для расширенной покадровой записи перехода между проектами и моделями выполнены две команды в отдельной серии.

```powershell
& $py -B -X utf8 "$r/evidence/browser/flow_trace/launch.py" $work final virtualfinalFlowTraceLongDraftChrome chrome
& $py -B -X utf8 "$r/evidence/browser/flow_trace/launch.py" $work final virtualfinalFlowTraceLongDraftEdge edge
```

Пересчёт по сохранённым данным без запуска приложения выполняется в новом экземпляре пакета из корня проекта.

```powershell
& $py -B -X utf8 "$r/evidence/tests/network.py"
& $py -B -X utf8 "$r/evidence/tests/supplement.py"
& $py -B -X utf8 "$r/evidence/performance/summarize.py"
& $py -B -X utf8 "$r/evidence/performance/quiet.py"
& $py -B -X utf8 "$r/evidence/performance/stages.py"
```

## Ручная приёмка на синтетической копии

1. **Окно.** Открыть GigaChat 2 Pro с разрешённым синтетическим подключением. Установить 200 000 и резерв 128, вставить 300 000 букв «т». Сначала вернуть каталог без окна, затем 128 000, затем 200 000. Проверить неопределённость, отказ с сохранённым текстом и совпадение исходной строки с последним телом. Ожидается 1 / 0 / 1 обращений.
2. **Выбор.** Открыть один чат в двух окнах, выбрать Pro. Временно задержать сохранение Max на стенде. Проверить Enter, два Enter и кнопку, отсутствие отправки. Отпустить запись. Лишь после явного действия должен уйти один запрос Max. Отдельно проверить отказ учёта и отказ записи. Нажать F5, сверить второе окно и длинный черновик. Сменить маршрут во время ответа и сверить исходное имя на завершённом ответе.
3. **Срок.** Для каждой из двух тестовых целей и внешнего профиля сверить статус в чате, EVM, избранном и списке API. Передвигать часы тестовой карточки, оставляя системные часы нетронутыми. На 29 сутках 23:59:59 подтверждение действует, на 30 сутках устаревает. Повторно открыть старый Turn. Время должно остаться прежним. Выполнить новый успешный ответ. Убедиться в новом сроке. Поменять ключ, отозвать разрешение, проверить раздельные действия подключения и статуса запроса.
4. **Перезапуск.** Подготовить 224 RAW, отправить реплику, ввести следующую. Во втором окне обновить страницу при загрузке истории, оборвать один GET до заголовков, затем проверить отдельно 503. В каждом окне сверить строку, ленту, сохранность нового ввода и отсутствие повторного POST. После успеха нужны 226 записей, одна попытка. Для Stop смотреть только подтверждённый префикс, допускается UNKNOWN без приписывания полного ответа.
5. **Прокрутка.** На 6 и 2 000 сообщениях разных моделей прокрутить над текстом и пустыми полями. Отойти на 1, 12, 32, 33 и 85 px, перейти ползунком к 1240. Сопоставить ID и смещение во время потока, смены модели, поиска, изменения высоты, сворачивания и разворачивания. Нажать «К последнему», проверить исчезновение кнопки. Проверить полное копирование кода, три совпадения и очистку.
6. **Настройки.** Убедиться, что папка выбирается в шапке. Проверить обе вкладки под EVM, закрытие панели по фону и при сохранении. Перетащить выделение редактора API наружу. Несохранённые изменения должны остаться. Проверить 851 → 850 → 851, масштаб 100/125/150 %, предупреждение при 1249/1250/1540. Сравнить данные и подписи до и после F5, в том числе 429.
7. **Изоляция.** Привязать два синтетических проекта с одноимёнными файлами. Поочерёдно проверить раздельные разрешения, отзыв, недоступную цель, занятый слот, остановку и возврат тестового Client. Проверить отсутствие дополнительных обращений и сохранность исходного разговора.

## Откат

[Изменения](changes.json) содержат хеши и тип конца строки до и после. [Обратимая разница](diff.patch) проверяется без записи вызовом `replay.py` без аргументов. С новым путём под reports/_local скрипт восстанавливает базу в отдельном каталоге. При согласованном откате сверить, что текущий файл всё ещё соответствует after, и перенести только 19 отмеченных исходных файлов из проверенной базы или из локальной резервной копии Backups по этому TASK ID. При расхождении зафиксировать параллельную правку и сохранить её. Сверить before и повторить защитные проверки. История, учёт, разрешения, чужие файлы, служебные записи сдачи и данные чатов откату исходников не подлежат.
