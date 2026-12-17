# Проверки и исходные отказы

У каждого имени есть журнал .txt и соседний .json с командой, длительностью, именем сборки и кодом выхода. Протоколы сохранены с исходным кодом выхода. Общий [указатель](evidence/runs.json) приводит хеш каждого очищенного журнала.

| Контроль | Копия | Код выхода | Результат |
|---|---|---:|---|
| [directGreen](evidence/runs/directGreen.txt) | stale | 0 | Штатное завершение испытания. |
| [draftRed](evidence/runs/draftRed.txt) | draftred | 1 | До исправления новый тест насчитал 48 полных кодирований вместо двух. |
| [edgebeforeBenchCloudChromeSoloMatchedB](evidence/runs/edgebeforeBenchCloudChromeSoloMatchedB.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchCloudChromeSoloMatchedTrace1](evidence/runs/edgebeforeBenchCloudChromeSoloMatchedTrace1.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchProChromePeerB](evidence/runs/edgebeforeBenchProChromePeerB.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchProChromePeerC](evidence/runs/edgebeforeBenchProChromePeerC.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchProChromePeerTrace1](evidence/runs/edgebeforeBenchProChromePeerTrace1.txt) | before | 1 | Та же неполная подготовка измерения памяти, исход оставлен. |
| [edgebeforeBenchProChromePeerTrace2](evidence/runs/edgebeforeBenchProChromePeerTrace2.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchProChromeSoloB](evidence/runs/edgebeforeBenchProChromeSoloB.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchProChromeSoloC](evidence/runs/edgebeforeBenchProChromeSoloC.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchProChromeSoloTrace1](evidence/runs/edgebeforeBenchProChromeSoloTrace1.txt) | before | 1 | Ранний драйвер не нашёл переносимый помощник замера памяти. Измерение началось, серия не завершилась. |
| [edgebeforeBenchProChromeSoloTrace2](evidence/runs/edgebeforeBenchProChromeSoloTrace2.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchProEdgeSoloB](evidence/runs/edgebeforeBenchProEdgeSoloB.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchSwitchChromeExactA](evidence/runs/edgebeforeBenchSwitchChromeExactA.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchSwitchChromeLongDraft](evidence/runs/edgebeforeBenchSwitchChromeLongDraft.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchSwitchChromePairedB](evidence/runs/edgebeforeBenchSwitchChromePairedB.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchSwitchChromePairedC](evidence/runs/edgebeforeBenchSwitchChromePairedC.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchSwitchChromeTrace1](evidence/runs/edgebeforeBenchSwitchChromeTrace1.txt) | before | 1 | Названием функции наблюдения перекрыта переменная профиля в драйвере. Браузер ещё не запустился. |
| [edgebeforeBenchSwitchChromeTrace2](evidence/runs/edgebeforeBenchSwitchChromeTrace2.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchSwitchEdgeExactA](evidence/runs/edgebeforeBenchSwitchEdgeExactA.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchSwitchEdgePairedB](evidence/runs/edgebeforeBenchSwitchEdgePairedB.txt) | before | 0 | Штатное завершение испытания. |
| [edgebeforeBenchSwitchEdgeTrace1](evidence/runs/edgebeforeBenchSwitchEdgeTrace1.txt) | before | 1 | Та же ошибка вспомогательного драйвера. |
| [edgebeforeBenchSwitchEdgeTrace2](evidence/runs/edgebeforeBenchSwitchEdgeTrace2.txt) | before | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchCloudChromeSoloMatchedB](evidence/runs/edgefinalfixBenchCloudChromeSoloMatchedB.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchNetworkChromeFollowUp](evidence/runs/edgefinalfixBenchNetworkChromeFollowUp.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchNetworkEdgeFollowUp](evidence/runs/edgefinalfixBenchNetworkEdgeFollowUp.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchProChromePeerB](evidence/runs/edgefinalfixBenchProChromePeerB.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchProChromePeerC](evidence/runs/edgefinalfixBenchProChromePeerC.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchProChromeSoloB](evidence/runs/edgefinalfixBenchProChromeSoloB.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchProChromeSoloC](evidence/runs/edgefinalfixBenchProChromeSoloC.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchProEdgeSoloB](evidence/runs/edgefinalfixBenchProEdgeSoloB.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchSwitchChromePairedB](evidence/runs/edgefinalfixBenchSwitchChromePairedB.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchSwitchChromePairedC](evidence/runs/edgefinalfixBenchSwitchChromePairedC.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgefinalfixBenchSwitchEdgePairedB](evidence/runs/edgefinalfixBenchSwitchEdgePairedB.txt) | finalfix | 0 | Штатное завершение испытания. |
| [edgesmoothBenchNetworkChromeConfirm](evidence/runs/edgesmoothBenchNetworkChromeConfirm.txt) | smooth | 0 | Два окна, один предписанный обрыв GET, один POST, одна попытка и 226 уникальных сообщений. |
| [edgesmoothBenchNetworkEdgeConfirm](evidence/runs/edgesmoothBenchNetworkEdgeConfirm.txt) | smooth | 0 | Контроль Edge повторил тот же сценарий на итоговом интерфейсе. |
| [edgesmoothBenchProChromeSoloVerify](evidence/runs/edgesmoothBenchProChromeSoloVerify.txt) | smooth | 0 | Штатное завершение испытания. |
| [edgesmoothBenchSwitchChromeLongDraft](evidence/runs/edgesmoothBenchSwitchChromeLongDraft.txt) | smooth | 0 | Штатное завершение испытания. |
| [finalAST](evidence/runs/finalAST.txt) | finalfix | 0 | Изменились только два разрешённых значения. Отдельно отклонены две мутации допуска и подмена журнала. |
| [finalCrash](evidence/runs/finalCrash.txt) | finalfix | 0 | 29/29. Вход N и N+1, 15–17 попыток сохранения, защищённый выход, четыре границы начальной публикации. |
| [finalLegacy](evidence/runs/finalLegacy.txt) | finalfix | 0 | Старый пустой RUN продолжен с прежними ID. Одна пара RAW, одна попытка. |
| [finalRoutes](evidence/runs/finalRoutes.txt) | finalfix | 0 | 6/6. Модели Cloud.ru, EVM, активный слот, обмен Client и смена выбранной модели. |
| [finalRunStore](evidence/runs/finalRunStore.txt) | finalfix | 0 | 51/51. Прежняя двухшаговая регистрация общего запуска, параллельность, отказ записи, права и восстановление прошли. |
| [finalS1](evidence/runs/finalS1.txt) | finalfix | 0 | Штатное завершение испытания. |
| [finalS2](evidence/runs/finalS2.txt) | finalfix | 0 | Штатное завершение испытания. |
| [fixedCore](evidence/runs/fixedCore.txt) | fixed | 0 | 56/56. Обычная отправка, учёт, границы контекста и восстановление на промежуточной сборке. |
| [fixedNode](evidence/runs/fixedNode.txt) | fixed | 0 | Штатное завершение испытания. |
| [fixedS1](evidence/runs/fixedS1.txt) | fixed | 0 | Штатное завершение испытания. |
| [fixedS2](evidence/runs/fixedS2.txt) | fixed | 0 | Штатное завершение испытания. |
| [nodeGreen](evidence/runs/nodeGreen.txt) | stale | 0 | Штатное завершение испытания. |
| [readyAST](evidence/runs/readyAST.txt) | ready | 0 | Штатное завершение испытания. |
| [readyModel](evidence/runs/readyModel.txt) | ready | 0 | Штатное завершение испытания. |
| [readyNodes](evidence/runs/readyNodes.txt) | ready | 0 | Штатное завершение испытания. |
| [readyRecovery](evidence/runs/readyRecovery.txt) | ready | 0 | Штатное завершение испытания. |
| [readyRunStore](evidence/runs/readyRunStore.txt) | ready | 1 | 50 PASS и 1 FAIL. Промежуточный общий путь изменил порядок публикации при смерти процесса. Применение оптимизации сужено до обычного Turn. |
| [redCore](evidence/runs/redCore.txt) | redcases | 1 | Два ожидаемых отказа начальной записи и ранняя ошибка подготовки проверки профиля. У профиля не было явного допуска и существующего журнала. |
| [redUI](evidence/runs/redUI.txt) | redcases | 1 | До изменения отсутствовал видимый статус сохранения модели. |
| [s1Stale](evidence/runs/s1Stale.txt) | stale | 0 | Штатное завершение испытания. |
| [s2Stale](evidence/runs/s2Stale.txt) | stale | 1 | Старые отпечатки двух изменённых модулей остановили проверку. Выполнена адресная сверка, не менялись тесты и политика. |
| [smoothNode](evidence/runs/smoothNode.txt) | smooth | 0 | 340/340. Смена модели в двух окнах, черновик, точность размеров и интерфейс EVM. |
| [smoothS1](evidence/runs/smoothS1.txt) | smooth | 0 | 18/18 на заключительном срезе. |
| [smoothS2](evidence/runs/smoothS2.txt) | smooth | 0 | 73/73 на заключительном срезе. |
| [virtualBeforeFlowChrome](evidence/runs/virtualBeforeFlowChrome.txt) | before | 0 | Штатное завершение испытания. |
| [virtualBeforeFlowEdge](evidence/runs/virtualBeforeFlowEdge.txt) | before | 0 | Штатное завершение испытания. |
| [virtualbeforeLongDraftChrome](evidence/runs/virtualbeforeLongDraftChrome.txt) | before | 0 | Штатное завершение испытания. |
| [virtualbeforeLongDraftEdge](evidence/runs/virtualbeforeLongDraftEdge.txt) | before | 0 | Штатное завершение испытания. |
| [virtualbeforePairedFlowChrome](evidence/runs/virtualbeforePairedFlowChrome.txt) | before | 0 | Штатное завершение испытания. |
| [virtualbeforePairedFlowEdge](evidence/runs/virtualbeforePairedFlowEdge.txt) | before | 0 | Штатное завершение испытания. |
| [virtualfinalfixPairedFlowChrome](evidence/runs/virtualfinalfixPairedFlowChrome.txt) | finalfix | 0 | Штатное завершение испытания. |
| [virtualfinalfixPairedFlowEdge](evidence/runs/virtualfinalfixPairedFlowEdge.txt) | finalfix | 0 | Штатное завершение испытания. |
| [virtualsmoothLongDraftChrome](evidence/runs/virtualsmoothLongDraftChrome.txt) | smooth | 0 | Штатное завершение испытания. |
| [virtualsmoothLongDraftEdge](evidence/runs/virtualsmoothLongDraftEdge.txt) | smooth | 0 | Штатное завершение испытания. |

[Браузерные пары](evidence/paired-plan.json), [попеременный контроль](evidence/alternate.txt), [окончательная правка интерфейса](evidence/ui-only.json), [сверка дельты](evidence/replay.txt).

Старые строки результата H89 не заменялись. Первые прогоны профиля не входят в таблицы сопоставимых пар. Счётчик пиков отражает наблюдения, системный кеш и фоновая работа Windows оставались в штатном режиме.
