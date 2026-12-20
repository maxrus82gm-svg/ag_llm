# Журнал №06.1 · все 32 замечания

Локальные записи 01–29 дополнены условиями 30–32 из БЛОКА 1 WEB_56. Источник колонки «До» указан в постановке, предыдущих сдачах и [сравнении на исходной версии](regressions.md). Полевые наблюдения и результаты предыдущих работ не считаются новыми отказами. В колонке «После» приведены проверки этой задачи.

Для перехода по номерам используйте [перекрёстную таблицу](crosswalk.md). Команды и первичные отказы сохранены в [реестре запусков](checks.md). Подробности замеров в [первой серии](timings.md) и [контрольных парах](quiet.md).

## J-01

**Своя реплика после Enter · PARTIAL** · [CASE-04](cases.md#case-04), [CASE-05](cases.md#case-05), [CASE-12](cases.md#case-12)

- **Ожидание.** Ответ отправителя виден сразу после нажатия Enter.
- **До.** Полевые замеры H90 показали небольшую задержку и разброс времени.
- **После.** Первый кадр измерен в каждом парном опыте. До подтверждения вопрос виден отдельно от нового ввода. Устойчивость ускорения оценивается отдельно в [разборе измерений](report.md). В исходных Edge T05/T08 условие появления реплики и POST не подтверждено.
- **Проверки.** [timings.md](timings.md) · [quiet.md](quiet.md) · [finalNode](evidence/runs/M/finalNode.txt)

## J-02

**Время ответа · PARTIAL** · [CASE-04](cases.md#case-04), [CASE-12](cases.md#case-12), [CASE-13](cases.md#case-13)

- **Ожидание.** Первый и последний текст видны до окончательной квитанции, если провайдер отдаёт поток.
- **До.** В H90 p95 первого текста Chrome на HDD до 4 249 мс.
- **После.** Один поиск проверенного адреса Run на сканирование и один проход индекса под блокировкой. Числа и худшие случаи в таблице измерений. Устойчивость ускорения оценивается отдельно в [разборе измерений](report.md).
- **Проверки.** [timings.md](timings.md) · [quiet.md](quiet.md) · [finalSSDrun](evidence/runs/S/finalSSDrun.txt)

## J-03

**Кнопка «В чат» · PASS OFFLINE** · [CASE-23](cases.md#case-23), [CASE-24](cases.md#case-24)

- **Ожидание.** Показ модели в чате, обзоре, избранном и Blueprint независим.
- **До.** Ранее требовалась проверка в двух окнах.
- **После.** Сверены 16 комбинаций флагов и сохранность после перезапуска, отдельно выбор через EVM.
- **Проверки.** [finalvisibility](evidence/runs/M/finalvisibility.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt)

## J-04

**Индикация подключения · PASS OFFLINE** · [CASE-21](cases.md#case-21), [CASE-25](cases.md#case-25)

- **Ожидание.** Одинаковая дата и подтверждение для одной модели.
- **До.** Подпись зависела от источника ответа.
- **После.** Использован один статус подтверждения и запись времени успеха. Цвет возраста, доступность и ошибка соединения отображаются отдельно.
- **Проверки.** [finalweb56](evidence/runs/M/finalweb56.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## J-05

**Параметры модели · PASS OFFLINE** · [CASE-26](cases.md#case-26)

- **Ожидание.** Показывать число параметров только при наличии данных.
- **До.** У GigaChat 4 не было подтверждённого значения.
- **После.** Проверены неизвестное значение и ручная запись. Реальный аккаунт не опрашивался.
- **Проверки.** [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt) · [finalvisibility](evidence/runs/M/finalvisibility.txt)

## J-06

**Исчезновение отправляемой реплики · PASS OFFLINE** · [CASE-07](cases.md#case-07), [CASE-08](cases.md#case-08), [CASE-14](cases.md#case-14)

- **Ожидание.** Подгрузка не теряет текущий вопрос и не создаёт дубликат.
- **До.** История H82 и H89 содержала отказы при перестановке ответов.
- **После.** Проверены два порядка загрузки, новый ввод и сохранённая пара.
- **Проверки.** [edgefinalBenchC1Chrome](evidence/runs/M/edgefinalBenchC1Chrome.txt) · [edgefinalBenchC1Edge](evidence/runs/M/edgefinalBenchC1Edge.txt) · [edgefinalBenchC2Chrome](evidence/runs/M/edgefinalBenchC2Chrome.txt) · [edgefinalBenchC2Edge](evidence/runs/M/edgefinalBenchC2Edge.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## J-07

**Отказы HTTP и Windows · PASS OFFLINE** · [CASE-08](cases.md#case-08), [CASE-14](cases.md#case-14)

- **Ожидание.** Ошибка сокета не запускает повторную генерацию.
- **До.** Ранее фиксировались 10053, потеря соединения и занятие временного файла.
- **После.** Проверены ветвь WinError 10053, FIN и RST на loopback. Наблюдавшийся прежде системный отказ не приписан конкретному источнику без трассы.
- **Проверки.** [finalSSDloopbackfin](evidence/runs/S/finalSSDloopbackfin.txt) · [finalSSDloopback](evidence/runs/S/finalSSDloopback.txt) · [network.md](network.md) · [finalSSDcore](evidence/runs/S/finalSSDcore.txt)

## J-08

**F5 и 503 · PASS OFFLINE** · [CASE-08](cases.md#case-08), [CASE-14](cases.md#case-14)

- **Ожидание.** Отказ статуса не скрывает доступную страницу.
- **До.** Предыдущий сценарий H83 требовал независимой проверки HTTP.
- **После.** Проверены 503, 404, подгрузка и видимая история в новом документе.
- **Проверки.** [edgefinalBenchLookupChrome](evidence/runs/M/edgefinalBenchLookupChrome.txt) · [edgefinalBenchLookupEdge](evidence/runs/M/edgefinalBenchLookupEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## J-09

**Обрыв GET без заголовков · PARTIAL** · [CASE-08](cases.md#case-08), [CASE-14](cases.md#case-14)

- **Ожидание.** Сохранить старые 224 сообщения, получить одну пару.
- **До.** H89 имел отдельный неуспешный Edge T08.
- **После.** Проведена заранее пронумерованная серия. Для каждого окна записаны отдельные наблюдения видимости и итога. В первичном плане Chrome 10/10, Edge 8/10. Два запуска Edge остановились до обрыва. [Дополнительная серия](edge.md) не замещает первичную.
- **Проверки.** [network.md](network.md)

## J-10

**Восстановление после аварии · PASS OFFLINE** · [CASE-08](cases.md#case-08), [CASE-09](cases.md#case-09)

- **Ожидание.** Сверить RAW и учёт до и после записи и очистки.
- **До.** После восстановления был риск потерять отметку проверки.
- **После.** Перезапуск проверяет исходный Turn и его время, оба способа запроса статуса, одну попытку и отсутствие повтора.
- **Проверки.** [finalSSDrecovery](evidence/runs/S/finalSSDrecovery.txt) · [finalSSDstd86c](evidence/runs/S/finalSSDstd86c.txt) · [finalweb56](evidence/runs/M/finalweb56.txt)

## J-11

**Отказ записи и объём памяти · PASS OFFLINE** · [CASE-08](cases.md#case-08), [CASE-09](cases.md#case-09)

- **Ожидание.** Удержать неподтверждённый текст и исключить вытеснение.
- **До.** Исторический риск исчерпания резерва черновиков.
- **После.** Проверены 15, 16, 17 отказов, 8 МиБ и восстановление записи без новой генерации.
- **Проверки.** [finalSSDrecovery](evidence/runs/S/finalSSDrecovery.txt) · [finalSSDbuffer](evidence/runs/S/finalSSDbuffer.txt) · [finalSSDextended](evidence/runs/S/finalSSDextended.txt)

## J-12

**Возврат к длинному чату · PARTIAL** · [CASE-01](cases.md#case-01), [CASE-02](cases.md#case-02), [CASE-03](cases.md#case-03), [CASE-06](cases.md#case-06), [CASE-07](cases.md#case-07), [CASE-14](cases.md#case-14)

- **Ожидание.** Загрузить 2 000 сообщений, проверить кеш, F5 и подгрузку.
- **До.** Время зависело от диска и холодного открытия.
- **После.** Проверены новые процессы и профили, кеш, ID и права. Ползунок и скорость измерены отдельно. Устойчивость ускорения оценивается отдельно в [разборе измерений](report.md).
- **Проверки.** [timings.md](timings.md) · [quiet.md](quiet.md) · [finalSSDstorage](evidence/runs/S/finalSSDstorage.txt) · [edgefinalBenchThumbChromeTest](evidence/runs/M/edgefinalBenchThumbChromeTest.txt) · [edgefinalBenchThumbEdgeTest](evidence/runs/M/edgefinalBenchThumbEdgeTest.txt)

## J-13

**Длинный контекст · PASS OFFLINE** · [CASE-11](cases.md#case-11), [CASE-12](cases.md#case-12), [CASE-13](cases.md#case-13), [CASE-31](cases.md#case-31)

- **Ожидание.** Отделять выбранное окно от данных модели и оценки.
- **До.** 300 000 букв «т» отклонялись при неизвестном окне.
- **После.** На неизвестном окне и подтверждённых 200 000 принята полная передача. На 128 000 отказ до вызова. Проверены 19 пар и три размера окна на N−1, N и N+1. Ещё две модели выполнены в шести отдельных комбинациях.
- **Проверки.** [finalSSDcontext](evidence/runs/S/finalSSDcontext.txt) · [finallimitsprobe](evidence/runs/M/finallimitsprobe.txt) · [finalexactjson](evidence/runs/M/finalexactjson.txt) · [finalSSDextended](evidence/runs/S/finalSSDextended.txt) · [finalSmallModels](evidence/runs/M/finalSmallModels.txt)

## J-14

**Восстановление профиля · PASS OFFLINE** · [CASE-10](cases.md#case-10), [CASE-20](cases.md#case-20), [CASE-21](cases.md#case-21), [CASE-22](cases.md#case-22), [CASE-23](cases.md#case-23), [CASE-28](cases.md#case-28)

- **Ожидание.** Восстанавливать владельца профиля и допустимые модели при входе.
- **До.** Владелец отмечал необходимость заходить в EVM.
- **После.** Проверены восстановление, удаление, два окна, сохранённый профиль и список без неявного обращения к модели.
- **Проверки.** [finalNode](evidence/runs/M/finalNode.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt)

## J-15

**Выбор модели · PARTIAL** · [CASE-10](cases.md#case-10), [CASE-22](cases.md#case-22), [CASE-31](cases.md#case-31)

- **Ожидание.** Согласовать интерфейс, сервер и диск, исключить отправку старой моделью.
- **До.** При LedgerDenied после выбора Max интерфейс показывал Pro. При задержке уходил прежний ID.
- **После.** Проверены оба отказа, задержка, три способа отправки, второй браузерный документ, F5, сохранение черновика и прежней цели начатого запроса. Для скорости см. измерения. Устойчивость ускорения оценивается отдельно в [разборе измерений](report.md).
- **Проверки.** [edgefinalBenchChoiceChrome](evidence/runs/M/edgefinalBenchChoiceChrome.txt) · [edgefinalBenchChoiceEdge](evidence/runs/M/edgefinalBenchChoiceEdge.txt) · [finalweb56](evidence/runs/M/finalweb56.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [timings.md](timings.md) · [quiet.md](quiet.md) · [finalmodelCrash](evidence/runs/M/finalmodelCrash.txt) · [edgefinalBenchSwitchChromeLongDraft](evidence/runs/M/edgefinalBenchSwitchChromeLongDraft.txt) · [edgefinalBenchSwitchEdgeLongDraft](evidence/runs/M/edgefinalBenchSwitchEdgeLongDraft.txt)

## J-16

**Вопрос остаётся во вводе · PASS OFFLINE** · [CASE-05](cases.md#case-05), [CASE-07](cases.md#case-07), [CASE-08](cases.md#case-08), [CASE-31](cases.md#case-31)

- **Ожидание.** Освободить ввод, не терять вопрос при отказе.
- **До.** Ранее одно и то же сообщение оставалось в ленте и форме.
- **После.** Обработчик хранит исходный вопрос отдельно. При отказе проверено восстановление без потери свежего черновика.
- **Проверки.** [finalNode](evidence/runs/M/finalNode.txt) · [network.md](network.md)

## J-17

**Компактный ввод · PASS OFFLINE** · [CASE-05](cases.md#case-05), [CASE-11](cases.md#case-11), [CASE-12](cases.md#case-12)

- **Ожидание.** Доступные настройки и один выбор модели находятся над вводом.
- **До.** Владелец отметил перегруженность интерфейса.
- **После.** Проверено положение шестерёнки, статистики и поля ввода. Технические параметры доступны в настройках.
- **Проверки.** [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [edgefinalBenchMixedChrome](evidence/runs/M/edgefinalBenchMixedChrome.txt) · [edgefinalBenchMixedEdge](evidence/runs/M/edgefinalBenchMixedEdge.txt)

## J-18

**Личный чат и Workspace · PASS OFFLINE** · [CASE-07](cases.md#case-07), [CASE-16](cases.md#case-16), [CASE-30](cases.md#case-30)

- **Ожидание.** Связь с несколькими проектами не выдаёт прав.
- **До.** Ранее требовалась независимая проверка разрешений двух проектов.
- **После.** Два проекта с одинаковым именем файла, чтение и запись на имитаторе по отдельным разрешениям, отзыв и отказ.
- **Проверки.** [finalSSDstorage](evidence/runs/S/finalSSDstorage.txt) · [finalSSDcore](evidence/runs/S/finalSSDcore.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## J-19

**Инструменты модели · PASS OFFLINE** · [CASE-23](cases.md#case-23), [CASE-28](cases.md#case-28), [CASE-30](cases.md#case-30)

- **Ожидание.** Различать подтверждённые инструменты, обычный чат и отсутствие данных.
- **До.** Возможности нельзя выводить из имени модели.
- **После.** Проверены подписи режима и независимый допуск инструмента с отказными путями.
- **Проверки.** [finalSSDcore](evidence/runs/S/finalSSDcore.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## J-20

**Расположение реплик · PASS OFFLINE** · [CASE-03](cases.md#case-03), [CASE-06](cases.md#case-06)

- **Ожидание.** Пользователь справа, ответ слева в общей колонке.
- **До.** На широком экране реплики слишком удалены друг от друга.
- **После.** Проверены реальные страницы с короткими и длинными сообщениями и ширины окна.
- **Проверки.** [edgefinalBenchMixedChrome](evidence/runs/M/edgefinalBenchMixedChrome.txt) · [edgefinalBenchMixedEdge](evidence/runs/M/edgefinalBenchMixedEdge.txt) · [edgefinalBenchLongMixedChrome](evidence/runs/M/edgefinalBenchLongMixedChrome.txt) · [edgefinalBenchLongMixedEdge](evidence/runs/M/edgefinalBenchLongMixedEdge.txt)

## J-21

**Узкий режим · PASS OFFLINE** · [CASE-01](cases.md#case-01), [CASE-03](cases.md#case-03), [CASE-14](cases.md#case-14)

- **Ожидание.** Сохранять ввод и видимую историю при сворачивании списка.
- **До.** Список вытеснял переписку при уменьшении окна.
- **После.** Выполнены 851 → 850 → 851, 100/125/150 %, проверено отсутствие переполнения.
- **Проверки.** [edgefinalBenchLongMixedChrome](evidence/runs/M/edgefinalBenchLongMixedChrome.txt) · [edgefinalBenchLongMixedEdge](evidence/runs/M/edgefinalBenchLongMixedEdge.txt) · [edgefinalBenchMixedChrome](evidence/runs/M/edgefinalBenchMixedChrome.txt) · [edgefinalBenchMixedEdge](evidence/runs/M/edgefinalBenchMixedEdge.txt)

## J-22

**Настройки под EVM · PASS OFFLINE** · [CASE-16](cases.md#case-16), [CASE-17](cases.md#case-17)

- **Ожидание.** Общие настройки содержат две вкладки, исходный выбор папки остаётся в шапке.
- **До.** У приложения отсутствовали вкладки общих настроек.
- **После.** Открываются «Чаты» и «Файлы и хранилище», используются существующие элементы выбора папки и настройки чата.
- **Проверки.** [finalNode](evidence/runs/M/finalNode.txt) · [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt)

## J-23

**Закрытие панели · PASS OFFLINE** · [CASE-15](cases.md#case-15), [CASE-16](cases.md#case-16), [CASE-17](cases.md#case-17), [CASE-18](cases.md#case-18), [CASE-19](cases.md#case-19)

- **Ожидание.** Панель папки закрывается по фону и после сохранения. Редактор API удерживает черновик.
- **До.** Изначально требовался контроль обоих видов панелей.
- **После.** Проверены сохранение синтетического пути, внешний клик и отпускание мыши за пределами редактора.
- **Проверки.** [finalNode](evidence/runs/M/finalNode.txt) · [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt)

## J-24

**Уведомление о лишних экземплярах · PASS OFFLINE** · [CASE-16](cases.md#case-16)

- **Ожидание.** Системную строку видно вне левого меню.
- **До.** На широком экране начало строки перекрывалось.
- **После.** Синтетическое уведомление проверено при 1249, 1250 и 1540 px.
- **Проверки.** [edgefinalBenchLongMixedChrome](evidence/runs/M/edgefinalBenchLongMixedChrome.txt) · [edgefinalBenchLongMixedEdge](evidence/runs/M/edgefinalBenchLongMixedEdge.txt) · [edgefinalBenchMixedChrome](evidence/runs/M/edgefinalBenchMixedChrome.txt) · [edgefinalBenchMixedEdge](evidence/runs/M/edgefinalBenchMixedEdge.txt)

## J-25

**Поиск · PASS OFFLINE** · [CASE-01](cases.md#case-01), [CASE-02](cases.md#case-02)

- **Ожидание.** Найти несколько совпадений в одной карточке и обнулить счётчик.
- **До.** Ранее после очистки оставалось старое число совпадений.
- **После.** Сверены точное выделение, повторный поиск в одном сообщении, очистка и копирование кода. В образце 34 181 знак и 2 696 строк.
- **Проверки.** [edgefinalBenchLongMixedChrome](evidence/runs/M/edgefinalBenchLongMixedChrome.txt) · [edgefinalBenchLongMixedEdge](evidence/runs/M/edgefinalBenchLongMixedEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## J-26

**Оформление и список · PASS OFFLINE** · [CASE-03](cases.md#case-03), [CASE-07](cases.md#case-07), [CASE-11](cases.md#case-11)

- **Ожидание.** Сохранить выбранный стиль и одну кнопку нового чата.
- **До.** Ранее требовалось согласовать карточки и кнопку нового диалога.
- **После.** Проверены раскрытие, сворачивание и восстановление состояний, компактное меню.
- **Проверки.** [finalNode](evidence/runs/M/finalNode.txt) · [virtualfinalLimitsChrome](evidence/runs/M/virtualfinalLimitsChrome.txt) · [virtualfinalLimitsEdge](evidence/runs/M/virtualfinalLimitsEdge.txt)

## J-27

**Прокрутка и возврат · PASS OFFLINE** · [CASE-03](cases.md#case-03), [CASE-06](cases.md#case-06)

- **Ожидание.** Позиция удерживается после движения и перерисовки.
- **До.** Подтверждён случай 1240 → 1993 без запроса страницы.
- **После.** Введён приоритет ручного перехода. Сверены ID, смещение, колесо, шаги 1/12/32/33/85 и кнопка возврата.
- **Проверки.** [edgefinalBenchThumbChromeTest](evidence/runs/M/edgefinalBenchThumbChromeTest.txt) · [edgefinalBenchThumbEdgeTest](evidence/runs/M/edgefinalBenchThumbEdgeTest.txt) · [edgefinalBenchLongMixedChrome](evidence/runs/M/edgefinalBenchLongMixedChrome.txt) · [edgefinalBenchLongMixedEdge](evidence/runs/M/edgefinalBenchLongMixedEdge.txt) · [edgefinalBenchSingleChrome](evidence/runs/M/edgefinalBenchSingleChrome.txt) · [edgefinalBenchSingleEdge](evidence/runs/M/edgefinalBenchSingleEdge.txt) · [edgefinalBenchLongSingleChrome](evidence/runs/M/edgefinalBenchLongSingleChrome.txt) · [edgefinalBenchLongSingleEdge](evidence/runs/M/edgefinalBenchLongSingleEdge.txt) · [edgefinalBenchMixedChrome](evidence/runs/M/edgefinalBenchMixedChrome.txt) · [edgefinalBenchMixedEdge](evidence/runs/M/edgefinalBenchMixedEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [edgefinalBenchAnchorChromeTest](evidence/runs/M/edgefinalBenchAnchorChromeTest.txt) · [edgefinalBenchAnchorEdgeTest](evidence/runs/M/edgefinalBenchAnchorEdgeTest.txt)

## J-28

**Поток и рассуждения · PASS OFFLINE** · [CASE-04](cases.md#case-04), [CASE-06](cases.md#case-06), [CASE-09](cases.md#case-09), [CASE-11](cases.md#case-11), [CASE-13](cases.md#case-13), [CASE-31](cases.md#case-31)

- **Ожидание.** Промежуточный текст виден до результата. Раскрытие не теряет окончательный ответ.
- **До.** Важна сохранность места чтения во время обновления потока.
- **После.** Проверены поток, публичный блок рассуждения имитатора, остановка, частичный ответ и восстановление.
- **Проверки.** [virtualfinalFlowLongDraftChrome](evidence/runs/M/virtualfinalFlowLongDraftChrome.txt) · [virtualfinalFlowLongDraftEdge](evidence/runs/M/virtualfinalFlowLongDraftEdge.txt) · [edgefinalBenchStopChrome](evidence/runs/M/edgefinalBenchStopChrome.txt) · [edgefinalBenchStopEdge](evidence/runs/M/edgefinalBenchStopEdge.txt) · [edgefinalBenchAnchorChromeTest](evidence/runs/M/edgefinalBenchAnchorChromeTest.txt) · [edgefinalBenchAnchorEdgeTest](evidence/runs/M/edgefinalBenchAnchorEdgeTest.txt) · [finalNode](evidence/runs/M/finalNode.txt)

## J-29

**Подсказка Qwen · PASS OFFLINE** · [CASE-07](cases.md#case-07), [CASE-10](cases.md#case-10), [CASE-27](cases.md#case-27), [CASE-28](cases.md#case-28), [CASE-29](cases.md#case-29), [CASE-30](cases.md#case-30), [CASE-31](cases.md#case-31)

- **Ожидание.** Отделять локальную модель от списка внешнего аккаунта.
- **До.** Владелец видел ложную подсказку недоступности при активной генерации.
- **После.** Проверены CPU, CUDA, отсутствие данных скорости, READY/BUSY, доступ, активный слот и повторный вход.
- **Проверки.** [finalSSDclient](evidence/runs/S/finalSSDclient.txt) · [virtualfinalFlowLongDraftChrome](evidence/runs/M/virtualfinalFlowLongDraftChrome.txt) · [virtualfinalFlowLongDraftEdge](evidence/runs/M/virtualfinalFlowLongDraftEdge.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [finalSSDlauncherReady](evidence/runs/S/finalSSDlauncherReady.txt)

## J-30

**Строка чата в списке · PASS OFFLINE** · [CASE-07](cases.md#case-07), [CASE-08](cases.md#case-08)

- **Ожидание.** Поздний ответ не удаляет выбранную строку.
- **До.** Воспроизведено удаление актуальной строки запоздалым снимком.
- **После.** Запросы списков получили версии. Строка отслеживается по ID отдельно от содержимого.
- **Проверки.** [finalNode](evidence/runs/M/finalNode.txt) · [network.md](network.md) · [edgefinalBenchLookupChrome](evidence/runs/M/edgefinalBenchLookupChrome.txt) · [edgefinalBenchLookupEdge](evidence/runs/M/edgefinalBenchLookupEdge.txt) · [edgefinalBenchSwitchChromeLongDraft](evidence/runs/M/edgefinalBenchSwitchChromeLongDraft.txt) · [edgefinalBenchSwitchEdgeLongDraft](evidence/runs/M/edgefinalBenchSwitchEdgeLongDraft.txt)

## J-31

**Содержимое открытого диалога · PARTIAL** · [CASE-06](cases.md#case-06), [CASE-07](cases.md#case-07), [CASE-08](cases.md#case-08)

- **Ожидание.** Запоздалый ответ и обновление не должны очищать видимую ленту.
- **До.** Старый список рабочих областей мог очистить актуальную историю.
- **После.** Введена проверка порядка результатов. Наблюдатель записывает положение, ID, изменение области и номер кадра по времени. Два неуспешных номера не дали полной трассы. Кадры без видимой карточки во время потока и переключения разобраны [отдельно](visibility.md).
- **Проверки.** [finalNode](evidence/runs/M/finalNode.txt) · [network.md](network.md) · [edgefinalBenchLookupChrome](evidence/runs/M/edgefinalBenchLookupChrome.txt) · [edgefinalBenchLookupEdge](evidence/runs/M/edgefinalBenchLookupEdge.txt) · [virtualfinalFlowLongDraftChrome](evidence/runs/M/virtualfinalFlowLongDraftChrome.txt) · [virtualfinalFlowLongDraftEdge](evidence/runs/M/virtualfinalFlowLongDraftEdge.txt) · [edgefinalBenchSwitchChromeLongDraft](evidence/runs/M/edgefinalBenchSwitchChromeLongDraft.txt) · [edgefinalBenchSwitchEdgeLongDraft](evidence/runs/M/edgefinalBenchSwitchEdgeLongDraft.txt)

## J-32

**Новая проверка модели · PASS OFFLINE** · [CASE-25](cases.md#case-25), [CASE-27](cases.md#case-27), [CASE-30](cases.md#case-30), [CASE-31](cases.md#case-31)

- **Ожидание.** Каждый новый подтверждённый ответ обновляет проверку на 30 суток только для своего подключения.
- **До.** После двух локальных ответов было ноль записей. Внешняя проверка зависела от источника. Устаревшее согласие не объяснялось в чате.
- **После.** Учитываются время завершения и стабильный ID цели. Проверены два успеха, CPU/CUDA, старые и новые права, перезапуск, дедупликация, точные границы и отдельное явное подключение. Проверены синтетические протоколы. Физические модели и рабочие аккаунты не запускались.
- **Проверки.** [finalweb56](evidence/runs/M/finalweb56.txt) · [finalSSDdiag](evidence/runs/S/finalSSDdiag.txt) · [finalSSDclient](evidence/runs/S/finalSSDclient.txt) · [finalSSDrecovery](evidence/runs/S/finalSSDrecovery.txt) · [finalNode](evidence/runs/M/finalNode.txt) · [finalconsent](evidence/runs/M/finalconsent.txt) · [finalSSDapp](evidence/runs/S/finalSSDapp.txt)

