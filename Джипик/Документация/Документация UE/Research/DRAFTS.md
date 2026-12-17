# Черновики · База знаний Unreal Engine

[Очередь](QUEUE.md) · [Чистовые итоги](SUMMARY.md). Одна запись на ID, с версией и двумя границами: что говорит источник и что действительно проверено. Сохраняй незавершённое, не имитируй прогоны. Первая запись перенесена из общего №10 без повторного исследования.

<a name="ue-01"></a>
**UE-01 · 16.12.2026 · Джипик · UE 5.8 / 5.9 · на сверке**<br>
**Вопрос и результат.** Создан пилот из девяти стабильных ID в отдельных JSONL по версиям. Для 5.9 пока есть два прямых соответствия на конкретных поверхностях; остальные не подтверждены.<br>
**Доказательства.** [Входы Epic и лицензии](../Sources/README.md) · [C++ SetActorRotation 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor/SetActorRotation?lang=en-US) · [Blueprint Add Local Rotation 5.9](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Transformation/AddLocalRotation?lang=en-US).<br>
**Самопроверка.** Одноимённые MTF и Editor Utility не засчитаны как Runtime. Полный архив и разрешение на массовый сбор не подтверждены. Редактор не запускался.<br>
**Дальше.** UE-02: дополнить прямые источники 5.9, проверку параметров, альтернативы Scale и затем подготовить контрольный раздел к проверке.

