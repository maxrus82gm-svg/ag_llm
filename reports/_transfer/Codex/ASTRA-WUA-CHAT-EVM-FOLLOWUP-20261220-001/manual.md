# Команды воспроизведения

Работать в отдельной копии на Windows с установленной средой проекта. Все временные каталоги должны быть новыми. Скрипты испытаний находятся только в отчётном пакете. Не переносить их в поставку приложения. Временный стенд S согласован только для этого исполнения. WUA запускается на loopback с синтетическими целями и отдельным браузерным профилем. Сохранить запрет выхода к поставщикам.

## Подготовка и регрессия

```powershell
$id='ASTRA-WUA-CHAT-EVM-FOLLOWUP-20261220-001'
$r="reports/$id"
$work="reports/_local/$id"
$py=(Resolve-Path '.venv/Scripts/python.exe').Path
$guard='reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
$s1='reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py'
$run="$r/evidence/tests/run.py"
$card='Документация/000_Задачи Codex.md'
$env:PYTHONDONTWRITEBYTECODE="1"
$env:PYTHONUTF8="1"

if (Test-Path -LiteralPath $work){throw 'Use a fresh isolated copy'}
& $py -B -X utf8 "$r/evidence/tests/replay.py" "$work/base"
if ($LASTEXITCODE){throw 'source mismatch'}
Copy-Item -LiteralPath "$r/evidence/before.json" -Destination "$work/base.json"
& $py -B -X utf8 "$r/evidence/tests/layout.py" done
if ($LASTEXITCODE){throw 'snapshot'}
& $py -B -X utf8 "$r/evidence/tests/layout.py" oldplus test_web_alarm_ultra_chat_ui.js test_web_alarm_chat_history_cache.py test_web_alarm_ordinary_application.py test_run_store_v2.py test_web_alarm_chat_recovery_browser.cjs
if($LASTEXITCODE){throw 'copy'}
& $py -B -X utf8 $run $work oldplusUI oldplus js --test-name-pattern H91 test_web_alarm_ultra_chat_ui.js
& $py -B -X utf8 $run $work oldplusIO oldplus direct $guard script (Resolve-Path "$r/evidence/tests/io.py").Path
& $py -B -X utf8 $run $work oldplusModel oldplus tests test_web_alarm_ordinary_application.CloudRuApplicationTests.test_selection_replaces_once_without_unlinking_the_consumed_temp
& $py -B -X utf8 $run $work oldplusCold oldplus tests test_web_alarm_chat_history_cache.HistoryTests.test_cold_batches_cover_every_raw_once_with_no_extra_futures
& $py -B -X utf8 $run $work doneUI done js --test-name-pattern H91 test_web_alarm_ultra_chat_ui.js
& $py -B -X utf8 $run $work doneIO done direct $guard script (Resolve-Path "$r/evidence/tests/io.py").Path
& $py -B -X utf8 $run $work doneModel done tests test_web_alarm_ordinary_application.CloudRuApplicationTests.test_selection_replaces_once_without_unlinking_the_consumed_temp
& $py -B -X utf8 $run $work doneCold done tests test_web_alarm_chat_history_cache.HistoryTests.test_cold_batches_cover_every_raw_once_with_no_extra_futures
& $py -B -X utf8 $run $work doneS1 done direct $s1
& $py -B -X utf8 $run $work doneS2 done direct test_rt002_s2_budget_policy.py
& $py -B -X utf8 $run $work doneNode done js test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js
& $py -B -X utf8 $run $work doneControls done direct $guard script (Resolve-Path "$r/evidence/ast/audit.py").Path
& $py -B -X utf8 "$r/evidence/browser/flow_trace/launch.py" $work done virtualdoneFlowTraceLongDraftChrome chrome
& $py -B -X utf8 "$r/evidence/browser/launch_choice.py" $work edgedoneBenchChoiceChrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgedoneBenchLookupChrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgedoneBenchC1Chrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgedoneBenchC2Chrome
& $py -B -X utf8 "$r/evidence/performance/launch_thumb.py" $work edgedoneBenchThumbChromeTest
& $py -B -X utf8 "$r/evidence/performance/launch_anchor.py" $work edgedoneBenchAnchorChromeTest
& $py -B -X utf8 "$r/evidence/browser/flow_trace/launch.py" $work done virtualdoneFlowTraceLongDraftEdge edge
& $py -B -X utf8 "$r/evidence/browser/launch_choice.py" $work edgedoneBenchChoiceEdge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgedoneBenchLookupEdge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgedoneBenchC1Edge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgedoneBenchC2Edge
& $py -B -X utf8 "$r/evidence/performance/launch_thumb.py" $work edgedoneBenchThumbEdgeTest
& $py -B -X utf8 "$r/evidence/performance/launch_anchor.py" $work edgedoneBenchAnchorEdgeTest
$plan=Get-Content -LiteralPath "$r/evidence/network-plan-done.json" -Raw -Encoding UTF8 | ConvertFrom-Json
foreach($label in $plan.labels){
 & $py -B -X utf8 "$r/evidence/browser/launch.py" $work $label
}
```

