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

<a name="bp-03-array-add"></a>
### BP-03 · Add и Add Unique: дубликат и возвращаемый индекс · 17.12.2026 · 15:30 ЕКБ

**UE 5.8 / 5.9, декларации.** [UKismetArrayLibrary 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary) отдельно показывают `Array_Add` и `Array_AddUnique` как BlueprintCallable CustomThunk категории Utilities → Array. Оба принимают изменяемый `TargetArray` и `NewItem` зависимого типа и возвращают `int32`. Это разные действия; показанный C++ тип массива не доказывает ограничение Blueprint целыми числами. Точная Blueprint-страница 5.8 при прямой повторной проверке недоступна, декларация 5.8 не подтверждает значение результата на дубликате.

**UE 5.9, Blueprint.** [Add](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/Add) документирует добавление элемента и индекс новой позиции. [Add Unique](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/AddUnique) документирует добавление только нового элемента, индекс добавленной позиции либо `INDEX_NONE`, если элемент уже был. Оба имеют Exec In/Out, wildcard-входы массива и элемента, целочисленный результат. Exec Out не говорит, что размер вырос. Значение для дубликата пока только документировано: не подменять поведение узла справочником [C++ TArray](https://dev.epicgames.com/documentation/en-us/unreal-engine/array-containers-in-unreal-engine), который объясняет сравнение элементов по равенству для контейнера, а не семантику возвращаемого пина K2.

**Следующая проверка.** После отдельного разрешения и Possess в каждой сборке взять одинаковый начальный массив с одним целым значением, добавить его же каждым узлом в отдельной копии и затем добавить новое значение. Сравнить длину, содержимое и возвращаемый индекс после каждого шага. При расхождении сохранить версию, источник и фактический результат отдельно; не маркировать изменение версии заранее. Без запуска, счётчики не менялись.

<a name="bp-03-array-append"></a>
### BP-03 · Append Array: изменение целевого массива, а не новый выход · 17.12.2026 · 16:30 ЕКБ

**UE 5.8.** [Паспорт Blueprint Append Array](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/Array/AppendArray) имеет заголовок 5.8: категория Utilities → Array, библиотека Kismet Array Library; входы `In`, `Target Array`, `Source Array`; единственный выход `Out` (Exec). Оба входа массива указаны как wildcard. [API 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?application_version=5.8) уточняет: `UKismetArrayLibrary::Array_Append`, `BlueprintCallable`, `CustomThunk`, изменяемый `TargetArray`, константный `SourceArray`, результат `void`; метаданные связывают тип второго массива с первым. Показанный C++ тип не следует выдавать за ограничение Blueprint целыми числами.

**UE 5.9.** [API 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary) отдельно подтверждает те же параметры, метаданные и `void`. Отдельная [страница Blueprint с параметром 5.9](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/Array/AppendArray?application_version=5.9) не загрузилась; доступный паспорт помечен 5.8. Для 5.9 пины установленного узла, фильтр и соединения остаются непроверенными. По декларациям различия не выявлены, не считать это полным сравнением.

**Для каталога.** Узел дописывает исходный массив к целевому; не искать выход массива и не путать с [Make Array](COVERAGE.md#bp-03-make-array), который строит значение из элементов. Если оба входных массива нужно сохранить, назначить копию первого отдельной переменной, вызвать Append Array с этой переменной как Target Array, и читать её после Exec Out. Отличие направления важно: источник и назначение не симметричны. Пины не подтверждают глубокого копирования объектов.

**Следующая проверка.** После разрешения и первой пробы Possess в каждой сборке взять разные переменные с массивами `[1, 2]` и `[2, 3]`. Проверить меню/соединение от типизированного массива, затем отдельно зафиксировать значения обеих переменных, длину и порядок после выполнения. Ожидание для проверки: `[1, 2, 2, 3]` в Target и неизменный Source, не результат прогона. Поведение при одном массиве на обоих входах не выводить из декларации. Реестр и счётчики не менялись.

**Уточнение 17:30 ЕКБ.** Прямой [Blueprint-паспорт Append Array 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/AppendArray) открылся с заголовком 5.9 и подтвердил `In`, wildcard `Target Array` / `Source Array` и единственный Exec `Out`. Версионный параметр в прежней ссылке не сработал, но пробел паспортов закрыт; поведения установленного узла это не подтверждает.

<a id="bp-03-array-remove"></a>
### BP-03 · Remove Item и Remove Index: значение, позиция и результат · 17.12.2026 · 17:30 ЕКБ

**UE 5.8.** [API UKismetArrayLibrary 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?application_version=5.8) подтверждает две `BlueprintCallable` / `CustomThunk` операции в Utilities → Array. `Array_RemoveItem` принимает изменяемый `TargetArray` и `Item`, тип которого связан с массивом, удаляет все совпадения и возвращает `bool`. Отдельный Blueprint-паспорт по старой ссылке из выдачи при открытии уже показал 5.9, поэтому точные подписи пинов 5.8 для этой операции отдельно не подтверждены. `Array_Remove` принимает изменяемый `TargetArray` и `IndexToRemove` (`int32`), возвращает `void`. [Blueprint Remove Index 5.8](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/Array/RemoveIndex?lang=en-US) показывает `In`, wildcard `Target Array`, целочисленный `Index to Remove` и только `Out`.

**UE 5.9.** [API UKismetArrayLibrary 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary) отдельно подтверждает те же декларации. [Blueprint Remove Item 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/RemoveItem) показывает `In`, wildcard `Target Array` и `Item`, а на выходе `Out` и Boolean `Return Value`: был ли удалён хотя бы один элемент, не число удалённых и не индекс. [Blueprint Remove Index 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/RemoveIndex) показывает `In`, wildcard `Target Array`, integer `Index to Remove` и только `Out`. C++ тип массива в декларациях не означает, что Blueprint принимает исключительно `int32`-массивы. По сверенным полям отличия версий не выявлены; меню и соединения не проверены.

**Для вызова.** Когда известен элемент и нужно убрать все его вхождения, использовать Remove Item. Если нужно убрать один элемент в известной позиции, сначала проверить эту позицию через [Is Valid Index](COVERAGE.md#bp-03-array-index-write) на том же массиве и вызвать Remove Index. Exec Out не подтверждает успех. При удалении из середины прежние позиции нельзя считать стабильными: перепроверяй индекс перед следующим обращением. Сдвиг для обоих узлов описан в [старом Blueprint-руководстве 4.27](https://dev.epicgames.com/documentation/unreal-engine/array-nodes?application_version=4.27), но это не наблюдение на 5.8/5.9. Ни реакцию Blueprint на неверный индекс, ни фактический порядок в целевых сборках не переносить из C++ TArray.

**Следующая проверка.** После отдельного разрешения и первой пробы Possess в каждой сборке взять отдельные копии `[7, 3, 7, 4]`: удалить значение 7 и отдельно позицию 2, затем проверить отсутствующее значение и фиксацию сдвига по содержимому. Проверку неверного индекса, если понадобится, фиксировать отдельно как диагностический сценарий, а не как рекомендацию к вызову. В каждом случае различать меню от пина, ответ схемы и результат выполнения. Редактор не запускался, показатели реестра без изменений.
