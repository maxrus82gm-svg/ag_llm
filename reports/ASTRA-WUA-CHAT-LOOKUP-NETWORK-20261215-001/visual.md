# Визуальная проверка Edge 159.0.4402.55

Временные окна A и Б, синтетический профиль STANDARD, сервер loopback. Тексты и цены на экране относятся к тестовым данным. Бейдж REAL формируется интерфейсом штатного профиля. Запрос перехвачен httpx.MockTransport, внешних обращений нет. На скриншотах виден сокращённый путь тестовой папки внутри reports/_local. Ключей и рабочих диалогов нет.

| Окно Б | H83 | Кандидат |
|---|---|---|
| После F5, до ручных действий | [Пустая история](evidence/screens/edgeRedNetwork1/after_reload.png) | [Чат 2, история и пагинация](evidence/screens/edgeGreenNetwork1/after_reload.png) |
| Проверка состояния | [0 старых сообщений](evidence/screens/edgeRedNetwork1/after_status.png) | [50 сохранены](evidence/screens/edgeGreenNetwork1/after_status.png) |
| Показать ранее до ↻ | Кнопки нет | [100 старых сообщений](evidence/screens/edgeGreenNetwork1/after_older.png) |
| Контрольный ↻ | [Восстановление](evidence/screens/edgeRedNetwork1/after_refresh.png) | [Штатная страница](evidence/screens/edgeGreenNetwork1/after_refresh.png) |
| Поток и итог | [Часть](evidence/screens/edgeRedNetwork1/stream.png) · [Итог](evidence/screens/edgeRedNetwork1/final.png) | [Часть](evidence/screens/edgeGreenNetwork1/stream.png) · [Итог](evidence/screens/edgeGreenNetwork1/final.png) |

В исходном кадре после F5 видны «Загружаем историю…», ошибка и единственное эхо. После правки на этом месте есть настоящий заголовок, «Показать ранее», прежние реплики, надпись «Отправляется…» и GigaChat 4, поле содержит исходный текст. Отображается уже следующий статус по 404. При выборе более ранней страницы сохранён якорь. [DOM и прокрутка](evidence/dom/edgeGreenNetwork1.json) · [Время](timings.md).

## Защита прежних результатов

- H83 — [после 503](evidence/screens/edgeGreenLookup1/after_reload.png), [подгрузка](evidence/screens/edgeGreenLookup1/after_older.png), [итог](evidence/screens/edgeGreenLookup1/final.png).
- H82 C1 — [до](evidence/screens/edgeGreenRetryC1/before.png), [после](evidence/screens/edgeGreenRetryC1/after.png), [поток](evidence/screens/edgeGreenRetryC1/stream.png).
- H82 C2 — [до](evidence/screens/edgeGreenRetryC2/before.png), [после](evidence/screens/edgeGreenRetryC2/after.png), [поток](evidence/screens/edgeGreenRetryC2/stream.png).
- Recovery — [до допуска](evidence/screens/edgeGreenRecovery1/preAcceptance.png), [при ответе](evidence/screens/edgeGreenRecovery1/during.png), [другое окно](evidence/screens/edgeGreenRecovery1/peer.png), [после](evidence/screens/edgeGreenRecovery1/after.png).

Все 32 PNG учтены в manifest, включая три кадра первого незавершённого C1. Первый C2 остановился при подготовке данных до создания окна. Число загруженных строк, их ID, видимость и окончательное сопоставление проверялись через DOM и сервер. По одному кадру эти величины установить нельзя.
