# JP-EN-004 · LM Studio

[Выбор движка](../07_Движки.md) · [Метрики](../04_Матрица%20параметров%20и%20телеметрии.md) · [Очередь](../06_Очередь.md) · 16.12.2026 · запуск не проводился

**E05 · соединение с действующим сервером.** Начать с [нативного REST API](https://lmstudio.ai/docs/developer/rest), ветку совместимости с OpenAI учитывать отдельно. Версия установленного сервера неизвестна.

- [GET /api/v1/models](https://lmstudio.ai/docs/developer/rest/list) даёт доступные модели и данные загруженных экземпляров. Различай `max_context_length` модели и `context_length` экземпляра. Проверь несколько экземпляров одной модели.
- [POST /api/v1/models/load](https://lmstudio.ai/docs/developer/rest/load) принимает `context_length`. Проверяй реально применённые параметры. [Выгрузка](https://lmstudio.ai/docs/developer/rest/unload) — операция над экземпляром. Перед ней нужны права и проверка владельца.
- В [POST /api/v1/chat](https://lmstudio.ai/docs/developer/rest/chat) указываются `model` и `input`. Отдельно проверяй `max_output_tokens`, `temperature`, режим рассуждения и `previous_response_id`. Не дублируй уже сохранённую историю.
- [События SSE](https://lmstudio.ai/docs/developer/rest/streaming-events) — `chat.start`, затем при наличии `reasoning.delta` и `message.delta`, в конце `chat.end` с собранным результатом. Сверить финальный текст с накопленным, не дописывать повторно. Хранить `model_instance_id`.
- В `stats` доступны `input_tokens`, `total_output_tokens`, `reasoning_output_tokens`, `tokens_per_second` и `time_to_first_token_seconds`. Не добавляй reasoning к total без проверки семантики. Для совместимого API заново проверь наличие полей.

**Сигнал сообщества.** [#1868](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/1868), Windows 0.4.12 Build 1, Qwen3.6-35B-A3B, открыто на дату сверки. Автор сообщает, что аргументы инструмента не дробятся в совместимом API. Проверить единую порцию и несколько порций на текущей версии. На native API вывод не переносить.

<a name="e05"></a>
### E05 · сверка 16.12.2026

**Результат.** Native `POST /api/v1/chat`: видимый текст строится из `message.delta`, рассуждения отдельно. `chat.end.result` — уже агрегированный ответ с `output` и `stats`: сверить/заменить черновик, не дополнять его агрегатом. Сохранить `model_instance_id`. При EOF до финала текст незавершён. После события `error` возможен `chat.end` с частичным результатом: не повышать статус до успеха только из-за финального события.<br>
**Доказательства.** [События](https://lmstudio.ai/docs/developer/rest/streaming-events) · [Native chat](https://lmstudio.ai/docs/developer/rest/chat) · [версия и API](https://lmstudio.ai/docs/developer/rest) · [совместимый Chat Completions](https://lmstudio.ai/docs/developer/openai-compat/chat-completions). Независимого замера двух контрактов на нашей версии нет.<br>
**Самопроверка.** Native сообщает `input_tokens`, `total_output_tokens`, `reasoning_output_tokens`, `tokens_per_second`, `time_to_first_token_seconds`. Последнее не равно времени Client до первого видимого текста. Для совместимого `/v1/chat/completions` не обещать native stats или финальный usage: `prompt_tokens`/ `completion_tokens` учитывать только при наличии и после проверки границ учёта. Не складывать total и reasoning, и не подменять отсутствие нулём.<br>
**Проверка после согласования.** После согласования на одной уже загруженной модели снять обе формы ответа, обычный конец и обрыв, отключив сохранение истории там, где это поддерживается. Проверить, что финальный текст появляется один раз, отдельно замерить первый видимый текст и сверить доступные счётчики. Перенести в [EN-004](Движки/JP-EN-004.md), далее V04.
