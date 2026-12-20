# Матрица исходных CASE-01–31

Ожидания и исходное наблюдение взяты из локальной матрицы H-CODEX-000089. Для сравнения с H90 заново проверены дефекты WEB_56, см. [исходные отказы](regressions.md) и измерения. Для остальных пунктов «До» обозначает исторический результат, отдельный прогон H90 для каждой строки не заявлен. Проверки «После» относятся к текущей итоговой версии.

[Перекрёстная таблица](crosswalk.md) · [Протоколы и команды](checks.md) · [Ограничения](report.md)

## CASE-01

**Поиск по истории · PASS OFFLINE** · [№12](journal.md#j-12), [№21](journal.md#j-21), [№25](journal.md#j-25)

- **Ожидание.** Показывать каждое совпадение и удерживать строку при изменении ширины.
- **Связь в H89.** 12, 21, 25
- **До работ H89.** Счётчик показывал номер записи, после очистки оставалось значение. Итог H89 — PASS OFFLINE.
- **После.** Все три совпадения найдены, включая два в одной записи. После очистки поле счётчика пустое. Проверены 850 и 851 px.
- **Проверки.** [edgefinalBenchLongMixedChrome](evidence/runs/M/edgefinalBenchLongMixedChrome.txt) · [edgefinalBenchLongMixedEdge](evidence/runs/M/edgefinalBenchLongMixedEdge.txt) · [edgefinalBenchMixedChrome](evidence/runs/M/edgefinalBenchMixedChrome.txt) · [edgefinalBenchMixedEdge](evidence/runs/M/edgefinalBenchMixedEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## CASE-02

**Копирование кода · PASS OFFLINE** · [№12](journal.md#j-12), [№25](journal.md#j-25)

- **Ожидание.** Копия включает начало, конец, отступы, пустые строки и Unicode за экраном.
- **Связь в H89.** 12, 25
- **До работ H89.** Для длинной карточки требовалось отделить видимый текст от исходной строки. Итог H89 — PASS OFFLINE.
- **После.** В браузере сверены начало, конец, отступы и вся строка. В сохранённом снимке теста есть длина и число строк.
- **Проверки.** [edgefinalBenchLongMixedChrome](evidence/runs/M/edgefinalBenchLongMixedChrome.txt) · [edgefinalBenchLongMixedEdge](evidence/runs/M/edgefinalBenchLongMixedEdge.txt) · [edgefinalBenchSingleChrome](evidence/runs/M/edgefinalBenchSingleChrome.txt) · [edgefinalBenchSingleEdge](evidence/runs/M/edgefinalBenchSingleEdge.txt) · [edgefinalBenchLongSingleChrome](evidence/runs/M/edgefinalBenchLongSingleChrome.txt) · [edgefinalBenchLongSingleEdge](evidence/runs/M/edgefinalBenchLongSingleEdge.txt)

## CASE-03

**Прокрутка и «К последнему» · PASS OFFLINE** · [№12](journal.md#j-12), [№20](journal.md#j-20), [№21](journal.md#j-21), [№26](journal.md#j-26), [№27](journal.md#j-27)

- **Ожидание.** Сохранять даже малый ручной отход от конца, возвращаться вниз только явно.
- **Связь в H89.** 12, 20, 21, 27
- **До работ H89.** Срабатывал порог 32 px. В гонке с ResizeObserver вместо позиции 1240 открывалась 1993. Итог H89 — PASS OFFLINE.
- **После.** Воспроизведён возврат к 1993 вместо 1240. После исправления прочитана ровно одна запрошенная страница. Проверены колесо, шаги 1/12/32/33/85 и кнопка возврата.
- **Проверки.** [edgefinalBenchLongMixedChrome](evidence/runs/M/edgefinalBenchLongMixedChrome.txt) · [edgefinalBenchLongMixedEdge](evidence/runs/M/edgefinalBenchLongMixedEdge.txt) · [edgefinalBenchThumbChromeTest](evidence/runs/M/edgefinalBenchThumbChromeTest.txt) · [edgefinalBenchThumbEdgeTest](evidence/runs/M/edgefinalBenchThumbEdgeTest.txt) · [edgefinalBenchMixedChrome](evidence/runs/M/edgefinalBenchMixedChrome.txt) · [edgefinalBenchMixedEdge](evidence/runs/M/edgefinalBenchMixedEdge.txt) · [edgefinalBenchSingleChrome](evidence/runs/M/edgefinalBenchSingleChrome.txt) · [edgefinalBenchSingleEdge](evidence/runs/M/edgefinalBenchSingleEdge.txt) · [edgefinalBenchLongSingleChrome](evidence/runs/M/edgefinalBenchLongSingleChrome.txt) · [edgefinalBenchLongSingleEdge](evidence/runs/M/edgefinalBenchLongSingleEdge.txt) · [edgefinalBenchAnchorChromeTest](evidence/runs/M/edgefinalBenchAnchorChromeTest.txt) · [edgefinalBenchAnchorEdgeTest](evidence/runs/M/edgefinalBenchAnchorEdgeTest.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## CASE-04

**Задержки отправки и потока · PARTIAL** · [№01](journal.md#j-01), [№02](journal.md#j-02), [№28](journal.md#j-28)

- **Ожидание.** Ускорить первое отображение и весь ответ. Разделить задержку интерфейса и поставщика.
- **Связь в H89.** 01, 02, 28
- **До работ H89.** Замеры H87 показывали регрессию первого текста на HDD. Промежуточный писатель запрашивал лишнюю память. Итог H89 — PARTIAL.
- **После.** Время отправки, отрисовки, полного текста, записи и худшие случаи приведены для обеих систем хранения. Остатки разброса отмечены отдельно. Устойчивость ускорения оценивается отдельно в [разборе измерений](report.md).
- **Проверки.** [timings.md](timings.md) · [quiet.md](quiet.md)

## CASE-05

**Освобождение поля ввода · PASS OFFLINE** · [№01](journal.md#j-01), [№16](journal.md#j-16), [№17](journal.md#j-17)

- **Ожидание.** Убирать отправленный текст при появлении эха, не терять следующий ввод при отказе.
- **Связь в H89.** 01, 16
- **До работ H89.** Отправляемое сообщение оставалось в поле до квитанции. Старые тесты требовали блокировки. Итог H89 — PASS OFFLINE.
- **После.** Проверен независимый ввод следующей реплики до завершения первой. Утрата исходного текста при локальном отказе исключается отдельным восстановлением.
- **Проверки.** [finalNode](evidence/runs/M/finalNode.txt) · [network.md](network.md)

## CASE-06

**Чтение во время ответа · PASS OFFLINE** · [№12](journal.md#j-12), [№20](journal.md#j-20), [№27](journal.md#j-27), [№28](journal.md#j-28), [№31](journal.md#j-31)

- **Ожидание.** Поступление фрагмента и изменение блока рассуждений сохраняют место чтения.
- **Связь в H89.** 12, 20, 27, 28
- **До работ H89.** Прежняя привязка могла ошибочно считать чтение режимом следования за концом. Итог H89 — PASS OFFLINE.
- **После.** Проверены удержание места чтения по ID и смещению, поток, изменение размеров, поиск и раскрытие публичных частей ответа.
- **Проверки.** [virtualfinalFlowLongDraftChrome](evidence/runs/M/virtualfinalFlowLongDraftChrome.txt) · [virtualfinalFlowLongDraftEdge](evidence/runs/M/virtualfinalFlowLongDraftEdge.txt) · [edgefinalBenchStopChrome](evidence/runs/M/edgefinalBenchStopChrome.txt) · [edgefinalBenchStopEdge](evidence/runs/M/edgefinalBenchStopEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## CASE-07

**Переходы во время генерации · PASS OFFLINE** · [№06](journal.md#j-06), [№12](journal.md#j-12), [№16](journal.md#j-16), [№18](journal.md#j-18), [№26](journal.md#j-26), [№29](journal.md#j-29), [№30](journal.md#j-30), [№31](journal.md#j-31)

- **Ожидание.** Сохранять запуск в исходном диалоге и возвращать его историю.
- **Связь в H89.** 12, 16, 18, 29
- **До работ H89.** Смена диалога конкурировала с ответом на запрос модели и обновлением истории. Итог H89 — PASS OFFLINE.
- **После.** Воспроизведены и устранены два варианта потери диалога при позднем списке. Повторно проверены переход туда и обратно, ID и независимость соседнего окна.
- **Проверки.** [virtualfinalFlowLongDraftChrome](evidence/runs/M/virtualfinalFlowLongDraftChrome.txt) · [virtualfinalFlowLongDraftEdge](evidence/runs/M/virtualfinalFlowLongDraftEdge.txt) · [edgefinalBenchLookupChrome](evidence/runs/M/edgefinalBenchLookupChrome.txt) · [edgefinalBenchLookupEdge](evidence/runs/M/edgefinalBenchLookupEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [network.md](network.md) · [edgefinalBenchSwitchChromeLongDraft](evidence/runs/M/edgefinalBenchSwitchChromeLongDraft.txt) · [edgefinalBenchSwitchEdgeLongDraft](evidence/runs/M/edgefinalBenchSwitchEdgeLongDraft.txt)

## CASE-08

**Два F5, подгрузка и обрыв статуса · PARTIAL** · [№06](journal.md#j-06), [№07](journal.md#j-07), [№08](journal.md#j-08), [№09](journal.md#j-09), [№10](journal.md#j-10), [№11](journal.md#j-11), [№16](journal.md#j-16), [№30](journal.md#j-30), [№31](journal.md#j-31)

- **Ожидание.** После двух обновлений сохранить черновик, заголовок, историю и единственность отправки.
- **Связь в H89.** 06–11, 16
- **До работ H89.** H87, Edge W04 — тайм-аут подготовки. При одновременных прогонах повторился на двух дополнительных сценариях. Итог H89 — PASS OFFLINE.
- **После.** Для каждого номера проверялись F5, второй документ, 224 исходных RAW, новая пара, черновик, один POST, одна попытка. См. номера в network.md. В первичном плане Chrome 10/10, Edge 8/10. Два запуска Edge остановились до обрыва. [Дополнительная серия](edge.md) не замещает первичную.
- **Проверки.** [network.md](network.md) · [edgefinalBenchC1Chrome](evidence/runs/M/edgefinalBenchC1Chrome.txt) · [edgefinalBenchC1Edge](evidence/runs/M/edgefinalBenchC1Edge.txt) · [edgefinalBenchC2Chrome](evidence/runs/M/edgefinalBenchC2Chrome.txt) · [edgefinalBenchC2Edge](evidence/runs/M/edgefinalBenchC2Edge.txt) · [edgefinalBenchLookupChrome](evidence/runs/M/edgefinalBenchLookupChrome.txt) · [edgefinalBenchLookupEdge](evidence/runs/M/edgefinalBenchLookupEdge.txt) · [virtualfinalReopenChrome](evidence/runs/M/virtualfinalReopenChrome.txt) · [virtualfinalReopenEdge](evidence/runs/M/virtualfinalReopenEdge.txt) · [finalSSDstd86c](evidence/runs/S/finalSSDstd86c.txt)

## CASE-09

**Остановка · PASS OFFLINE** · [№10](journal.md#j-10), [№11](journal.md#j-11), [№28](journal.md#j-28)

- **Ожидание.** После Stop показать частичный ответ и позволить его скопировать и прочитать после F5.
- **Связь в H89.** 10, 11, 28
- **До работ H89.** Нужно было исключить превращение незаконченного текста в готовую пару. Итог H89 — PASS OFFLINE.
- **После.** Для Stop проверялись первый подтверждённый префикс, копирование незавершённого текста после F5 и отсутствие повтора.
- **Проверки.** [edgefinalBenchStopChrome](evidence/runs/M/edgefinalBenchStopChrome.txt) · [edgefinalBenchStopEdge](evidence/runs/M/edgefinalBenchStopEdge.txt) · [finalSSDrecovery](evidence/runs/S/finalSSDrecovery.txt)

## CASE-10

**Смена модели · PARTIAL** · [№14](journal.md#j-14), [№15](journal.md#j-15), [№29](journal.md#j-29)

- **Ожидание.** Переключать профиль и модель без потери черновика и переназначения начатого запроса.
- **Связь в H89.** 14, 15, 29
- **До работ H89.** При выборе внешней модели выполнялось лишнее обновление Client. Меню ждало весь каталог. Итог H89 — PARTIAL.
- **После.** Во время отложенного сохранения Max три способа запуска не отправляют Pro. Проверены отказ fsync, отказ учёта, два окна, F5 и сохранённый ID. См. длительности отдельно. Устойчивость ускорения оценивается отдельно в [разборе измерений](report.md).
- **Проверки.** [edgefinalBenchChoiceChrome](evidence/runs/M/edgefinalBenchChoiceChrome.txt) · [edgefinalBenchChoiceEdge](evidence/runs/M/edgefinalBenchChoiceEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [finalweb56](evidence/runs/M/finalweb56.txt) · [finalSSDclient](evidence/runs/S/finalSSDclient.txt) · [timings.md](timings.md) · [quiet.md](quiet.md) · [edgefinalBenchSwitchChromeLongDraft](evidence/runs/M/edgefinalBenchSwitchChromeLongDraft.txt) · [edgefinalBenchSwitchEdgeLongDraft](evidence/runs/M/edgefinalBenchSwitchEdgeLongDraft.txt) · [finalmodelCrash](evidence/runs/M/finalmodelCrash.txt)

## CASE-11

**Лимиты и контекст · PASS OFFLINE** · [№13](journal.md#j-13), [№17](journal.md#j-17), [№26](journal.md#j-26), [№28](journal.md#j-28)

- **Ожидание.** Обеспечить выбор окна и целых пар, отделить токены от байтов и накопленного расхода.
- **Связь в H89.** 13, 17, 26, 28
- **До работ H89.** Воспроизведены 3 803/2 048, 4 817, 4 841, 4 815, 4 914 при пределе 4 096. Отдельно найдены 32 сообщения, 8 192 байта и смешение единиц. Итог H89 — PASS OFFLINE.
- **После.** Неизвестное окно пропускает вопрос из 300 000 букв «т» при явно выбранных 200 000 токенов. Подтверждённые 128 000 дают 400, 200 000 пропускают. Сверены N−1/N/N+1 для трёх размеров и 19 пар. Дополнительно испытаны GigaChat 2 и 3 Lightning на разных синтетических профилях с ориентиром 128 000 или 32 768.
- **Проверки.** [finalSSDcontext](evidence/runs/S/finalSSDcontext.txt) · [finallimitsprobe](evidence/runs/M/finallimitsprobe.txt) · [finalweb56](evidence/runs/M/finalweb56.txt) · [finalexactjson](evidence/runs/M/finalexactjson.txt) · [finalSSDextended](evidence/runs/S/finalSSDextended.txt) · [finalSmallModels](evidence/runs/M/finalSmallModels.txt)

## CASE-12

**Расход · PASS OFFLINE** · [№01](journal.md#j-01), [№02](journal.md#j-02), [№13](journal.md#j-13), [№17](journal.md#j-17)

- **Ожидание.** Повторное обновление сохраняет одно начисление. Отделить неизвестный расход и кеш.
- **Связь в H89.** 01, 02, 13, 17
- **До работ H89.** В проекции действовало отсечение после 512 записей. Малый предел чтения индекса расходился с писателем. Итог H89 — PASS OFFLINE.
- **После.** В потоке API → Client → API проверены три попытки и 21 токен. Проверены повторное чтение статистики, известный кеш и отсутствие сведений.
- **Проверки.** [virtualfinalFlowLongDraftChrome](evidence/runs/M/virtualfinalFlowLongDraftChrome.txt) · [virtualfinalFlowLongDraftEdge](evidence/runs/M/virtualfinalFlowLongDraftEdge.txt) · [finalSSDcore](evidence/runs/S/finalSSDcore.txt) · [finalSSDapp](evidence/runs/S/finalSSDapp.txt)

## CASE-13

**HTTP 429 · PASS OFFLINE** · [№02](journal.md#j-02), [№13](journal.md#j-13), [№28](journal.md#j-28)

- **Ожидание.** Сохранить объяснение у исходного вопроса после F5.
- **Связь в H89.** 02, 13, 28
- **До работ H89.** Локальный запрет до вызова мог выглядеть как ответ внешней службы. Итог H89 — PASS OFFLINE.
- **После.** После F5 текст об ограничении поставщика сохранён возле исходной реплики. Отличается от отказа до вызова.
- **Проверки.** [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt) · [finalSSDapp](evidence/runs/S/finalSSDapp.txt) · [edgefinalBenchSwitchChromeLongDraft](evidence/runs/M/edgefinalBenchSwitchChromeLongDraft.txt) · [edgefinalBenchSwitchEdgeLongDraft](evidence/runs/M/edgefinalBenchSwitchEdgeLongDraft.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## CASE-14

**Холодная и повторная история · PARTIAL** · [№06](journal.md#j-06), [№07](journal.md#j-07), [№08](journal.md#j-08), [№09](journal.md#j-09), [№12](journal.md#j-12), [№21](journal.md#j-21)

- **Ожидание.** Сократить ожидание открытия и исключить повторное чтение тел на прогретом кеше.
- **Связь в H89.** 06–09, 12, 21
- **До работ H89.** При первом чтении Windows повторялись запросы метаданных и преобразование дескрипторов. Итог H89 — PASS OFFLINE.
- **После.** Проверены первая и повторная выборки 2 000 записей, переход к отдалённой странице и доступ после смены версии или прав. Устойчивость ускорения оценивается отдельно в [разборе измерений](report.md).
- **Проверки.** [timings.md](timings.md) · [quiet.md](quiet.md) · [finalSSDstorage](evidence/runs/S/finalSSDstorage.txt)

## CASE-15

**Выделение тайм-аута · PASS OFFLINE** · [№23](journal.md#j-23)

- **Ожидание.** Выделить число и отпустить мышь за границей окна.
- **Связь в H89.** Проверка EVM 1
- **До работ H89.** Нужно было исключить закрытие редактора по окончании выделения. Итог H89 — PASS OFFLINE.
- **После.** Перетаскивание выделения за форму оставляет редактор открытым.
- **Проверки.** [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt)

## CASE-16

**Щелчок по фону и настройки Студии · PASS OFFLINE** · [№18](journal.md#j-18), [№22](journal.md#j-22), [№23](journal.md#j-23), [№24](journal.md#j-24)

- **Ожидание.** Оставить редактор открытым. Настройки хранения закрывать снаружи и после сохранения.
- **Связь в H89.** 22–24
- **До работ H89.** Настройки хранения после подтверждения оставались видимыми. Итог H89 — PASS OFFLINE.
- **После.** Редактор API сохраняет ввод при щелчке за формой. Проверены открытие обеих общих вкладок, наличие всех элементов под курсором и сохранение папки.
- **Проверки.** [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt)

## CASE-17

**Возврат к исходным настройкам · PASS OFFLINE** · [№22](journal.md#j-22), [№23](journal.md#j-23)

- **Ожидание.** Предупреждение убрать при 30 → 31 → 30, сохранить при другой правке.
- **Связь в H89.** Проверка EVM 2
- **До работ H89.** Требовалось проверить сравнение всей формы с исходным состоянием. Итог H89 — PASS OFFLINE.
- **После.** Возврат с 31 к 30 с убирает признак изменения. Несохранённые данные другого окна не теряются.
- **Проверки.** [finalNode](evidence/runs/M/finalNode.txt) · [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt)

## CASE-18

**Тайм-аут · PASS OFFLINE** · [№23](journal.md#j-23)

- **Ожидание.** Проверить 4, 5, 120, 121, ввод и сохранение.
- **Связь в H89.** Проверка EVM 3
- **До работ H89.** Ошибка поля была доступна преимущественно при сохранении. Итог H89 — PASS OFFLINE.
- **После.** Синтетическое приложение проверило 4/5/120/121 с, Enter, Tab и снятие фокуса.
- **Проверки.** [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt)

## CASE-19

**Предел диагностики · PASS OFFLINE** · [№23](journal.md#j-23)

- **Ожидание.** Проверить 199, 200, 4000, 4001.
- **Связь в H89.** Проверка EVM 3
- **До работ H89.** Риск смешения числа символов диагностики с размером обычного ответа. Итог H89 — PASS OFFLINE.
- **После.** Синтетическое приложение проверило 199/200/4000/4001 символ, Enter, Tab и снятие фокуса.
- **Проверки.** [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt)

## CASE-20

**Смена профиля · PASS OFFLINE** · [№14](journal.md#j-14)

- **Ожидание.** Сохранить только выбранный профиль, защитить несохранённые правки и отклонённый ключ.
- **Связь в H89.** 14, проверка EVM 4 и 6
- **До работ H89.** Риск повторного сохранения отклонённого ключа при смене шаблона и выходе. Итог H89 — PASS OFFLINE.
- **После.** Сверены сохранение, отмена и отказ CAS при переходе между профилями и отклонённый ключ.
- **Проверки.** [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## CASE-21

**Два окна EVM · PASS OFFLINE** · [№04](journal.md#j-04), [№14](journal.md#j-14)

- **Ожидание.** Удержать частные черновики и актуальное состояние модели.
- **Связь в H89.** 04, 14, проверка EVM 4
- **До работ H89.** Задержанные результаты проверок могут приходить в другом порядке. Итог H89 — PASS OFFLINE.
- **После.** Два окна получили один выбранный ID. В другом редакторе подтверждены собственные несохранённые значения и порядок версий.
- **Проверки.** [edgefinalBenchChoiceChrome](evidence/runs/M/edgefinalBenchChoiceChrome.txt) · [edgefinalBenchChoiceEdge](evidence/runs/M/edgefinalBenchChoiceEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt)

## CASE-22

**Восстановление профиля · PASS OFFLINE** · [№14](journal.md#j-14), [№15](journal.md#j-15)

- **Ожидание.** Открывать каталог до первого посещения EVM, восстанавливать явный выбор.
- **Связь в H89.** 14, 15
- **До работ H89.** Ключ браузера содержал меняющийся идентификатор сеанса. Итог H89 — PASS OFFLINE.
- **После.** Проверены открытие с сохранённым профилем, восстановление после перезапуска, отзыв и удалённый профиль.
- **Проверки.** [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## CASE-23

**Видимость моделей · PASS OFFLINE** · [№03](journal.md#j-03), [№14](journal.md#j-14), [№19](journal.md#j-19)

- **Ожидание.** Проверить чат, Blueprint, обзор и избранное во всех сочетаниях.
- **Связь в H89.** 03, 14
- **До работ H89.** Скрытие в списке могли принять за отзыв доступа. Итог H89 — PASS OFFLINE.
- **После.** Проверены 16 комбинаций избранного и трёх списков. Скрытие не отзывает права.
- **Проверки.** [finalvisibility](evidence/runs/M/finalvisibility.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt)

## CASE-24

**Отключение модели · PASS OFFLINE** · [№03](journal.md#j-03)

- **Ожидание.** Различать скрытие, отключение и повторное включение.
- **Связь в H89.** 03, проверка EVM 5
- **До работ H89.** Сохранённая модель может исчезнуть из списка. Итог H89 — PASS OFFLINE.
- **После.** Проверены отключение, отказ до провайдера и повторное включение без удаления переписки.
- **Проверки.** [finalSSDapp](evidence/runs/S/finalSSDapp.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt) · [finalSSDclient](evidence/runs/S/finalSSDclient.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## CASE-25

**Индикаторы API · PASS OFFLINE** · [№04](journal.md#j-04), [№32](journal.md#j-32)

- **Ожидание.** Проверить единую индикацию и возраст результата.
- **Связь в H89.** 04
- **До работ H89.** У карточки, выбора и избранного разные моменты обновления. В чате отсутствовала часть сведений Cloud.ru. Итог H89 — PASS OFFLINE.
- **После.** Новый ответ и диагностика обновляют идентичную отметку. Подтверждены 0/20/27 суток, последняя секунда и ровно 30 суток, новый успех до и после границы.
- **Проверки.** [finalweb56](evidence/runs/M/finalweb56.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt) · [finalSSDclient](evidence/runs/S/finalSSDclient.txt) · [finalSSDrecovery](evidence/runs/S/finalSSDrecovery.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## CASE-26

**Параметры GigaChat 4 · PASS OFFLINE** · [№05](journal.md#j-05)

- **Ожидание.** Показать подтверждённое число с источником либо отсутствие данных.
- **Связь в H89.** 05
- **До работ H89.** Ранее у отсутствующего значения оставалась единица «млрд». Итог H89 — PASS OFFLINE.
- **После.** Без подтверждённого источника число параметров остаётся неизвестным. Проверен отдельный пользовательский ввод.
- **Проверки.** [finalvisibility](evidence/runs/M/finalvisibility.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt)

## CASE-27

**Отключение Client · PASS OFFLINE** · [№29](journal.md#j-29), [№32](journal.md#j-32)

- **Ожидание.** После явного отключения сохранять профиль, исключить самозапуск.
- **Связь в H89.** 29, проверка локальных моделей
- **До работ H89.** Проверить границы доверия, отмену и повторное подключение. Итог H89 — PASS OFFLINE.
- **После.** Подтверждён отказ при отзыве доверия, смене экземпляра и занятости, проверялся запуск обоих компонентов с временным Client.
- **Проверки.** [finalSSDclient](evidence/runs/S/finalSSDclient.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [finalSSDlauncherReady](evidence/runs/S/finalSSDlauncherReady.txt)

## CASE-28

**Обновление локального каталога · PASS OFFLINE** · [№14](journal.md#j-14), [№19](journal.md#j-19), [№29](journal.md#j-29)

- **Ожидание.** Согласовать разные порядки запуска и доступность внешних API.
- **Связь в H89.** 14, 29
- **До работ H89.** Лишние чтения Client замедляли выбор внешней модели. Итог H89 — PASS OFFLINE.
- **После.** Проверены ротация экземпляра, частично доступный каталог и работа без необязательной CAPACITY.
- **Проверки.** [finalSSDclient](evidence/runs/S/finalSSDclient.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [finalSSDlauncherReady](evidence/runs/S/finalSSDlauncherReady.txt)

## CASE-29

**Подсказка о Qwen · PASS OFFLINE** · [№29](journal.md#j-29)

- **Ожидание.** Согласовать статус выполняемого запроса и доступность для следующего.
- **Связь в H89.** 29
- **До работ H89.** Условие каталога облачного аккаунта срабатывало для локальной модели. Итог H89 — PASS OFFLINE.
- **После.** Проверен текст о действующем локальном ответе Qwen при поступлении данных и после перезапуска.
- **Проверки.** [virtualfinalFlowLongDraftChrome](evidence/runs/M/virtualfinalFlowLongDraftChrome.txt) · [virtualfinalFlowLongDraftEdge](evidence/runs/M/virtualfinalFlowLongDraftEdge.txt) · [finalSSDclient](evidence/runs/S/finalSSDclient.txt)

## CASE-30

**CPU, CUDA и слоты · PASS OFFLINE** · [№18](journal.md#j-18), [№19](journal.md#j-19), [№29](journal.md#j-29), [№32](journal.md#j-32)

- **Ожидание.** Показать подтверждённые характеристики конкретного экземпляра.
- **Связь в H89.** 18, 19, 29 и проверка локальных моделей
- **До работ H89.** Риск неверной привязки при общем названии модели. Итог H89 — PASS OFFLINE.
- **После.** Для двух разных целей CUDA и CPU подтверждены независимые даты и корректное отсутствие неизвестной телеметрии.
- **Проверки.** [finalSSDclient](evidence/runs/S/finalSSDclient.txt) · [finalweb56](evidence/runs/M/finalweb56.txt)

## CASE-31

**Общая история при смене маршрута · PASS OFFLINE** · [№13](journal.md#j-13), [№15](journal.md#j-15), [№16](journal.md#j-16), [№28](journal.md#j-28), [№29](journal.md#j-29), [№32](journal.md#j-32)

- **Ожидание.** В одном чате API → локальная модель → API, с восстановлением и сверкой расхода.
- **Связь в H89.** 13, 15, 16, 28, 29
- **До работ H89.** Длинный предыдущий ответ прежде блокировал короткий вопрос. Итог H89 — PASS OFFLINE.
- **После.** Проверены маршрут API → локальная модель → API, шесть уникальных RAW, повторное открытие и правильный контекст после 3 803 байт и вопроса из 12 байт.
- **Проверки.** [virtualfinalFlowLongDraftChrome](evidence/runs/M/virtualfinalFlowLongDraftChrome.txt) · [virtualfinalFlowLongDraftEdge](evidence/runs/M/virtualfinalFlowLongDraftEdge.txt) · [finalSSDcontext](evidence/runs/S/finalSSDcontext.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [edgefinalBenchSwitchChromeLongDraft](evidence/runs/M/edgefinalBenchSwitchChromeLongDraft.txt) · [edgefinalBenchSwitchEdgeLongDraft](evidence/runs/M/edgefinalBenchSwitchEdgeLongDraft.txt) · [finalweb56](evidence/runs/M/finalweb56.txt)

