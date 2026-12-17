# Проверка на копии и возврат предыдущей версии

## Что проверяет Сильвер

1. В новой версии STANDARD откройте существующий диалог. Кнопка с шестерёнкой расположена у модели. Сверьте сохранённое окно, резерв, число прошлых реплик и прогноз. Пустое число прошлых реплик означает отсутствие дополнительного ограничения. Ноль оставляет новый вопрос и системную часть. В режиме «Предупредить без сокращения» Студия не исключает пары для подгонки под окно. Вариант «Последние целые пары» выбирается явно.
2. Убедитесь, что после F5 значения принадлежат именно этому диалогу. Выбор большего окна сам по себе не подтверждает возможности модели. Строка «Подробности» отделяет объём JSON и RAW от прогноза в токенах. Согласие GigaChat зависит от параметров подключения. Если появится сообщение об изменившейся политике, ознакомьтесь с новыми условиями перед повторным подтверждением в EVM. Ключи и рабочие профили в испытаниях не менялись.
3. Откройте длинную историю. Найдите «математическая модель» дважды в одном ответе. Сузьте окно, разверните и снова найдите строку. Скопируйте многострочный код в пустой редактор без исполнения. Очистите поиск. Прокрутите вверх на несколько пикселей и вернитесь кнопкой «К последнему».
4. В профиле API проверьте отпускание мыши за формой, щелчок по фону, диапазоны 5–120 и 200–4 000, возврат к прежнему значению, отмену и выход. В другом окне убедитесь, что правка в первом окне не уничтожила собственное несохранённое значение. В личном чате откройте список проектов и проверьте две разные привязки. Привязка не выдаёт прав на чтение и запись.
5. Сетевые, аварийные и платные сценарии разделены. Для воспроизведения ниже служат изолированные имитаторы. Рабочий процесс не завершать ради повторения аварии. Рабочий диск не заполнять. Отдельная реальная попытка со стороны владельца зависит от его решения и тарифа.

## Повтор WEB_56

Используется новая изолированная копия исходников с проверенными зависимостями Python 3.12 и Node. Нужны установленные Chrome и Edge. Оригинальные протоколы остаются неизменными. Рабочий каталог для команд — корень копии. Внешний накопитель в примере не требуется.

~~~powershell
$id = 'ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001'
$r = "reports/$id"
$work = "reports/_local/$id"
$py = '.venv/Scripts/python.exe'
$run = "$r/evidence/tests/run.py"
$guard = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
$s1 = 'reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py'
& $py -B -X utf8 "$r/evidence/ast/replay.py" "$work/base"
Copy-Item -LiteralPath "$r/evidence/ast/before.json" -Destination "$work/base.json"
& $py -B -X utf8 "$r/evidence/tests/layout.py" verified
& $py -B -X utf8 "$r/evidence/tests/environment.py"
& $py -B $run $work reviewS1 verified direct $s1
& $py -B $run $work reviewS2 verified direct test_rt002_s2_budget_policy.py
& $py -B $run $work reviewAST verified direct $guard script (Resolve-Path "$r/evidence/ast/audit.py").Path
& $py -B $run $work reviewContext verified tests test_web_alarm_chat_context_limits
& $py -B $run $work reviewNode verified js test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js
& $py -B $run $work reviewMany verified direct $guard script (Resolve-Path "$r/evidence/tests/extended.py").Path
& $py -B $run $work reviewMasks verified direct $guard script (Resolve-Path "$r/evidence/tests/visibility.py").Path
& $py -B $run $work reviewCrash verified direct $guard script (Resolve-Path "$r/evidence/recovery/std86c.py").Path
& $py -B $run $work reviewOrigin verified direct $guard script (Resolve-Path "$r/evidence/tests/origin_receipts.py").Path
& $py -B $run $work reviewConsent verified direct $guard script (Resolve-Path "$r/evidence/tests/consent.py").Path
& $py -B $run $work reviewExit verified direct $guard script (Resolve-Path "$r/evidence/tests/drain_trace.py").Path
& $py -B $run $work reviewRestore verified tests test_web_alarm_chat_recovery test_web_alarm_graceful_exit
& $py -B $run $work reviewClient verified tests test_web_alarm_colibri_bridge_transport test_web_alarm_colibri_standard_wiring
& $py -B $run $work reviewOrder verified tests test_web_alarm_api_model_diagnostics test_web_alarm_api_profiles test_web_alarm_model_cards
& $py -B $run $work reviewHistory verified direct $guard script (Resolve-Path "$r/evidence/performance/history.py").Path 3 base verified
foreach ($browser in @('Chrome','Edge')) {
  & $py -B -X utf8 "$r/evidence/browser/launch_reopen.py" $work verified "virtualReviewReopen$browser" $browser.ToLowerInvariant()
  & $py -B -X utf8 "$r/evidence/browser/flow/launch.py" $work verified "virtualReviewFlow$browser" $browser.ToLowerInvariant()
  & $py -B -X utf8 "$r/evidence/browser/limits/launch.py" $work verified "virtualReviewLimits$browser" $browser.ToLowerInvariant()
  & $py -B -X utf8 "$r/evidence/performance/launch_accept.py" $work "edgeverifiedBenchView${browser}Review"
  & $py -B -X utf8 "$r/evidence/performance/launch_small.py" $work "edgeverifiedBenchMixed${browser}Review"
  & $py -B -X utf8 "$r/evidence/performance/launch_anchor.py" $work "edgeverifiedBenchAnchor${browser}Review"
  & $py -B -X utf8 "$r/evidence/performance/launch_small.py" $work "edgeverifiedBenchSingle${browser}Review"
  & $py -B -X utf8 "$r/evidence/performance/launch_thumb.py" $work "edgeverifiedBenchThumb${browser}Review"
  & $py -B -X utf8 "$r/evidence/browser/launch_stop.py" $work "edgeverifiedBenchStop${browser}Review"
  foreach ($kind in @('C1','C2','Lookup','Recovery','Switch')) {
    & $py -B -X utf8 "$r/evidence/browser/launch.py" $work "edgeverifiedBench$kind${browser}Review"
  }
}
~~~

