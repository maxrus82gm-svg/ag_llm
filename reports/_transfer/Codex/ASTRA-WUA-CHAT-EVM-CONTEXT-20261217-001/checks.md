# Контрольные протоколы

Команды, аргументы, длительность и код выхода доступны в JSON с той же меткой. Имена run_edge.py в записях раннего драйвера — общий шаблон. Фактические точки запуска указаны в [инструкции](manual.md). У launch-драйверов точный вход приведён в manual.md. Браузерные отказы и повторные номера сохраняются отдельно.

В поставку вошла **verified**. Последняя правка касается удержания вопроса, выдачи разрешений при разрыве и трёх проверочных файлов. [Сравнение с deliver](evidence/layout-verified.json). В предшествующем этапе **deliver** исправлен список диалогов. От **sealed** её отличают только процедура загрузки боковой панели и подписи в ui.py и два теста интерфейса. Остальные 465 файлов совпадают побайтово. См. [сверку](evidence/layout-delivery.json). Копии **sealed** и **release** в последовательной серии имеют совпадающие суммы всех 467 файлов. Для ранних опытов с другим содержимым сохранена метка preWriter и список исходных запусков. Серия joint проверяла сервер до исправления выделения памяти при открытии и последней правки интерфейса. Она служит дополнительным регрессионным материалом. Суммы опубликованы в [указателе](evidence/layout-index.json) и [протоколе переключения](evidence/layout-receipt.json). Все основные сценарии матрицы имеют отдельные итоговые проверки.

Единичный пропуск и другие пропуски отражаются в строках запуска. Ниже указаны фактические группы, их размеры не суммируются из-за пересечения методов. Команда с падением сохраняет FAIL, даже если проверяемая причина исправлена позже.

