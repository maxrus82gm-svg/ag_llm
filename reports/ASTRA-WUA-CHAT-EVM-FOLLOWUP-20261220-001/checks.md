# Запуски и первичные отказы

В столбце с командой указаны точные аргументы и код завершения. Подстановка путей описана в [инструкции](manual.md). Версию каждого прогона можно сверить по [M](evidence/runs-M.json), [S](evidence/runs-S.json) и [сводному JSON](evidence/checks.json). Дата проведения 20.12.2026, Windows, часовой пояс UTC+05.

Для Python число запусков соответствует тестовым методам. При отказах unittest учитывает также отдельные subTest и исключения очистки. В красных строках PASS показывает число явных «... ok» и может быть нижней оценкой. Сумма колонок иногда превышает число методов. Итоговый срез обозначен done. До него проверялись срезы final и release. Их различие — только метод tell тестового имитатора. Для браузера и отдельных опытов единица подсчёта — сценарий с внутренними утверждениями. Для AST — отказ на подмене. Для S2 — встроенный манифест. Повторы и фильтры пересекаются и не суммируются как разные тесты.

В двух штатных группах пропущены проверки с ранним защитным модулем. Оба метода явно запущены с ним в doneSSDguard, вместе с третьим контролем. Технический SKIP исходных групп сохранён. История нестабильных запусков — в [разборе](failures.md).

## Совместные группы и сценарии · 89