Сетевую серию запускать отдельно, без других испытаний. Каждый вызов создаёт новый временный профиль. Каждый номер используется один раз, первый отказ сохраняется. В браузере «edge» в начале имени означает только формат имени, выбор браузера задаёт Chrome или Edge внутри метки.

~~~powershell
foreach ($browser in @('Chrome','Edge')) {
  foreach ($i in 1..10) {
    $label = 'edgeverifiedBenchNetwork{0}T{1:00}' -f $browser,$i
    & $py -B -X utf8 "$r/evidence/browser/launch.py" $work $label
  }
}
~~~

Для отдельного теста физического CMD копии требуется локальное окружение Python в каталоге этой копии. Как и в H87, в одноразовой подпапке `verified/.venv` использованы копии `pyvenv.cfg` и `Scripts/python.exe` с локальной ссылкой через `Lib/site-packages/project.pth` на установленные зависимости. Штатные CMD не менялись. Временная конфигурация не входит в поставку.

## Воспроизведение измерений

Замеры запускаются отдельно от серии обрывов, на одинаковом оборудовании и в двух чистых копиях. В начале каждого браузерного замера проверяются суммы файлов. Указатель порядка запусков и исходов содержится в checks.md. В ранних JSON строка run_edge.py была общей меткой драйвера. Сохранены исходные команды и ярлыки. Для повтора с нуля служат указанные здесь имена сценариев.

~~~powershell
foreach ($build in @('base','verified')) {
  foreach ($kind in @('ProChromeSoloB','ProChromePeerB','UltraChromeSoloB','CloudChromeSoloMatched','ProEdgeSoloB')) {
    & $py -B -X utf8 "$r/evidence/performance/launch.py" $work "edge${build}Bench$kind"
  }
  & $py -B -X utf8 "$r/evidence/browser/launch.py" $work "edge${build}BenchSwitchChromeMeasure"
  foreach ($app in @('Chrome','Edge')) {
    & $py -B -X utf8 "$r/evidence/performance/launch_trace_open.py" $work "edge${build}BenchOpen${app}B"
  }
}
~~~

Метки Trace1 и Trace2 у открытия Chrome относятся к двум дополнительным замерам. Для deliver проверялись оба порядка запуска, для verified повторно использованы две исходные записи base. Профиль создаётся заново каждый раз. Имя стенда S разрешалось только для замеров Астры по этой задаче. Для повторной проверки достаточно собственной изолированной копии. Выходы сырых испытаний не следует подменять повторными протоколами.

## Версии и доказательства

- Итоговая версия **verified**. Все 467 файлов перечислены в sources.json. Изменения после второй сетевой серии перечислены в [сверке verified](evidence/layout-verified.json). В проверках загрузки под именем **deliver** от версии **sealed** отличаются только ui.py и тест интерфейса. В [сверке версий](evidence/layout-delivery.json) указаны оба хеша срезов и файлов.
- Версия **release** в последовательной проверке на M совпадает с **sealed**. Ранее под именем release проверялась другая версия. [Протокол замены](evidence/layout-receipt.json) перечисляет ранние запуски с именем preWriter. Совпадение имени само по себе не подтверждает совпадение исходников.
- В каталоге evidence/runs находятся M (HDD), S (первый опыт на SSD), SSD (серия до изменения панели) и NVMe (финальный клиент на S). Протоколы имеют расширения .txt, .json и .dom.json, если драйвер записывал данные страницы. Время внешнего поставщика не измерялось.
- В сохранённой копии отчёта рядом с папкой evidence можно повторно рассчитать таблицы из обезличенных журналов командами `python -B -X utf8 evidence/tests/network.py` и `python -B -X utf8 evidence/performance/summarize.py`. Файлы пакета с зафиксированной контрольной суммой при этом не менять.

## Откат

1. Сверить `sources.json`, `changes.json` и `evidence/ast/before.json` с файлами, которые предстоит вернуть. Сохранить изменения, сделанные после сдачи. Сверить, что активные попытки закончены и все подтверждения записи получены. Рабочую установку в ходе этой задачи исполнитель не менял и не перезапускал.
2. Запустить `python -B -X utf8 reports/ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001/evidence/ast/replay.py` из корня с итоговыми исходниками. Скрипт проверяет обратную и прямую дельту в памяти. С указанием нового каталога внутри `reports/_local` он восстанавливает только копию исходной версии. Локальная страховочная копия затронутых файлов находится в `Backups/ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001`.
3. Для возврата исходников использовать согласованный комплект программы и проверок вместе с соответствующими отпечатками. Новые файлы `web_alarm/chat_context_limits.py` и `test_web_alarm_chat_context_limits.py` исключаются из старого комплекта. При несовпадении суммы сохранить оба варианта для адресной сверки. Не применять восстановление поверх поздних чужих правок.
4. Перед возвратом проверить копию данных на совместимость. Прежний код может отказаться от нового формата настроек, связей, длинного сообщения или большого черновика. Не открывать такие единственные рабочие данные старым кодом. Сохранить новую историю отдельно, не терять незаписанные части. Не откатывать учёт, ключи повторов, факты отправок, карточку исполнителя и историю ID.
