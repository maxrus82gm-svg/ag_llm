# Визуальная приёмка · Edge headless, 1450 × 1040

Снимки сделаны с HTTP-страницы Studio в новом временном профиле Edge. Данные и сообщения синтетические. Надпись REAL относится к ветви STANDARD, на её HTTP-границе установлен MockTransport. Доказательств внешнего выполнения здесь нет. Сценарий видимости запрещает даже отправку через имитатор.

|Момент проверки|Исходная версия|Итоговая версия|
|---|---|---|
|Проверка спустя 360 мс при задержке сервера на 2,6 с|[До приёма](evidence/screens/edgeRed7/admission.png)|[Видна реплика «Отправляется…»](evidence/screens/edgeQuiet/admission.png)|
|Пауза 2,35 с в малом чате|[Чат ждёт](evidence/screens/edgeRed7/small-warm-gap.png)|[Начало до продолжения](evidence/screens/edgeQuiet/small-warm-gap.png)|
|Пауза 1,6 с в большом чате|[Чат ждёт](evidence/screens/edgeRed7/large-warm-gap.png)|[Виден первый фрагмент](evidence/screens/edgeQuiet/large-warm-gap.png)|
|Ответ и статистика|[Исходные метрики](evidence/screens/edgeRed7/complete.png)|[Раздельное время и прежний расход](evidence/screens/edgeQuiet/complete.png)|
|История после F5|[До изменения](evidence/screens/edgeRed7/F5.png)|[Единый ответ, время страницы неизвестно](evidence/screens/edgeQuiet/F5.png)|

## Восстановление во время ответа

На [первом снимке](evidence/screens/edgeRecovery1/during.png) одновременно видны «Прервано» и незавершённый ответ. Первоначальный тест проверял только восстановление текста, количество отправок и сохранность черновика. В ходе просмотра обнаружено расхождение статуса. [Дополнительный тест до исправления](evidence/logs/redRecovery.txt) подтвердил его. История видит один журнал без финала. Действующий владелец подтверждает ATTEMPTING адресно по user_message_id, поэтому теперь переопределяется только эта подпись. Оригинальные записи остаются неизменными.

[Второе окно](evidence/screens/edgeRecovery2/peer.png) · [F5 в паузе, статус «Выполняется»](evidence/screens/edgeRecovery2/during.png) · [Завершение](evidence/screens/edgeRecovery2/after.png) · [Проверки двух окон](evidence/logs/edgeRecovery2.txt)

## Выбранная модель

Окно A содержит выбранную GigaChat 4 и черновик. Окно Б открывает EVM и профиль «Личный». Изменения делались через дерево, системные сообщения о статусе получены в другом окне автоматически.

- [Старое поведение после скрытия](evidence/screens/edgeRedVisibility3/hidden.png)
- [Выбор до скрытия](evidence/screens/edgeVisibility3/before.png) и [флаг в дереве](evidence/screens/edgeVisibility3/tree.png)
- [Скрытая модель и объяснение пути](evidence/screens/edgeVisibility3/hidden.png)
- [Переключение профиля](evidence/screens/edgeVisibility3/profile.png), [возврат](evidence/screens/edgeVisibility3/again.png), [полное отключение](evidence/screens/edgeVisibility3/disabled.png)
- [Выбор другой модели](evidence/screens/edgeVisibility3/other.png) и [возврат видимости без автопереключения](evidence/screens/edgeVisibility3/returned.png)
- [Протокол до](evidence/logs/edgeRedVisibility3.txt) и [после](evidence/logs/edgeVisibility3.txt)

## Что проверяет автоматизация

Скрипты фиксируют кадр через DevTools и DOM независимо от метрик приложения. Условия прохождения включают видимую реплику до подтверждения, отсутствие полного текста и скрытых рассуждений в обеих паузах, одну пару сообщений на отправку, один POST, одно списание в искусственном журнале и сохранность выбора и черновика. Точные отметки и алгоритм наблюдения приведены в [timings.md](timings.md). На физической машине владельца интерфейс не запускался в рабочем профиле.
