# Контроль Edge после первичной серии

Два из десяти исходных опытов остановились на шаге post, до создания второй страницы и запланированного обрыва. Условие этого шага объединяет единственный POST, вычисленный идентификатор и видимую на двух наблюдениях собственную реплику. Невыполнение составного условия не позволяет само по себе установить, какое из трёх полей отсутствовало. В обоих случаях сервер зарегистрировал SUCCEEDED. В исходных T05 и T08 не была выполнена последующая независимая сверка всех RAW, черновика и счётчика.

[Заранее записанный план дополнительной серии](evidence/network-supplement-plan.json). Repeat использует прежний драйвер. В Trace добавлено наблюдение страницы. В Foreground дополнительно явно активируется собственная временная страница перед вводом. Условия успешного исхода и время ожидания сохранены. Исходные T05 и T08 остаются неуспешными.

| Номер | Проверка | Видимость до ввода | Состояние отправки | Итог сервера | Строка и история |
|---|---|---|---|---|---|
| [T05](evidence/runs/M/edgefinalBenchNetworkEdgeT05.txt) | FAIL · post | — | — | SUCCEEDED | — |
| [T08](evidence/runs/M/edgefinalBenchNetworkEdgeT08.txt) | FAIL · post | — | — | SUCCEEDED | — |
| [Repeat05](evidence/runs/M/edgefinalBenchNetworkEdgeRepeat05.txt) | PASS | — | — | SUCCEEDED | 1909 кадров без потерь |
| [Repeat08](evidence/runs/M/edgefinalBenchNetworkEdgeRepeat08.txt) | PASS | — | — | SUCCEEDED | 1910 кадров без потерь |
| [Trace01](evidence/runs/M/edgefinalBenchNetworkEdgeTrace01.txt) | PASS | visible | POST 1, ID True, кадры 27, эхо 8.5 | SUCCEEDED | 1923 кадров без потерь |
| [Trace02](evidence/runs/M/edgefinalBenchNetworkEdgeTrace02.txt) | PASS | visible | POST 1, ID True, кадры 17, эхо 7.1 | SUCCEEDED | 1917 кадров без потерь |
| [Trace03](evidence/runs/M/edgefinalBenchNetworkEdgeTrace03.txt) | PASS | visible | POST 1, ID True, кадры 26, эхо 15.3 | SUCCEEDED | 2323 кадров без потерь |
| [Trace04](evidence/runs/M/edgefinalBenchNetworkEdgeTrace04.txt) | PASS | visible | POST 1, ID True, кадры 17, эхо 6.8 | SUCCEEDED | 2980 кадров без потерь |
| [Trace05](evidence/runs/M/edgefinalBenchNetworkEdgeTrace05.txt) | PASS | visible | POST 1, ID True, кадры 26, эхо 17.3 | SUCCEEDED | 2161 кадров без потерь |
| [Foreground01](evidence/runs/M/edgefinalBenchNetworkEdgeForeground01.txt) | PASS | visible | POST 1, ID True, кадры 26, эхо 14 | SUCCEEDED | 2341 кадров без потерь |
| [Foreground02](evidence/runs/M/edgefinalBenchNetworkEdgeForeground02.txt) | PASS | visible | POST 1, ID True, кадры 17, эхо 8.9 | SUCCEEDED | 2837 кадров без потерь |
| [Foreground03](evidence/runs/M/edgefinalBenchNetworkEdgeForeground03.txt) | PASS | visible | POST 1, ID True, кадры 18, эхо 8.2 | SUCCEEDED | 2237 кадров без потерь |

Повторы исходного сценария 2/2. С наблюдением страницы 5/5. С предварительной активацией 3/3. [Детальные данные](evidence/supplement.json).
