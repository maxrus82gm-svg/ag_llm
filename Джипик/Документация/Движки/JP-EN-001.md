# JP-EN-001 · Colibri 2.1.0

[Выбор движка](../07_Движки.md) · [Метрики](../04_Матрица%20параметров%20и%20телеметрии.md) · [Очередь](../06_Очередь.md) · 16.12.2026 · запуск не проводился

**E03 · контрольный вариант.** В [исходниках №223](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Manager_Ultra_LLM/control_runtime.py#L37-L124) есть ColibriBackend и управление экземплярами. [ColibriAdapter](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Manager_Ultra_LLM/engine_telemetry.py#L14-L67) проецирует данные наблюдения для разрешённых слотов. Его метод `observe` сам по себе ещё не реализует запуск другого движка.

## Настройки

В [проверке поставки](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Manager_Ultra_LLM/colibri2_runner.py#L351-L373) закреплена версия 2.1.0. В [коде подготовки запуска](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Manager_Ultra_LLM/colibri2_runner.py#L490-L564) проверь `--ctx` (контекст в токенах), `--ngen` (предел генерации), `--gpu` (выбор устройства), `--ram` (параметр кеша). Число CPU-потоков задаётся через окружение. Изменение профиля само по себе не меняет уже запущенный процесс. Полная карта, ограничения и наблюдения — [№24](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Documents/24_Настройка%20и%20оптимизация%20запуска%20LLM.md).

## Поток и наблюдение

Client читает поток Manager, см. [общий контракт](../07_Движки.md). Для совпадающего `instance_id` смотри `request.current_tok_s`, `request.request_mean_tok_s`, `request.first_token_s`, `request.prompt_tokens` и `request.output_tokens`. Память в `memory_gib` разделена по типам. Данные памяти старше 20 секунд отбрасываются именно в данном коде. Не переносить этот порог на другие источники без проверки.

## Что передать

Для 05A выясни, что можно определить в чистой поставке без старых профилей и служебных файлов. Сравни требования к Qwen3.6 и KAT-Coder отдельно. Проверь готовность по версии, модели и слоту. Для будущего теста нужны один ответ через Client, остановка, повторный старт и отсутствие старых показателей у нового экземпляра. Живой запуск требует решения владельца.

<a name="e03"></a>
### E03 · повторная сверка 16.12.2026 17:59 ЕКБ
Readiness удостоверяет процесс и API ID, не применённые CPU-потоки и CUDA Chain. №24 фиксирует старый экземпляр KAT (2 потока после сохранения 26 и рестарта Manager). Runner готовит окружение до старта. 05A не найден; контроль одного слота после явной замены экземпляра открыт.

**Доказательства.** [№24: семантика и effective](<https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Documents/24_Настройка%20и%20оптимизация%20запуска%20LLM.md#L7-L31>), [runner: параметры](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Manager_Ultra_LLM/colibri2_runner.py#L518-L559), [runner: readiness](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Manager_Ultra_LLM/colibri2_runner.py#L632-L639), [явный restart](https://github.com/maxrus82gm-svg/local_LLM/blob/8a05f1ae67f6fc28ea73795100bbd324830a1695/Manager_Ultra_LLM/restart_runtime.py#L1-L5), [upstream Chain v2.1.0](https://github.com/JustVugg/colibri/blob/v2.1.0/docs/qwen36-cuda-tier.md). Документ 05A в целевом срезе не идентифицирован; полную матрицу не утверждаем.
