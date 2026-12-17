# Два окна до исправления обработки уведомления соседней вкладки

Серия заранее пронумерована в файле `evidence/network-plan-deliver.json`. Chrome, затем Edge. Один опыт за раз, с новым временным профилем. Соседние испытания на время этой серии не запускались. Состояние сторонних приложений не изменялось. [Предыдущая серия и исходные номера](network-first.md) сохранены.

| Браузер | № | Секунд | Инъекций обрыва | POST / модель / учёт | RAW до → после | Черновик | Исход |
|---|---|---:|---:|---|---|---|---|
| Chrome | [T01](evidence/runs/M/edgedeliverBenchNetworkChromeT01.txt) | 26.89 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T02](evidence/runs/M/edgedeliverBenchNetworkChromeT02.txt) | 27.53 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T03](evidence/runs/M/edgedeliverBenchNetworkChromeT03.txt) | 27.99 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T04](evidence/runs/M/edgedeliverBenchNetworkChromeT04.txt) | 30.76 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T05](evidence/runs/M/edgedeliverBenchNetworkChromeT05.txt) | 30.52 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T06](evidence/runs/M/edgedeliverBenchNetworkChromeT06.txt) | 30.16 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T07](evidence/runs/M/edgedeliverBenchNetworkChromeT07.txt) | 30.28 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T08](evidence/runs/M/edgedeliverBenchNetworkChromeT08.txt) | 31.99 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T09](evidence/runs/M/edgedeliverBenchNetworkChromeT09.txt) | 31.45 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T10](evidence/runs/M/edgedeliverBenchNetworkChromeT10.txt) | 30.89 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T01](evidence/runs/M/edgedeliverBenchNetworkEdgeT01.txt) | 35.28 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T02](evidence/runs/M/edgedeliverBenchNetworkEdgeT02.txt) | 34.39 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T03](evidence/runs/M/edgedeliverBenchNetworkEdgeT03.txt) | 36.39 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T04](evidence/runs/M/edgedeliverBenchNetworkEdgeT04.txt) | 36.14 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T05](evidence/runs/M/edgedeliverBenchNetworkEdgeT05.txt) | 34.78 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T06](evidence/runs/M/edgedeliverBenchNetworkEdgeT06.txt) | 32.91 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T07](evidence/runs/M/edgedeliverBenchNetworkEdgeT07.txt) | 32.3 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T08](evidence/runs/M/edgedeliverBenchNetworkEdgeT08.txt) | 32.16 | — | не подтверждено | — | — | FAIL |
| Edge | [T09](evidence/runs/M/edgedeliverBenchNetworkEdgeT09.txt) | 32.8 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T10](evidence/runs/M/edgedeliverBenchNetworkEdgeT10.txt) | 32.99 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |

**Итог** · Chrome 10/10, Edge 9/10. Каждый номер относится к исходному запуску.

В успешном опыте проверяются открытие двух окон, обрыв GET поиска по ключу после F5, сверка старых ID и текстов, переход от 50 к 100 сообщениям и обратно, граница страницы, полная копия исходных 224 RAW и одна добавленная пара, один POST, одно обращение к имитатору, одна запись расхода. У каждого лога есть отдельные параметры и данные страницы.

## Управляемое соединение

| Контроль | Клиент получил HTTP | Записей сервера до закрытия | Состояние |
|---|---|---:|---|
| [1](evidence/runs/M/releaseClientTrace1.txt) | [403, 200, 403, 200] | 4 | PASS |
| [2](evidence/runs/M/releaseClientTrace2.txt) | [403, 200, 403, 200] | 4 | PASS |
| [3](evidence/runs/M/releaseClientTrace3.txt) | [403, 200, 403, 200] | 4 | PASS |

## Как различались отказы

- WEB_55 зафиксировал на H87 Chrome 10/10, Edge 9/10, восстановление 20/21 и Managed Client 2/3. В Edge W04 истекло ожидание подготовительного POST до F5. В этом цикле такой же участок остановил исходные C2 в Chrome и C1 в Edge под нагрузкой. Событие произошло до инъекции обрыва. Отдельные повторы имеют другие имена и не меняют исходные результаты.
- В опытах [FIN](evidence/runs/M/releaseFin.txt) и [RST](evidence/runs/M/releaseLoop.txt) управляемый клиент разрывает соединение после фиксации результата. Сервер не формирует второй ответ 500 в тот же закрытый канал. Состояние сверяется отдельным GET, одним вызовом и одной парой RAW.
- WinError 10053 фиксирует разрыв сокета. В промежуточной версии успели зафиксировать ошибку при записи результата и повторную попытку отправить ошибку на закрытом соединении. При WinError 32 во временной копии удаление файла началось, пока обработчик ещё удерживал ресурс после тайм-аута. Эти механизмы различаются. Для всех старых случаев единственная причина не доказана.
- Тайм-аут 12 секунд является параметром испытательного HTTP-клиента. В обычной отправке интерфейса отсутствует этот тестовый тайм-аут. Пределы пользовательского соединения, отказ при потере авторизации и статус UNKNOWN не подменялись повторной отправкой.