<a name="ue-02"></a>
**UE-02 · 16.12.2026 11:29 UTC+5 · Джипик · UE 5.9 · ручной проход, на сверке**<br>
**Результат.** Все девять пилотных операций теперь сопоставлены с Runtime-классами или Kismet в версионной документации Epic. У ранее неподтверждённых семи есть прямое свидетельство C++/Blueprint, независимо от одноимённых узлов MTF. Ниже — черновые соответствия, не утверждённые карточки.<br>
**Доказательства.** [AActor 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor#L1309-L1393) · [USceneComponent 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/USceneComponent#L572-L612) · [Math Library: Look at](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetMathLibrary#L1196-L1199) · [RInterp](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetMathLibrary#L3595-L3608).<br>
**Самопроверка.** Не переносил пины, defaults или типы возврата из Python 5.8 в 5.9. Привязка к Python 5.9, точные defaults, поведение Sweep у вращения и связь с MCP пока не подтверждены. Испытаний редактора не было.<br>
**Дальше.** В следующий трёхчасовой проход повторно открыть точные страницы, разделить Blueprint/C++ и перенести подтверждённое в JSONL 5.9; 5.8 не трогать. Затем дополнить пакет UE-03 для проверки.

| ID | Runtime / Math в 5.9 | Что важно для импорта |
|---|---|---|
| JP-UE-TR-001, 003 | [AActor](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor#L1309-L1316): `K2_GetActorRotation` → `FRotator`; `K2_GetActorLocation` → `FVector`. | Входов кроме актора нет, результат относится к корневому компоненту, а не к дочернему мешу. |
| JP-UE-TR-002 | [`K2_SetActorRotation`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor#L1380-L1384): `FRotator` и флаг `bTeleportPhysics` → `bool`. | В C++ [`SetActorRotation`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor/SetActorRotation?lang=en-US) параметр телепортации имеет тип `ETeleportType`; не объединять сигнатуры. |
| JP-UE-TR-004, 005 | [`K2_SetActorLocation`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor#L1339-L1345) принимает `FVector`, [`K2_SetActorTransform`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor#L1386-L1393) — `FTransform`; обе имеют флаги sweep/teleport, результат попадания и `bool`. | Это Runtime `AActor`, не Editor Utility. |
| JP-UE-TR-006, 007 | [Add Local Rotation](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Transformation/AddLocalRotation?lang=en-US) прибавляет поворот в осях компонента. [`K2_SetWorldRotation`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/USceneComponent#L605-L612) принимает абсолютный мировой `FRotator`, флаги sweep/teleport и выход `FHitResult`, возврат `void`. | [`K2_SetRelativeRotation`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/USceneComponent#L572-L579) задаёт поворот относительно родителя, а не прибавляет угол к текущему. |
| JP-UE-TR-008, 009 | [`FindLookAtRotation`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetMathLibrary#L1196-L1199) берёт две точки; [`RInterpTo`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetMathLibrary#L3595-L3608) — текущий и целевой повороты, `DeltaTime` и `InterpSpeed`. | Обе возвращают вычисленный поворот, не меняют объект. Для постоянной угловой скорости отдельно рассмотреть `RInterpTo_Constant`. |

**Масштаб — кандидаты для следующей сверки.** [`SetActorScale3D`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor#L1625-L1628) задаёт мировой масштаб актёра; [`SetWorldScale3D`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/USceneComponent#L779-L782) — мировой масштаб компонента; [`SetRelativeScale3D`](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/USceneComponent#L705-L708) — масштаб относительно родителя. Все принимают вектор; возвращаемого значения нет. Это три разных операции, а не три имени одной карточки.
 
<a name="bp-01"></a>
**BP-01 · 16.12.2026 · Джипик · UE 5.8 / 5.9 · на сверке**<br>
**Результат.** Расширены исходные данные за пределы Transform: девять записей по коллизии, анимации, UMG, аудио, Niagara, материалам, инструментам графа и диагностике.<br>
**Доказательства.** [Оговорка о неполноте Blueprint API](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI) и [реестр действий Editor 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FBlueprintActionDatabase/GetAllActions); в каждой JSONL-записи указан точный источник.<br>
**Самопроверка.** Два `Set Scalar Parameter Value` относятся к разным владельцам, это не доказательство замены или изменения между версиями. Экспорт из Editor, значения по умолчанию и одновременный охват всех плагинов не проверены.<br>
**Дальше.** BP-02: продолжить пакет по Gameplay/Input/AI/Physics/Networking. BP-03: определить измеряемый охват editor export отдельно от открытых страниц.
 
<a name="bp-02a"></a>
**BP-02a · 16.12.2026 · Джипик · UE 5.8 / 5.9 · ручной пакет, на сверке**<br>
**Результат.** 29 операций 5.9 и 7 отдельно подтверждённых записей 5.8. В каждой новой записи есть действие, Target/владелец, контекст игрового графа или Editor, входы/выходы и краткий вызов. Связки создания актора и передачи управления в [памятке](CALLS.md).<br>
**Доказательства.** [Spawn Actor 5.9](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Game/SpawnActorfromClass) · [Possess 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AController/Possess?application_version=5.8) · [AI, 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/AIModule/UAIBlueprintHelperLibrary#L115-L130) · [UEditorActorSubsystem 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/UEditorActorSubsystem#L227-L234) · [обнаружение Unreal MCP](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor).<br>
**Самопроверка.** Операции Editor отделены от игровых; вызов Possess не заменён Spawn. Внутренний AddComponentByClass не выдан за прямой Blueprint-вызов, а 5.8 K2-класс Spawn не использован как доказательство точных пинов 5.8. Не подключались к редактору и не объявляли установленным какой-либо MCP toolset.<br>
**Дальше.** Перенести подтверждённые ограничения в чистовую, продолжить BP-02b и описать подтверждаемую схему выгрузки для BP-03.
 
<a name="bp-03"></a>
**BP-03 · 16.12.2026 12:00 UTC+5 · Джипик · UE 5.8 / 5.9 · исходники пилота, выгрузка NOT RUN**<br>
**Результат.** Отдельный редакторский модуль с явной командой; снимок зарегистрированных действий, ограниченная выборка шаблонов пинов и паспорт прогона. [Экспортёр и локальный протокол для Астры](RegistryExporter/README.md).<br>
**Доказательства.** [Реестр 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FBlueprintActionDatabase/GetAllActions) · [реестр 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FBlueprintActionDatabase) · [контекст палитры](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FBlueprintActionContext).<br>
**Самопроверка.** На доступной машине Linux Unreal не найден; C++ не компилировался, реестр и MCP не запрашивались. Девять синтетических тестов валидатора PASS, .uplugin разобран как JSON. [Машиночитаемый охват](RegistryExporter/coverage.jsonl): метрики реального прогона null, а не нули.<br>
**Дальше.** На чистом проекте собрать и запустить каждую версию отдельно, затем проверить матрицу графов и плагинов и снять фактические MCP-схемы. Не считать ID кандидат конкретного запуска окончательным ID базы.

<a name="bp-03-live"></a>
**BP-03 · 16.12.2026 12:25 UTC+5 · Джипик · реальный прогон 5.8.4 и 5.9.0**<br>
**Результат.** Оба изолированных C++ проекта собраны; архивы данных проверены, тестовые редакторы завершились. [Отчёт, ограничения и контрольные суммы](RegistryExporter/LIVE-20261216.md).<br>
**Самопроверка.** 48 720 и 58 085 записей без утверждения глобальной полноты. В 5.9 описано 121 MCP-наборов; прочитаны имена и схемы, не выполнялись изменяющие вызовы. После коррекции регистра категорий 11/11 тестов и обе проверки JSONL PASS.<br>
**Дальше.** Контроль изменяемых пинов Spawn Pawn на одинаковом классе в двух версиях и повторная сверка. Полные исходные материалы остаются локально на ПК.

<a name="bp-03-context"></a>
**BP-03 · пины и фильтр графа · 16.12.2026 · две реальные пробы**<br>
**Результат.** Spawn Actor: пустой снимок шаблона != сигнатура, размещённый узел 8 пинов до класса, 10 после класса Pawn. Тип результата сменился с Actor на выбранный подкласс. Delay пропускают Event Graph, но не Function Graph.<br>
**Доказательства.** [Сценарий и границы](RegistryExporter/CONTEXT-20261216.md) · [JSONL и хеши](RegistryExporter/context-results.jsonl).<br>
**Самопроверка.** Две установки, шесть выбранных действий в каждой, проверены только три графовых контекста без выделенного соединительного пина. Рабочий Unreal оставлен открытым. Ранние nil-pin asserts устранены и документированы.<br>
**Дальше.** Масштабировать проверку на выбранный пин, совместимость Target и специальные палитры; пока не принимать её за полное покрытие.

<a name="bp-03-selected-pin"></a>
**BP-03 · 16.12.2026 13:29 UTC+5 · выбранный пин и Target · документальная проверка 5.8 / 5.9**<br>
**Результат.** Разделяем три наблюдения: фильтр действия при выбранном пине; ответ схемы о соединении конкретных пинов размещённых узлов; ограничения выполнения. Для первых двух в обеих версиях документированы `FBlueprintActionContext.Pins` и `UEdGraphSchema_K2::CanCreateConnection`. Положительный ответ одного уровня не подменяет другой.<br>
**Источники.** Контекст [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FBlueprintActionContext?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FBlueprintActionContext); схема K2 [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2); ответы [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ECanCreateConnectionResponse?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ECanCreateConnectionResponse); сетевой авторитет Possess [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AController/Possess?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AController/Possess).<br>
**Контроль.** В одном тестовом K2 Event Graph для размещённого `Possess` проверить Controller→Target и Pawn→In Pawn, а также Actor→In Pawn и Pawn→Target. В фильтре менять только выбранный пин относительно прогона без него; для ответа схемы фиксировать порядок A/B, имена, направления, типы и уже имеющиеся связи. Сохранять точный ответ: прямое соединение, отказ, замена на A/B/обоих, преобразующий узел или повышение типа. Не сводить к true/false. Контроль замены связей требует отдельной пробы с уже связанной парой в тестовом графе.<br>
**Дальше.** Пары и результаты фильтра проверять раздельно в обеих сборках, не соединяя пины в ходе запроса и не запуская PIE. Режим сетевого авторитета отмечать как ограничение из документации, а не наблюдение. Контроль ещё не проводился. Перенос на UMG/AnimGraph/PCG требует явно назвать схему графа; результат K2 не распространять автоматически.

<a name="bp-03-graph-surfaces"></a>
**BP-03 · 16.12.2026 14:31 UTC+5 · специальные графы · документальная проверка**<br>
**Результат.** [API PCG 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/PCGEditor/UPCGEditorGraphSchema?application_version=5.8) показывает `UPCGEditorGraphSchema : UEdGraphSchema` и собственный `GetGraphContextActions`. [Справочник PCG 5.9](https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-framework-node-reference-in-unreal-engine) подтверждает отдельный PCG Graph, но страницу класса схемы именно для 5.9 подтвердить не удалось. Не переносить сигнатуру 5.8 в паспорт 5.9. [Уточнение 17.12: API схемы PCG 5.9 найден и сверён](COVERAGE.md#bp-03-pcg-cross-surface). [Инструкция PCG MCP 5.9](https://dev.epicgames.com/documentation/unreal-engine/working-with-pcg-and-llms-using-unreal-mcp-in-unreal-engine) требует отдельный плагин PCGToolset; это не подтверждает состав установленного набора или полноту палитры.<br>
**Контрпримеры.** [AnimGraph 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/AnimGraph/UAnimationGraphSchema?application_version=5.8) наследует K2, но это не доказывает совпадения меню с Actor Event Graph. Схема 5.9 отдельно не подтверждена. Widget Blueprint разделяет Designer и Graph в [5.8](https://dev.epicgames.com/documentation/unreal-engine/widget-blueprints-in-umg-for-unreal-engine?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/widget-blueprints-in-umg-for-unreal-engine): элементы раскладки не засчитывать как действия графа.<br>
**Дальше.** После выбранных пинов `Possess` открыть пустой PCG Graph в отдельных тестовых проектах, прочитать фактический класс схемы и наличие плагина, собрать меню без выделения и от одного типизированного пина. Сравнить с реестром по происхождению и контексту, не по одному отображаемому имени. Если пункт существует только в меню схемы, сохранить отдельно с происхождением `schema_menu`. Отсутствие в реестре не означает удаления. Нового запуска и чисел покрытия нет.

<a name="bp-03-umg-palette"></a>
_Перенесено после повторной сверки в [карту охвата](COVERAGE.md#bp-03-umg-palette)._

<a name="bp-03-animation-transition"></a>
_Перенесено после повторной сверки в [карту охвата](COVERAGE.md#bp-03-animation-transition)._

<a name="bp-03-handoff-status"></a>
**BP-03 · 16.12.2026 18:30 UTC+5 · проверка передачи пилота**<br>
[Исходный README](RegistryExporter/README.md) и [отчёт прогона](RegistryExporter/LIVE-20261216.md) согласованы по [фактической пробе Spawn/Pawn](RegistryExporter/CONTEXT-20261216.md) и инвентарю MCP: 5.9 снят, 5.8 не запрашивался. [Точка входа Астры](../Handoff/README.md#bp-03--что-уже-можно-передать-астре-как-пилот) разделяет доступные паспорта, локальные архивы и недостающие данные. Это сверка документов, без нового сбора, без отправки и без приёмки. Следующий разрешённый живой тест не меняется: выбранные пины Possess.

<a name="bp-03-niagara-scope"></a>
_Перенесено после повторной сверки в [карту охвата](COVERAGE.md#bp-03-niagara-scope)._

<a name="bp-03-rigvm-surfaces"></a>
_Перенесено после повторной сверки в [карту охвата](COVERAGE.md#bp-03-rigvm-surfaces)._

<a name="bp-03-menu-vs-filter"></a>
_Перенесено в [карту охвата](COVERAGE.md#bp-03-menu-vs-filter) после сверки 17.12.2026._

<a name="bp-03-pin-instance-defaults"></a>
_Перенесено в [карту охвата](COVERAGE.md#bp-03-pin-instance-defaults) после сверки 17.12.2026._

<a name="bp-03-implicit-target"></a>
_Перенесено в [карту охвата](COVERAGE.md#bp-03-implicit-target) после сверки 17.12.2026._

<a name="bp-03-pcg-cross-surface"></a>
Сверено 17.12.2026 в 03:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-pcg-cross-surface).

<a name="bp-03-material-graph"></a>
Сверено 17.12.2026 в 03:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-material-graph).

<a name="bp-03-module-state"></a>
Сверено 17.12.2026 в 03:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-module-state).

<a name="bp-03-pcg-action-sources"></a>
Сверено 17.12.2026 в 06:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-pcg-action-sources).

<a name="bp-03-metasound-surfaces"></a>
Сверено 17.12.2026 в 06:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-metasound-surfaces).

<a name="bp-03-enhanced-input-assets"></a>
Сверено 17.12.2026 в 06:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-enhanced-input-assets).

<a name="bp-03-ability-tasks"></a>
Сверено 17.12.2026 в 09:30 ЕКБ → [проверенный результат](COVERAGE.md#bp-03-ability-tasks).

<a name="bp-03-mcp-discovery-evidence"></a>
Сверено 17.12.2026 в 09:30 ЕКБ → [проверенный результат](CALLS.md#mcp-evidence).

<a name="bp-03-macro-instance"></a>
Сверено 17.12.2026 в 09:30 ЕКБ → [проверенный результат](COVERAGE.md#bp-03-macro-instance).

<a id="bp-03-interface-call-variants"></a>
- Интерфейс: декларация, реализация и форма вызова: [перенесено после сверки в карту охвата](COVERAGE.md#bp-03-interface-call-variants).

<a id="bp-03-dispatcher-actions"></a>
- Event Dispatcher: свойство, операции и обработчики: [перенесено после сверки в карту охвата](COVERAGE.md#bp-03-dispatcher-actions).

<a id="bp-03-variable-scope"></a>
- Переменная: операция Get/Set, объявление и размещённый узел: [перенесено после сверки в карту охвата](COVERAGE.md#bp-03-variable-scope).

<a id="bp-03-array-get"></a>
Сверено 17.12.2026 в 15:30 ЕКБ → [Array Get](COVERAGE.md#bp-03-array-get).

<a id="bp-03-array-index-write"></a>
Сверено 17.12.2026 в 15:30 ЕКБ → [Is Valid Index / Set Array Elem](COVERAGE.md#bp-03-array-index-write).

<a id="bp-03-make-array"></a>
Сверено 17.12.2026 в 15:30 ЕКБ → [Make Array](COVERAGE.md#bp-03-make-array).

<a id="bp-03-array-add"></a>
Сверено 17.12.2026 в 18:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-array-add). Исходный черновик сохранён в истории Git.

<a id="bp-03-array-append"></a>
Сверено 17.12.2026 в 18:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-array-append). Исходный черновик сохранён в истории Git.

<a id="bp-03-array-remove"></a>
Сверено 17.12.2026 в 18:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-array-remove). Исходный черновик сохранён в истории Git.

<a id="bp-03-array-insert-resize"></a>
### BP-03 · Insert и Resize: позиция и новая длина · 17.12.2026 · 18:30 ЕКБ

**UE 5.8.** [Декларации UKismetArrayLibrary](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?application_version=5.8): `Array_Insert` принимает изменяемый `TargetArray`, зависимый `NewItem` и `Index` (`int32`); `Array_Resize` принимает изменяемый `TargetArray` и `Size` (`int32`). Обе BlueprintCallable CustomThunk, категория Utilities → Array, возвращают `void`. Индексированные копии Epic с заголовком 5.8 показывают Exec In/Out и wildcard-массив, у Insert также wildcard New Item и integer Index, у Resize — только integer Size сверх массива. Прямые [Insert](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/Insert) и [Resize](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/Resize) сейчас открываются с заголовком 5.9; отдельный стабильный адрес двух паспортов 5.8 не подтверждён.

**UE 5.9.** [Декларации UKismetArrayLibrary](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary) показывают те же параметры и метаданные. Прямой [Blueprint Insert](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/Insert): `In`, wildcard `Target Array` и `New Item`, integer `Index`, только `Out`. Прямой [Blueprint Resize](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/Resize): `In`, wildcard `Target Array`, integer `Size`, только `Out`. Нет возврата индекса, нового массива или признака успеха. Из декларации CustomThunk нельзя выводить ограничение wildcard целочисленным типом.

**Для вызова.** Insert вставляет перед имеющимся элементом на выбранной позиции, не заменяет элемент как [Set Array Elem](COVERAGE.md#bp-03-array-index-write) и не задаёт длину. Для обычного добавления в конец выбрать [Add](COVERAGE.md#bp-03-array-add), не полагаться на допустимость `Index == Length` у Insert без проверки. Resize меняет число элементов, не резервирует только память. [Руководство Blueprint 4.27](https://dev.epicgames.com/documentation/unreal-engine/array-nodes?application_version=4.27) поясняет: при сокращении отбрасывается хвост, при увеличении появляются новые позиции в конце. Это старый источник; фактическое содержимое при росте по типам, отрицательный Size и реакция на неверный Index в 5.8.4 / 5.9.0 пока не проверены. Если старые элементы нужны, не сокращать исходный массив без копии.

**Следующая проверка.** После отдельного решения и пробы Possess в каждой сборке взять отдельные копии `[10, 20, 30]`: Insert значения 99 на позицию 1; Resize до 2 и отдельно до 5. Измерить длину, порядок и значения после операции. Для роста типизированной структуры проверить также экземпляр с отличимым заданным default; не подставлять ноль или None по аналогии. Отдельно записать меню от пина, ответ схемы и результат исполнения. Редактор и MCP не запускались; счётчики не менялись.

<a id="bp-03-array-contains-find"></a>
### BP-03 · Contains Item и Find Item: признак наличия и первая позиция · 17.12.2026 · 19:30 ЕКБ

**UE 5.8.** [Декларации UKismetArrayLibrary](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?application_version=5.8) подтверждают: `Array_Contains` возвращает `bool`, `Array_Find` — `int32` с индексом первого совпадения. Оба читают константный `TargetArray`, тип `ItemToFind` связан с массивом, метаданные включают BlueprintPure, CustomThunk, BlueprintThreadSafe. Это Kismet Array Library → Utilities → Array. Индексированные копии Epic с заголовком 5.8 показывают wildcard `Target Array` / `Item to Find`, только выход значения, для Find Item при отсутствии `-1`. При прямом открытии ссылки меняют версию или недоступны; стабильные Blueprint-паспорта 5.8 отдельно не подтверждены. Само значение `-1` не следует из декларации C++.

**UE 5.9.** [Декларации UKismetArrayLibrary](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary) показывают те же сигнатуры и метаданные. Прямые Blueprint-паспорта [Contains Item](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/ContainsItem) и [Find Item](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/FindItem) открылись с заголовком 5.9. В обоих wildcard-входы `Target Array` и `Item to Find`, нет Exec. `Return Value` у Contains Item — Boolean, у Find Item — integer, первая позиция либо `-1`. Не переносить показанный в CustomThunk C++ тип массива на все Blueprint-вызовы.

**Для вызова.** Если нужен только ответ «есть ли», брать Contains Item. Если нужна первая позиция, использовать Find Item и проверить индекс на том же массиве через [Is Valid Index](COVERAGE.md#bp-03-array-index-write) перед Get или Remove Index. Если массив изменился, поиск надо повторить: прежний индекс может всё ещё быть допустимым, но указывать уже на другой элемент. Ноль — действительная позиция, не отсутствие. Find Item не возвращает найденное значение или все совпадения; Contains Item не следует из метаданных C++ `TArray` для произвольных типов.

**Следующая проверка.** После отдельного решения и первой пробы Possess в каждой сборке взять `[7, 3, 7]`, запросить 7, 3 и 8. Ожидания по документам: `true/0`, `true/1`, `false/-1`. Сверить появление в меню от типизированного пина, ответ схемы и результат отдельно. Правила сравнения для структур и ссылок, набор доступных графов и значения в этих сборках не измерялись. Редактор и MCP не запускались; счётчики не менялись.

<a id="bp-03-array-length-last-empty"></a>
### BP-03 · Length, Last Index и Is Empty: размер, позиция, пустота · 17.12.2026 · 20:30 ЕКБ

**UE 5.8.** [Декларации UKismetArrayLibrary](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?application_version=5.8) подтверждают: `Array_Length` и `Array_LastIndex` возвращают `int32`, `Array_IsEmpty` — `bool`. Все принимают только константный `TargetArray`, отмечены BlueprintPure, CustomThunk и BlueprintThreadSafe, категория Utilities → Array. В индексированных копиях Epic с заголовком 5.8 указан wildcard Target Array и выход результата без Exec. При повторном открытии эти ссылки переключались на 5.9 или не выдавали паспорт 5.8.

**UE 5.9.** [Декларации UKismetArrayLibrary](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary) подтверждают те же поля. Прямые Blueprint-паспорта [Length](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/Length), [Last Index](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/LastIndex), [Is Empty](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/IsEmpty) открылись с заголовком 5.9: один wildcard-вход и только `Return Value` (integer, integer, Boolean соответственно). Length считает элементы, Last Index даёт позицию последнего, Is Empty проверяет отсутствие элементов. Это узлы Kismet Array Library, не одноимённые операции Set/Map.

**Безопасное применение.** У массива с элементами позиции начинаются с 0 и последний индекс на единицу меньше Length; перед чтением или удалением последнего элемента проверить `Is Empty == false` или валидность индекса на том же массиве. У пустого массива валидного последнего индекса нет; точное возвращаемое число в 5.8.4 и 5.9.0 не подтверждено. Не переносить `-1` из [Find Item](DRAFTS.md#bp-03-array-contains-find) и не переносить `0` из описания [C++ вспомогательного API 5.5](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/Kismet/UKismetArrayLibrary?application_version=5.5) для сообщений об ошибках. Если массив содержит одну пустую объектную ссылку, «есть позиция» и «ссылка валидна» остаются отдельными проверками; Length не фильтрует слоты по состоянию ссылки.

**Следующая проверка.** После отдельного решения и пробы Possess в каждой сборке отдельно посмотреть типизированные `[]`, `[7]` и `[7, 3]`. Проверить меню от массива, затем ответ схемы, затем Length/Last Index/Is Empty; число из Last Index для пустого массива записать отдельно и не передавать его в Get. Отдельно проверить массив объектных ссылок с одним незаполненным слотом. Редактор и MCP не запускались; счётчики не менялись.
