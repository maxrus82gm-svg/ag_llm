# Воспроизведение, проверка и откат

Работать из корня проекта в Windows. Используются Python 3.12.10, pywin32 312, httpx 0.28.1, Node 22.20, Edge 159 и штатные материалы H75–H77. Все имена ниже указывают на новые пустые подкаталоги `reports/_local`. Не направлять команды в действующее хранилище. Весь сценарий повторения OFFLINE. Ключи и доступ к провайдеру ему не нужны.

```powershell
$task = 'reports/ASTRA-WUA-EVM-PROFILE-TREE-CHECK-20261213-001'
.venv/Scripts/python.exe -B -X utf8 "$task/replay.py" reports/_local/tree_review
.venv/Scripts/python.exe -B -X utf8 "$task/audit.py" reports/_local/tree_review
.venv/Scripts/python.exe -B -X utf8 "$task/verify.py" reports/_local/tree_tests gates
.venv/Scripts/python.exe -B -X utf8 "$task/verify.py" reports/_local/tree_tests app
.venv/Scripts/python.exe -B -X utf8 "$task/verify.py" reports/_local/tree_tests storage
.venv/Scripts/python.exe -B -X utf8 "$task/cmd_recheck.py" reports/_local/tree_cmd
.venv/Scripts/python.exe -B -X utf8 "$task/verify.py" reports/_local/tree_tests boundary
.venv/Scripts/python.exe -B -X utf8 "$task/verify.py" reports/_local/tree_tests visual
.venv/Scripts/python.exe -B -X utf8 "$task/rehearsal.py" reports/_local/tree_review
```

Исполнять из канонической папки отчёта. Если требуются отдельные группы, можно передать `app diagnostics external` или `gates ui` после нового имени рабочего каталога. Не применять `-O`. Каждый рабочий каталог создаётся один раз. Вспомогательные файлы проверки WEB_50 подключаются только в копиях. В boundary применяется контрольная вставка H76 в копию теста H33, поэтому её SHA отличается. Для тестов отказа на junction и приватных NTFS ACL нужна среда с созданием тестовых ссылок. Для CMD собирается временное окружение из существующих зависимостей без загрузки. Оба штатных запуска сохранены.

**Проверка дельты.** При первой сборке `replay.py reports/_local/tree78_replay --baseline reports/_local/tree78/base` сверил 458 исходных файлов по H77, построил прямой и обратный патчи. Для повторения достаточно первой строки Python выше. Получаем `restored` с точными исходниками H77 и `final` с 459 файлами кандидата. Replayer сверяет каноническое LF и восстанавливает объявленные окончания строк, затем проверяет байты в обоих направлениях. `audit.py` проверяет состав 17 изменений контрольного JSON, хеши, логи, повторы H77, повторы NTFS, снимки, единственный сохранённый запрос и SHA его сериализации UTF-8. Это чтение evidence, сетевых вызовов нет. Для независимого вычисления деклараций маршрутов служит gates S1/S2.

**Первоначальный RED.** В копии `restored` к тесту H77 добавить ровно [два исходных сценария](evidence/red-tests.js.txt). Исходный продукт оставить неизменным. Из корня проекта после replay сделать отдельную копию для теста и запустить изолированный runner.

```powershell
$runner = 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py'
$box = 'reports/_local/tree_review'
Copy-Item -LiteralPath "$box/restored" -Destination "$box/red" -Recurse
$test = (Resolve-Path "$box/red/test_web_alarm_evm_ui.js").Path
$fragment = [System.IO.File]::ReadAllText((Resolve-Path "$task/evidence/red-tests.js.txt").Path)
[System.IO.File]::AppendAllText($test, ("`n" + $fragment), [System.Text.UTF8Encoding]::new($false))
.venv/Scripts/python.exe -B -X utf8 $runner $box before red js test_web_alarm_evm_ui.js
1..5 | ForEach-Object {
  .venv/Scripts/python.exe -B -X utf8 $runner $box "pass$_" final js test_web_alarm_evm_ui.js
}
```

Ожидаются два отказа исходника. В двух окнах после сохранения правок A должен остаться активным B. После отказа в ключе выбор шаблона и уход с сохранением не должны записать соединение. Первые повторы на этапе разработки включали 76 тестов каждый. После добавления сценария большого каталога полный файл содержит 77. Первое и итоговое покрытия перечислены в [реестре](registry_delta.md).

**Проверка UI.** `browser.py` и `screen.js` работают на отдельном loopback-стенде с фиктивными провайдерами и явной надписью «ИМИТАЦИЯ». Кадр sync объединяет состояния двух открытых окон после фактического обмена. При узкой ширине суффикс 0 означает 492 CSS px. `rehearsal.py` запускает отдельный временный STANDARD с синтетическим DPAPI и перехватывает HTTP до сети. Используется тот же [драйвер Edge](play_ws.cjs), что при разрешённой пробе, с настоящим диалогом браузера. Сохранены [повтор](evidence/rehearsal.json), [первичная репетиция](evidence/dry-transport.json) и [фактическая запись REAL](evidence/real/result.json). В воспроизводителе отсутствует режим отправки провайдеру. Не повторять платный запрос по этой задаче.

**Откат.** Остановить изменённый экземпляр перед заменой его кода. Сохранить резервную копию данных выбранного экземпляра вместе с его защищённым хранилищем локально. Проверить совпадение исходников по [changes.json](changes.json), сверить обратную дельту в чистом дереве. Восстановить 14 исходных версий по [rollback.patch](rollback.patch) и [rollback.json](rollback.json). Исключить добавленный тест только при совпадении с [rollback_added.json](rollback_added.json). Рабочие данные и ключи патчами не затрагиваются. H77 читает старую пару destinations. Отдельные поля обзора, оценок и тестового текста старой версией не управляются. Старый Turn не знает новых привязок Cloud.ru. Не открывать для записи новое хранилище старым исполняемым кодом без проверки на резервной копии. Для полного возврата среды использовать согласованный снимок до обновления, сохраняя отдельно более новые истории и учёт. Проверен байтовый откат исходников и чтение старых настроек новым кодом, обратная миграция рабочих данных не выполнялась.
