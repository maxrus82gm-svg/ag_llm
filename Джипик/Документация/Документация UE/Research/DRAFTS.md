# Черновики · База знаний Unreal Engine

[Очередь](QUEUE.md) · [Чистовые итоги](SUMMARY.md). Одна запись на ID, с версией и двумя границами: что говорит источник и что действительно проверено. Сохраняй незавершённое, не имитируй прогоны. Первая запись перенесена из общего №10 без повторного исследования.

<a name="ue-01"></a>
**UE-01 · 16.12.2026 · Джипик · UE 5.8 / 5.9 · на сверке**<br>
**Вопрос и результат.** Создан пилот из девяти стабильных ID в отдельных JSONL по версиям. Для 5.9 пока есть два прямых соответствия на конкретных поверхностях; остальные не подтверждены.<br>
**Доказательства.** [Входы Epic и лицензии](../Sources/README.md) · [C++ SetActorRotation 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor/SetActorRotation?lang=en-US) · [Blueprint Add Local Rotation 5.9](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Transformation/AddLocalRotation?lang=en-US).<br>
**Самопроверка.** Одноимённые MTF и Editor Utility не засчитаны как Runtime. Полный архив и разрешение на массовый сбор не подтверждены. Редактор не запускался.<br>
**Дальше.** UE-02: дополнить прямые источники 5.9, проверку параметров, альтернативы Scale и затем подготовить контрольный раздел к проверке.

