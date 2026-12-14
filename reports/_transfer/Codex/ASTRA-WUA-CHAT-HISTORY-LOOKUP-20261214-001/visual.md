# Проверка в Microsoft Edge

Реальный Edge 159.0.4402.55 под Windows, headless, временные профили, 1450 × 1040 CSS px, только синтетический Workspace. Обозначение REAL на экране относится к штатной ветке представления Cloud.ru. На границе HTTP провайдера подключён httpx.MockTransport. Платных запросов не было.

## Сразу после F5

В H82 видна ожидающая реплика, прежняя история пуста, заголовок загрузки остался. После исправления видны заголовок «Чат 2», предыдущая переписка, кнопка «Показать ранее», ожидающее сообщение и его черновик. В DOM 50 прежних ID. В пределах экрана физически помещается только часть страницы.

| H82 | Проверяемая версия |
|---|---|
| ![До F5](evidence/screens/edgeRedLookup3/after_reload.png) | ![После F5](evidence/screens/edgeGreenLookup2/after_reload.png) |

| Момент | Доказательства |
|---|---|
| Ручная проверка состояния | [До](evidence/screens/edgeRedLookup3/after_status.png) · [После](evidence/screens/edgeGreenLookup2/after_status.png) |
| Сто прежних строк до ↻ | [Вторая страница](evidence/screens/edgeGreenLookup2/after_older.png) · [ID, контроль текста и ответы](evidence/dom/edgeGreenLookup2.json) |
| Контрольное ↻ | [До](evidence/screens/edgeRedLookup3/after_refresh.png) · [После](evidence/screens/edgeGreenLookup2/after_refresh.png) |
| Вывод ответа | [Промежуточный текст](evidence/screens/edgeGreenLookup2/stream.png) · [Итоговая пара](evidence/screens/edgeGreenLookup2/final.png) |
| C1, сначала предыдущая страница | [Ожидание](evidence/screens/edgeGreenC1/before.png) · [После подгрузки](evidence/screens/edgeGreenC1/after.png) · [Финал](evidence/screens/edgeGreenC1/final.png) |
| C2, сначала Enter | [Ожидание](evidence/screens/edgeGreenC2/before.png) · [После подгрузки](evidence/screens/edgeGreenC2/after.png) · [Финал](evidence/screens/edgeGreenC2/final.png) |
| Повторное открытие и новый черновик | [До приёма](evidence/screens/edgeGreenRecovery2/preAcceptance.png) · [Во время потока](evidence/screens/edgeGreenRecovery2/during.png) · [После завершения](evidence/screens/edgeGreenRecovery2/after.png) |

Снимки дополняют сверку DOM и данных сервера. Для oldVisible учитываются отображаемые элементы с реальным текстом, исключены ID предварительных строк. Отдельно проверено пересечение прежней строки с областью чтения. Контроль first50Match проверяет одновременно порядок всех ID и текст каждого сообщения относительно исходной страницы. Идентификаторы сверены на сервере с RAW. Для C1 и C2 проверяется видимость текста и статуса именно в окне после возврата вниз.