Команды oldplus проверяют RED и должны дать ненулевой exit. Сравнить хеши с [описью тестов](evidence/tests-only.json). Интерфейс, ранний guard, команды Python и аргументы каждого сценария также перечислены в [квитанциях](checks.md). Для повторения групп с меткой SSD на новом месте используйте путь своего изолированного корня. Изготовление одинаковых снимков на S выполнялось через layout.py с именем base или done и абсолютным каталогом последним аргументом. В этом примере $work уже содержит обе копии. Маркировка SSD не меняет физическое расположение файлов.

```powershell
& $py -B -X utf8 "$r/evidence/browser/launch_probe.py" $work edgedoneBenchNetworkChromeProbe
& $py -B -X utf8 "$r/evidence/browser/launch_probe.py" $work edgedoneBenchNetworkEdgeProbe
& $py -B -X utf8 $run $work doneSSDturns done tests test_web_alarm_ultra_chat_turn test_web_alarm_ultra_chat_turn_http test_web_alarm_ultra_chat_turn_service test_web_alarm_ultra_chat_turn_s4b
& $py -B -X utf8 $run $work doneSSDrun done direct $guard script (Resolve-Path "$r/evidence/tests/run_store_tests.py").Path
& $py -B -X utf8 $run $work doneSSDcore done tests test_web_alarm_ordinary_admission test_web_alarm_ordinary_core_bridge test_web_alarm_ultra_chat_s5 test_web_alarm_ultra_chat_s5_recovery test_web_alarm_ultra_chat_storage test_web_alarm_agent_chat test_web_alarm_agent_provider_codec test_web_alarm_ui
& $py -B -X utf8 $run $work doneSSDapp done tests test_web_alarm_ordinary_application test_web_alarm_perchat_usage_settings
& $py -B -X utf8 $run $work doneSSDclient done tests test_web_alarm_colibri_bridge_transport test_web_alarm_colibri_standard_wiring
& $py -B -X utf8 $run $work doneSSDrecovery done tests test_web_alarm_chat_recovery test_web_alarm_graceful_exit
& $py -B -X utf8 $run $work doneSSDdiag done tests test_web_alarm_api_constructor test_web_alarm_api_profiles test_web_alarm_api_model_diagnostics test_web_alarm_evm_unified test_web_alarm_external_api test_web_alarm_model_cards test_web_alarm_ultra_connections
& $py -B -X utf8 $run $work doneSSDcontext done tests test_web_alarm_chat_context_limits
& $py -B -X utf8 $run $work doneSSDstorage done tests test_web_alarm_chat_sidebar test_web_alarm_chat_history_cache test_web_alarm_chat_performance test_web_alarm_ultra_chat test_readonly_recovery test_web_alarm_persistent_connection test_web_alarm_workspace_registry
& $py -B -X utf8 $run $work doneSSDguard done early test_web_alarm_ultra_chat_turn_s4b.OfflineTurnTests.test_no_oauth_http_or_credentials_and_guard_controls test_web_alarm_ultra_chat_s5.HttpAndTkTests.test_guard_and_provider_controls test_ordinary_chat_service.OfflineBoundary.test_early_process_guard_negative_controls
& $py -B -X utf8 $run $work doneSSDchecks done tests test_wua_666_gates test_negative_controls.NegativeControls test_cloudru_oracle_controls
& $py -B -X utf8 $run $work doneSSDdirect done tests test_web_alarm_gigachat_multimodel.ProtocolTests.test_real_route_six_models_history_cached_reasoning_reopen_and_no_replay test_web_alarm_gigachat_multimodel.ProtocolTests.test_catalog_unavailable_and_caps_are_not_preferences test_web_alarm_gigachat_multimodel.ProtocolTests.test_errors_one_physical_post_no_auto_refresh_retry test_web_alarm_gigachat_multimodel.ProtocolTests.test_approval_reuse_expiry_tls_and_default_authority_denied test_web_alarm_gigachat_multimodel.ProtocolTests.test_version_mismatch_missing_usage_and_budget_limit
& $py -B -X utf8 $run $work doneSSDcontrol done tests test_independent_external_api.IndependentExternalApiTests.test_local_write_capability test_negative_controls.NegativeControls.test_N01
& $py -B -X utf8 $run $work doneStore done direct $guard script (Resolve-Path "$r/evidence/tests/run_store_tests.py").Path
```