| Запуск | Диск | Срез | Тип | n | PASS | FAIL | ERROR | SKIP | exit | секунд |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| [doneCold](evidence/runs/M/doneCold.txt) · [команда](evidence/runs/M/doneCold.json) | M | done | unittest | 1 | 1 | 0 | 0 | 0 | 0 | 0.8 |
| [doneControls](evidence/runs/M/doneControls.txt) · [команда](evidence/runs/M/doneControls.json) | M | done | AST | 22 | 22 | 0 | 0 | 0 | 0 | 59.34 |
| [doneIO](evidence/runs/M/doneIO.txt) · [команда](evidence/runs/M/doneIO.json) | M | done | pytest | 1 | 1 | 0 | 0 | 0 | 0 | 1.94 |
| [doneModel](evidence/runs/M/doneModel.txt) · [команда](evidence/runs/M/doneModel.json) | M | done | unittest | 1 | 1 | 0 | 0 | 0 | 0 | 2.2 |
| [doneNode](evidence/runs/M/doneNode.txt) · [команда](evidence/runs/M/doneNode.json) | M | done | Node | 355 | 355 | 0 | 0 | 0 | 0 | 5.08 |
| [doneS1](evidence/runs/M/doneS1.txt) · [команда](evidence/runs/M/doneS1.json) | M | done | unittest | 18 | 18 | 0 | 0 | 0 | 0 | 16.83 |
| [doneS2](evidence/runs/M/doneS2.txt) · [команда](evidence/runs/M/doneS2.json) | M | done | S2 | 73 | 73 | 0 | 0 | 0 | 0 | 12.23 |
| [doneStore](evidence/runs/M/doneStore.txt) · [команда](evidence/runs/M/doneStore.json) | M | done | pytest | 53 | 53 | 0 | 0 | 0 | 0 | 69.39 |
| [doneUI](evidence/runs/M/doneUI.txt) · [команда](evidence/runs/M/doneUI.json) | M | done | Node | 3 | 3 | 0 | 0 | 0 | 0 | 0.48 |
| [edgedoneBenchAnchorChromeTest](evidence/runs/M/edgedoneBenchAnchorChromeTest.txt) · [команда](evidence/runs/M/edgedoneBenchAnchorChromeTest.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 13.41 |
| [edgedoneBenchAnchorEdgeTest](evidence/runs/M/edgedoneBenchAnchorEdgeTest.txt) · [команда](evidence/runs/M/edgedoneBenchAnchorEdgeTest.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 19.27 |
| [edgedoneBenchC1Chrome](evidence/runs/M/edgedoneBenchC1Chrome.txt) · [команда](evidence/runs/M/edgedoneBenchC1Chrome.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 25.12 |
| [edgedoneBenchC1Edge](evidence/runs/M/edgedoneBenchC1Edge.txt) · [команда](evidence/runs/M/edgedoneBenchC1Edge.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 28.95 |
| [edgedoneBenchC2Chrome](evidence/runs/M/edgedoneBenchC2Chrome.txt) · [команда](evidence/runs/M/edgedoneBenchC2Chrome.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 24.86 |
| [edgedoneBenchC2Edge](evidence/runs/M/edgedoneBenchC2Edge.txt) · [команда](evidence/runs/M/edgedoneBenchC2Edge.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 29.8 |
| [edgedoneBenchChoiceChrome](evidence/runs/M/edgedoneBenchChoiceChrome.txt) · [команда](evidence/runs/M/edgedoneBenchChoiceChrome.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 12.61 |
| [edgedoneBenchChoiceEdge](evidence/runs/M/edgedoneBenchChoiceEdge.txt) · [команда](evidence/runs/M/edgedoneBenchChoiceEdge.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 15.78 |
| [edgedoneBenchLookupChrome](evidence/runs/M/edgedoneBenchLookupChrome.txt) · [команда](evidence/runs/M/edgedoneBenchLookupChrome.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 31.01 |
| [edgedoneBenchLookupEdge](evidence/runs/M/edgedoneBenchLookupEdge.txt) · [команда](evidence/runs/M/edgedoneBenchLookupEdge.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 34.7 |
| [edgedoneBenchNavChrome](evidence/runs/M/edgedoneBenchNavChrome.txt) · [команда](evidence/runs/M/edgedoneBenchNavChrome.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 13.52 |
| [edgedoneBenchNavEdge](evidence/runs/M/edgedoneBenchNavEdge.txt) · [команда](evidence/runs/M/edgedoneBenchNavEdge.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 17.95 |
| [edgedoneBenchNetworkChromeT01](evidence/runs/M/edgedoneBenchNetworkChromeT01.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT01.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 28.61 |
| [edgedoneBenchNetworkChromeT02](evidence/runs/M/edgedoneBenchNetworkChromeT02.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT02.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 35.36 |
| [edgedoneBenchNetworkChromeT03](evidence/runs/M/edgedoneBenchNetworkChromeT03.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT03.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 30.5 |
| [edgedoneBenchNetworkChromeT04](evidence/runs/M/edgedoneBenchNetworkChromeT04.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT04.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 29.56 |
| [edgedoneBenchNetworkChromeT05](evidence/runs/M/edgedoneBenchNetworkChromeT05.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT05.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 32.41 |
| [edgedoneBenchNetworkChromeT06](evidence/runs/M/edgedoneBenchNetworkChromeT06.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT06.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 30.52 |
| [edgedoneBenchNetworkChromeT07](evidence/runs/M/edgedoneBenchNetworkChromeT07.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT07.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 29.28 |
| [edgedoneBenchNetworkChromeT08](evidence/runs/M/edgedoneBenchNetworkChromeT08.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT08.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 29.11 |
| [edgedoneBenchNetworkChromeT09](evidence/runs/M/edgedoneBenchNetworkChromeT09.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT09.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 30.2 |
| [edgedoneBenchNetworkChromeT10](evidence/runs/M/edgedoneBenchNetworkChromeT10.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkChromeT10.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 30.59 |
| [edgedoneBenchNetworkEdgeT01](evidence/runs/M/edgedoneBenchNetworkEdgeT01.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT01.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 33.06 |
| [edgedoneBenchNetworkEdgeT02](evidence/runs/M/edgedoneBenchNetworkEdgeT02.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT02.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 33.81 |
| [edgedoneBenchNetworkEdgeT03](evidence/runs/M/edgedoneBenchNetworkEdgeT03.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT03.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 32.45 |
| [edgedoneBenchNetworkEdgeT04](evidence/runs/M/edgedoneBenchNetworkEdgeT04.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT04.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 33.28 |
| [edgedoneBenchNetworkEdgeT05](evidence/runs/M/edgedoneBenchNetworkEdgeT05.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT05.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 33.19 |
| [edgedoneBenchNetworkEdgeT06](evidence/runs/M/edgedoneBenchNetworkEdgeT06.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT06.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 31.5 |
| [edgedoneBenchNetworkEdgeT07](evidence/runs/M/edgedoneBenchNetworkEdgeT07.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT07.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 35.81 |
| [edgedoneBenchNetworkEdgeT08](evidence/runs/M/edgedoneBenchNetworkEdgeT08.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT08.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 36.23 |
| [edgedoneBenchNetworkEdgeT09](evidence/runs/M/edgedoneBenchNetworkEdgeT09.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT09.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 34.22 |
| [edgedoneBenchNetworkEdgeT10](evidence/runs/M/edgedoneBenchNetworkEdgeT10.txt) · [команда](evidence/runs/M/edgedoneBenchNetworkEdgeT10.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 34.91 |
| [edgedoneBenchOpenChrome](evidence/runs/M/edgedoneBenchOpenChrome.txt) · [команда](evidence/runs/M/edgedoneBenchOpenChrome.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 12.75 |
| [edgedoneBenchOpenEdge](evidence/runs/M/edgedoneBenchOpenEdge.txt) · [команда](evidence/runs/M/edgedoneBenchOpenEdge.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 17.36 |
| [edgedoneBenchProChromePeer](evidence/runs/M/edgedoneBenchProChromePeer.txt) · [команда](evidence/runs/M/edgedoneBenchProChromePeer.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 41.8 |
| [edgedoneBenchProChromePeerRank](evidence/runs/M/edgedoneBenchProChromePeerRank.txt) · [команда](evidence/runs/M/edgedoneBenchProChromePeerRank.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 40.44 |
| [edgedoneBenchProChromePeerReverse](evidence/runs/M/edgedoneBenchProChromePeerReverse.txt) · [команда](evidence/runs/M/edgedoneBenchProChromePeerReverse.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 42.62 |
| [edgedoneBenchProChromeSolo](evidence/runs/M/edgedoneBenchProChromeSolo.txt) · [команда](evidence/runs/M/edgedoneBenchProChromeSolo.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 39.62 |
| [edgedoneBenchProChromeSoloRank](evidence/runs/M/edgedoneBenchProChromeSoloRank.txt) · [команда](evidence/runs/M/edgedoneBenchProChromeSoloRank.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 36.92 |
| [edgedoneBenchProChromeSoloReverse](evidence/runs/M/edgedoneBenchProChromeSoloReverse.txt) · [команда](evidence/runs/M/edgedoneBenchProChromeSoloReverse.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 38.26 |
| [edgedoneBenchProEdgeSolo](evidence/runs/M/edgedoneBenchProEdgeSolo.txt) · [команда](evidence/runs/M/edgedoneBenchProEdgeSolo.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 43.19 |
| [edgedoneBenchProEdgeSoloRank](evidence/runs/M/edgedoneBenchProEdgeSoloRank.txt) · [команда](evidence/runs/M/edgedoneBenchProEdgeSoloRank.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 43.01 |
| [edgedoneBenchProEdgeSoloReverse](evidence/runs/M/edgedoneBenchProEdgeSoloReverse.txt) · [команда](evidence/runs/M/edgedoneBenchProEdgeSoloReverse.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 37.98 |
| [edgedoneBenchSwitchChromeLongDraft](evidence/runs/M/edgedoneBenchSwitchChromeLongDraft.txt) · [команда](evidence/runs/M/edgedoneBenchSwitchChromeLongDraft.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 19.72 |
| [edgedoneBenchSwitchEdgeLongDraft](evidence/runs/M/edgedoneBenchSwitchEdgeLongDraft.txt) · [команда](evidence/runs/M/edgedoneBenchSwitchEdgeLongDraft.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 21.77 |
| [edgedoneBenchThumbChromeTest](evidence/runs/M/edgedoneBenchThumbChromeTest.txt) · [команда](evidence/runs/M/edgedoneBenchThumbChromeTest.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 15.14 |
| [edgedoneBenchThumbEdgeTest](evidence/runs/M/edgedoneBenchThumbEdgeTest.txt) · [команда](evidence/runs/M/edgedoneBenchThumbEdgeTest.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 22.03 |
| [timedFinalHistory](evidence/runs/M/timedFinalHistory.txt) · [команда](evidence/runs/M/timedFinalHistory.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 41.34 |
| [virtualdoneFlowLongDraftChrome](evidence/runs/M/virtualdoneFlowLongDraftChrome.txt) · [команда](evidence/runs/M/virtualdoneFlowLongDraftChrome.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 24.8 |
| [virtualdoneFlowLongDraftEdge](evidence/runs/M/virtualdoneFlowLongDraftEdge.txt) · [команда](evidence/runs/M/virtualdoneFlowLongDraftEdge.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 26.75 |
| [virtualdoneFlowTraceLongDraftChrome](evidence/runs/M/virtualdoneFlowTraceLongDraftChrome.txt) · [команда](evidence/runs/M/virtualdoneFlowTraceLongDraftChrome.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 25.99 |
| [virtualdoneFlowTraceLongDraftEdge](evidence/runs/M/virtualdoneFlowTraceLongDraftEdge.txt) · [команда](evidence/runs/M/virtualdoneFlowTraceLongDraftEdge.json) | M | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 30.78 |
| [doneSSDapp](evidence/runs/S/doneSSDapp.txt) · [команда](evidence/runs/S/doneSSDapp.json) | S | done | unittest | 72 | 72 | 0 | 0 | 0 | 0 | 93.74 |
| [doneSSDchecksIsolated](evidence/runs/S/doneSSDchecksIsolated.txt) · [команда](evidence/runs/S/doneSSDchecksIsolated.json) | S | done | unittest | 41 | 41 | 0 | 0 | 0 | 0 | 106.05 |
| [doneSSDclient](evidence/runs/S/doneSSDclient.txt) · [команда](evidence/runs/S/doneSSDclient.json) | S | done | unittest | 52 | 52 | 0 | 0 | 0 | 0 | 49.5 |
| [doneSSDcontext](evidence/runs/S/doneSSDcontext.txt) · [команда](evidence/runs/S/doneSSDcontext.json) | S | done | unittest | 18 | 18 | 0 | 0 | 0 | 0 | 71.31 |
| [doneSSDcontrol](evidence/runs/S/doneSSDcontrol.txt) · [команда](evidence/runs/S/doneSSDcontrol.json) | S | done | unittest | 2 | 2 | 0 | 0 | 0 | 0 | 2.66 |
| [doneSSDcore](evidence/runs/S/doneSSDcore.txt) · [команда](evidence/runs/S/doneSSDcore.json) | S | done | unittest | 118 | 117 | 0 | 0 | 1 | 0 | 95.45 |
| [doneSSDdiag](evidence/runs/S/doneSSDdiag.txt) · [команда](evidence/runs/S/doneSSDdiag.json) | S | done | unittest | 117 | 117 | 0 | 0 | 0 | 0 | 75.08 |
| [doneSSDdirect](evidence/runs/S/doneSSDdirect.txt) · [команда](evidence/runs/S/doneSSDdirect.json) | S | done | unittest | 5 | 5 | 0 | 0 | 0 | 0 | 14.81 |
| [doneSSDguard](evidence/runs/S/doneSSDguard.txt) · [команда](evidence/runs/S/doneSSDguard.json) | S | done | unittest | 3 | 3 | 0 | 0 | 0 | 0 | 3.03 |
| [doneSSDrecovery](evidence/runs/S/doneSSDrecovery.txt) · [команда](evidence/runs/S/doneSSDrecovery.json) | S | done | unittest | 23 | 23 | 0 | 0 | 0 | 0 | 59.66 |
| [doneSSDrun](evidence/runs/S/doneSSDrun.txt) · [команда](evidence/runs/S/doneSSDrun.json) | S | done | pytest | 53 | 53 | 0 | 0 | 0 | 0 | 25.34 |
| [doneSSDstorage](evidence/runs/S/doneSSDstorage.txt) · [команда](evidence/runs/S/doneSSDstorage.json) | S | done | unittest | 66 | 66 | 0 | 0 | 0 | 0 | 72.94 |
| [doneSSDturns](evidence/runs/S/doneSSDturns.txt) · [команда](evidence/runs/S/doneSSDturns.json) | S | done | unittest | 50 | 49 | 0 | 0 | 1 | 0 | 44.0 |
| [edgedoneBenchNetworkChromeProbe](evidence/runs/S/edgedoneBenchNetworkChromeProbe.txt) · [команда](evidence/runs/S/edgedoneBenchNetworkChromeProbe.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 27.95 |
| [edgedoneBenchNetworkEdgeProbe](evidence/runs/S/edgedoneBenchNetworkEdgeProbe.txt) · [команда](evidence/runs/S/edgedoneBenchNetworkEdgeProbe.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 29.5 |
| [edgedoneBenchOpenChrome](evidence/runs/S/edgedoneBenchOpenChrome.txt) · [команда](evidence/runs/S/edgedoneBenchOpenChrome.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 4.34 |
| [edgedoneBenchOpenEdge](evidence/runs/S/edgedoneBenchOpenEdge.txt) · [команда](evidence/runs/S/edgedoneBenchOpenEdge.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 4.44 |
| [edgedoneBenchProChromePeer](evidence/runs/S/edgedoneBenchProChromePeer.txt) · [команда](evidence/runs/S/edgedoneBenchProChromePeer.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 20.33 |
| [edgedoneBenchProChromePeerReverse](evidence/runs/S/edgedoneBenchProChromePeerReverse.txt) · [команда](evidence/runs/S/edgedoneBenchProChromePeerReverse.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 20.03 |
| [edgedoneBenchProChromeSolo](evidence/runs/S/edgedoneBenchProChromeSolo.txt) · [команда](evidence/runs/S/edgedoneBenchProChromeSolo.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 19.52 |
| [edgedoneBenchProChromeSoloReverse](evidence/runs/S/edgedoneBenchProChromeSoloReverse.txt) · [команда](evidence/runs/S/edgedoneBenchProChromeSoloReverse.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 19.34 |
| [edgedoneBenchProEdgeSolo](evidence/runs/S/edgedoneBenchProEdgeSolo.txt) · [команда](evidence/runs/S/edgedoneBenchProEdgeSolo.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 19.53 |
| [edgedoneBenchProEdgeSoloReverse](evidence/runs/S/edgedoneBenchProEdgeSoloReverse.txt) · [команда](evidence/runs/S/edgedoneBenchProEdgeSoloReverse.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 19.53 |
| [edgedoneBenchSwitchChromeLongDraft](evidence/runs/S/edgedoneBenchSwitchChromeLongDraft.txt) · [команда](evidence/runs/S/edgedoneBenchSwitchChromeLongDraft.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 10.86 |
| [edgedoneBenchSwitchEdgeLongDraft](evidence/runs/S/edgedoneBenchSwitchEdgeLongDraft.txt) · [команда](evidence/runs/S/edgedoneBenchSwitchEdgeLongDraft.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 10.17 |
| [timedFinalHistory](evidence/runs/S/timedFinalHistory.txt) · [команда](evidence/runs/S/timedFinalHistory.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 37.72 |
| [virtualdoneFlowLongDraftChrome](evidence/runs/S/virtualdoneFlowLongDraftChrome.txt) · [команда](evidence/runs/S/virtualdoneFlowLongDraftChrome.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 12.59 |
| [virtualdoneFlowLongDraftEdge](evidence/runs/S/virtualdoneFlowLongDraftEdge.txt) · [команда](evidence/runs/S/virtualdoneFlowLongDraftEdge.json) | S | done | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 12.61 |

## Все ненулевые коды, включая ожидаемый RED · 16

| Запуск | Диск | Срез | Тип | n | PASS | FAIL | ERROR | SKIP | exit | секунд |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| [edgefinalBenchNetworkChromeT01](evidence/runs/M/edgefinalBenchNetworkChromeT01.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT01.json) | M | final | сценарий | 1 | 0 | 1 | 0 | 0 | 1 | 28.55 |
| [oldplusCold](evidence/runs/M/oldplusCold.txt) · [команда](evidence/runs/M/oldplusCold.json) | M | oldplus | unittest | 1 | 0 | 1 | 0 | 0 | 1 | 0.92 |
| [oldplusIO](evidence/runs/M/oldplusIO.txt) · [команда](evidence/runs/M/oldplusIO.json) | M | oldplus | pytest | 1 | 0 | 1 | 0 | 0 | 1 | 1.17 |
| [oldplusModel](evidence/runs/M/oldplusModel.txt) · [команда](evidence/runs/M/oldplusModel.json) | M | oldplus | unittest | 1 | 0 | 1 | 0 | 0 | 1 | 2.64 |
| [oldplusUI](evidence/runs/M/oldplusUI.txt) · [команда](evidence/runs/M/oldplusUI.json) | M | oldplus | Node | 3 | 0 | 3 | 0 | 0 | 1 | 0.25 |
| [previousCold](evidence/runs/M/previousCold.txt) · [команда](evidence/runs/M/previousCold.json) | M | previous | unittest | 1 | 0 | 1 | 0 | 0 | 1 | 0.75 |
| [previousIO](evidence/runs/M/previousIO.txt) · [команда](evidence/runs/M/previousIO.json) | M | previous | pytest | 1 | 0 | 1 | 0 | 0 | 1 | 1.02 |
| [previousModel](evidence/runs/M/previousModel.txt) · [команда](evidence/runs/M/previousModel.json) | M | previous | unittest | 1 | 0 | 1 | 0 | 0 | 1 | 2.12 |
| [previousUI](evidence/runs/M/previousUI.txt) · [команда](evidence/runs/M/previousUI.json) | M | previous | Node | 2 | 0 | 2 | 0 | 0 | 1 | 0.19 |
| [redIO](evidence/runs/M/redIO.txt) · [команда](evidence/runs/M/redIO.json) | M | red | pytest | 1 | 0 | 1 | 0 | 0 | 1 | 1.14 |
| [redModel](evidence/runs/M/redModel.txt) · [команда](evidence/runs/M/redModel.json) | M | red | unittest | 1 | 0 | 1 | 0 | 0 | 1 | 1.72 |
| [redUI](evidence/runs/M/redUI.txt) · [команда](evidence/runs/M/redUI.json) | M | red | Node | 1 | 0 | 1 | 0 | 0 | 1 | 0.19 |
| [doneSSDchecks](evidence/runs/S/doneSSDchecks.txt) · [команда](evidence/runs/S/doneSSDchecks.json) | S | done | unittest | 41 | 39 | 1 | 0 | 0 | 1 | 129.22 |
| [edgereleaseBenchNetworkChromeProbe](evidence/runs/S/edgereleaseBenchNetworkChromeProbe.txt) · [команда](evidence/runs/S/edgereleaseBenchNetworkChromeProbe.json) | S | release | сценарий | 1 | 0 | 1 | 0 | 0 | 1 | 28.28 |
| [finalSSDrun](evidence/runs/S/finalSSDrun.txt) · [команда](evidence/runs/S/finalSSDrun.json) | S | final | pytest | 53 | 52 | 1 | 0 | 0 | 1 | 24.8 |
| [finalSSDturns](evidence/runs/S/finalSSDturns.txt) · [команда](evidence/runs/S/finalSSDturns.json) | S | final | unittest | 50 | 47 | 1 | 0 | 1 | 1 | 41.36 |

## База, промежуточные версии и положительные контроли · 87

| Запуск | Диск | Срез | Тип | n | PASS | FAIL | ERROR | SKIP | exit | секунд |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| [baseS1](evidence/runs/M/baseS1.txt) · [команда](evidence/runs/M/baseS1.json) | M | base | unittest | 18 | 18 | 0 | 0 | 0 | 0 | 15.28 |
| [baseS2](evidence/runs/M/baseS2.txt) · [команда](evidence/runs/M/baseS2.json) | M | base | S2 | 73 | 73 | 0 | 0 | 0 | 0 | 11.42 |
| [edgebaseBenchNavChrome](evidence/runs/M/edgebaseBenchNavChrome.txt) · [команда](evidence/runs/M/edgebaseBenchNavChrome.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 16.81 |
| [edgebaseBenchNavEdge](evidence/runs/M/edgebaseBenchNavEdge.txt) · [команда](evidence/runs/M/edgebaseBenchNavEdge.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 20.3 |
| [edgebaseBenchOpenChrome](evidence/runs/M/edgebaseBenchOpenChrome.txt) · [команда](evidence/runs/M/edgebaseBenchOpenChrome.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 13.97 |
| [edgebaseBenchOpenEdge](evidence/runs/M/edgebaseBenchOpenEdge.txt) · [команда](evidence/runs/M/edgebaseBenchOpenEdge.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 19.02 |
| [edgebaseBenchProChromePeer](evidence/runs/M/edgebaseBenchProChromePeer.txt) · [команда](evidence/runs/M/edgebaseBenchProChromePeer.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 38.34 |
| [edgebaseBenchProChromePeerRank](evidence/runs/M/edgebaseBenchProChromePeerRank.txt) · [команда](evidence/runs/M/edgebaseBenchProChromePeerRank.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 39.53 |
| [edgebaseBenchProChromePeerReverse](evidence/runs/M/edgebaseBenchProChromePeerReverse.txt) · [команда](evidence/runs/M/edgebaseBenchProChromePeerReverse.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 40.69 |
| [edgebaseBenchProChromeSolo](evidence/runs/M/edgebaseBenchProChromeSolo.txt) · [команда](evidence/runs/M/edgebaseBenchProChromeSolo.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 39.72 |
| [edgebaseBenchProChromeSoloRank](evidence/runs/M/edgebaseBenchProChromeSoloRank.txt) · [команда](evidence/runs/M/edgebaseBenchProChromeSoloRank.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 36.59 |
| [edgebaseBenchProChromeSoloReverse](evidence/runs/M/edgebaseBenchProChromeSoloReverse.txt) · [команда](evidence/runs/M/edgebaseBenchProChromeSoloReverse.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 39.97 |
| [edgebaseBenchProEdgeSolo](evidence/runs/M/edgebaseBenchProEdgeSolo.txt) · [команда](evidence/runs/M/edgebaseBenchProEdgeSolo.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 42.11 |
| [edgebaseBenchProEdgeSoloRank](evidence/runs/M/edgebaseBenchProEdgeSoloRank.txt) · [команда](evidence/runs/M/edgebaseBenchProEdgeSoloRank.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 41.05 |
| [edgebaseBenchProEdgeSoloReverse](evidence/runs/M/edgebaseBenchProEdgeSoloReverse.txt) · [команда](evidence/runs/M/edgebaseBenchProEdgeSoloReverse.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 39.48 |
| [edgebaseBenchSwitchChromeLongDraft](evidence/runs/M/edgebaseBenchSwitchChromeLongDraft.txt) · [команда](evidence/runs/M/edgebaseBenchSwitchChromeLongDraft.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 20.38 |
| [edgebaseBenchSwitchEdgeLongDraft](evidence/runs/M/edgebaseBenchSwitchEdgeLongDraft.txt) · [команда](evidence/runs/M/edgebaseBenchSwitchEdgeLongDraft.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 25.58 |
| [edgebaseBenchTraceChrome](evidence/runs/M/edgebaseBenchTraceChrome.txt) · [команда](evidence/runs/M/edgebaseBenchTraceChrome.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 14.2 |
| [edgefinalBenchAnchorChromeTest](evidence/runs/M/edgefinalBenchAnchorChromeTest.txt) · [команда](evidence/runs/M/edgefinalBenchAnchorChromeTest.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 14.64 |
| [edgefinalBenchAnchorEdgeTest](evidence/runs/M/edgefinalBenchAnchorEdgeTest.txt) · [команда](evidence/runs/M/edgefinalBenchAnchorEdgeTest.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 21.5 |
| [edgefinalBenchC1Chrome](evidence/runs/M/edgefinalBenchC1Chrome.txt) · [команда](evidence/runs/M/edgefinalBenchC1Chrome.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 24.5 |
| [edgefinalBenchC1Edge](evidence/runs/M/edgefinalBenchC1Edge.txt) · [команда](evidence/runs/M/edgefinalBenchC1Edge.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 26.25 |
| [edgefinalBenchC2Chrome](evidence/runs/M/edgefinalBenchC2Chrome.txt) · [команда](evidence/runs/M/edgefinalBenchC2Chrome.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 23.3 |
| [edgefinalBenchC2Edge](evidence/runs/M/edgefinalBenchC2Edge.txt) · [команда](evidence/runs/M/edgefinalBenchC2Edge.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 27.72 |
| [edgefinalBenchChoiceChrome](evidence/runs/M/edgefinalBenchChoiceChrome.txt) · [команда](evidence/runs/M/edgefinalBenchChoiceChrome.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 10.69 |
| [edgefinalBenchChoiceEdge](evidence/runs/M/edgefinalBenchChoiceEdge.txt) · [команда](evidence/runs/M/edgefinalBenchChoiceEdge.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 14.72 |
| [edgefinalBenchLookupChrome](evidence/runs/M/edgefinalBenchLookupChrome.txt) · [команда](evidence/runs/M/edgefinalBenchLookupChrome.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 30.22 |
| [edgefinalBenchLookupEdge](evidence/runs/M/edgefinalBenchLookupEdge.txt) · [команда](evidence/runs/M/edgefinalBenchLookupEdge.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 32.44 |
| [edgefinalBenchNetworkChromeT02](evidence/runs/M/edgefinalBenchNetworkChromeT02.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT02.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 28.09 |
| [edgefinalBenchNetworkChromeT03](evidence/runs/M/edgefinalBenchNetworkChromeT03.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT03.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 27.81 |
| [edgefinalBenchNetworkChromeT04](evidence/runs/M/edgefinalBenchNetworkChromeT04.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT04.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 27.48 |
| [edgefinalBenchNetworkChromeT05](evidence/runs/M/edgefinalBenchNetworkChromeT05.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT05.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 29.41 |
| [edgefinalBenchNetworkChromeT06](evidence/runs/M/edgefinalBenchNetworkChromeT06.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT06.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 28.66 |
| [edgefinalBenchNetworkChromeT07](evidence/runs/M/edgefinalBenchNetworkChromeT07.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT07.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 32.09 |
| [edgefinalBenchNetworkChromeT08](evidence/runs/M/edgefinalBenchNetworkChromeT08.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT08.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 32.95 |
| [edgefinalBenchNetworkChromeT09](evidence/runs/M/edgefinalBenchNetworkChromeT09.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT09.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 30.64 |
| [edgefinalBenchNetworkChromeT10](evidence/runs/M/edgefinalBenchNetworkChromeT10.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkChromeT10.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 29.67 |
| [edgefinalBenchNetworkEdgeT01](evidence/runs/M/edgefinalBenchNetworkEdgeT01.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT01.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 33.77 |
| [edgefinalBenchNetworkEdgeT02](evidence/runs/M/edgefinalBenchNetworkEdgeT02.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT02.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 33.09 |
| [edgefinalBenchNetworkEdgeT03](evidence/runs/M/edgefinalBenchNetworkEdgeT03.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT03.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 33.92 |
| [edgefinalBenchNetworkEdgeT04](evidence/runs/M/edgefinalBenchNetworkEdgeT04.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT04.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 32.94 |
| [edgefinalBenchNetworkEdgeT05](evidence/runs/M/edgefinalBenchNetworkEdgeT05.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT05.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 34.11 |
| [edgefinalBenchNetworkEdgeT06](evidence/runs/M/edgefinalBenchNetworkEdgeT06.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT06.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 33.08 |
| [edgefinalBenchNetworkEdgeT07](evidence/runs/M/edgefinalBenchNetworkEdgeT07.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT07.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 32.69 |
| [edgefinalBenchNetworkEdgeT08](evidence/runs/M/edgefinalBenchNetworkEdgeT08.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT08.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 34.67 |
| [edgefinalBenchNetworkEdgeT09](evidence/runs/M/edgefinalBenchNetworkEdgeT09.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT09.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 35.72 |
| [edgefinalBenchNetworkEdgeT10](evidence/runs/M/edgefinalBenchNetworkEdgeT10.txt) · [команда](evidence/runs/M/edgefinalBenchNetworkEdgeT10.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 34.05 |
| [edgefinalBenchThumbChromeTest](evidence/runs/M/edgefinalBenchThumbChromeTest.txt) · [команда](evidence/runs/M/edgefinalBenchThumbChromeTest.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 14.08 |
| [edgefinalBenchThumbEdgeTest](evidence/runs/M/edgefinalBenchThumbEdgeTest.txt) · [команда](evidence/runs/M/edgefinalBenchThumbEdgeTest.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 18.12 |
| [finalCold](evidence/runs/M/finalCold.txt) · [команда](evidence/runs/M/finalCold.json) | M | final | unittest | 1 | 1 | 0 | 0 | 0 | 0 | 0.75 |
| [finalControls](evidence/runs/M/finalControls.txt) · [команда](evidence/runs/M/finalControls.json) | M | final | AST | 22 | 22 | 0 | 0 | 0 | 0 | 58.77 |
| [finalIO](evidence/runs/M/finalIO.txt) · [команда](evidence/runs/M/finalIO.json) | M | final | pytest | 1 | 1 | 0 | 0 | 0 | 0 | 1.06 |
| [finalModel](evidence/runs/M/finalModel.txt) · [команда](evidence/runs/M/finalModel.json) | M | final | unittest | 1 | 1 | 0 | 0 | 0 | 0 | 2.09 |
| [finalNode](evidence/runs/M/finalNode.txt) · [команда](evidence/runs/M/finalNode.json) | M | final | Node | 354 | 354 | 0 | 0 | 0 | 0 | 5.01 |
| [finalS1](evidence/runs/M/finalS1.txt) · [команда](evidence/runs/M/finalS1.json) | M | final | unittest | 18 | 18 | 0 | 0 | 0 | 0 | 15.27 |
| [finalS2](evidence/runs/M/finalS2.txt) · [команда](evidence/runs/M/finalS2.json) | M | final | S2 | 73 | 73 | 0 | 0 | 0 | 0 | 11.53 |
| [finalUI](evidence/runs/M/finalUI.txt) · [команда](evidence/runs/M/finalUI.json) | M | final | Node | 2 | 2 | 0 | 0 | 0 | 0 | 0.23 |
| [virtualbaseFlowLongDraftChrome](evidence/runs/M/virtualbaseFlowLongDraftChrome.txt) · [команда](evidence/runs/M/virtualbaseFlowLongDraftChrome.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 26.28 |
| [virtualbaseFlowLongDraftEdge](evidence/runs/M/virtualbaseFlowLongDraftEdge.txt) · [команда](evidence/runs/M/virtualbaseFlowLongDraftEdge.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 32.08 |
| [virtualfinalFlowTraceLongDraftChrome](evidence/runs/M/virtualfinalFlowTraceLongDraftChrome.txt) · [команда](evidence/runs/M/virtualfinalFlowTraceLongDraftChrome.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 23.08 |
| [virtualfinalFlowTraceLongDraftEdge](evidence/runs/M/virtualfinalFlowTraceLongDraftEdge.txt) · [команда](evidence/runs/M/virtualfinalFlowTraceLongDraftEdge.json) | M | final | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 27.91 |
| [workers](evidence/runs/M/workers.txt) · [команда](evidence/runs/M/workers.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 42.78 |
| [workers2](evidence/runs/M/workers2.txt) · [команда](evidence/runs/M/workers2.json) | M | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 20.8 |
| [edgebaseBenchOpenChrome](evidence/runs/S/edgebaseBenchOpenChrome.txt) · [команда](evidence/runs/S/edgebaseBenchOpenChrome.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 5.17 |
| [edgebaseBenchOpenEdge](evidence/runs/S/edgebaseBenchOpenEdge.txt) · [команда](evidence/runs/S/edgebaseBenchOpenEdge.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 5.33 |
| [edgebaseBenchProChromePeer](evidence/runs/S/edgebaseBenchProChromePeer.txt) · [команда](evidence/runs/S/edgebaseBenchProChromePeer.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 21.09 |
| [edgebaseBenchProChromePeerReverse](evidence/runs/S/edgebaseBenchProChromePeerReverse.txt) · [команда](evidence/runs/S/edgebaseBenchProChromePeerReverse.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 20.31 |
| [edgebaseBenchProChromeSolo](evidence/runs/S/edgebaseBenchProChromeSolo.txt) · [команда](evidence/runs/S/edgebaseBenchProChromeSolo.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 19.95 |
| [edgebaseBenchProChromeSoloReverse](evidence/runs/S/edgebaseBenchProChromeSoloReverse.txt) · [команда](evidence/runs/S/edgebaseBenchProChromeSoloReverse.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 19.39 |
| [edgebaseBenchProEdgeSolo](evidence/runs/S/edgebaseBenchProEdgeSolo.txt) · [команда](evidence/runs/S/edgebaseBenchProEdgeSolo.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 20.33 |
| [edgebaseBenchProEdgeSoloReverse](evidence/runs/S/edgebaseBenchProEdgeSoloReverse.txt) · [команда](evidence/runs/S/edgebaseBenchProEdgeSoloReverse.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 20.06 |
| [edgebaseBenchSwitchChromeLongDraft](evidence/runs/S/edgebaseBenchSwitchChromeLongDraft.txt) · [команда](evidence/runs/S/edgebaseBenchSwitchChromeLongDraft.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 10.76 |
| [edgebaseBenchSwitchEdgeLongDraft](evidence/runs/S/edgebaseBenchSwitchEdgeLongDraft.txt) · [команда](evidence/runs/S/edgebaseBenchSwitchEdgeLongDraft.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 10.34 |
| [finalSSDapp](evidence/runs/S/finalSSDapp.txt) · [команда](evidence/runs/S/finalSSDapp.json) | S | final | unittest | 72 | 72 | 0 | 0 | 0 | 0 | 97.06 |
| [finalSSDchecks](evidence/runs/S/finalSSDchecks.txt) · [команда](evidence/runs/S/finalSSDchecks.json) | S | final | unittest | 41 | 41 | 0 | 0 | 0 | 0 | 117.72 |
| [finalSSDclient](evidence/runs/S/finalSSDclient.txt) · [команда](evidence/runs/S/finalSSDclient.json) | S | final | unittest | 52 | 52 | 0 | 0 | 0 | 0 | 48.08 |
| [finalSSDcontext](evidence/runs/S/finalSSDcontext.txt) · [команда](evidence/runs/S/finalSSDcontext.json) | S | final | unittest | 18 | 18 | 0 | 0 | 0 | 0 | 67.75 |
| [finalSSDcore](evidence/runs/S/finalSSDcore.txt) · [команда](evidence/runs/S/finalSSDcore.json) | S | final | unittest | 118 | 117 | 0 | 0 | 1 | 0 | 96.59 |
| [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt) · [команда](evidence/runs/S/finalSSDdiag.json) | S | final | unittest | 117 | 117 | 0 | 0 | 0 | 0 | 73.09 |
| [finalSSDdirect](evidence/runs/S/finalSSDdirect.txt) · [команда](evidence/runs/S/finalSSDdirect.json) | S | final | unittest | 5 | 5 | 0 | 0 | 0 | 0 | 14.52 |
| [finalSSDguard](evidence/runs/S/finalSSDguard.txt) · [команда](evidence/runs/S/finalSSDguard.json) | S | final | unittest | 3 | 3 | 0 | 0 | 0 | 0 | 1.66 |
| [finalSSDrecovery](evidence/runs/S/finalSSDrecovery.txt) · [команда](evidence/runs/S/finalSSDrecovery.json) | S | final | unittest | 23 | 23 | 0 | 0 | 0 | 0 | 58.06 |
| [finalSSDstorage](evidence/runs/S/finalSSDstorage.txt) · [команда](evidence/runs/S/finalSSDstorage.json) | S | final | unittest | 66 | 66 | 0 | 0 | 0 | 0 | 69.53 |
| [releaseSSDio](evidence/runs/S/releaseSSDio.txt) · [команда](evidence/runs/S/releaseSSDio.json) | S | release | pytest | 53 | 53 | 0 | 0 | 0 | 0 | 26.64 |
| [virtualbaseFlowLongDraftChrome](evidence/runs/S/virtualbaseFlowLongDraftChrome.txt) · [команда](evidence/runs/S/virtualbaseFlowLongDraftChrome.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 13.64 |
| [virtualbaseFlowLongDraftEdge](evidence/runs/S/virtualbaseFlowLongDraftEdge.txt) · [команда](evidence/runs/S/virtualbaseFlowLongDraftEdge.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 13.26 |
| [workers2](evidence/runs/S/workers2.txt) · [команда](evidence/runs/S/workers2.json) | S | base | сценарий | 1 | 1 | 0 | 0 | 0 | 0 | 17.94 |

