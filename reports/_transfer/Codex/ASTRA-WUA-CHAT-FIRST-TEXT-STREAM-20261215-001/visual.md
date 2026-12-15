# Проверка отображения в настоящем Edge

OFFLINE · Edge 159.0.4402.55, headless · область 1450 × 1040 · временный профиль внутри изолированного корня. Провайдер заменён на уровне HTTP-транспорта, ответ проходит существующие адаптеры, Turn, допуск и учёт. Все показанные диалоги синтетические. Обозначение REAL на странице Cloud.ru отражает ветвь STANDARD, фактическое обращение выполнено только к MockTransport. Подпись TEST у прямых моделей относится к ProviderSession.offline. На кадрах может быть виден укороченный путь к каталогу синтетического Workspace.

## 01 и 02 · показ текста при закрытом барьере

Драйвер запрашивает состояние контролируемого барьера в имитаторе. После захвата кадра безопасно разрешает продолжение. На исходной версии ожидается отсутствие фрагмента у двух прямых маршрутов. На версии сдачи во всех трёх документах текст уже в области чтения, полный ответ запрещён до явного снятия барьера. Для сравнения времени использованы остальные 186 наблюдений без барьера. [Метод и распределения](timings.md).

| Маршрут | ДО, пауза | ПОСЛЕ, пауза | ПОСЛЕ, завершено | Факты DOM |
|---|---|---|---|---|
| GigaChat 2 Pro | [Эхо и ожидание](evidence/screens/edgeRedBenchPro1/held.png) | [Первый фрагмент](evidence/screens/edgeGreenBenchPro3/held.png) | [Финал](evidence/screens/edgeGreenBenchPro3/final.png) | [ДО](evidence/dom/edgeRedBenchPro1.json) · [ПОСЛЕ](evidence/dom/edgeGreenBenchPro3.json) |
| GigaChat 3 Ultra | [Эхо и ожидание](evidence/screens/edgeRedBenchUltra1/held.png) | [Первый фрагмент](evidence/screens/edgeGreenBenchUltra3/held.png) | [Финал](evidence/screens/edgeGreenBenchUltra3/final.png) | [ДО](evidence/dom/edgeRedBenchUltra1.json) · [ПОСЛЕ](evidence/dom/edgeGreenBenchUltra3.json) |
| Cloud.ru / GigaChat 4 | [Фрагмент](evidence/screens/edgeRedBenchCloud1/held.png) | [Фрагмент](evidence/screens/edgeGreenBenchCloud3/held.png) | [Финал](evidence/screens/edgeGreenBenchCloud3/final.png) | [ДО](evidence/dom/edgeRedBenchCloud1.json) · [ПОСЛЕ](evidence/dom/edgeGreenBenchCloud3.json) |

## 429, переключение на Ultra и F5

В отдельном опыте пользователь дважды отправляет разные сообщения через Cloud.ru. Первый ответ — HTTP 429 с произвольным скрытым текстом. Переключаемся на Ultra через список и перезагружаем страницу. Затем выбираем Cloud.ru, отправляем второй вопрос и после успешного ответа снова выбираем Ultra. Сверяем состояние ещё после одного F5. Отправки непосредственно к Ultra в этом сценарии нет. Её транспорт проверяется в собственной серии.

| Срез | H84 | Итог |
|---|---|---|
| У первой реплики | [Общий исход](evidence/screens/edgeRedSwitch1/limited.png) | [Объяснение 429](evidence/screens/edgeGreenSwitch1/limited.png) |
| После выбора Ultra и F5 | [Причина отсутствует](evidence/screens/edgeRedSwitch1/reopen.png) | [Причина сохранена](evidence/screens/edgeGreenSwitch1/reopen.png) |
| После успешного ответа и второго F5 | [ДО](evidence/screens/edgeRedSwitch1/success.png) | [ПОСЛЕ](evidence/screens/edgeGreenSwitch1/success.png) |

[Исходный журнал](evidence/runs/edgeRedSwitch1.txt) · [результат](evidence/runs/edgeGreenSwitch1.txt). В обоих случаях 2 намеренных POST, 2 попытки, 3 уникальных RAW и итоговый выбор gigachat_ultra. История сохранена на обеих версиях. Количество объяснений у соответствующих сообщений после перезагрузки изменилось с нуля до одного.

## 06–09 · сохранность предыдущих исправлений

| Опыт | Кадры | Подтверждение |
|---|---|---|
| 06 C1 — предыдущая страница до Enter | [До](evidence/screens/edgeGreenC1/before.png) · [после](evidence/screens/edgeGreenC1/after.png) · [поток](evidence/screens/edgeGreenC1/stream.png) | [DOM C1](evidence/dom/edgeGreenC1.json) · 101 строка до приёма за 488 мс, сдвиг −0,5 px |
| 06 C2 — Enter до подгрузки | [До](evidence/screens/edgeGreenRetryC2/before.png) · [после](evidence/screens/edgeGreenRetryC2/after.png) · [поток](evidence/screens/edgeGreenRetryC2/stream.png) | [DOM C2](evidence/dom/edgeGreenRetryC2.json) · 101 строка до приёма за 777 мс, сдвиг −0,5 px |
| 08 — 503 при проверке | [F5](evidence/screens/edgeGreenLookup1/after_reload.png) · [подгрузка](evidence/screens/edgeGreenLookup1/after_older.png) | [DOM](evidence/dom/edgeGreenLookup1.json) · 50 / 50 / 100 / 50 |
| 09 — ConnectionClosed без HTTP | [F5](evidence/screens/edgeGreenNetwork1/after_reload.png) · [подгрузка](evidence/screens/edgeGreenNetwork1/after_older.png) | [DOM](evidence/dom/edgeGreenNetwork1.json) · 50 / 50 / 100 / 50 |
| Двойной Enter, два окна и F5 при ответе | [До приёма](evidence/screens/edgeGreenRecovery1/preAcceptance.png) · [другое окно](evidence/screens/edgeGreenRecovery1/peer.png) · [итог](evidence/screens/edgeGreenRecovery1/after.png) | [Один POST, одна попытка и пара RAW](evidence/runs/edgeGreenRecovery1.txt) |

Первый C2 в условиях одновременных дисковых проверок не достиг конечного подтверждения. Сохранены [ранний кадр](evidence/screens/edgeGreenC2/after.png) и [первый журнал](evidence/runs/edgeGreenC2.txt). Повтор после окончания группы core, параллельно с группой провайдеров, прошёл без изменения условий. Для 07 в [сводке по исключениям](evidence/loopback.json) указаны исходные журналы и моменты F5 и закрытия. WinError 10053 в этих опытах не зарегистрирован. Наблюдение остаётся OPEN.
