# Воспроизведение и границы доказательств

08.12.2026, HOME Windows, Astra. Из корня репозитория в PowerShell. База до правок `23bf2013dfa381326007495e6a4ea5b46156325e`. Локальная GPT переведена на актуальный main fast-forward через `git fetch . main:GPT` после проверки ancestry. Первое переключение Git безопасно отказал из-за разных деревьев. После выравнивания переключение сохранило карточку и локальное состояние Obsidian. H65, включая исходники, историю и успешный [независимый запуск](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/47405857044), сохранён.

```powershell
$id='WUA-UNIFIED-API-REAL-20261205-001'
$e="reports/$id/evidence"
$py='.venv/Scripts/python.exe'
$env:PYTHONPATH=$env:CODEX_REVIEW_ARENA=(pwd).Path
$env:PYTHONUTF8='1'
$env:CODEX_REVIEW_SANDBOX="$pwd/runtime/$id/offline"
& $py -B "$e/offline_runner.py" tests test_web_alarm_external_api test_web_alarm_ordinary_application test_web_alarm_standard_live test_web_alarm_live_bootstrap test_web_alarm_gigachat_multimodel test_web_alarm_gigachat_live_control test_web_alarm_model_cards test_web_alarm_chat_sidebar test_web_alarm_ordinary_admission test_web_alarm_ordinary_core_bridge test_web_alarm_ordinary_test_activation test_ordinary_chat_service
& $py -B "$e/offline_runner.py" tests test_web_alarm_launcher.RunTests.test_r1_standard_self_test_serves_the_unchanged_page_from_the_standard_storage test_web_alarm_launcher.RunTests.test_r2_test_profile_uses_its_own_temp_storage_and_marks_the_page test_web_alarm_launcher.RunTests.test_r8_a_refused_configuration_stops_with_a_red_message_and_nothing_starts
node --test test_web_alarm_evm_ui.js test_web_alarm_ultra_chat_ui.js
& $py -B "$e/replay.py"
& $py -B "$e/edge.py"
```

RED (exit 1). Для повторения выгрузить из базы через git show три исходных модуля cloudru_transport.py, ordinary_provider.py, model_cards.py в отдельный каталог. Запустить baseline.py с этим каталогом первым аргументом, затем replay.py либо offline_runner.py и селекторами ExternalApiTests, CloudRuApplicationTests. Первоначальный red.log предшествует добавлению тестов гонки и native. Отдельный race-red.log воспроизводит ложный успех. Для ui-red.log скопировать оба JS-теста в изолированный каталог с исходным web_alarm/ui.py и запустить Node с --test-name-pattern='Manual API values|Native template stages|STANDARD local and API choices'. GREEN (exit 0) см. final.log, launcher.log, ui.log, replay-green.log и edge.log. Промежуточный green.log не суммировать. Edge использует локальную страницу и подменённый ответ настроек. При отладке исправлены фикстура generation_allowed, выбор видимой вкладки Edge, синтаксис JS заглушки и argv помощника RED.

REAL. Лимит исчерпан. probe.py приведён для аудита, повторный запуск требует нового разрешения. В первой версии не было сохранения sample и отдельной ветки HTTP-ошибки, поэтому строка invalid_stream после 429 относится к попытке разбора пустого SSE. Второй запрос дошёл до 200. Исходный парсер остановился на identity. sample.json содержит только обезличенную структуру событий с заменой текста на X. replay.py восстанавливает обрамление и терминатор синтетически. Подлинные байты, наличие [DONE] и полный результат исправленной REAL генерации не подтверждены. Нет повторов, обращения к чужим чатам или вывода ключа. Время и пути в логах относятся к локальному прогону.

PLAN_READ 08.12.2026 18:07 и при сдаче +05, физический №34.1 через shared_integration_plan.py, SHA256 bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0. Общий этап не менялся. Проверки CI запускаются push в GPT, результат привязан к SHA опубликованного коммита и сообщается отдельно после создания неизменяемого отчёта.

**Поправка к запуску Python.** В final.log из 220 сценариев 218 PASS, один FAIL и один SKIP. Внутренний guard физического TEST запрещает любой путь .ultra под корнем репозитория, включая runtime. Укорочение пути не помогло, диагностический прогон показал ordinary_enrollment_required. Второй сценарий требует загрузки sitecustomize до импорта. Запустить `& "$pwd/$e/isolated.ps1"` в отдельном PowerShell с переменными $py и $e из примера. Внешний временный каталог и штатный ранний guard дали два PASS, см. cmd-final.log и guard-final.log. Итог по уникальным сценариям 220 PASS. В ходе длинного прогона уточнялся UI, его окончательные байты проверены Node, Edge и тремя launcher-тестами. В журнале исходные локальные пути и синтетические ID сокращены, хеши оригиналов сохранены.
