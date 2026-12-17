# Матрица 01–31 · Студия Нейрополис

ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001 · 17.12.2026

Критерии сгруппированы по номерам Сильвера в БЛОКЕ 1. Вторая колонка после названия показывает связь с №06.1, где номера отличаются. Приведены только авторские результаты. PASS OFFLINE относится к описанному сценарию на временных данных. Независимую и пользовательскую приёмку ведут WEB_56 и Сильвер.

В итоговой версии эти проверки дали **29 PASS OFFLINE и 2 PARTIAL**. Первичные отказы и ограничения сохранены в [журнале повторов](retests.md).

| № | Сценарий | Журнал №06.1 | Результат |
|---|---|---|---|
| 01 | [Поиск по истории](#case-01) | 12, 21, 25 | PASS OFFLINE |
| 02 | [Копирование кода](#case-02) | 12, 25 | PASS OFFLINE |
| 03 | [Прокрутка и «К последнему»](#case-03) | 12, 20, 21, 27 | PASS OFFLINE |
| 04 | [Задержки отправки и потока](#case-04) | 01, 02, 28 | PARTIAL |
| 05 | [Освобождение поля ввода](#case-05) | 01, 16 | PASS OFFLINE |
| 06 | [Чтение во время ответа](#case-06) | 12, 20, 27, 28 | PASS OFFLINE |
| 07 | [Переходы во время генерации](#case-07) | 12, 16, 18, 29 | PASS OFFLINE |
| 08 | [Два F5, подгрузка и обрыв статуса](#case-08) | 06–11, 16 | PASS OFFLINE |
| 09 | [Остановка](#case-09) | 10, 11, 28 | PASS OFFLINE |
| 10 | [Смена модели](#case-10) | 14, 15, 29 | PARTIAL |
| 11 | [Лимиты и контекст](#case-11) | 13, 17, 26, 28 | PASS OFFLINE |
| 12 | [Расход](#case-12) | 01, 02, 13, 17 | PASS OFFLINE |
| 13 | [HTTP 429](#case-13) | 02, 13, 28 | PASS OFFLINE |
| 14 | [Холодная и повторная история](#case-14) | 06–09, 12, 21 | PASS OFFLINE |
| 15 | [Выделение тайм-аута](#case-15) | Проверка EVM 1 | PASS OFFLINE |
| 16 | [Щелчок по фону и настройки Студии](#case-16) | 22–24 | PASS OFFLINE |
| 17 | [Возврат к исходным настройкам](#case-17) | Проверка EVM 2 | PASS OFFLINE |
| 18 | [Тайм-аут](#case-18) | Проверка EVM 3 | PASS OFFLINE |
| 19 | [Предел диагностики](#case-19) | Проверка EVM 3 | PASS OFFLINE |
| 20 | [Смена профиля](#case-20) | 14, проверка EVM 4 и 6 | PASS OFFLINE |
| 21 | [Два окна EVM](#case-21) | 04, 14, проверка EVM 4 | PASS OFFLINE |
| 22 | [Восстановление профиля](#case-22) | 14, 15 | PASS OFFLINE |
| 23 | [Видимость моделей](#case-23) | 03, 14 | PASS OFFLINE |
| 24 | [Отключение модели](#case-24) | 03, проверка EVM 5 | PASS OFFLINE |
| 25 | [Индикаторы API](#case-25) | 04 | PASS OFFLINE |
| 26 | [Параметры GigaChat 4](#case-26) | 05 | PASS OFFLINE |
| 27 | [Отключение Client](#case-27) | 29, проверка локальных моделей | PASS OFFLINE |
| 28 | [Обновление локального каталога](#case-28) | 14, 29 | PASS OFFLINE |
| 29 | [Подсказка о Qwen](#case-29) | 29 | PASS OFFLINE |
| 30 | [CPU, CUDA и слоты](#case-30) | 18, 19, 29 и проверка локальных моделей | PASS OFFLINE |
| 31 | [Общая история при смене маршрута](#case-31) | 13, 15, 16, 28, 29 | PASS OFFLINE |

Пункты 30 и 31 — номера списка владельца. В прочитанной редакции №06.1 отдельных заголовков 30 и 31 не обнаружено. Они сопоставлены с замечаниями к подключению и подтверждёнными эпизодами №29. В частных проверках цифры после названия модели обозначают вариант API.

## CASE-01

**Поиск по истории · PASS OFFLINE**

- **Ожидание.** Показывать каждое совпадение и удерживать строку при изменении ширины.
- **Исходная проверка.** Счётчик показывал номер записи, после очистки оставалось значение.
- **Причина и решение.** Поиск проходит страницы, хранит позицию и порядковый номер совпадения. Привязка по ID и символу восстанавливает строку.
- **Файлы и проверенные зависимости** — ui.py.
- **Результат.** Три вхождения «математическая модель», два в одной записи. Переход на второе, пустое поле, ширины 851 → 850 → 851, коэффициенты 1, 1,25 и 1,5.
- **Границы.** Масштаб имитировался параметрами экрана.
- **Тест и свидетельства** — [edgeverifiedBenchViewChromeA](evidence/runs/M/edgeverifiedBenchViewChromeA.txt) · [edgeverifiedBenchViewEdgeA](evidence/runs/M/edgeverifiedBenchViewEdgeA.txt).

## CASE-02

**Копирование кода · PASS OFFLINE**

- **Ожидание.** Копия включает начало, конец, отступы, пустые строки и Unicode за экраном.
- **Исходная проверка.** Для длинной карточки требовалось отделить видимый текст от исходной строки.
- **Причина и решение.** Проверена передача всей строки из записи сообщения в clipboard.writeText. Исходный код из примера не исполнялся.
- **Файлы и проверенные зависимости** — ui.py, сценарий accept.cjs.
- **Результат.** Сравнение всей строки на входе в API копирования. 34 181 единица UTF-16, 2 696 строк.
- **Границы.** Windows может преобразовать LF в CRLF. Побайтовое равенство после вставки во все внешние приложения не утверждается.
- **Тест и свидетельства** — [edgeverifiedBenchViewChromeA](evidence/runs/M/edgeverifiedBenchViewChromeA.txt) · [edgeverifiedBenchViewEdgeA](evidence/runs/M/edgeverifiedBenchViewEdgeA.txt).

## CASE-03

**Прокрутка и «К последнему» · PASS OFFLINE**

- **Ожидание.** Сохранять даже малый ручной отход от конца, возвращаться вниз только явно.
- **Исходная проверка.** Срабатывал порог 32 px. В гонке с ResizeObserver вместо позиции 1240 открывалась 1993.
- **Причина и решение.** Убрана зона притяжения. Перед перерисовкой сравниваются фактическая и последняя установленная позиции. Кнопка закреплена над вводом.
- **Файлы и проверенные зависимости** — ui.py.
- **Результат.** Переход с одним запросом страницы. Проверены 1, 12, 32, 33, 85 пикселей, два шага колеса, текст и фон, 6 и 2 000 сообщений, разные подписи моделей.
- **Границы.** Перетаскивание воспроизведено изменением положения ползунка в браузере.
- **Тест и свидетельства** — [edgeverifiedBenchThumbChromeTest](evidence/runs/M/edgeverifiedBenchThumbChromeTest.txt) · [edgeverifiedBenchThumbEdgeTest](evidence/runs/M/edgeverifiedBenchThumbEdgeTest.txt) · [edgedeliverBenchSingleChromeB](evidence/runs/M/edgedeliverBenchSingleChromeB.txt) · [edgeverifiedBenchMixedEdgeA](evidence/runs/M/edgeverifiedBenchMixedEdgeA.txt) · [edgedeliverBenchAnchorChromeB](evidence/runs/M/edgedeliverBenchAnchorChromeB.txt) · [edgedeliverBenchAnchorEdgeB](evidence/runs/M/edgedeliverBenchAnchorEdgeB.txt).

## CASE-04

**Задержки отправки и потока · PARTIAL**

- **Ожидание.** Ускорить первое отображение и весь ответ. Разделить задержку интерфейса и поставщика.
- **Исходная проверка.** Замеры H87 показывали регрессию первого текста на HDD. Промежуточный писатель запрашивал лишнюю память.
- **Причина и решение.** Уменьшена работа при открытии и записи черновика, сокращён JSON интерфейса. Текст ответа и кадры SSE ограничены раздельно.
- **Файлы и проверенные зависимости** — ui.py, server.py, chat_recovery_writer.py, cloudru_transport.py, gigachat_runtime.py.
- **Результат.** В обеих сериях Chrome Pro на HDD выросла медиана ожидания первого текста. В основной серии 1 713 → 1 879 мс, в обратном порядке 1 704 → 1 825 мс. На SSD основной замер показал 1 008 → 968 мс. Время видимого ответа, записи, готовности и размеры всех восьми запросов каждой пары сверены.
- **Границы.** Скорость зависит от маршрута и нагрузки. Единого ускорения во всех сериях нет. Время внешнего API не измерялось.
- **Тест и свидетельства** — [edgeverifiedBenchC1ChromeCheck](evidence/runs/M/edgeverifiedBenchC1ChromeCheck.txt) · [edgeverifiedBenchC2EdgeCheck](evidence/runs/M/edgeverifiedBenchC2EdgeCheck.txt) · [virtualFlowVerifiedEdge](evidence/runs/M/virtualFlowVerifiedEdge.txt) · [edgeverifiedBenchProChromeSoloB](evidence/runs/NVMe/edgeverifiedBenchProChromeSoloB.txt) · [edgeverifiedBenchProChromeSoloB](evidence/runs/M/edgeverifiedBenchProChromeSoloB.txt) · [edgeverifiedBenchProChromeSoloOrderC](evidence/runs/M/edgeverifiedBenchProChromeSoloOrderC.txt).

## CASE-05

**Освобождение поля ввода · PASS OFFLINE**

- **Ожидание.** Убирать отправленный текст при появлении эха, не терять следующий ввод при отказе.
- **Исходная проверка.** Отправляемое сообщение оставалось в поле до квитанции. Старые тесты требовали блокировки.
- **Причина и решение.** После сохранения неизменяемой пары «ключ и текст» поле освобождается. При явном отказе исходная реплика восстанавливается отдельно от нового черновика.
- **Файлы и проверенные зависимости** — ui.py, тесты H82–H84 и драйвер сети.
- **Результат.** Проверены 510 000 символов, новый ввод, локальный отказ, явное восстановление, один POST.
- **Границы.** При исчерпании хранилища браузера нельзя гарантировать перенос несохранённых данных через F5.
- **Тест и свидетельства** — [verifiedNode](evidence/runs/M/verifiedNode.txt) · [virtualVerifiedChrome](evidence/runs/M/virtualVerifiedChrome.txt) · [virtualVerifiedEdge](evidence/runs/M/virtualVerifiedEdge.txt).

## CASE-06

**Чтение во время ответа · PASS OFFLINE**

- **Ожидание.** Поступление фрагмента и изменение блока рассуждений сохраняют место чтения.
- **Исходная проверка.** Прежняя привязка могла ошибочно считать чтение режимом следования за концом.
- **Причина и решение.** Учитываются ID, смещение и строка. Проверен отдельный блок публичных событий рассуждения Client.
- **Файлы и проверенные зависимости** — ui.py.
- **Результат.** Удержано смещение при обновлении ленты. Прошли сворачивание, раскрытие и продолжение ответа.
- **Границы.** Закрытые рассуждения API не извлекаются.
- **Тест и свидетельства** — [virtualFlowVerifiedChrome](evidence/runs/M/virtualFlowVerifiedChrome.txt) · [virtualFlowVerifiedEdge](evidence/runs/M/virtualFlowVerifiedEdge.txt).

## CASE-07

**Переходы во время генерации · PASS OFFLINE**

- **Ожидание.** Сохранять запуск в исходном диалоге и возвращать его историю.
- **Исходная проверка.** Смена диалога конкурировала с ответом на запрос модели и обновлением истории.
- **Причина и решение.** Список и история проверяются по идентификаторам и версии выбора. Модель и история загружаются параллельно с проверкой актуальности.
- **Файлы и проверенные зависимости** — ui.py, ordinary_provider.py.
- **Результат.** Проверен пустой сосед, возврат к фрагменту Qwen и неизменная принадлежность результата.
- **Границы.** Проверка на двух синтетических диалогах с одним серверным владельцем.
- **Тест и свидетельства** — [virtualFlowVerifiedChrome](evidence/runs/M/virtualFlowVerifiedChrome.txt) · [virtualFlowVerifiedEdge](evidence/runs/M/virtualFlowVerifiedEdge.txt).

## CASE-08

**Два F5, подгрузка и обрыв статуса · PASS OFFLINE**

- **Ожидание.** После двух обновлений сохранить черновик, заголовок, историю и единственность отправки.
- **Исходная проверка.** H87, Edge W04 — тайм-аут подготовки. При одновременных прогонах повторился на двух дополнительных сценариях.
- **Причина и решение.** Неизменяемый ожидающий запрос отделён от ввода. Проверены сверка по ключу, отсутствие второго POST, 503 и отказ до заголовков. При завершении в другом окне принятый вопрос остаётся на экране до загрузки записанной пары. Обработан обрыв при получении полномочий чата.
- **Файлы и проверенные зависимости** — ui.py, server.py, test_web_alarm_chat_recovery_browser.cjs, test_web_alarm_ultra_chat_ui.js, test_web_alarm_chat_recovery.py.
- **Результат.** Итоговые номера T01–T10 дали 10/10 Chrome и 10/10 Edge, в обоих окнах подтверждены единственные вопрос и ответ. В каждом опыте после всех проверок было 226 уникальных сообщений. У нового ввода сохранены содержимое и ключ черновика.
- **Границы.** На этапе подготовки были тайм-ауты при большой фоновой нагрузке. Причина всех прежних обрывов не доказана. Edge T08 промежуточной серии зафиксирован как отказ состояния окна. См. retests.md.
- **Тест и свидетельства** — [virtualFlowVerifiedChrome](evidence/runs/M/virtualFlowVerifiedChrome.txt) · [virtualFlowVerifiedEdge](evidence/runs/M/virtualFlowVerifiedEdge.txt) · [edgeverifiedBenchLookupChromeCheck](evidence/runs/M/edgeverifiedBenchLookupChromeCheck.txt) · [edgeverifiedBenchLookupEdgeCheck](evidence/runs/M/edgeverifiedBenchLookupEdgeCheck.txt) · [edgeverifiedBenchC2ChromeCheck](evidence/runs/M/edgeverifiedBenchC2ChromeCheck.txt) · [edgeverifiedBenchC1EdgeCheck](evidence/runs/M/edgeverifiedBenchC1EdgeCheck.txt) · [virtualReopenVerifiedChrome](evidence/runs/M/virtualReopenVerifiedChrome.txt) · [virtualReopenVerifiedEdge](evidence/runs/M/virtualReopenVerifiedEdge.txt) · [edgeverifiedBenchNetworkChromeT01](evidence/runs/M/edgeverifiedBenchNetworkChromeT01.txt) · [edgeverifiedBenchNetworkEdgeT01](evidence/runs/M/edgeverifiedBenchNetworkEdgeT01.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt) · [verifiedDisconnect](evidence/runs/M/verifiedDisconnect.txt) · [verifiedQuietRecovery](evidence/runs/M/verifiedQuietRecovery.txt).

## CASE-09

**Остановка · PASS OFFLINE**

- **Ожидание.** После Stop показать частичный ответ и позволить его скопировать и прочитать после F5.
- **Исходная проверка.** Нужно было исключить превращение незаконченного текста в готовую пару.
- **Причина и решение.** Проверены сохранение подтверждённого префикса, отмена и повторное чтение с прежним ключом.
- **Файлы и проверенные зависимости** — chat_recovery_writer.py, turn_service.py, ui.py.
- **Результат.** Копия незавершённого текста сверена целиком. При неопределённом исходе повтор только по явной команде.
- **Границы.** Stop не гарантирует отмену уже начатой операции на стороне внешнего API.
- **Тест и свидетельства** — [edgeverifiedBenchStopChromeJ1](evidence/runs/M/edgeverifiedBenchStopChromeJ1.txt) · [edgeverifiedBenchStopEdgeJ1](evidence/runs/M/edgeverifiedBenchStopEdgeJ1.txt) · [verifiedQuietRecovery](evidence/runs/M/verifiedQuietRecovery.txt).

## CASE-10

**Смена модели · PARTIAL**

- **Ожидание.** Переключать профиль и модель без потери черновика и переназначения начатого запроса.
- **Исходная проверка.** При выборе внешней модели выполнялось лишнее обновление Client. Меню ждало весь каталог.
- **Причина и решение.** Сначала показывается известный список, проверка перед отправкой сохранена. Повторный запрос состояния Client исключён для смены внешней модели.
- **Файлы и проверенные зависимости** — ordinary_provider.py, ui.py.
- **Результат.** Подтверждена исходная привязка текущей генерации и сохранность истории. Медиана переключения в Chrome с опросом состояния на HDD за 9 выборов 164 → 169 мс, p95 318 → 482 мс. На SSD за 3 выбора медиана 168 → 163 мс.
- **Границы.** Быстродействие зависит от диска и подключения. Отдельно указано время опроса браузера.
- **Тест и свидетельства** — [edgeverifiedBenchSwitchChromeCheck](evidence/runs/M/edgeverifiedBenchSwitchChromeCheck.txt) · [edgeverifiedBenchSwitchEdgeCheck](evidence/runs/M/edgeverifiedBenchSwitchEdgeCheck.txt) · [virtualFlowVerifiedChrome](evidence/runs/M/virtualFlowVerifiedChrome.txt) · [sealedWindowsManaged](evidence/runs/M/sealedWindowsManaged.txt) · [edgeverifiedBenchSwitchChromeMeasure](evidence/runs/NVMe/edgeverifiedBenchSwitchChromeMeasure.txt) · [edgeverifiedBenchSwitchChromeOrderA](evidence/runs/M/edgeverifiedBenchSwitchChromeOrderA.txt) · [edgeverifiedBenchSwitchChromeOrderB](evidence/runs/M/edgeverifiedBenchSwitchChromeOrderB.txt).

## CASE-11

**Лимиты и контекст · PASS OFFLINE**

- **Ожидание.** Обеспечить выбор окна и целых пар, отделить токены от байтов и накопленного расхода.
- **Исходная проверка.** Воспроизведены 3 803/2 048, 4 817, 4 841, 4 815, 4 914 при пределе 4 096. Отдельно найдены 32 сообщения, 8 192 байта и смешение единиц.
- **Причина и решение.** Планировщик контекста общий для прогноза и подготовки запроса. Предельные случаи описаны в limits.md. Учитываются данные конкретной модели и резерв.
- **Файлы и проверенные зависимости** — chat_context_limits.py, ordinary_chat_bridge.py, ordinary_provider.py, ultra_chat.py, server.py, turn_service.py, standard_live.py, gigachat_runtime.py, context_storage.py, colibri_bridge_transport.py, colibri_turn.py, ui.py.
- **Результат.** На N−1, N и N+1 для 128 000, 200 000 и 1 000 000 проверены вход, резерв и отказ до отправки. Проверены 200 000 и 204 800 байт, 2 024 RAW, следующая отправка, контроль ID и SHA.
- **Границы.** Фактическая ёмкость аккаунта неизвестна. На обычном профиле прогноз оценочный, длину выданного ответа определяет поставщик.
- **Тест и свидетельства** — [sealedFirst](evidence/runs/M/sealedFirst.txt) · [deliverContext](evidence/runs/M/deliverContext.txt) · [virtualVerifiedChrome](evidence/runs/M/virtualVerifiedChrome.txt) · [virtualVerifiedEdge](evidence/runs/M/virtualVerifiedEdge.txt) · [timedSealedDialogs](evidence/runs/SSD/timedSealedDialogs.txt) · [deliverConsent](evidence/runs/M/deliverConsent.txt).

## CASE-12

**Расход · PASS OFFLINE**

- **Ожидание.** Повторное обновление сохраняет одно начисление. Отделить неизвестный расход и кеш.
- **Исходная проверка.** В проекции действовало отсечение после 512 записей. Малый предел чтения индекса расходился с писателем.
- **Причина и решение.** Общий индекс RUN согласован с форматом хранения. Обновление читает сохранённые попытки, на экране разделены последнее сообщение и чат.
- **Файлы и проверенные зависимости** — ultra_chat.py, ui.py.
- **Результат.** Два обновления дали три попытки и 21 синтетический токен. Проверены вложенное рассуждение, кеш и неизвестный расход.
- **Границы.** Не все провайдеры сообщают все поля.
- **Тест и свидетельства** — [sealedWindowsManaged](evidence/runs/M/sealedWindowsManaged.txt) · [virtualFlowVerifiedChrome](evidence/runs/M/virtualFlowVerifiedChrome.txt) · [virtualFlowVerifiedEdge](evidence/runs/M/virtualFlowVerifiedEdge.txt) · [sealedSelections](evidence/runs/M/sealedSelections.txt) · [verifiedS2](evidence/runs/M/verifiedS2.txt).

## CASE-13

**HTTP 429 · PASS OFFLINE**

- **Ожидание.** Сохранить объяснение у исходного вопроса после F5.
- **Исходная проверка.** Локальный запрет до вызова мог выглядеть как ответ внешней службы.
- **Причина и решение.** Разделены подсказка о вместимости, локальный отказ и сохранённый код провайдера.
- **Файлы и проверенные зависимости** — ui.py, ultra_chat.py, ordinary_provider.py.
- **Результат.** Один отказ виден на прежней строке после F5 и смены модели. Повторного платного вызова нет.
- **Границы.** Проверено через имитатор.
- **Тест и свидетельства** — [edgeverifiedBenchSwitchChromeCheck](evidence/runs/M/edgeverifiedBenchSwitchChromeCheck.txt) · [edgeverifiedBenchSwitchEdgeCheck](evidence/runs/M/edgeverifiedBenchSwitchEdgeCheck.txt) · [virtualVerifiedChrome](evidence/runs/M/virtualVerifiedChrome.txt) · [virtualVerifiedEdge](evidence/runs/M/virtualVerifiedEdge.txt) · [sealedQuiet](evidence/runs/M/sealedQuiet.txt).

## CASE-14

**Холодная и повторная история · PASS OFFLINE**

- **Ожидание.** Сократить ожидание открытия и исключить повторное чтение тел на прогретом кеше.
- **Исходная проверка.** При первом чтении Windows повторялись запросы метаданных и преобразование дескрипторов.
- **Причина и решение.** Чтение небольшого файла непосредственно через проверенный дескриптор Windows с проверкой типа, пути, длины и роста. Пакеты чтения распределены между ограниченным числом работников. В конце выявлен и устранён повторный запрос полного списка сразу после чтения панели, при котором исчезала отметка о привязке проектов. Отдельно проверены архивные данные, новое и неполное представления списка.
- **Файлы и проверенные зависимости** — context_storage.py, ultra_chat.py, ui.py.
- **Результат.** На HDD в Chrome медиана времени до видимого конца истории из 2 000 записей сократилась с 8,17 до 7,85 с. F5 сократился с 287 до 214 мс. В браузерах на обеих системах хранения устранён второй обход списка. Серверный опыт показал по 2 000 первичных чтений и ни одного чтения тела в 100 повторах и 40 перелистываниях.
- **Границы.** Проверялся новый процесс без принудительной очистки кеша Windows. На SSD по одному браузерному измерению каждого режима. Отдельно измеренный прогретый HTTP без браузера остался немного медленнее. Стабильная длительность каждого открытия не гарантирована.
- **Тест и свидетельства** — [releaseAccess](evidence/runs/M/releaseAccess.txt) · [sealedD10](evidence/runs/M/sealedD10.txt) · [sealedHistory](evidence/runs/SSD/sealedHistory.txt) · [pairedHistory](evidence/runs/M/pairedHistory.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt) · [deliverUI](evidence/runs/M/deliverUI.txt) · [edgeverifiedBenchOpenChromeTrace1](evidence/runs/M/edgeverifiedBenchOpenChromeTrace1.txt) · [edgebaseBenchOpenChromeTrace1](evidence/runs/M/edgebaseBenchOpenChromeTrace1.txt) · [edgeverifiedBenchOpenEdgeB](evidence/runs/M/edgeverifiedBenchOpenEdgeB.txt) · [edgeverifiedBenchOpenChromeB](evidence/runs/NVMe/edgeverifiedBenchOpenChromeB.txt) · [edgeverifiedBenchOpenEdgeB](evidence/runs/NVMe/edgeverifiedBenchOpenEdgeB.txt).

## CASE-15

**Выделение тайм-аута · PASS OFFLINE**

- **Ожидание.** Выделить число и отпустить мышь за границей окна.
- **Исходная проверка.** Нужно было исключить закрытие редактора по окончании выделения.
- **Причина и решение.** Изолирована обработка фона редактора. Проверено исходное поле, сохранена явная команда закрытия.
- **Файлы и проверенные зависимости** — ui.py.
- **Результат.** Обе проверки drag outside прошли с событиями мыши.
- **Границы.** Тест на временных профилях.
- **Тест и свидетельства** — [virtualVerifiedChrome](evidence/runs/M/virtualVerifiedChrome.txt) · [virtualVerifiedEdge](evidence/runs/M/virtualVerifiedEdge.txt).

## CASE-16

**Щелчок по фону и настройки Студии · PASS OFFLINE**

- **Ожидание.** Оставить редактор открытым. Настройки хранения закрывать снаружи и после сохранения.
- **Исходная проверка.** Настройки хранения после подтверждения оставались видимыми.
- **Причина и решение.** Вынесена отдельная панель хранения. Добавлены обработчики внешнего щелчка и подтверждённого сохранения. Системное сообщение поднято над меню.
- **Файлы и проверенные зависимости** — ui.py, chat_sidebar.py.
- **Результат.** Щелчок по фону API оставляет форму открытой. Адрес хранения сохраняется. На ширинах 1249, 1250 и 1540 перекрытий не обнаружено.
- **Границы.** Использованы синтетические пути и событие. Реальные процессы не завершались.
- **Тест и свидетельства** — [virtualVerifiedChrome](evidence/runs/M/virtualVerifiedChrome.txt) · [virtualVerifiedEdge](evidence/runs/M/virtualVerifiedEdge.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt) · [releaseAccess](evidence/runs/M/releaseAccess.txt) · [edgeverifiedBenchViewChromeA](evidence/runs/M/edgeverifiedBenchViewChromeA.txt) · [sealedOriginCalls](evidence/runs/M/sealedOriginCalls.txt).

## CASE-17

**Возврат к исходным настройкам · PASS OFFLINE**

- **Ожидание.** Предупреждение убрать при 30 → 31 → 30, сохранить при другой правке.
- **Исходная проверка.** Требовалось проверить сравнение всей формы с исходным состоянием.
- **Причина и решение.** Повторно использовано сравнение полей и строк редактора. Добавлена отдельная регрессия для независимого изменения названия.
- **Файлы и проверенные зависимости** — ui.py, test_web_alarm_evm_ui.js.
- **Результат.** Оба варианта dirty state проверены без записи в хранилище.
- **Границы.** Проверка браузерной логики.
- **Тест и свидетельства** — [verifiedNode](evidence/runs/M/verifiedNode.txt).

## CASE-18

**Тайм-аут · PASS OFFLINE**

- **Ожидание.** Проверить 4, 5, 120, 121, ввод и сохранение.
- **Исходная проверка.** Ошибка поля была доступна преимущественно при сохранении.
- **Причина и решение.** Проверка на Enter и потере фокуса, отметка aria-invalid и конкретный диапазон. Сохраняется введённое число. Серверный диапазон не изменён.
- **Файлы и проверенные зависимости** — ui.py, model_cards.py.
- **Результат.** Границы 5–120 подтверждены, выход за границы показывает ошибку без потери ввода.
- **Границы.** Сохранение проверено отдельно от взаимодействия с полем.
- **Тест и свидетельства** — [virtualVerifiedChrome](evidence/runs/M/virtualVerifiedChrome.txt) · [virtualVerifiedEdge](evidence/runs/M/virtualVerifiedEdge.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt) · [sealedWindowsExternal](evidence/runs/M/sealedWindowsExternal.txt).

## CASE-19

**Предел диагностики · PASS OFFLINE**

- **Ожидание.** Проверить 199, 200, 4000, 4001.
- **Исходная проверка.** Риск смешения числа символов диагностики с размером обычного ответа.
- **Причина и решение.** Проверка отдельного поля с диапазоном 200–4 000 символов. Сохранены имеющиеся серверные проверки.
- **Файлы и проверенные зависимости** — ui.py, model_cards.py.
- **Результат.** Каждое из четырёх значений проверено с Enter, Tab и потерей фокуса.
- **Границы.** Ограничение относится к диагностике.
- **Тест и свидетельства** — [virtualVerifiedChrome](evidence/runs/M/virtualVerifiedChrome.txt) · [virtualVerifiedEdge](evidence/runs/M/virtualVerifiedEdge.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt) · [sealedWindowsExternal](evidence/runs/M/sealedWindowsExternal.txt).

## CASE-20

**Смена профиля · PASS OFFLINE**

- **Ожидание.** Сохранить только выбранный профиль, защитить несохранённые правки и отклонённый ключ.
- **Исходная проверка.** Риск повторного сохранения отклонённого ключа при смене шаблона и выходе.
- **Причина и решение.** Повторная проверка отклонённого значения перед записью. Изменение провайдера очищает поле. Проверяются решение остаться, запись, отказ записи и сброс.
- **Файлы и проверенные зависимости** — ui.py, test_web_alarm_evm_ui.js.
- **Результат.** Отказ каталога и смена шаблона не приводят к перезаписи рабочего ключа.
- **Границы.** Имитаторы защищённого хранилища и API.
- **Тест и свидетельства** — [verifiedNode](evidence/runs/M/verifiedNode.txt) · [sealedWindowsExternal](evidence/runs/M/sealedWindowsExternal.txt).

## CASE-21

**Два окна EVM · PASS OFFLINE**

- **Ожидание.** Удержать частные черновики и актуальное состояние модели.
- **Исходная проверка.** Задержанные результаты проверок могут приходить в другом порядке.
- **Причина и решение.** Проверены ревизия, конфликт, сохранение исходной формы, отклонение устаревшего ответа и синхронизация выбора без передачи секрета.
- **Файлы и проверенные зависимости** — ui.py, model_cards.py, тесты H77–H80.
- **Результат.** Сценарии H77–H80 и отдельная проверка записи после смены окна.
- **Границы.** Два редактора проверены в синтетическом окружении. Для сетевого сценария использовались два настоящих окна.
- **Тест и свидетельства** — [verifiedNode](evidence/runs/M/verifiedNode.txt) · [sealedWindowsExternal](evidence/runs/M/sealedWindowsExternal.txt) · [sealedQuiet](evidence/runs/M/sealedQuiet.txt).

## CASE-22

**Восстановление профиля · PASS OFFLINE**

- **Ожидание.** Открывать каталог до первого посещения EVM, восстанавливать явный выбор.
- **Исходная проверка.** Ключ браузера содержал меняющийся идентификатор сеанса.
- **Причина и решение.** Сохраняются только идентификаторы профиля и подключения в пределах источника и режима. На новом сеансе сервер снова проверяет доступ. Недоступный профиль не подменяется.
- **Файлы и проверенные зависимости** — ui.py.
- **Результат.** Проверены F5, смена ID сеанса, существующий и удалённый профиль.
- **Границы.** При другом адресе, порте или профиле браузера хранилище выбора отдельное.
- **Тест и свидетельства** — [verifiedNode](evidence/runs/M/verifiedNode.txt) · [virtualVerifiedChrome](evidence/runs/M/virtualVerifiedChrome.txt) · [virtualVerifiedEdge](evidence/runs/M/virtualVerifiedEdge.txt) · [sealedNative](evidence/runs/M/sealedNative.txt).

## CASE-23

**Видимость моделей · PASS OFFLINE**

- **Ожидание.** Проверить чат, Blueprint, обзор и избранное во всех сочетаниях.
- **Исходная проверка.** Скрытие в списке могли принять за отзыв доступа.
- **Причина и решение.** Проверены все маски видимости и включённость, данные перечитаны после создания нового сервиса.
- **Файлы и проверенные зависимости** — api_profiles.py, model_cards.py, ui.py.
- **Результат.** 16 из 16 сочетаний воспроизведены. Модель сохраняет собственный ID и включённость.
- **Границы.** Подтверждена проекция списка Blueprint. Исполнение схем не запускалось.
- **Тест и свидетельства** — [deliverMask](evidence/runs/M/deliverMask.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt).

## CASE-24

**Отключение модели · PASS OFFLINE**

- **Ожидание.** Различать скрытие, отключение и повторное включение.
- **Исходная проверка.** Сохранённая модель может исчезнуть из списка.
- **Причина и решение.** Сохранены контроль включения при отправке, объяснение скрытого выбора, отказ при изменении полномочий и привязка текущей попытки.
- **Файлы и проверенные зависимости** — ordinary_provider.py, ui.py.
- **Результат.** При отказе до вызова сохраняются сообщения, платного повтора нет. Повторное включение проверено отдельно.
- **Границы.** Требования авторизации сохраняются.
- **Тест и свидетельства** — [verifiedNode](evidence/runs/M/verifiedNode.txt) · [sealedSelections](evidence/runs/M/sealedSelections.txt) · [sealedWindowsExternal](evidence/runs/M/sealedWindowsExternal.txt) · [sealedQuiet](evidence/runs/M/sealedQuiet.txt).

## CASE-25

**Индикаторы API · PASS OFFLINE**

- **Ожидание.** Проверить единую индикацию и возраст результата.
- **Исходная проверка.** У карточки, выбора и избранного разные моменты обновления. В чате отсутствовала часть сведений Cloud.ru.
- **Причина и решение.** В список чата передан статус из той же карточки. Отдельно проверены каталог, доступ, диагностический и реальный по протоколу результат на имитаторе.
- **Файлы и проверенные зависимости** — ordinary_provider.py, model_cards.py, ui.py.
- **Результат.** Проверены интервалы 20, 27, 30 дней и предшествующие секунды, ошибки и смена настроек.
- **Границы.** Частное наблюдение владельца по старому профилю не воспроизводилось на его данных.
- **Тест и свидетельства** — [sealedD10](evidence/runs/M/sealedD10.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt) · [sealedWindowsExternal](evidence/runs/M/sealedWindowsExternal.txt) · [sealedQuiet](evidence/runs/M/sealedQuiet.txt).

## CASE-26

**Параметры GigaChat 4 · PASS OFFLINE**

- **Ожидание.** Показать подтверждённое число с источником либо отсутствие данных.
- **Исходная проверка.** Ранее у отсутствующего значения оставалась единица «млрд».
- **Причина и решение.** При отсутствии числового поля выводится «Нет данных». Название модели не разбирается для вычисления числа. У введённого значения обозначается происхождение.
- **Файлы и проверенные зависимости** — ui.py, model_cards.py.
- **Результат.** На карточке без фактических данных осталось неизвестное значение. Вручную указанное число сохраняется отдельно.
- **Границы.** Данные реального каталога и личная карточка владельца не запрашивались.
- **Тест и свидетельства** — [deliverMask](evidence/runs/M/deliverMask.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt) · [sealedWindowsExternal](evidence/runs/M/sealedWindowsExternal.txt).

## CASE-27

**Отключение Client · PASS OFFLINE**

- **Ожидание.** После явного отключения сохранять профиль, исключить самозапуск.
- **Исходная проверка.** Проверить границы доверия, отмену и повторное подключение.
- **Причина и решение.** Повторно проверены сохранение пути, auto_connect после disconnect, отмена команд, повторное подключение и отзыв доверия перед отправкой.
- **Файлы и проверенные зависимости** — colibri_binding.py, ordinary_provider.py, ui.py.
- **Результат.** Работа только с временной привязкой. Отключение исключает выдачу прежних прав.
- **Границы.** Рабочий Client не останавливался.
- **Тест и свидетельства** — [sealedWindowsManaged](evidence/runs/M/sealedWindowsManaged.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt) · [sealedActivation](evidence/runs/M/sealedActivation.txt).

## CASE-28

**Обновление локального каталога · PASS OFFLINE**

- **Ожидание.** Согласовать разные порядки запуска и доступность внешних API.
- **Исходная проверка.** Лишние чтения Client замедляли выбор внешней модели.
- **Причина и решение.** Для выбора внешней модели пропущено ненужное обновление Client. Для локального каталога используется единый снимок. Фактический допуск перепроверяется.
- **Файлы и проверенные зависимости** — ordinary_provider.py, colibri_bridge_transport.py, ui.py.
- **Результат.** Проверены ротация экземпляра, частично доступный каталог и сохранение цели.
- **Границы.** Данные Manager получены через имитацию Client v1.
- **Тест и свидетельства** — [sealedWindowsManaged](evidence/runs/M/sealedWindowsManaged.txt) · [verifiedNode](evidence/runs/M/verifiedNode.txt) · [virtualFlowVerifiedEdge](evidence/runs/M/virtualFlowVerifiedEdge.txt).

## CASE-29

**Подсказка о Qwen · PASS OFFLINE**

- **Ожидание.** Согласовать статус выполняемого запроса и доступность для следующего.
- **Исходная проверка.** Условие каталога облачного аккаунта срабатывало для локальной модели.
- **Причина и решение.** Локальная ветка не проходит через подсказку аккаунта. Занятость и текущая генерация отображаются отдельно. В статусе пользователю показывается имя модели.
- **Файлы и проверенные зависимости** — ui.py, test_web_alarm_ultra_chat_ui.js.
- **Результат.** CPU/CUDA, состояния до, во время и после генерации. В снимке после двух F5 нет ложного требования смены модели.
- **Границы.** Синтетическая Qwen.
- **Тест и свидетельства** — [verifiedNode](evidence/runs/M/verifiedNode.txt) · [virtualFlowVerifiedChrome](evidence/runs/M/virtualFlowVerifiedChrome.txt) · [virtualFlowVerifiedEdge](evidence/runs/M/virtualFlowVerifiedEdge.txt).

## CASE-30

**CPU, CUDA и слоты · PASS OFFLINE**

- **Ожидание.** Показать подтверждённые характеристики конкретного экземпляра.
- **Исходная проверка.** Риск неверной привязки при общем названии модели.
- **Причина и решение.** Для раскрываемых карточек используются Manager, экземпляр, слот, режим и доступные метрики. Изменения цели и BUSY проверяются перед вызовом.
- **Файлы и проверенные зависимости** — ordinary_provider.py, ui.py, colibri_bridge_transport.py.
- **Результат.** Проверены общий заголовок двух целей и отсутствие выдуманной скорости при неизвестной телеметрии.
- **Границы.** Настоящие CPU, CUDA и измеритель скорости не запускались.
- **Тест и свидетельства** — [verifiedNode](evidence/runs/M/verifiedNode.txt) · [sealedWindowsManaged](evidence/runs/M/sealedWindowsManaged.txt) · [virtualFlowVerifiedChrome](evidence/runs/M/virtualFlowVerifiedChrome.txt).

## CASE-31

**Общая история при смене маршрута · PASS OFFLINE**

- **Ожидание.** В одном чате API → локальная модель → API, с восстановлением и сверкой расхода.
- **Исходная проверка.** Длинный предыдущий ответ прежде блокировал короткий вопрос.
- **Причина и решение.** Один жизненный цикл Turn и RAW сохраняет контекст и настройки. Повторная загрузка видит те же ID, исходный маршрут и счётчики.
- **Файлы и проверенные зависимости** — ordinary_provider.py, colibri_turn.py, turn_service.py, ui.py.
- **Результат.** Ответ Qwen 3 803 байта, вопрос 12 байт. Шесть уникальных RAW, два облачных и один локальный вызов, 21 синтетический токен. Проверены переключение, два F5 и перезапуск.
- **Границы.** Без физических генераций и доступа к рабочему аккаунту.
- **Тест и свидетельства** — [sealedWindowsManaged](evidence/runs/M/sealedWindowsManaged.txt) · [virtualFlowVerifiedChrome](evidence/runs/M/virtualFlowVerifiedChrome.txt) · [virtualFlowVerifiedEdge](evidence/runs/M/virtualFlowVerifiedEdge.txt) · [timedSealedDialogs](evidence/runs/SSD/timedSealedDialogs.txt).

## Дополнения к журналу

№17, 20–22, 26–28. Поле ввода, единая колонка, выравнивание реплик, фиолетовая палитра, шестерёнка, переключатель панели и кнопка возврата проверены на широких и узких окнах. Измерены 851 → 850 → 851 пиксель. Для 125% и 150% использовались размеры области просмотра и коэффициенты масштабирования браузера. Физическая смена DPI Windows и аппаратная мышь не испытывались.

№18–19. Проекты связываются с одним личным диалогом по регистрации. Привязка не создаёт дубликат истории и не выдаёт права. В проверке двух тестовых проектов с одноимённым отчётом имитатору разрешалось чтение первого и запись второго. Обратная операция и действие после отзыва отклонялись. Полномочия агента в рабочей среде не расширялись. Отдельный тест воспроизвёл потерю отметки проекта после получения списка. Теперь один ответ панели отражает привязки, а страница сообщений запрашивается с актуальными правами. Проверены снятие связи и предыдущий формат. См. [контроль связей](evidence/runs/M/sealedD10.txt), [исходный отказ](evidence/runs/M/sideRedNode.txt) и [исправление](evidence/runs/M/verifiedNode.txt).

№23–25. Проверены закрытие формы, отсутствие перекрытия тестового уведомления меню и очистка счётчика поиска. Ни один рабочий процесс пользователя не останавливался.