| Протокол | Версия | Проверено / запущено | SKIP | Exit и результат |
|---|---|---|---|---|
| [baseS1](evidence/runs/M/baseS1.txt) | base | 18 | 0 | 0 · OK 0 ошибок |
| [baseS2](evidence/runs/M/baseS2.txt) | base | 73 | 0 | 0 · OK  |
| [baseNode](evidence/runs/M/baseNode.txt) | base | 328 | 0 | 0 · OK  |
| [beforeLimits](evidence/runs/M/beforeLimits.txt) | base | сценарий | — | 0 · OK  |
| [beforeWire](evidence/runs/M/beforeWire.txt) | base | сценарий | — | 0 · OK  |
| [redS1](evidence/runs/M/redS1.txt) | early | 18 | 0 | 1 · FAIL failures=3 |
| [redS2](evidence/runs/M/redS2.txt) | early | 73 | 0 | 1 · FAIL failures=1 |
| [contractS1](evidence/runs/M/contractS1.txt) | contract | 18 | 0 | 1 · FAIL failures=3 |
| [contractS2](evidence/runs/M/contractS2.txt) | contract | 73 | 0 | 1 · FAIL failures=1 |
| [sealedS1](evidence/runs/M/sealedS1.txt) | sealed | 18 | 0 | 0 · OK 0 ошибок |
| [sealedS2](evidence/runs/M/sealedS2.txt) | sealed | 73 | 0 | 0 · OK  |
| [sealedControls](evidence/runs/M/sealedControls.txt) | sealed | 22 | — | 0 · OK отрицательные мутации |
| [sealedNode](evidence/runs/M/sealedNode.txt) | sealed | 335 | 0 | 0 · OK  |
| [sealedContext](evidence/runs/M/sealedContext.txt) | sealed | 14 | 0 | 0 · OK 0 ошибок |
| [sealedMasks](evidence/runs/M/sealedMasks.txt) | sealed | сценарий | — | 0 · OK  |
| [sealedFirst](evidence/runs/M/sealedFirst.txt) | sealed | сценарий | — | 0 · OK  |
| [sealedNative](evidence/runs/M/sealedNative.txt) | sealed | 2 | 0 | 0 · OK 0 ошибок |
| [sealedConsent](evidence/runs/M/sealedConsent.txt) | sealed | сценарий | — | 0 · OK  |
| [sealedSafety](evidence/runs/M/sealedSafety.txt) | sealed | 17 | 0 | 0 · OK 0 ошибок |
| [sealedD10](evidence/runs/M/sealedD10.txt) | sealed | 3 | 0 | 0 · OK 0 ошибок |
| [releaseRecovery](evidence/runs/M/releaseRecovery.txt) | release | 21 | 0 | 0 · OK 0 ошибок |
| [releaseCrash](evidence/runs/M/releaseCrash.txt) | release | сценарий | — | 0 · OK  |
| [releaseFin](evidence/runs/M/releaseFin.txt) | release | сценарий | — | 0 · OK  |
| [releaseLoop](evidence/runs/M/releaseLoop.txt) | release | сценарий | — | 0 · OK  |
| [releaseManaged](evidence/runs/M/releaseManaged.txt) | release | 79 | 0 | 1 · FAIL failures=1 |
| [releaseClientTrace1](evidence/runs/M/releaseClientTrace1.txt) | release | 1 | 0 | 0 · OK 0 ошибок |
| [releaseClientTrace2](evidence/runs/M/releaseClientTrace2.txt) | release | 1 | 0 | 0 · OK 0 ошибок |
| [releaseClientTrace3](evidence/runs/M/releaseClientTrace3.txt) | release | 1 | 0 | 0 · OK 0 ошибок |
| [sealedPrior](evidence/runs/M/sealedPrior.txt) | sealed | 4 | 0 | 1 · FAIL errors=2 |
| [sealedQuiet](evidence/runs/M/sealedQuiet.txt) | sealed | 4 | 0 | 0 · OK 0 ошибок |
| [sealedSlow](evidence/runs/M/sealedSlow.txt) | sealed | 4 | 0 | 0 · OK 0 ошибок |
| [sealedRecoveryTrace](evidence/runs/M/sealedRecoveryTrace.txt) | sealed | сценарий | — | 0 · OK  |
| [sealedCoreQuiet](evidence/runs/M/sealedCoreQuiet.txt) | sealed | 5 | 0 | 0 · OK 0 ошибок |
| [sealedGuard](evidence/runs/M/sealedGuard.txt) | sealed | 3 | 0 | 0 · OK 0 ошибок |
| [sealedActivation](evidence/runs/M/sealedActivation.txt) | sealed | 29 | 0 | 0 · OK 0 ошибок |
| [jointProviders](evidence/runs/M/jointProviders.txt) | joint | 110 | 0 | 0 · OK 0 ошибок |
| [jointStorage](evidence/runs/M/jointStorage.txt) | joint | 65 | 0 | 0 · OK 0 ошибок |
| [jointOrdinary](evidence/runs/M/jointOrdinary.txt) | joint | 68 | 0 | 0 · OK 0 ошибок |
| [jointTurns](evidence/runs/M/jointTurns.txt) | joint | 50 | 1 | 0 · OK skipped=1 |
| [jointCore](evidence/runs/M/jointCore.txt) | joint | 116 | 1 | 1 · FAIL failures=5, errors=1, skipped=1 |
| [jointExternal](evidence/runs/M/jointExternal.txt) | joint | 114 | 0 | 0 · OK 0 ошибок |
| [jointUsage](evidence/runs/M/jointUsage.txt) | joint | 127 | 5 | 0 · OK skipped=5 |
| [jointRecovery](evidence/runs/M/jointRecovery.txt) | joint | 20 | 0 | 1 · FAIL failures=1 |
| [jointSafety](evidence/runs/M/jointSafety.txt) | joint | 17 | 0 | 0 · OK 0 ошибок |
| [releaseAccess](evidence/runs/M/releaseAccess.txt) | preWriter | 65 | 0 | 0 · OK 0 ошибок |
| [releaseEVM](evidence/runs/M/releaseEVM.txt) | preWriter | 114 | 0 | 1 · FAIL errors=4 |
| [virtualFlowSealedChrome](evidence/runs/M/virtualFlowSealedChrome.txt) | sealed | сценарий | — | 0 · OK  |
| [virtualFlowSealedEdge](evidence/runs/M/virtualFlowSealedEdge.txt) | sealed | сценарий | — | 0 · OK  |
| [virtualSealedChrome](evidence/runs/M/virtualSealedChrome.txt) | sealed | сценарий | — | 0 · OK  |
| [virtualSealedEdge](evidence/runs/M/virtualSealedEdge.txt) | sealed | сценарий | — | 0 · OK  |
| [virtualReopenSealedChrome](evidence/runs/M/virtualReopenSealedChrome.txt) | release | сценарий | — | 0 · OK  |
| [virtualReopenSealedEdge](evidence/runs/M/virtualReopenSealedEdge.txt) | release | сценарий | — | 0 · OK  |
| [sealedManaged](evidence/runs/M/sealedManaged.txt) | sealed | 79 | 0 | 1 · FAIL failures=5 |
| [sealedWindowsManaged](evidence/runs/M/sealedWindowsManaged.txt) | sealed | 79 | 0 | 0 · OK 0 ошибок |
| [sealedExternal](evidence/runs/M/sealedExternal.txt) | sealed | 114 | 0 | 1 · FAIL errors=1 |
| [sealedOrigin](evidence/runs/M/sealedOrigin.txt) | sealed | 1 | 0 | 0 · OK 0 ошибок |
| [baseOriginCalls](evidence/runs/M/baseOriginCalls.txt) | base | сценарий | — | 0 · OK  |
| [sealedOriginCalls](evidence/runs/M/sealedOriginCalls.txt) | sealed | сценарий | — | 0 · OK  |
| [sealedWindowsExternal](evidence/runs/M/sealedWindowsExternal.txt) | sealed | 114 | 0 | 0 · OK 0 ошибок |
| [sealedCore](evidence/runs/M/sealedCore.txt) | sealed | 116 | 1 | 1 · FAIL errors=3, skipped=1 |
| [sealedSelections](evidence/runs/M/sealedSelections.txt) | sealed | 14 | 0 | 0 · OK 0 ошибок |
| [sideRedNode](evidence/runs/M/sideRedNode.txt) | sideRed | 179 | 0 | 1 · FAIL  |
| [deliverNode](evidence/runs/M/deliverNode.txt) | deliver | 337 | 0 | 0 · OK  |
| [deliverUI](evidence/runs/M/deliverUI.txt) | deliver | 14 | 0 | 0 · OK 0 ошибок |
| [deliverGuard](evidence/runs/M/deliverGuard.txt) | deliver | 3 | 0 | 0 · OK 0 ошибок |
| [deliverStorage](evidence/runs/M/deliverStorage.txt) | deliver | 3 | 0 | 0 · OK 0 ошибок |
| [deliverControls](evidence/runs/M/deliverControls.txt) | deliver | 22 | — | 0 · OK отрицательные мутации |
| [deliverS1](evidence/runs/M/deliverS1.txt) | deliver | 18 | 0 | 0 · OK 0 ошибок |
| [deliverS2](evidence/runs/M/deliverS2.txt) | deliver | 73 | 0 | 0 · OK  |
| [deliverContext](evidence/runs/M/deliverContext.txt) | deliver | 14 | 0 | 0 · OK 0 ошибок |
| [deliverMask](evidence/runs/M/deliverMask.txt) | deliver | сценарий | — | 0 · OK  |
| [deliverConsent](evidence/runs/M/deliverConsent.txt) | deliver | сценарий | — | 0 · OK  |
| [releaseBuffer](evidence/runs/M/releaseBuffer.txt) | release | сценарий | — | 0 · OK  |
| [virtualFlowDeliverChrome](evidence/runs/M/virtualFlowDeliverChrome.txt) | deliver | сценарий | — | 0 · OK  |
| [virtualFlowDeliverEdge](evidence/runs/M/virtualFlowDeliverEdge.txt) | deliver | сценарий | — | 0 · OK  |
| [virtualDeliverChrome](evidence/runs/M/virtualDeliverChrome.txt) | deliver | сценарий | — | 0 · OK  |
| [virtualDeliverEdge](evidence/runs/M/virtualDeliverEdge.txt) | deliver | сценарий | — | 0 · OK  |
| [virtualReopenDeliverChrome](evidence/runs/M/virtualReopenDeliverChrome.txt) | deliver | сценарий | — | 0 · OK  |
| [virtualReopenDeliverEdge](evidence/runs/M/virtualReopenDeliverEdge.txt) | deliver | сценарий | — | 0 · OK  |
| [receiptDisconnectRed](evidence/runs/M/receiptDisconnectRed.txt) | receiptRed | 1 | 0 | 1 · FAIL errors=4 |
| [receiptWindowRed](evidence/runs/M/receiptWindowRed.txt) | receiptRed | 180 | 0 | 1 · FAIL  |
| [verifiedDisconnect](evidence/runs/M/verifiedDisconnect.txt) | verified | 1 | 0 | 0 · OK 0 ошибок |
| [verifiedNode](evidence/runs/M/verifiedNode.txt) | verified | 338 | 0 | 0 · OK  |
| [verifiedS1](evidence/runs/M/verifiedS1.txt) | verified | 18 | 0 | 0 · OK 0 ошибок |
| [verifiedS2](evidence/runs/M/verifiedS2.txt) | verified | 73 | 0 | 0 · OK  |
| [verifiedControls](evidence/runs/M/verifiedControls.txt) | verified | 22 | — | 0 · OK отрицательные мутации |
| [verifiedFin](evidence/runs/M/verifiedFin.txt) | verified | сценарий | — | 0 · OK  |
| [verifiedLoop](evidence/runs/M/verifiedLoop.txt) | verified | сценарий | — | 0 · OK  |
| [verifiedOrigin](evidence/runs/M/verifiedOrigin.txt) | verified | сценарий | — | 0 · OK  |
| [verifiedRecovery](evidence/runs/M/verifiedRecovery.txt) | verified | 22 | 0 | 1 · FAIL errors=1 |
| [verifiedWindowsRecovery](evidence/runs/M/verifiedWindowsRecovery.txt) | verified | 22 | 0 | 1 · FAIL errors=1 |
| [verifiedQuietRecovery](evidence/runs/M/verifiedQuietRecovery.txt) | verified | 22 | 0 | 0 · OK 0 ошибок |
| [virtualVerifiedChrome](evidence/runs/M/virtualVerifiedChrome.txt) | verified | сценарий | — | 0 · OK  |
| [virtualVerifiedEdge](evidence/runs/M/virtualVerifiedEdge.txt) | verified | сценарий | — | 0 · OK  |
| [virtualFlowVerifiedChrome](evidence/runs/M/virtualFlowVerifiedChrome.txt) | verified | сценарий | — | 0 · OK  |
| [virtualFlowVerifiedEdge](evidence/runs/M/virtualFlowVerifiedEdge.txt) | verified | сценарий | — | 0 · OK  |
| [virtualReopenVerifiedChrome](evidence/runs/M/virtualReopenVerifiedChrome.txt) | verified | сценарий | — | 0 · OK  |
| [virtualReopenVerifiedEdge](evidence/runs/M/virtualReopenVerifiedEdge.txt) | verified | сценарий | — | 0 · OK  |