## Измерения

Последовательно на M и на отдельно согласованном S. Сохранить отдельные копии выходных таблиц каждого диска. В скриптах интерливинга имена alternate-M для второй копии заменяются на alternate-S. Каждый опыт должен иметь свой новый профиль. Серия A идёт до обратного порядка B.

```powershell
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromeSolo
& $py -B -X utf8 "$r/evidence/performance/launch_open.py" $work edgebaseBenchOpenChrome
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProEdgeSolo
& $py -B -X utf8 "$r/evidence/performance/launch_open.py" $work edgebaseBenchOpenEdge
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromePeer
& $py -B -X utf8 "$r/evidence/performance/launch_trace_open.py" $work edgebaseBenchNavChrome
& $py -B -X utf8 "$r/evidence/performance/launch_trace_open.py" $work edgebaseBenchNavEdge
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgedoneBenchProChromeSolo
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgedoneBenchProChromePeer
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgedoneBenchProEdgeSolo
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgebaseBenchSwitchChromeLongDraft
& $py -B -X utf8 "$r/evidence/browser/flow/launch.py" $work base virtualbaseFlowLongDraftChrome chrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgebaseBenchSwitchEdgeLongDraft
& $py -B -X utf8 "$r/evidence/browser/flow/launch.py" $work base virtualbaseFlowLongDraftEdge edge
& $py -B -X utf8 "$r/evidence/performance/launch_open.py" $work edgedoneBenchOpenChrome
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgedoneBenchSwitchChromeLongDraft
& $py -B -X utf8 "$r/evidence/browser/flow/launch.py" $work done virtualdoneFlowLongDraftChrome chrome
& $py -B -X utf8 "$r/evidence/performance/launch_open.py" $work edgedoneBenchOpenEdge
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgedoneBenchSwitchEdgeLongDraft
& $py -B -X utf8 "$r/evidence/browser/flow/launch.py" $work done virtualdoneFlowLongDraftEdge edge
& $py -B -X utf8 "$r/evidence/performance/interleave.py" $work Final | Set-Content -LiteralPath "$r/evidence/alternate-M-Final.txt" -Encoding UTF8
Write-Output "INTERLEAVED_EXIT=$LASTEXITCODE"
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgedoneBenchProEdgeSoloReverse
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProEdgeSoloReverse
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgedoneBenchProChromePeerReverse
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromePeerReverse
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgedoneBenchProChromeSoloReverse
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromeSoloReverse
& $py -B -X utf8 "$r/evidence/performance/interleave.py" $work Quiet | Set-Content -LiteralPath "$r/evidence/alternate-M-Quiet.txt" -Encoding UTF8
Write-Output "INTERLEAVED_EXIT=$LASTEXITCODE"
& $py -B -X utf8 $run $work timedFinalHistory done direct $guard script (Resolve-Path "$r/evidence/performance/history.py").Path 3 base done
& $py -B -X utf8 "$r/evidence/performance/launch_trace_open.py" $work edgedoneBenchNavChrome
& $py -B -X utf8 "$r/evidence/performance/launch_trace_open.py" $work edgedoneBenchNavEdge
```

