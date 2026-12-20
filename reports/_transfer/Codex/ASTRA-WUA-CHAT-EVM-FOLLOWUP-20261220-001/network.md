# Два окна и потеря запроса статуса

Серия объявлена до запуска в [плане](evidence/network-plan-done.json). Сначала Chrome, затем Edge. В каждой попытке новый временный профиль, локальный STANDARD и один обрыв GET поиска по ключу на странице после F5. Таблица сохраняет исходный результат каждого номера.

Покадровый контроль выполнен в исходном окне, во втором окне до и после обновления. Во время видимой сессии после первой подтверждённой отрисовки обеих частей фиксируется потеря строки выбранного диалога или видимых сообщений. В протоколе есть время, ID, позиция и источник последней перерисовки. Счётчики наблюдений включают также загрузку до готовности. Не наблюдаемые браузером периоды между кадрами и фоновые вкладки в результат видимости не включаются.

| Номер | Браузер | Секунд | Кадры | Потери строки / ленты | POST / вызов / учёт | RAW | Результат |
|---|---|---:|---:|---|---|---|---|
| [T01](evidence/runs/M/edgedoneBenchNetworkChromeT01.txt) | Chrome | 28.61 | 1904 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T02](evidence/runs/M/edgedoneBenchNetworkChromeT02.txt) | Chrome | 35.36 | 1905 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T03](evidence/runs/M/edgedoneBenchNetworkChromeT03.txt) | Chrome | 30.5 | 1930 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T04](evidence/runs/M/edgedoneBenchNetworkChromeT04.txt) | Chrome | 29.56 | 1925 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T05](evidence/runs/M/edgedoneBenchNetworkChromeT05.txt) | Chrome | 32.41 | 1924 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T06](evidence/runs/M/edgedoneBenchNetworkChromeT06.txt) | Chrome | 30.52 | 1931 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T07](evidence/runs/M/edgedoneBenchNetworkChromeT07.txt) | Chrome | 29.28 | 1907 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T08](evidence/runs/M/edgedoneBenchNetworkChromeT08.txt) | Chrome | 29.11 | 1917 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T09](evidence/runs/M/edgedoneBenchNetworkChromeT09.txt) | Chrome | 30.2 | 1934 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T10](evidence/runs/M/edgedoneBenchNetworkChromeT10.txt) | Chrome | 30.59 | 1925 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T01](evidence/runs/M/edgedoneBenchNetworkEdgeT01.txt) | Edge | 33.06 | 1922 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T02](evidence/runs/M/edgedoneBenchNetworkEdgeT02.txt) | Edge | 33.81 | 1970 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T03](evidence/runs/M/edgedoneBenchNetworkEdgeT03.txt) | Edge | 32.45 | 1901 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T04](evidence/runs/M/edgedoneBenchNetworkEdgeT04.txt) | Edge | 33.28 | 1940 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T05](evidence/runs/M/edgedoneBenchNetworkEdgeT05.txt) | Edge | 33.19 | 1890 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T06](evidence/runs/M/edgedoneBenchNetworkEdgeT06.txt) | Edge | 31.5 | 1891 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T07](evidence/runs/M/edgedoneBenchNetworkEdgeT07.txt) | Edge | 35.81 | 1941 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T08](evidence/runs/M/edgedoneBenchNetworkEdgeT08.txt) | Edge | 36.23 | 1943 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T09](evidence/runs/M/edgedoneBenchNetworkEdgeT09.txt) | Edge | 34.22 | 1956 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |
| [T10](evidence/runs/M/edgedoneBenchNetworkEdgeT10.txt) | Edge | 34.91 | 1934 | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS |

Всего успешных исходов в Chrome 10/10, в Edge 10/10. Подробные наблюдения — в [JSON](evidence/network-summary.json).

[edgedoneBenchLookupChrome](evidence/runs/M/edgedoneBenchLookupChrome.txt) · кадров 1907, без строки 0, без видимого элемента истории 0.

[edgedoneBenchLookupEdge](evidence/runs/M/edgedoneBenchLookupEdge.txt) · кадров 1918, без строки 0, без видимого элемента истории 0.

[virtualdoneFlowTraceLongDraftChrome](evidence/runs/M/virtualdoneFlowTraceLongDraftChrome.txt) · кадров 892, без строки 0, без видимого элемента истории 5.

[virtualdoneFlowTraceLongDraftEdge](evidence/runs/M/virtualdoneFlowTraceLongDraftEdge.txt) · кадров 834, без строки 0, без видимого элемента истории 0.

[edgedoneBenchSwitchChromeLongDraft](evidence/runs/M/edgedoneBenchSwitchChromeLongDraft.txt) · кадров 639, без строки 0, без видимого элемента истории 0.

[edgedoneBenchSwitchEdgeLongDraft](evidence/runs/M/edgedoneBenchSwitchEdgeLongDraft.txt) · кадров 547, без строки 0, без видимого элемента истории 0.

В потоке API → Client → API первый и второй снимки исходной страницы накопительные. Первый не прибавлен к сумме повторно. Наблюдатель проверяет видимые элементы списка сообщений. Вывод текущего потока расположен в отдельном элементе и при длинном ответе может занимать весь экран. При переходе между чатами история сначала очищается. Поэтому такой кадр требует отдельной проверки. См. [разбор страницы](visibility.md) и [проверку собственного текста](regressions.md).