## Браузерные протоколы

| Протокол | Версия | Проверка | SKIP | Exit и результат |
|---|---|---|---|---|
| [edgedeliverBenchAnchorChromeB](evidence/runs/M/edgedeliverBenchAnchorChromeB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchAnchorEdgeB](evidence/runs/M/edgedeliverBenchAnchorEdgeB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchC1ChromeCheck](evidence/runs/M/edgedeliverBenchC1ChromeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchC1EdgeCheck](evidence/runs/M/edgedeliverBenchC1EdgeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchC2ChromeCheck](evidence/runs/M/edgedeliverBenchC2ChromeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchC2EdgeCheck](evidence/runs/M/edgedeliverBenchC2EdgeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchCloudChromeSoloMatched](evidence/runs/M/edgedeliverBenchCloudChromeSoloMatched.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchLookupChromeCheck](evidence/runs/M/edgedeliverBenchLookupChromeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchLookupEdgeCheck](evidence/runs/M/edgedeliverBenchLookupEdgeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchMixedChromeA](evidence/runs/M/edgedeliverBenchMixedChromeA.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchMixedEdgeA](evidence/runs/M/edgedeliverBenchMixedEdgeA.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchOpenChromeB](evidence/runs/M/edgedeliverBenchOpenChromeB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchOpenChromeTrace1](evidence/runs/M/edgedeliverBenchOpenChromeTrace1.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchOpenChromeTrace2](evidence/runs/M/edgedeliverBenchOpenChromeTrace2.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchOpenEdgeB](evidence/runs/M/edgedeliverBenchOpenEdgeB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchProChromePeerB](evidence/runs/M/edgedeliverBenchProChromePeerB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchProChromeSoloB](evidence/runs/M/edgedeliverBenchProChromeSoloB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchProEdgeSoloB](evidence/runs/M/edgedeliverBenchProEdgeSoloB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchRecoveryChromeCheck](evidence/runs/M/edgedeliverBenchRecoveryChromeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchRecoveryEdgeCheck](evidence/runs/M/edgedeliverBenchRecoveryEdgeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchSingleChromeB](evidence/runs/M/edgedeliverBenchSingleChromeB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchSingleEdgeB](evidence/runs/M/edgedeliverBenchSingleEdgeB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchStopChromeJ1](evidence/runs/M/edgedeliverBenchStopChromeJ1.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchStopEdgeJ1](evidence/runs/M/edgedeliverBenchStopEdgeJ1.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchSwitchChromeCheck](evidence/runs/M/edgedeliverBenchSwitchChromeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchSwitchChromeMeasure](evidence/runs/M/edgedeliverBenchSwitchChromeMeasure.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchSwitchEdgeCheck](evidence/runs/M/edgedeliverBenchSwitchEdgeCheck.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchThumbChromeTest](evidence/runs/M/edgedeliverBenchThumbChromeTest.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchThumbEdgeTest](evidence/runs/M/edgedeliverBenchThumbEdgeTest.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchUltraChromeSoloB](evidence/runs/M/edgedeliverBenchUltraChromeSoloB.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchViewChromeA](evidence/runs/M/edgedeliverBenchViewChromeA.txt) | deliver | сценарий | — | 1 · FAIL  |
| [edgedeliverBenchViewChromeFollow](evidence/runs/M/edgedeliverBenchViewChromeFollow.txt) | deliver | сценарий | — | 0 · OK  |
| [edgedeliverBenchViewEdgeA](evidence/runs/M/edgedeliverBenchViewEdgeA.txt) | deliver | сценарий | — | 0 · OK  |
| [edgesealedBenchC1ChromeCheck](evidence/runs/M/edgesealedBenchC1ChromeCheck.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchC1EdgeCheck](evidence/runs/M/edgesealedBenchC1EdgeCheck.txt) | sealed | сценарий | — | 1 · FAIL  |
| [edgesealedBenchC1EdgeRetry](evidence/runs/M/edgesealedBenchC1EdgeRetry.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchC2ChromeCheck](evidence/runs/M/edgesealedBenchC2ChromeCheck.txt) | sealed | сценарий | — | 1 · FAIL  |
| [edgesealedBenchC2ChromeRetry](evidence/runs/M/edgesealedBenchC2ChromeRetry.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchC2EdgeCheck](evidence/runs/M/edgesealedBenchC2EdgeCheck.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchCloudChromeSoloMatched](evidence/runs/M/edgesealedBenchCloudChromeSoloMatched.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchLookupChromeCheck](evidence/runs/M/edgesealedBenchLookupChromeCheck.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchLookupEdgeCheck](evidence/runs/M/edgesealedBenchLookupEdgeCheck.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchMixedChromeA](evidence/runs/M/edgesealedBenchMixedChromeA.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchMixedEdgeA](evidence/runs/M/edgesealedBenchMixedEdgeA.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchOpenChromeReverse](evidence/runs/M/edgesealedBenchOpenChromeReverse.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchOpenChromeThird](evidence/runs/M/edgesealedBenchOpenChromeThird.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchProChromePeerReverse](evidence/runs/M/edgesealedBenchProChromePeerReverse.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchProChromeSoloReverse](evidence/runs/M/edgesealedBenchProChromeSoloReverse.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchRecoveryChromeCheck](evidence/runs/M/edgesealedBenchRecoveryChromeCheck.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchRecoveryEdgeCheck](evidence/runs/M/edgesealedBenchRecoveryEdgeCheck.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchSingleChromeA](evidence/runs/M/edgesealedBenchSingleChromeA.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchSingleEdgeA](evidence/runs/M/edgesealedBenchSingleEdgeA.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchStopChromeJ1](evidence/runs/M/edgesealedBenchStopChromeJ1.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchStopEdgeJ1](evidence/runs/M/edgesealedBenchStopEdgeJ1.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchSwitchChromeCheck](evidence/runs/M/edgesealedBenchSwitchChromeCheck.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchSwitchEdgeCheck](evidence/runs/M/edgesealedBenchSwitchEdgeCheck.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchThumbChromeTest](evidence/runs/M/edgesealedBenchThumbChromeTest.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchThumbEdgeTest](evidence/runs/M/edgesealedBenchThumbEdgeTest.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchTraceChromeActive](evidence/runs/M/edgesealedBenchTraceChromeActive.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchTraceChromeLoad](evidence/runs/M/edgesealedBenchTraceChromeLoad.txt) | sealed | сценарий | — | 1 · FAIL  |
| [edgesealedBenchViewChromeA](evidence/runs/M/edgesealedBenchViewChromeA.txt) | sealed | сценарий | — | 0 · OK  |
| [edgesealedBenchViewEdgeA](evidence/runs/M/edgesealedBenchViewEdgeA.txt) | sealed | сценарий | — | 0 · OK  |
| [edgeverifiedBenchC1ChromeCheck](evidence/runs/M/edgeverifiedBenchC1ChromeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchC1EdgeCheck](evidence/runs/M/edgeverifiedBenchC1EdgeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchC2ChromeCheck](evidence/runs/M/edgeverifiedBenchC2ChromeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchC2EdgeCheck](evidence/runs/M/edgeverifiedBenchC2EdgeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchCloudChromeSoloMatched](evidence/runs/M/edgeverifiedBenchCloudChromeSoloMatched.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchLookupChromeCheck](evidence/runs/M/edgeverifiedBenchLookupChromeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchLookupEdgeCheck](evidence/runs/M/edgeverifiedBenchLookupEdgeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchMixedChromeA](evidence/runs/M/edgeverifiedBenchMixedChromeA.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchMixedEdgeA](evidence/runs/M/edgeverifiedBenchMixedEdgeA.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchOpenChromeB](evidence/runs/M/edgeverifiedBenchOpenChromeB.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchOpenChromeTrace1](evidence/runs/M/edgeverifiedBenchOpenChromeTrace1.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchOpenChromeTrace2](evidence/runs/M/edgeverifiedBenchOpenChromeTrace2.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchOpenEdgeB](evidence/runs/M/edgeverifiedBenchOpenEdgeB.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchProChromePeerB](evidence/runs/M/edgeverifiedBenchProChromePeerB.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchProChromeSoloB](evidence/runs/M/edgeverifiedBenchProChromeSoloB.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchProChromeSoloOrderC](evidence/runs/M/edgeverifiedBenchProChromeSoloOrderC.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchProEdgeSoloB](evidence/runs/M/edgeverifiedBenchProEdgeSoloB.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchRecoveryChromeCheck](evidence/runs/M/edgeverifiedBenchRecoveryChromeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchRecoveryEdgeCheck](evidence/runs/M/edgeverifiedBenchRecoveryEdgeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchStopChromeJ1](evidence/runs/M/edgeverifiedBenchStopChromeJ1.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchStopEdgeJ1](evidence/runs/M/edgeverifiedBenchStopEdgeJ1.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchSwitchChromeCheck](evidence/runs/M/edgeverifiedBenchSwitchChromeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchSwitchChromeMeasure](evidence/runs/M/edgeverifiedBenchSwitchChromeMeasure.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchSwitchChromeOrderA](evidence/runs/M/edgeverifiedBenchSwitchChromeOrderA.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchSwitchChromeOrderB](evidence/runs/M/edgeverifiedBenchSwitchChromeOrderB.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchSwitchEdgeCheck](evidence/runs/M/edgeverifiedBenchSwitchEdgeCheck.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchThumbChromeTest](evidence/runs/M/edgeverifiedBenchThumbChromeTest.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchThumbEdgeTest](evidence/runs/M/edgeverifiedBenchThumbEdgeTest.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchUltraChromeSoloB](evidence/runs/M/edgeverifiedBenchUltraChromeSoloB.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchViewChromeA](evidence/runs/M/edgeverifiedBenchViewChromeA.txt) | verified | сценарий | — | 0 · OK  |
| [edgeverifiedBenchViewEdgeA](evidence/runs/M/edgeverifiedBenchViewEdgeA.txt) | verified | сценарий | — | 0 · OK  |

