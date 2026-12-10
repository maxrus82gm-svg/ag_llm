# Воспроизведение External API OFFLINE

Windows 11, Python 3.12.10, Node 22.20.0, httpx 0.28.1, pywin32 312, jsonschema 4.26.0, mcp 2.2.0. Проверка зависимостей и импортов прошла. [Окружение](evidence/env-check.txt)

Для RED собрать изолированное дерево по всем путям `source_fingerprints.json` H68. Сверить отпечатки `tested.sha256_lf`. Наложить три файла из `snapshot/` H69 по разделу `changes` его манифеста. Для GREEN скопировать дерево RED и заменить два файла из `snapshot/` этого пакета. Сверить нормализованные байты с [source manifest](source_manifest.json). Опубликованный HEAD не проверялся. Оригинал независимого теста сохранён отдельным файлом.

В каждом запуске cwd — соответствующая папка `src` под `runtime/E70`. `$py` — абсолютный путь к штатной .venv. `$evidence` — абсолютный путь к папке evidence. `CODEX_REVIEW_SANDBOX` указывает на новую папку рядом с `src`, свою для каждого Python-прогона. Для отдельных S1/S2 TEMP/TMP направлялись в свежие папки той же копии. Переменные, содержащие TOKEN, SECRET, CREDENTIAL, API_KEY, PASSWORD, PROXY, GIGACHAT и CLOUDRU, убирались из среды дочерней PowerShell. Запуски используют `-B -X utf8`.

```powershell
$ext='reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001'
$d7='reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001'
$runner="$ext/offline_runner.py"
$env:PYTHONPATH=@((Get-Location).Path,(Join-Path (Get-Location).Path $d7),(Join-Path (Get-Location).Path $ext),$evidence)-join[IO.Path]::PathSeparator
# RED
& $py -B -X utf8 $runner tests test_independent_external_api.IndependentExternalApiTests.test_cloud_connection_confers_no_generation
# Полный RED и полный GREEN, каждый на своём дереве
& $py -B -X utf8 $runner tests test_web_alarm_external_api test_web_alarm_model_cards test_web_alarm_ultra_connections test_independent_external_api
# GREEN
& $py -B -X utf8 $runner tests test_negative_controls.NegativeControls test_cloudru_oracle_controls.CloudRuOracleControls
& $py -B -X utf8 $runner tests test_web_alarm_ultra_chat test_web_alarm_ordinary_application
& $py -B -X utf8 $runner tests test_readonly_recovery.ReadOnlyRecoveryTests test_d7_negative_controls.D7NegativeControls test_web_alarm_ultra_chat.D7ManagedReadOnlyTests
& $py -B -X utf8 $runner tests test_wua_666_gates
& $py -B -X utf8 'reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py'
& $py -B -X utf8 test_rt002_s2_budget_policy.py
& $py -B -X utf8 $runner tests test_web_alarm_colibri_bridge_transport test_web_alarm_launcher
& $py -B -X utf8 $runner tests test_web_alarm_standard_live test_web_alarm_live_bootstrap test_web_alarm_gigachat_multimodel test_web_alarm_gigachat_live_control
node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js
```

| Evidence | Exit и объём |
|---|---|
| [red-external](evidence/red-external.txt) · [red-external-full](evidence/red-external-full.txt) | Exit 1, 0/1 и 82/83. Единственный FAIL на историческом ожидании enabled |
| [external-final](evidence/external-final.txt) | Exit 0, 87/87 после добавления выключения в исторический oracle для сохранения силы N06 |
| [external-controls](evidence/external-controls.txt) | Exit 0, 10/10 ожидаемых RED с проверкой причины. Два новых контролируемых сбоя меняют только результат в тестовой среде |
| [green-s1](evidence/green-s1.txt) · [green-s2](evidence/green-s2.json) · [S2 unit](evidence/green-s2-unittest.txt) · [negative gates](evidence/green-safety.txt) | Exit 0, 18/18, 73/73 и 7/7. Приватный RAW не использовался |
| [D7](evidence/green-d7.txt) · [HTTP](evidence/green-http.txt) | Exit 0, 17/17 и 51/51. Четыре D7-сценария входят в оба набора. D8 проверен в HTTP |
| [STANDARD](evidence/green-standard.txt) · [Managed/launcher](evidence/green-managed-launcher.txt) · [JS](evidence/green-js.txt) | Exit 0, 57/57, 61/61 и 228/228. TEST и STANDARD проверены в изолированных конфигурациях |
| [oracle-first](evidence/oracle-first.txt) · [green-external](evidence/green-external.txt) | Промежуточные 5/5 и 87/87 до последнего усиления исторического теста. Итоговые метрики берутся из external-final |

В санитизированных журналах заменены рабочие пути и временные ID. Хеши оригиналов и код выхода каждого прогона сохранены. [Карта журналов](evidence/log_hashes.json)

Физический №34.1 прочитан на входе и при сдаче. SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`. Действующие блокировки и сигналы перечитаны. [Preflight](evidence/preflight.json)
