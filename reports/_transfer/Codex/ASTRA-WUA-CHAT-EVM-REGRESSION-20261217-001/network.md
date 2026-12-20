# Два окна и потеря запроса статуса

Серия объявлена до запуска в [плане](evidence/network-plan.json). Сначала Chrome, затем Edge. В каждой попытке новый временный профиль, локальный STANDARD и один обрыв GET поиска по ключу на странице после F5. Таблица сохраняет исходный результат каждого номера.

Покадровый контроль выполнен в исходном окне, во втором окне до и после обновления. Во время видимой сессии после первой подтверждённой отрисовки обеих частей фиксируется потеря строки выбранного диалога или видимых сообщений. В протоколе есть время, ID, позиция и источник последней перерисовки. Счётчики наблюдений включают также загрузку до готовности. Не наблюдаемые браузером периоды между кадрами и фоновые вкладки в результат видимости не включаются.

| Номер | Браузер | Секунд | Кадры | Потери строки / ленты | POST / вызов / учёт | RAW | Результат |
|---|---|---:|---:|---|---|---|---|
| [T01](evidence/runs/M/edgefinalBenchNetworkChromeT01.txt) | Chrome | 41.69 | 2281 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T02](evidence/runs/M/edgefinalBenchNetworkChromeT02.txt) | Chrome | 33.3 | 1958 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T03](evidence/runs/M/edgefinalBenchNetworkChromeT03.txt) | Chrome | 32.17 | 1940 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T04](evidence/runs/M/edgefinalBenchNetworkChromeT04.txt) | Chrome | 30.73 | 1958 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T05](evidence/runs/M/edgefinalBenchNetworkChromeT05.txt) | Chrome | 31.76 | 1950 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T06](evidence/runs/M/edgefinalBenchNetworkChromeT06.txt) | Chrome | 29.95 | 1915 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T07](evidence/runs/M/edgefinalBenchNetworkChromeT07.txt) | Chrome | 30.14 | 1968 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T08](evidence/runs/M/edgefinalBenchNetworkChromeT08.txt) | Chrome | 30.67 | 1927 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T09](evidence/runs/M/edgefinalBenchNetworkChromeT09.txt) | Chrome | 30.11 | 1929 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T10](evidence/runs/M/edgefinalBenchNetworkChromeT10.txt) | Chrome | 30.08 | 1910 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T01](evidence/runs/M/edgefinalBenchNetworkEdgeT01.txt) | Edge | 33.53 | 1901 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T02](evidence/runs/M/edgefinalBenchNetworkEdgeT02.txt) | Edge | 33.2 | 1917 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T03](evidence/runs/M/edgefinalBenchNetworkEdgeT03.txt) | Edge | 35.25 | 1925 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T04](evidence/runs/M/edgefinalBenchNetworkEdgeT04.txt) | Edge | 32.69 | 1950 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T05](evidence/runs/M/edgefinalBenchNetworkEdgeT05.txt) | Edge | 33.64 | — | см. журнал | — | — | FAIL |
| [T06](evidence/runs/M/edgefinalBenchNetworkEdgeT06.txt) | Edge | 36.77 | 2104 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T07](evidence/runs/M/edgefinalBenchNetworkEdgeT07.txt) | Edge | 33.3 | 1904 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T08](evidence/runs/M/edgefinalBenchNetworkEdgeT08.txt) | Edge | 32.2 | — | см. журнал | — | — | FAIL |
| [T09](evidence/runs/M/edgefinalBenchNetworkEdgeT09.txt) | Edge | 32.72 | 1910 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T10](evidence/runs/M/edgefinalBenchNetworkEdgeT10.txt) | Edge | 33.14 | 1908 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |

Всего успешных исходов в Chrome 10/10, в Edge 8/10. Подробные наблюдения — в [JSON](evidence/network-summary.json).

[edgefinalBenchLookupChrome](evidence/runs/M/edgefinalBenchLookupChrome.txt) · кадров 2274, без строки 0, без видимого элемента истории 0.

[edgefinalBenchLookupEdge](evidence/runs/M/edgefinalBenchLookupEdge.txt) · кадров 2212, без строки 0, без видимого элемента истории 0.

[virtualfinalFlowLongDraftChrome](evidence/runs/M/virtualfinalFlowLongDraftChrome.txt) · кадров 786, без строки 0, без видимого элемента истории 77.

[virtualfinalFlowLongDraftEdge](evidence/runs/M/virtualfinalFlowLongDraftEdge.txt) · кадров 855, без строки 0, без видимого элемента истории 6.

[edgefinalBenchSwitchChromeLongDraft](evidence/runs/M/edgefinalBenchSwitchChromeLongDraft.txt) · кадров 669, без строки 0, без видимого элемента истории 0.

[edgefinalBenchSwitchEdgeLongDraft](evidence/runs/M/edgefinalBenchSwitchEdgeLongDraft.txt) · кадров 653, без строки 0, без видимого элемента истории 0.

В потоке API → Client → API первый и второй снимки исходной страницы накопительные. Первый не прибавлен к сумме повторно. Наблюдатель проверяет видимые элементы списка сообщений. Вывод текущего потока расположен в отдельном элементе и при длинном ответе может занимать весь экран. При переходе между чатами история сначала очищается. Поэтому такой кадр требует отдельной проверки. См. [разбор страницы](visibility.md) и [дополнительные опыты Edge](edge.md).
