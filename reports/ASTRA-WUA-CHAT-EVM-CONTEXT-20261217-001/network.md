# Два окна и потеря статуса

Серия заранее пронумерована в файле `evidence/network-plan-verified.json`. Chrome, затем Edge. Один опыт за раз, с новым временным профилем. Соседние испытания на время этой серии не запускались. Состояние сторонних приложений не изменялось. [Первая серия](network-first.md) и [серия с отказом T08](network-deliver.md) сохранены. Текущие номера относятся к третьей серии на verified. Сверка результата требует тех же условий, дополнительно сохранены счётчики каждого окна.

| Браузер | № | Секунд | Инъекций обрыва | POST / модель / учёт | RAW до → после | Черновик | Исход |
|---|---|---:|---:|---|---|---|---|
| Chrome | [T01](evidence/runs/M/edgeverifiedBenchNetworkChromeT01.txt) | 28.75 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T02](evidence/runs/M/edgeverifiedBenchNetworkChromeT02.txt) | 27.38 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T03](evidence/runs/M/edgeverifiedBenchNetworkChromeT03.txt) | 27.92 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T04](evidence/runs/M/edgeverifiedBenchNetworkChromeT04.txt) | 28.69 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T05](evidence/runs/M/edgeverifiedBenchNetworkChromeT05.txt) | 30.52 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T06](evidence/runs/M/edgeverifiedBenchNetworkChromeT06.txt) | 28.42 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T07](evidence/runs/M/edgeverifiedBenchNetworkChromeT07.txt) | 30.52 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T08](evidence/runs/M/edgeverifiedBenchNetworkChromeT08.txt) | 30.11 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T09](evidence/runs/M/edgeverifiedBenchNetworkChromeT09.txt) | 29.52 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Chrome | [T10](evidence/runs/M/edgeverifiedBenchNetworkChromeT10.txt) | 35.11 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T01](evidence/runs/M/edgeverifiedBenchNetworkEdgeT01.txt) | 36.05 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T02](evidence/runs/M/edgeverifiedBenchNetworkEdgeT02.txt) | 33.45 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T03](evidence/runs/M/edgeverifiedBenchNetworkEdgeT03.txt) | 35.28 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T04](evidence/runs/M/edgeverifiedBenchNetworkEdgeT04.txt) | 36.03 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T05](evidence/runs/M/edgeverifiedBenchNetworkEdgeT05.txt) | 35.38 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T06](evidence/runs/M/edgeverifiedBenchNetworkEdgeT06.txt) | 33.47 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T07](evidence/runs/M/edgeverifiedBenchNetworkEdgeT07.txt) | 46.45 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T08](evidence/runs/M/edgeverifiedBenchNetworkEdgeT08.txt) | 35.26 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T09](evidence/runs/M/edgeverifiedBenchNetworkEdgeT09.txt) | 34.78 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |
| Edge | [T10](evidence/runs/M/edgeverifiedBenchNetworkEdgeT10.txt) | 36.22 | 1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS |

**Итог** · Chrome 10/10, Edge 10/10. Каждый номер относится к исходному запуску.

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
