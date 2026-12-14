# Визуальная проверка

Все 20 PNG сняты с настоящего интерфейса в Edge headless. На экране синтетические данные и папка изолированного стенда. Метка REAL относится к варианту отображения штатного транспорта. На сетевой границе все вызовы Cloud.ru принимает имитатор.

|Вариант|Перед подгрузкой|После возврата вниз|Первая часть|Финал|
|---|---|---|---|---|
|H81|[51 строка](evidence/screens/edgeRed1/before.png)|[100 строк](evidence/screens/edgeRed1/after.png)|[Поток](evidence/screens/edgeRed1/stream.png)|[Статистика](evidence/screens/edgeRed1/final.png)|
|Промежуточный|[51 строка](evidence/screens/edgeCandidate1/before.png)|[101 строка](evidence/screens/edgeCandidate1/after.png)|[Поток](evidence/screens/edgeCandidate1/stream.png)|[Статистика](evidence/screens/edgeCandidate1/final.png)|
|Финальный 1|[51 строка](evidence/screens/edgeGreen1/before.png)|[101 строка](evidence/screens/edgeGreen1/after.png)|[Поток](evidence/screens/edgeGreen1/stream.png)|[Статистика](evidence/screens/edgeGreen1/final.png)|
|Финальный 2|[51 строка](evidence/screens/edgeGreen2/before.png)|[101 строка](evidence/screens/edgeGreen2/after.png)|[Поток](evidence/screens/edgeGreen2/stream.png)|[Статистика](evidence/screens/edgeGreen2/final.png)|

## После «Показать ранее»

На старой версии фраза «Проверка 82 · загрузить историю» остаётся только в нижнем поле. В исправленной версии видна и собственная реплика с меткой «Отправляется…». Видимость проверялась по содержимому сообщения и границам DOM в истории отдельно от значения поля ввода.

![H81 после загрузки](evidence/screens/edgeRed1/after.png)

![Исправление после загрузки](evidence/screens/edgeGreen1/after.png)

## Второе окно

[После F5 до приёма](evidence/screens/edgeRecovery1/preAcceptance.png) · [первый фрагмент](evidence/screens/edgeRecovery1/peer.png) · [повторное F5 во время потока](evidence/screens/edgeRecovery1/during.png) · [окончание](evidence/screens/edgeRecovery1/after.png) · [журнал](evidence/logs/edgeRecovery1.txt).

В первом окне выполнен двойной Enter. Во втором после перезагрузки до приёма видна одна реплика и поле доступно только для чтения. Во время генерации повторная перезагрузка сохраняет новый черновик. Текущая RAW отображается как выполняемая. В обоих окнах по одному сообщению пользователя, по одному ответу, новый черновик сохранён, промежуточный текст убран.