Отдельные номера сетевой серии — [журнал обрывов](network.md). Реестр файлов замеров — [M](evidence/runs-M.json), [первичная серия S](evidence/runs-S.json), [контроль SSD](evidence/runs-SSD.json), [после правки панели на S](evidence/runs-NVMe.json).

## Причины пропусков

- jointTurns · test_no_oauth_http_or_credentials_and_guard_controls · 'Physical negative controls require the early guard'
- jointCore · test_guard_and_provider_controls · 'Requires the task guard for physical negative probes'
- jointUsage · test_early_process_guard_negative_controls · 'early guard is installed by the task evidence runner'
- jointUsage · test_the_lock_file_is_never_a_symlink_when_the_platform_allows_creating_one · 'symlink creation needs a privilege this host does not grant (NOT RUN, junctions covered)'
- jointUsage · test_a_state_file_symlink_is_refused_when_the_platform_allows_creating_one · 'symlink creation needs a privilege this host does not grant (NOT RUN, folder case covered)'
- jointUsage · test_directory_symlinks_are_refused_when_the_platform_allows_creating_them · 'symlink creation needs a privilege this host does not grant (NOT RUN, junctions covered)'
- jointUsage · test_a_project_context_symlink_is_refused_when_the_platform_allows_creating_one · 'symlink creation needs a privilege this host does not grant (NOT RUN, hard link and junction covered)'
- sealedCore · test_guard_and_provider_controls · 'Requires the task guard for physical negative probes'
