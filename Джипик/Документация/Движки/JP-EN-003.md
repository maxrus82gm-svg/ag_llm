# JP-EN-003 · Ollama

[Выбор движка](../07_Движки.md) · [Метрики](../04_Матрица%20параметров%20и%20телеметрии.md) · [Очередь](../06_Очередь.md) · 16.12.2026 · запуск не проводился

**E04 · существующий сервис.** [Windows](https://docs.ollama.com/windows) · [каталог](https://docs.ollama.com/api/tags) · [загруженные модели](https://docs.ollama.com/api/ps) · [чат](https://docs.ollama.com/api/chat). Версия сервера не закреплена. В качестве первого варианта Manager только подключается к разрешённому узлу и читает состояние.

- Сопоставь `GET /api/tags` и `GET /api/ps` по модели и доступному digest. Модель в каталоге может быть выгружена. Из `/api/ps` бери `context_length` и `size_vram`, когда поля есть. Проверяй единицы и актуальность. Это данные модели на сервере, не точный расход одного запроса.
- [Modelfile](https://docs.ollama.com/modelfile) задаёт `num_ctx` (окно в токенах), `num_predict` (предел вывода), `temperature`. Для `POST /api/chat` отдельно проверь `options`, `think` и `keep_alive` (удержание модели в памяти). Уточни значение по умолчанию и фактическую перезагрузку при изменении окна. Не выгружай общую модель при отмене одного чата.
- [Поток](https://docs.ollama.com/capabilities/streaming) с `stream=true` разбирай как NDJSON. Направляй `message.content` в текст. `thinking` и `tool_calls` обрабатывай раздельно. Дождись `done=true`, проверь причину и ошибки. При `stream=false` ожидается один объект.
- Для итога нужны `prompt_eval_count`, `eval_count`, `load_duration`, `prompt_eval_duration`, `eval_duration` и `total_duration`. Время в нс. Скорость в токенах/с — `eval_count × 10⁹ / eval_duration` при положительной длительности. Кеш, текущее окно и длина входа — разные величины.

**Следующий тест.** Одинаковая модель в каталоге и вне памяти, затем загруженная. Сравнить холодный и тёплый запросы, отсутствие статистики на промежуточном событии и обрыв до финала. Изучить [сообщение о потере вызова инструмента](../08_Команды.md) для точной модели.

<a name="e04"></a>
### E04 · повторная сверка 16.12.2026 17:59 ЕКБ
Ollama b0741f3: tags — каталог, ps — загруженные модели. Сопоставлять имя и digest; size_vram не метрика запроса. Итоговый done даёт время и счётчики; при обрыве не подставлять нули. Отдельно измерять время до thinking и видимого content. Холодный/тёплый контроль и обрыв ещё впереди.

**Доказательства.** [Каталог](https://docs.ollama.com/api/tags) · [в памяти](https://docs.ollama.com/api/ps) · [парсер и границы метрик](https://github.com/ollama/ollama/blob/b0741f3afda6eb4416849462805206a3937a5589/server/routes.go#L3430-L3453) · [источник ps](https://github.com/ollama/ollama/blob/b0741f3afda6eb4416849462805206a3937a5589/server/routes.go#L2860-L2906) · [формат ответа](https://docs.ollama.com/api/chat). Фактических наблюдений с нашего сервиса нет.

<a id="m01-20261218-review"></a>
### M01 · разрыв потока Ollama v0.40.23 · 18.12.2026 09:00 ЕКБ

В [коде v0.40.23](https://github.com/ollama/ollama/blob/eaa0a17dfbf61ef062452e45f676c4d8ccc30803/llm/llama_server.go#L1966-L1990) конец внутреннего потока GGUF без финала — ошибка. [Тест совместимого /v1/completions](https://github.com/ollama/ollama/blob/eaa0a17dfbf61ef062452e45f676c4d8ccc30803/server/routes_generate_test.go#L195-L279): отказ до текста даёт HTTP 500, после текста — HTTP 200, частичный текст, ошибка и [DONE]. Маркер завершает передачу, не отменяет ошибку. Для Client сохранять показанный текст и состояние сбоя, не писать нули за отсутствующие метрики. [Client №223](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Client_Ultra_LLM/chat_client.py#L190-L224) различает NDJSON error/done, но это не проверка входного SSE или других маршрутов Ollama. [#17272](https://github.com/ollama/ollama/issues/17272) относится к ограничению контекста в /api/chat, другой случай. Дешёвый тест после согласования: три фиктивных потока (ошибка до текста, ошибка после текста, штатный финал), без повторного запроса. Запусков нет.

<a id="m01-20261219-review"></a>
### M01 · Ollama: точные числа схемы инструментов · сверка 19.12.2026

[Ollama v0.40.24](https://github.com/ollama/ollama/releases/tag/v0.40.24) · [#20564](https://github.com/ollama/ollama/pull/20564/files). В `/v1/responses` декодер сохраняет числа схемы до преобразования в native schema. Регрессия содержит default 9007199254740993, maximum и дробный multipleOf, включая namespace. Это не гарантия точности всех JSON-полей, параметров от модели или клиента. [Bridge №223](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Client_Ultra_LLM/bridge_runtime.py#L141-L152) объявляет tool calling unsupported; используемый маршрут и версия не подтверждены. После согласования сравнить числа до и после адаптера на фиктивной схеме без модели. Если число округлено на клиенте, сервер его не восстановит. Сверка кода, не запуск.