Дополнительная серия M даёт 24 наблюдения на вариант и отдельный максимум.

```powershell
$plan=Get-Content -LiteralPath "$r/evidence/rank-plan.json" -Raw -Encoding UTF8 | ConvertFrom-Json
foreach($n in $plan.labels){
 & $py -B -X utf8 "$r/evidence/performance/launch.py" $work $n
}
& $py -B -X utf8 "$r/evidence/performance/interleave.py" $work Reverse | Set-Content -LiteralPath "$r/evidence/alternate-M-Reverse.txt" -Encoding UTF8
Write-Output "INTERLEAVED_EXIT=$LASTEXITCODE"
```

При переносе результатов из нового стенда используйте копию отчёта без старых квитанций. Скрипт collect.py поддерживает M и S и отказывается заменять несовпадающий исходный результат. Для S дополнительно проверяется метка владельца стенда. Уже готовые квитанции позволяют пересчитать таблицы непосредственно на копии пакета.

```powershell
& $py -B -X utf8 "$r/evidence/tests/network.py"
& $py -B -X utf8 "$r/evidence/performance/summarize.py"
& $py -B -X utf8 "$r/evidence/performance/quiet.py"
& $py -B -X utf8 "$r/evidence/performance/stages.py"
& $py -B -X utf8 "$r/evidence/performance/rank.py"
```

## Ручная приёмка

1. В синтетическом чате на 224 сообщения вводить текст при первом показе страницы и при позднем изменении статуса. Внизу должна быть видна новая реплика. После прокрутки вверх на 1, 12, 32, 33 и 85 px сохраняется позиция. Проверить возврат кнопкой и ползунком на 2 000 сообщениях.
2. Во втором окне обновить страницу при отправке. Оборвать один запрос статуса до заголовков. Сверить ID, 224 → 226, одну генерацию, одно начисление и следующий черновик. Отдельно проверить 503.
3. Перейти с API на локальную модель во время работы соседнего чата. Свернуть и раскрыть рассуждения, вернуться из пустого диалога, дважды обновить. Сопоставить строки, поток и три пары сохранённых сообщений.
4. Сменить Pro на Max с ошибкой синхронизации, с отказом учёта и при задержке. Проверить после перезапуска, что только подтверждённый выбор изменяет модель. Пока запись не подтверждена, ввод и повторное нажатие не порождают запросов.
5. Сравнить время первого HTTP-запроса, выдачи истории, собственной реплики, первого и полного ответа. Время подготовки свежего профиля учитывается отдельно. Операционная система сохраняет свой файловый кеш.

## Откат

Сначала сверить изменяемые файлы с [контрольными суммами](changes.json). При расхождении сохранить параллельную правку. [Проверка](evidence/tests/replay.py) без аргументов ничего не записывает. С новым подкаталогом reports/_local она восстанавливает базу H91 в отдельной копии. В случае согласованного отката для совпавших файлов вернуть исходные байты из этой копии или из Backups по ID данного продолжения, сверить before и повторить защитные проверки. Не изменять историю чатов, учёт, разрешения, рабочую Студию и прежние сдачи.