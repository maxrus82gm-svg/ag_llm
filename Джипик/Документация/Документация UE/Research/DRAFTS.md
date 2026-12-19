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
[Insert и Resize](COVERAGE.md#bp-03-array-insert-resize) перенесены в карту охвата после повторной сверки 17.12.2026.

<a id="bp-03-array-contains-find"></a>
[Contains Item и Find Item](COVERAGE.md#bp-03-array-contains-find) перенесены в карту охвата после повторной сверки 17.12.2026.

<a id="bp-03-array-length-last-empty"></a>
[Length, Last Index и Is Empty](COVERAGE.md#bp-03-array-length-last-empty) перенесены в карту охвата после повторной сверки 17.12.2026.

<a id="bp-03-array-filter-class"></a>
_Перенесено после сверки 18.12.2026: [Filter Array: фильтр по классу Actor](COVERAGE.md#bp-03-array-filter-class)._

<a id="bp-03-array-clear-reverse"></a>
_Перенесено после сверки 18.12.2026: [Clear и Reverse: меняют переданный массив](COVERAGE.md#bp-03-array-clear-reverse)._

<a id="bp-03-array-identical"></a>
_Перенесено после сверки 18.12.2026: [Identical: сравнение двух массивов](COVERAGE.md#bp-03-array-identical)._

<a id="bp-03-array-swap"></a>
Перенесено после сверки 18.12.2026 в 03:30 ЕКБ → [Swap Array Elements](COVERAGE.md#bp-03-array-swap). Исходный черновик сохранён в истории Git.

<a id="bp-03-array-shuffle"></a>
Перенесено после сверки 18.12.2026 в 03:30 ЕКБ → [Shuffle / Shuffle from Stream](COVERAGE.md#bp-03-array-shuffle). Исходный черновик сохранён в истории Git.

<a id="bp-03-array-random-item"></a>
**BP-03 · Random Array Item / Random Array Item from Stream · 18.12.2026 04:30 ЕКБ · черновик**

- **C++ 5.8 и 5.9.** В `UKismetArrayLibrary` (Engine, `Utilities|Array`) есть `Array_Random` и `Array_RandomFromStream`: оба `BlueprintPure`, `CustomThunk`, возвращают `void`, имеют вход `TargetArray` по const-ссылке и отдельные выходы `OutItem`, `OutIndex`. У второго дополнительный параметр `FRandomStream& RandomStream`. В нативной декларации `int32` у `OutItem` не задаёт универсальный тип Blueprint: метаданные связывают его с типом элемента массива. [C++ 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?application_version=5.8) · [C++ 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?lang=en-US).
- **Blueprint 5.8.** Обе прямые страницы показывают wildcard `Target Array`, wildcard `Out Item` и целочисленный `Out Index`; у варианта From Stream также вход `Random Stream` (struct). Exec не указан. Для пустого массива документирован `Out Index = -1`, но значение `Out Item` не задано. [Random Array Item 5.8](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/Array/RandomArrayItem) · [Random Array Item from Stream 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/RandomArrayItemfromStream).
- **Blueprint 5.9.** Прямая страница обычного узла подтверждает те же вход и два выхода, включая `-1` на пустом массиве. Страница From Stream вернулась с заголовком 5.8, а явный параметр 5.9 не открылся. Для From Stream в 5.9 пока подтверждена только нативная декларация; точные пины и пустой случай по паспорту 5.9 остаются открытыми. [Random Array Item 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/RandomArrayItem).
- **Как применять.** Для случайного выбора из списка объектов подать типизированный массив и проверить индекс перед использованием выбранного объекта. Для одного согласованного выбора в нескольких ветках сохранить значения, не полагаться на однократное вычисление чистого узла. Это рекомендация, не результат прогона.
- **Следующая проверка.** Отдельно записать тип/значение `Out Item` и индекс на пустом массиве и на массиве из одного элемента, связность двух выходов при разных потребителях и состояние потока до/после обычного вызова и пустого случая. Редактор не запускался. Не считать переход состояния или совпадение последовательностей между сборками доказанным. Первая живая проба остаётся `Possess`.

<a id="bp-03-array-sort"></a>
**BP-03 · типизированная сортировка массивов · 18.12.2026 05:30 ЕКБ · черновик**

- **C++ 5.8 и 5.9.** В Engine, `UKismetArrayLibrary`, категория `Utilities|Array|Sort`, обе страницы перечисляют шесть отдельных функций, а не одну wildcard-сортировку: Sort Byte Array / `SortByteArray` (uint8), Sort Float Array / `SortFloatArray` (double), Sort Integer Array / `SortIntArray` (int32), Sort Integer64 Array / `SortInt64Array` (int64), Sort Name Array / `SortNameArray` (FName), Sort String Array / `SortStringArray` (FString). Все `BlueprintCallable`: меняемый типизированный массив по ссылке, результат `void`, дополнительные `bStableSort` и `EArraySortOrder` в AdvancedDisplay. Только Name добавляет `bLexicalSort`. [C++ 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?application_version=5.8) · [C++ 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetArrayLibrary?lang=en-US).
- **Blueprint 5.8.** Прямые паспорта [Integer](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Array/Sort/SortIntegerArray), [Float](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/Array/Sort/SortFloatArray?lang=en-US) и [Name](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/Array/Sort/SortNameArray?lang=en-US) подтверждают Exec In/Out, типизированный Target Array и отсутствие выхода с копией массива. Sort Order задаёт возрастание или убывание. Stable Sort сохраняет исходный порядок элементов, считающихся равными. Lexical Sort у Name выбирает сравнение по тексту вместо внутреннего индекса сравнения. Float показывает real в Blueprint и double в нативном API; не классифицировать по слову Float в названии. Для String и Integer64 найдены индексированные страницы 5.8; прямые пины в этом проходе не перепроверены. Открытая страница Byte помечена 5.7 и не используется как паспорт 5.8.
- **Blueprint 5.9.** Версионный паспорт 5.9 не подтверждён: прямая страница Name не дала читаемого содержания, явный URL Float 5.9 не открылся. Нативные сигнатуры 5.9 подтверждены отдельно; настройки по умолчанию и видимость в меню не переносить из другой версии или Python.
- **Как применить и что проверить.** Для сортировки списка числовых приоритетов передать изменяемую переменную массива нужного типа; если исходный порядок ещё нужен, сначала сделать копию. В изолированных проектах после Possess проверить появление шести вызовов от типизированных пинов, мутацию переменной, значения расширенных настроек в новых экземплярах и работу обоих порядков. Не обещать generic-сортировку Actor/struct с компаратором на основании этих функций. Редактор не запускался; строки реестра не менялись.

**Чистовая сверка 18.12, 06:30 ЕКБ:** [Random](COVERAGE.md#bp-03-array-random-item) · [Sort](COVERAGE.md#bp-03-array-sort). Исторические результаты этапов №988 и №992 оставлены выше; вновь открытые паспорта отмечены в карте.

<a id="bp-03-array-foreach"></a>
Перенесено после сверки 18.12.2026 в 09:30 ЕКБ → [For Each Loop и вариант с Break](COVERAGE.md#bp-03-array-foreach). История черновика: [№997](https://github.com/maxrus82gm-svg/ag_llm/commit/97a2d0f28b55693980cdce6b06ad864818f810d8).

<a id="bp-03-map-make-find-add"></a>
Перенесено после сверки 18.12.2026 в 09:30 ЕКБ → [Make Map, Find и Add](COVERAGE.md#bp-03-map-make-find-add). История черновика: [№1000](https://github.com/maxrus82gm-svg/ag_llm/commit/fd7624e81be6baaa49875e681e6867c9967fd3c2).

<a id="bp-03-map-index-iteration"></a>
Перенесено после сверки 18.12.2026 в 12:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-map-index-iteration). История черновика: [№1004](https://github.com/maxrus82gm-svg/ag_llm/commit/8148acdf3e2c14657879fc337ceb660790c828a1).

<a id="bp-03-map-keys-values-contains"></a>
Перенесено после сверки 18.12.2026 в 12:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-map-keys-values-contains). История черновика: [№1006](https://github.com/maxrus82gm-svg/ag_llm/commit/e03f8f62afd0f5c07465bb7895ca7f79e94e7648).

<a id="bp-03-map-remove-clear"></a>
После повторной сверки 18.12.2026 в 15:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-map-remove-clear). [Исходный черновик №1013](https://github.com/maxrus82gm-svg/ag_llm/commit/c28185c6dbdb76d3a4df63e72dee6c62446bc3e7).

<a id="bp-03-map-length-empty"></a>
После повторной сверки 18.12.2026 в 15:30 ЕКБ → [карта охвата](COVERAGE.md#bp-03-map-length-empty). [Исходный черновик №1015](https://github.com/maxrus82gm-svg/ag_llm/commit/e862821bfe64e923e59c1c3d9f2fba3b70f8a853).

<a id="bp-03-set-make-add-contains"></a>
[Повторная сверка 18.12, 18:30 ЕКБ](COVERAGE.md#bp-03-set-make-add-contains). Ранее сохранённые наблюдения доступны в истории Git.

<a id="bp-03-set-remove-items-clear"></a>
[Повторная сверка 18.12, 18:30 ЕКБ](COVERAGE.md#bp-03-set-remove-items-clear). Ранее сохранённые наблюдения доступны в истории Git.

_Сверка 18.12, 21:30 ЕКБ: три черновика Set перенесены в карту охвата. Прогона не было._

<a id="bp-03-set-add-items-to-array"></a>
[Повторная сверка и источники](COVERAGE.md#bp-03-set-add-items-to-array).

<a id="bp-03-set-length-empty"></a>
[Повторная сверка и источники](COVERAGE.md#bp-03-set-length-empty).

<a id="bp-03-set-algebra"></a>
[Повторная сверка и источники](COVERAGE.md#bp-03-set-algebra).

<a id="bp-03-set-index-iteration"></a>
### BP-03 · Set Last Index и Get Item By Index · 18.12.2026, цикл 21:30 ЕКБ · на сверке

- **Last Index.** [Паспорт Blueprint](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Set/LastIndex) сейчас открылся как 5.9, поисковый снимок той же страницы называл 5.8. Target Set wildcard → Integer, без Exec. Заголовок назначения указывает последний допустимый индекс, таблица выхода говорит о числе элементов. [Библиотека 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary) показывают Set_GetLastIndex, BlueprintPure/CustomThunk; отображаемое имя Last Index, компактная подпись GET LAST INDEX. Не приравнивать результат к Length, Length−1 или GetMaxIndex−1 по одному паспорту. Пустой Set отдельно не проверен.
- **Get Item By Index.** [API 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary/Set_GetItemByIndex?application_version=5.8) / [API 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary/Set_GetItemByIndex): TargetSet и целый Index, выходной Item по ссылке с семантикой копии, C++ void, BlueprintPure/CustomThunk. Отдельного Boolean успеха нет в декларации. Порядок вставки не гарантирован. Прямой паспорт Blueprint не подтвердился, поведение на недействительном индексе и появление узла в контекстном меню неизвестны.
- **Нативная поверхность.** [FScriptSetHelper 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/FScriptSetHelper?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/CoreUObject/FScriptSetHelper): внутренние индексы могут иметь пробелы; логический индекс считает только действительные записи. Num — количество; GetMaxIndex — верхняя граница без включения. Для собственного обхода C++ использовать итератор либо проверять внутренний индекс перед чтением. Эти сведения сами по себе не устанавливают, какой тип индекса передаётся конкретному Blueprint thunk. Не использовать ProbeSet[3] из MCP/Editor-свойств как подсказку об адресации.
- **Дальше.** Проверить происхождение и правила For Each Set отдельно. После Possess в пустом проекте взять Set<Name> с четырьмя значениями, снять действительные позиции, удалить значение из нетерминальной позиции без вставки и сопоставить Length, Last Index и результаты обхода. Не вызывать чтение недействительного индекса в основном тесте. Документация без запуска Editor/MCP; счётчики прежние.

<a id="bp-03-set-foreach"></a>
### BP-03 · For Each Loop (Set): нативный K2, не макрос · 18.12.2026 · 22:30 ЕКБ

- **5.8.** [Официальный паспорт Blueprint](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Set/ForEachLoop_Set): Utilities → Set, точное имя For Each Loop (Set). Входы In и Break (exec), Set (wildcard); выходы Loop Body и Completed (exec), Set Value (wildcard). Отдельный Index не указан. Для обработки каждого значения использовать Loop Body/Set Value. Порядок и поведение Completed при досрочном Break здесь не установлены.
- **Поставщик в 5.8.** [UK2Node_SetForEach](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_SetForEach?application_version=5.8) прямо наследует UK2Node, объявляет GetMenuActions, AllocateDefaultPins, ExpandNode и аксессоры Set/Value/Break/Completed; API допускает изменяемую подпись значения. [Разъяснение Epic](https://forums.unrealengine.com/t/questions-requests-around-blueprint-functions-nodes/2668710/2) отделяет нативные узлы Set/Map от макросов. Совпадающее название [стороннего плагина](https://www.fab.com/listings/0a911dc8-92ce-49d7-9e6d-c99552edc62f) не означает совпадение пинов: поставщик своего узла отдельно указывает Index.
- **5.9.** [Раздел Set](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Set) открылся с маркировкой 5.9, но не показал список действий. Прямой паспорт и страница класса с параметром 5.9 недоступны в этой проверке; незакреплённые ссылки дали 5.8. Не переносить карточку и не считать узел удалённым.
- **Контроль в изоляции после Possess.** Сначала поиск от типизированного Set и отдельно чистое меню Actor Event/Function Graph: фиксировать метку, класс и фактические пины. Затем проверить посещённые значения по множеству, не по порядку: обычный, пустой, с удалённым заранее значением, отдельный Break после первого элемента. Посчитать Loop Body/Completed, не менять Set из тела цикла. Не выводить внутренние индексы из результата обхода. Сегодня только источники: без Editor, MCP, новых строк JSONL и изменения счётчиков.

<a id="bp-03-set-foreach-59"></a>
### BP-03 · For Each Loop (Set): граница подтверждения 5.9 · 18.12.2026 · 23:30 ЕКБ

- **Независимые пути к версии.** Адресный поиск по точному имени K2 и Blueprint-паспорту вернул класс только с меткой 5.8. [Отдельная страница GetMenuActions](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_SetForEach/GetMenuActions?application_version=5.8) в 5.8 подтверждает регистрацию спавнеров для контекстных меню, но её вариант 5.9 не открылся. [Индекс BlueprintGraph](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph) не отдал доступного списка классов; точное имя не обнаружено и в доступном тексте [release notes 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-9-release-notes?application_version=5.9). Результаты одноимённых ForEach для enum или контейнера C++ не относятся к этому Blueprint-узлу. Ни один из этих результатов не доказывает удаление или перенос.
- **Следующий источник без новой выгрузки.** При отдельном разрешении проверить точное имя класса SetForEach и подпись действия в уже снятом [архиве 5.9.0 CL61469031](RegistryExporter/LIVE-20261216.md), с контрольным поиском в 5.8.4. Если запись найдена, зафиксировать версию, run ID, класс узла и происхождение спавнера отдельно от подписи; если не найдена, отметить только отсутствие в этом снимке. [Границы экспортёра](RegistryExporter/README.md): пины доступны не для всех шаблонов, наличие в реестре не подтверждает доступность в графе. Ни совпадение подписи, ни пустой список входов в сырой записи не заменяют проверку реального экземпляра.
- **Итог.** Для 5.8 сохраняются подтверждённые [паспорт и класс](#bp-03-set-foreach); для 5.9 состояние открыто. Не повторять те же URL; следующий запланированный проход — чистовая сверка Set. Архив, Editor и MCP в этом проходе не открывали; JSONL и счётчики без изменений.

_Повторная сверка 19.12, цикл 00:30 ЕКБ: [индексы](COVERAGE.md#bp-03-set-index-iteration), [For Each Set](COVERAGE.md#bp-03-set-foreach). В 5.9 теперь открыт Blueprint-паспорт по тому же URL, класс не подтверждён. Прежние наблюдения выше сохранены; это не запуск и не изменение реального охвата._

<a id="bp-03-struct-actions"></a>
### BP-03 · Make / Break / Set Members in Struct: семейство, тип и экземпляр · 19.12.2026 · цикл 01:30 ЕКБ

- **UE 5.8, декларации редактора.** Найдены [UK2Node_MakeStruct](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeStruct?application_version=5.8), [UK2Node_BreakStruct](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_BreakStruct?application_version=5.8) и [UK2Node_SetFieldsInStruct](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_SetFieldsInStruct?application_version=5.8), все в BlueprintGraph. Set наследуется от Make и переопределяет AllocateDefaultPins / IsNodePure; вводный текст класса повторяет описание Make. Не переносить из него Pure или семантику создания в карточку Set. Точный паспорт конкретного типа Blueprint 5.8 в этом проходе не подтверждён.
- **UE 5.9, правила Blueprint.** [Struct Variables](https://dev.epicgames.com/documentation/en-us/unreal-engine/blueprint-struct-variables-in-unreal-engine): от входа структуры искать Make [имя типа], от выхода — Break [имя типа]. Имена и наборы пинов зависят от структуры. Set Members in Struct открывает нужные поля через Details; невыставленные поля не меняет. Split/Recombine меняет форму пина имеющегося узла, это не регистрация отдельной операции Make/Break. Найден [класс Make 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeStruct); точные страницы классов Break и Set для 5.9 не подтвердились. Не считать отсутствием в движке.
- **UE 5.9, один подтверждённый тип.** [Make Blueprint Variable Info](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Struct/MakeBlueprintVariableInfo?lang=en-US): Name string, Writable boolean → Blueprint Variable Info struct. [Break Blueprint Variable Info](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Struct/BreakBlueprintVariableInfo?lang=en-US): обратное направление тех же полей. [Set members in Blueprint Variable Info](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Struct/SetmembersinBlueprintVariableInf-?lang=en-US): входы In exec / Struct Ref struct, выходы Out exec / Struct Out struct (ссылка на входную структуру по паспорту). Отсутствие полей Name/Writable в этой таблице не доказывает их недоступность в экземпляре. Пины приведённого типа не переносить на другие типы или в 5.8.
- **Что хранить.** Различать семейство операции, путь типа структуры, конкретный класс или функцию спавнера, видимые поля и фактические пины экземпляра. [Метаданные 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/metadata-specifiers-in-unreal-engine#struct-metadata-specifiers) описывают HasNativeMake / HasNativeBreak и HiddenByDefault: одно название не гарантирует стандартный K2-узел или один набор пинов. Следующий документальный контроль — один тип с нативными Make/Break: подтвердить функции и точные версии, не выводить параметры из класса K2.
- **Отложенная проба.** Только после отдельного разрешения и после Possess: в пустом проекте завести структуру A:int, B:bool, показать только A у Set, затем снять меню от типизированного пина, пины в графе и значения до/после по отдельности. Сравнить вариант связанного A и открытого несвязанного A; не делать вывод о записи в исходное хранилище из одного Struct Out. Сегодня только источники: без Editor/MCP, новых строк выгрузки и изменения счётчиков.

<a id="bp-03-struct-native"></a>

### BP-03 · нативные Make/Break: FVector_NetQuantize10 · 19.12.2026, цикл 02:30 ЕКБ

- **UE 5.8.** [Декларация структуры](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FVector_NetQuantize10?application_version=5.8) задаёт HasNativeMake и HasNativeBreak на `/Script/Engine.KismetMathLibrary.MakeVector_NetQuantize10` и `/Script/Engine.KismetMathLibrary.BreakVector_NetQuantize10`. [Индексированная таблица C++ UKismetMathLibrary](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetMathLibrary?application_version=5.8): статический Make принимает три double и возвращает структуру; Break принимает структуру по значению и выдаёт X/Y/Z через три double&. Оба помечены BlueprintPure и Math|Vector; у каждого свой признак NativeMakeFunc / NativeBreakFunc. Прямые страницы отдельных C++ функций не открылись.
- **Blueprint 5.8.** [Make Vector Net Quantize 10](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Math/Vector/MakeVectorNetQuantize10) собирает значение из X/Y/Z (real), выход Return Value (struct). [Break Vector Net Quantize 10](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Math/Vector/BreakVectorNetQuantize10) извлекает X/Y/Z (real) из In Vec (struct). Kismet Math Library здесь принадлежность функции, не доказательство видимого Target-пина. Паспорта не подтверждают меню, defaults или состояние размещённого экземпляра.
- **UE 5.9.** [Декларация структуры с заголовком 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FVector_NetQuantize10?lang=en-US) показывает те же два пути метаданных. Паспорта Blueprint 5.9 и точные статические C++ сигнатуры 5.9 не подтверждены. Нельзя переносить ни типы пинов, ни доступность меню из 5.8; совпадение путей не доказывает отсутствие изменений.
- **Для реестра.** Сопоставлять путь типа и путь функции с наблюдением на графе; не дублировать нативный Make/Break как общий UK2Node_MakeStruct/BreakStruct по одному заголовку меню. Make/Break не считать доказательством округления: документ описывает точность сетевой сериализации структуры, а не результат локального Make → Break. При будущей отдельной проверке после Possess разнести меню от типизированного пина, класс и пины экземпляра и, если понадобится, точность после сетевого прохода. В этом цикле только документация; Editor/MCP, JSONL и счётчики без изменений.

<a name="bp-03-split-struct-eligibility"></a>
**BP-03 · 19.12.2026 04:30 ЕКБ · Split Struct Pin: разрешение и восстановление · по источникам**<br>
- **UE 5.8 и 5.9, сверены раздельно по заголовкам Epic.** [Схема 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2?application_version=5.8), [схема 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2): отдельные запросы `PinHasSplittableStructType`, `CanSplitStructPin`, `CanRecombineStructPin`; операции `SplitPin` и `RecombinePin` выделены отдельно. Признак типа и результат для выбранного экземпляра не следует хранить одним флагом. Таблица API не показывает полный алгоритм этих проверок и не доказывает видимость пункта меню.
- **Уровень узла.** [UK2Node 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node?application_version=5.8) и [UK2Node 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node) объявляют виртуальный `CanSplitPin` и отдельно описывают восстановление ранее разделённых пинов при реконструкции через `RestoreSplitPins`. Это не обещание, что конкретный узел восстановит состояние. [SetFieldsInStruct 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_SetFieldsInStruct?application_version=5.8) переопределяет `CanSplitPin`; точную страницу 5.9 и условия переопределения не подтвердили. [MakeStruct 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeStruct?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeStruct) документируют `CanBeSplit` со структурой и Blueprint; [BreakStruct 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_BreakStruct) документирует одноимённую проверку только со структурой. BreakStruct 5.9 и роль `DisableSplitPin` не установлены; порядок вызовов по одним декларациям не выводим.
- **Для инвентаризации.** Записывать отдельно ответ схемы о типе, ответ схемы для конкретного пина, ответ узла если измерен, фактический пункт в меню и состояние дочерних пинов после операции. Для будущей проверки после Possess на том же тестовом входе Vector сравнить несоединённый и уже соединённый родитель, затем проверить сохранение дочерних пинов после реконструкции отдельно от Recombine; ничего не предполагать об их значениях и связях. Это состояния одного размещённого узла, а не новые строки каталога. Редактор, MCP и экспорт не запускались; JSONL и счётчики без изменений.

<a name="bp-03-struct-reconstruction"></a>
**BP-03 · 19.12.2026 05:30 ЕКБ · Recombine и реконструкция разбитых пинов · по источникам**<br>
- **Recombine — операция на графе.** [Схема 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2?application_version=5.8) и [схема 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2) объявляют `CanRecombineStructPin` и `RecombinePin` отдельно. [Руководство 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/blueprint-struct-variables-in-unreal-engine) показывает запуск Recombine из контекстного меню дочернего пина; оно не подтверждает условия при подключённом дочернем пине или перенос его значения в родительский default. Меню 5.8 в этом проходе не проверяли.
- **Реконструкция — отдельный путь сопоставления.** [UK2Node 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node?application_version=5.8) и [UK2Node 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node) перечисляют `RestoreSplitPins`, `RewireOldPinsToNewPins` и `DoPinsMatchForReconstruction`. Последний принимает старый и новый пин и их индексы, возвращает `ERedirectType`; Make и Break дают свои переопределения ([Make 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeStruct/DoPinsMatchForReconstruction?application_version=5.8) · [Make 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeStruct/DoPinsMatchForReconstruction) · [Break 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_BreakStruct/DoPinsMatchForReconstruction?application_version=5.8) · [Break 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_BreakStruct/DoPinsMatchForReconstruction)). Это подтверждение метода Break 5.9, а не пропущенного в предыдущем проходе `BreakStruct::CanBeSplit` 5.9. Наличие `MovePersistentDataFromOldPin` в [пине 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin?application_version=5.8) и [пине 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin) не раскрывает, что именно переживёт конкретную реконструкцию.
- **Различающий будущий тест после Possess и согласования:** два одинаковых размещённых узла с входом Vector; изменить X и связать Y. Одну копию только реконструировать, на второй отдельно проверить доступность Recombine при связи и после отсоединения Y. Снять дерево пинов, имена/типы и идентификаторы, links, default/auto/ignore до и после каждой операции; изменившийся идентификатор не равен удалению узла из каталога. Перенос значений, links и условия меню не установлены. Editor/MCP и экспорт не запускались; пилот без изменений.

<a name="bp-03-optional-nested-pins"></a>
**BP-03 · 19.12.2026, 07:30 ЕКБ · UE 5.8 / 5.9 · вложенная структура и опциональные пины**<br>
**Общее для версий по API Epic.** `FOptionalPinManager::RebuildPropertyList` пересобирает список из `UStruct`; `CanTreatPropertyAsOptional` принимает `FProperty`, а `GetRecordDefaults` получает свойство и изменяемую запись (настройка показа по умолчанию, не значение данных на пине). `CreateVisiblePins` принимает список, структуру, направление, целевой узел и указатели на память структуры и значений по умолчанию. `FOptionalPinFromProperty` отдельно хранит `PropertyName`, `bShowPin` и `bCanToggleVisibility`. У `UK2Node_StructMemberSet` есть свой массив `ShowPinForProperties`; у `FSetFieldsInStructPinManager` собственный `GetRecordDefaults`. Наличие свойства, возможность менять показ, его настройка и фактический `UEdGraphPin` на экземпляре — четыре разных утверждения.
**UE 5.8:** [менеджер](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FOptionalPinManager?application_version=5.8), [запись](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FOptionalPinFromProperty?application_version=5.8), [StructMemberSet](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_StructMemberSet?application_version=5.8), [менеджер Set Fields](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_SetFieldsInStruct/FSetFieldsInStructPinManager?application_version=5.8). **UE 5.9:** [менеджер](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FOptionalPinManager), [запись](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FOptionalPinFromProperty), [StructMemberSet](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_StructMemberSet), [менеджер Set Fields](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_SetFieldsInStruct/FSetFieldsInStructPinManager). [Руководство 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/blueprint-struct-variables-in-unreal-engine) отдельно описывает флажки Details на экземпляре Set Members: невыведенные поля не меняются. Это не доказательство поведения дочерних пинов при частичном вводе и не проверка исполнения. Та же формулировка в руководстве с заголовком 5.8 пока не подтверждена.
**Что даёт каталогу.** Не разворачивать вложенный тип в список входов автоматически. Например, для `Outer{Inner:Vector, Sibling:Int}` поле `Inner` может быть в типе, но отсутствие фактического пина в экспорте не означает, что поле удалено, недоступно повсюду или записано дефолтом. Если в снимке пин есть, его дети и настройки опционального показа фиксируются отдельно; ни наличие `bShowPin`, ни настройка показа по умолчанию сами не обещают `Inner.X/Y/Z`. Не делать выводов о числе уровней, неинициализированных компонентах или различии версий.
**Проверка после разрешения, не вместо Possess.** В изолированном тесте на каждой сборке сравнить тот же узел с `Inner` скрытым, выведенным целиком и раскрытым, если редактор разрешит. Сохранить список Details, дерево фактических пинов и их связи; отдельно от снимка проверить исходные ненулевые компоненты и `Sibling` после изменения только X. До этого остаётся следующее документальное сравнение: какие данные о начальном значении подтверждают `FMakeStructPinManager::PostInitNewPin` и поля `UEdGraphPin`, а каких утверждений об unlinked-пине это не даёт. Редактор, экспортёр и MCP не запускались; карточки и счётчики прежние.

<a name="bp-03-pin-default-evidence"></a>
**BP-03 · 19.12.2026, 08:30 ЕКБ · UE 5.8 / 5.9 · чьи значения видны в выгрузке пинов**<br>
**Документальный результат.** [UEdGraphPin 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin): `AutogeneratedDefaultValue` — исходная строка сравнения, а `DefaultValue`, `DefaultObject`, `DefaultTextValue` — разные формы текущего значения порта. `DoesDefaultValueMatchAutogenerated` сравнивает текущий дефолт с автосгенерированным; одинаковые значения не доказывают, что поле никогда не редактировали. `GetDefaultAsString` даёт внутреннее строковое представление, не универсальное значение для выполнения. `bDefaultValueIsIgnored` и `bDefaultValueIsReadOnly` — разные признаки; не отождествлять их с `bHidden`. Строка дефолта сама по себе не обещает, что его использует подключённый вход.
**Откуда берётся значение.** [MakeStructPinManager 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeStruct/FMakeStructPinManager?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeStruct/FMakeStructPinManager?lang=en-US) показывают `SampleStructMemory`, `CustomizePinData`, `GetRecordDefaults`; [базовый OptionalPinManager 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FOptionalPinManager?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FOptionalPinManager) документирует `PostInitNewPin` с двумя адресами свойства. Не найдено подтверждение отдельного переопределения `PostInitNewPin` у Make или приоритета источников начального значения для вложенного поля. Дефолт `UStruct`, дефолт пина экземпляра и значение после выполнения не считать взаимозаменяемыми. Отличий версий по этим декларациям не установлено.
**Фактический охват.** [Сериализатор BP-03](https://github.com/maxrus82gm-svg/ag_llm/blob/738b58c67f2d726d1cd69acc651e4f80d2533409/%D0%94%D0%B6%D0%B8%D0%BF%D0%B8%D0%BA/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F%20UE/Research/RegistryExporter/Source/GipikUERegistry/Private/GipikUERegistry.cpp#L75-L119) записывает raw/auto/object/text и `parent_pin` в ограниченной выборке шаблонов; основной проход по реестру эту выборку по умолчанию не включает. [Контекстный снимок №832](https://github.com/maxrus82gm-svg/ag_llm/blob/738b58c67f2d726d1cd69acc651e4f80d2533409/%D0%94%D0%B6%D0%B8%D0%BF%D0%B8%D0%BA/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F%20UE/Research/RegistryExporter/Source/GipikUERegistry/Private/GipikRegistryContext.cpp#L37-L53) пишет raw/auto/object, но не text. Ни один из этих двух сериализаторов не записывает оба флага ignored/read-only, `DoesDefaultValueMatchAutogenerated` и связи пина. Поля, описанные в предыдущем разборе пинов не считать доказательством того, что они присутствуют в этих JSON. Пустая строка или отсутствующее поле не доказывают нулевой дефолт, отсутствие поддержки либо удаление узла.
**Следующий шаг.** На 09:30 перепроверить эту запись вместе с опциональными полями и отметить в карте охвата, какие поля достоверно доступны именно в каждом виде снимка. Если сочтут полезным после разрешения: в изолированном проекте разделить исходный дефолт, явную установку того же значения, новое значение, подключение и отключение; записать флаги, связи, raw/auto/object/text и отдельно результат выполнения. Первый живой тест по-прежнему Possess. Новых выгрузок, запусков или карточек не было.

<a id="bp-03-k2-default-operations"></a>
### 19.12.2026 · 10:30 ЕКБ · BP-03: проверка, изменение и сброс default в K2

**Метод:** отдельно прочитаны страницы класса [K2 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2?application_version=5.8) и [K2 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2); версии подтверждены по заголовкам. Это редакторский C++ API, не узлы Blueprint и не вызовы MCP.

- **Проверка ≠ запись.** В обеих версиях `IsPinDefaultValid` — const-метод с const-пином и отдельными кандидатами string/object/text, возвращает `FString`. Это не `bool`, не ответ на соединение пинов и не доказательство записи. Точный результат для каждого валидного/невалидного кандидата в этих версиях не проверен. `GetPinDefaultValuesFromString` разбирает строку в отдельные выходы string/object/text с параметром сохранения идентичности текста; один результат разбора не доказывает запись в узел.
- **Изменение ≠ подтверждённый результат.** У K2 в обеих версиях `TrySetDefaultValue`, `TrySetDefaultObject`, `TrySetDefaultText` принимают изменяемый пин и `bMarkAsModified`, возвращают `void`. Для наблюдения сохранять фактическое состояние до/после, а не считать сам вызов признаком успешной записи. `SetPinDefaultValueAtConstruction` по описанию класса меняет текущий, не исходный автодефолт; [индексированный паспорт метода 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2/SetPinDefaultValueAtConstruction) уточняет, что этот путь пропускает валидацию и callbacks. Для 5.9 подтверждено только описание в классе, расширенное уточнение пока не подтверждено.
- **Сброс ≠ очистка.** В списках K2 есть `ResetPinToAutogeneratedDefaultValue` с флагом `bCallModifyCallbacks`, отдельно — `SetPinAutogeneratedDefaultValue` и вариант по типу. [Паспорт установки автодефолта 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UEdGraphSchema_K2/SetPinAutogeneratedDefaultValue) указывает, что при этом обновляется и текущее значение; это уточнение не проверено отдельным паспортом 5.9. У [UEdGraphPin 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin) другой метод, `ResetDefaultValue`: документация описывает очистку значений, а не восстановление автодефолта.
- **Уведомление ≠ реконструкция.** В схеме `HandleParameterDefaultValueChanged` и `ReconstructNode` задокументированы отдельно. У [UK2Node_EditablePinBase 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_EditablePinBase?lang=en-US) заявлено переопределение `PinDefaultValueChanged`. Это не устанавливает порядок вызовов, обязательность реконструкции, судьбу связей или использование дефолта в исполнении. Различий между версиями в сверенных декларациях не обнаружено; равенство поведения из них не следует.

**Дальше:** документально проверить два конкретных класса узлов, где смена значения может перестроить пины: выбор класса у Spawn и выбор таблицы у Get Data Table Row. Разделить заявленный callback, изменение типизации/состава пинов и реально наблюдавшееся в №832. Не повторять прогон. При будущей разрешённой проверке отдельно записать ответ валидатора, фактические значения, уведомления и состав пинов; первым остаётся Possess. Карточки 21/50 и счётчики выгрузок без изменений.

<a id="bp-03-class-table-pin-callbacks"></a>
## BP-03 · Изменение класса Spawn и таблицы Get Data Table Row · 19.12.2026, 11:30 ЕКБ

**Spawn Actor from Class.** В обоих паспортах Epic базовый `UK2Node_ConstructObjectFromClass` имеет разные переопределения `PinDefaultValueChanged` и `PinConnectionListChanged`. Для `OnClassPinChanged` задокументировано обновление пинов при смене класса; отдельно перечислены `CreatePinsForClass` и сопоставление пинов при реконструкции. У наследника `UK2Node_SpawnActorFromClass` отдельно заявлены выделение пинов по умолчанию, переразмещение пинов при реконструкции и компиляторный `ExpandNode`. Списки методов не доказывают точную цепочку callback → refresh → реконструкция, политику переноса связей или вызов `ExpandNode` при смене дефолта. Источники: базовый класс [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_ConstructObjectFromClass?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_ConstructObjectFromClass); Spawn [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_SpawnActorFromClass?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_SpawnActorFromClass).

**Реальное наблюдение Spawn:** [№832](RegistryExporter/CONTEXT-20261216.md) в 5.8.4 и 5.9.0: при выборе тестового Pawn через схему K2 размещённый узел показал 8 → 10 пинов, добавились `Instigator` и тестовый `RegistryProbeValue` с default 73, а `Return Value` сменил тип с Actor на конкретный Pawn. Проба фиксировала состояния, не трассировку вызовов; компиляция, спавн и сохранение подключённых проводов из неё не следуют.

**Get Data Table Row.** У редакторского `UK2Node_CallDataTableFunction` API отдельно подтверждает `PinDefaultValueChanged` и `NotifyPinConnectionListChanged`; по описанию последнее уведомление привязано к смене списка связей после очистки литерала пина. У ресурса `UDataTable` подтверждён отдельный `GetRowStruct()` с результатом `const UScriptStruct*`. В проверенных паспортах нет описания, какие именно пины меняет каждый callback, когда выход переходит из wildcard в конкретную структуру и сохраняются ли провода; полная публичная карточка самого Blueprint-узла с пинами не открылась. Источники: редакторский класс [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_CallDataTableFunction?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_CallDataTableFunction); ресурс [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UDataTable?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UDataTable). Не переносить наблюдение Spawn на таблицу или отсутствие карточки на наличие узла.

**Как проверить позже:** в отдельной разрешённой пробе сравнить один размещённый узел без таблицы, с литералом таблицы A, с литералом B другого типа строки, с подключённой ссылкой на таблицу и после отсоединения. Фиксировать тип **и** состав пинов, дефолт объекта, старые связи и диагностические сообщения отдельно. Это кандидат после Possess и Split Vector, не новый запуск. Различий версий в сверенных декларациях не установлено; пилот 21/50 и выгрузки без изменений.

<a id="bp-03-object-literal-connections"></a>
**BP-03 · Объектный default, связь и регистрация литерала · 19.12.2026, цикл 13:30 ЕКБ · Джипик · на сверке**<br>
**Отличия по источнику.** Таблицы [UEdGraphPin 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin) связывают применение строкового `DefaultValue` с отсутствием связей, но в отдельной строке `DefaultObject` документируют только способ хранения объекта. `HasAnyConnections` учитывает и связи в дереве подпинов; для разложенного значения результат на родителе не заменяет снимок связей каждого ребёнка. `bDefaultValueIsIgnored` — отдельный запрет на использование дефолта; наличие связи его не доказывает. [Отдельный паспорт GetDefaultAsString 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin/GetDefaultAsString) прямо не рекомендует сравнивать сырые строки для определения дефолта; для 5.9 подтверждены представление и наличие `DoesDefaultValueMatchAutogenerated` по классу, не отдельный паспорт с таким предупреждением.<br>
**Граница компилятора.** [FNodeHandlingFunctor 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/KismetCompiler/FNodeHandlingFunctor) отдельно объявляет `ValidateAndRegisterNetIfLiteral` (проверка дефолта при регистрации уже определённого литерала) и `RegisterLiteral`. Из деклараций не установлены точные ветки выбора литерала для подключённого объектного входа, очистка `DefaultObject` при подключении, его восстановление при разрыве или фактическое значение в исполнении. Эквивалентный паспорт 5.9 для этого обработчика пока не подтверждён.<br>
**Дальше.** Отдельно искать 5.9 API обработчика и первоисточник о выборе терма для конкретного K2-узла. Для будущей изолированной пробы разводить четыре наблюдения: сохранённый объект до/после подключения/разрыва, состояние связей, ignored/equality отдельно, фактический объект на исполнении после компиляции. Не переносить результаты Spawn №832: там меняли выбранный класс, а не проводили контролируемое сравнение для объектного входа. Запусков, новых строк JSONL и изменения счётчиков не было.

<a id="bp-03-k2-compiler-registration"></a>
**BP-03 · Реестр действий и регистрация термов компилятора · 19.12.2026, цикл 14:30 ЕКБ · Джипик · на сверке**<br>
**Что подтверждено по версиям.** [FNodeHandlingFunctor 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/KismetCompiler/FNodeHandlingFunctor?application_version=5.8) и [индексированный Epic паспорт 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/KismetCompiler/FNodeHandlingFunctor) содержат `RegisterNet(s)`, `ValidateAndRegisterNetIfLiteral` и `RegisterLiteral`. Один URL без версии отдавал и старый 5.8, и свежий 5.9; запись 5.9 принята по заголовку и таблице в свежем представлении, не по URL. [Паспорт FBPTerminal 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/KismetCompiler/FBPTerminal?application_version=5.8) отдельно показывает поле `ObjectLiteral`. В [списке модуля 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/KismetCompiler?lang=en-US) подтверждён сам тип, не это поле.<br>
**Практическое следствие для каталога.** [Обзор компилятора 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/compiler-overview-for-blueprints-visual-scripting-in-unreal-engine) описывает отсев узлов без запланированного исполнения и зависимостей данных перед `RegisterNets` оставшихся. Поэтому наличие действия в базе, размещённый узел и наблюдаемый терм — разные свидетельства; отсутствие терма в пробе с неиспользуемым узлом ничего не говорит о его удалении или использовании default. В [классе для Data Table 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_CallDataTableFunction) подтверждено наследование от `UK2Node_CallFunction`, но публичная таблица не раскрывает выбор конкретного терма для объектного входа.<br>
**Дальше.** В 15:30 свести с [предыдущим черновиком](#bp-03-object-literal-connections). Если впоследствии разрешат пробу, сохранить живую exec/data-цепь и потребить результат перед сравнением «литерал → подключённая ссылка → разрыв». Не утверждать порядок очистки, восстановления или применения `DefaultObject`, не переносить поле компилятора из 5.8 в 5.9. Запусков и новых строк JSONL нет.


<a id="bp-03-compiler-graph-origin"></a>
### 19.12.2026 16:30 ЕКБ · BP-03 · Исходный пин и пин графа компиляции

**5.8.** [Паспорт FKCHandler_CallFunction](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FKCHandler_CallFunction?application_version=5.8) объявляет RegisterNet, RegisterNets и CreateFunctionCallStatement; последняя проверяет проводку и создаёт оператор вызова. [FKismetFunctionContext](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/KismetCompiler/FKismetFunctionContext?lang=en-US) описывает NetMap как соответствие сети терму (литералу или месту хранения), а у LiteralHackMap указан только тип. Из этих деклараций не вывести порядок поиска или приоритет этих карт для объектного входа.

**5.9.** [Иерархия FNodeHandlingFunctor](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/KismetCompiler/FNodeHandlingFunctor) подтверждает наличие FKCHandler_CallFunction; его отдельная страница отдала 5.8, поэтому сигнатуры выше не переносим. [Обзор компилятора 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/compiler-overview-for-blueprints-visual-scripting-in-unreal-engine) описывает объединение Event Graph в копию и отдельную временную копию Function Graph; узлы могут расширяться в этих графах до регистрации сетей.

**Обе версии.** [FEdGraphUtilities 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FEdGraphUtilities?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FEdGraphUtilities) описывают GetNetFromPin как поиск сети пина, но не раскрывают обход, а CloneGraph копирует узлы, пины и связи и сохраняет сопоставление копий с исходными узлами. Следствие для отложенной пробы Data Table: снимок авторского графа и наблюдение в графе компиляции помечать отдельно; при сопоставлении опираться на подтверждённое происхождение, а не на имя пина или равенство указателей. Если происхождение промежуточного пина нельзя доказать, оставить связь с исходным пином неизвестной. Это план проверки, не наблюдение в редакторе.

**Далее.** На следующем проходе сверить отдельный шаг сопоставления через FCompilerResultsLog для исходного узла и пина; не делать вывод о выбранном DefaultObject. Запусков и новых записей JSONL нет, первый живой тест остаётся Possess.


<a id="bp-03-compiler-source-backtracking"></a>
### 19.12.2026 17:30 ЕКБ · BP-03 · Как различать происхождение узла и пина

**Обе версии.** [FCompilerResultsLog 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FCompilerResultsLog?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FCompilerResultsLog) объявляют отдельные поиски FindSourceObject и FindSourcePin. Обе таблицы также объявляют NotifyIntermediateObjectCreation и NotifyIntermediatePinCreation, отдельно от регистрации макро- и туннельных узлов. [FBacktrackMap 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FBacktrackMap?application_version=5.8) уточняет, что регистрация промежуточного пина указывает ближайший исходный пин, послуживший причиной его создания. Открытый отдельный паспорт FBacktrackMap показал 5.8, поэтому его описание внутренних карт отдельно для 5.9 не подтверждено.

**Что записывать в будущей пробе.** Результат сопоставления узла и соответствие конкретного пина фиксировать раздельно. Если известен исходный узел, но соответствие его пина не показано, оставить поле происхождения пина неизвестным, не подставлять совпадение по имени или позиции. Подтверждённое происхождение всё равно не раскрывает, какой терм выбран для объектного входа. Не утверждать поведение поиска при отсутствии регистрации, его обратимость или полноту для разворачиваемых узлов. Это ориентир для наблюдения, не проверка в редакторе.

**Далее.** В 18:30 собрать со [сверкой временного графа](#bp-03-compiler-graph-origin). Реальные выгрузки и JSONL без изменений; первым живым тестом остаётся Possess после отдельного согласования.

**Повторная сверка 19.12, 18:30 ЕКБ:** два черновика перенесены в [карту охвата](COVERAGE.md#bp-03-compiler-origin-reviewed). Отдельный `FBacktrackMap` теперь открыт и подтверждён для 5.9. Editor/MCP не запускались.

<a id="bp-03-intermediate-pin-links"></a>
### 19.12.2026 19:30 ЕКБ · BP-03 · Перенос и копирование связей промежуточного пина

**UE 5.8.** [Паспорт FKismetCompilerContext, строки 107–120 и 163–165](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/KismetCompiler/FKismetCompilerContext?application_version=5.8) объявляет два публичных метода в `KismetCompiler.h`: `MovePinLinksToIntermediate` переносит связи, `CopyPinLinksToIntermediate` их копирует. У обоих два аргумента `UEdGraphPin&` (`SourcePin`, `IntermediatePin`) и результат `FPinConnectionResponse`. Документация обоих описывает проверку результата и регистрацию обратного соответствия от промежуточного пина к исходному для отладки. Отдельный защищённый `CheckConnectionResponse` документирован как проверка с ошибкой при неуспехе.

**UE 5.9.** [PrecompileFunction](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/KismetCompiler/FKismetCompilerContext/PrecompileFunction) показывает заголовок 5.9 и подтверждает контекст работы с копией графа, но не декларации этих методов. Страница класса без параметра не раскрыла таблицу, `lang=en-US` вернула 5.8, а запрос `application_version=5.9` не открылся. Сигнатуры и поведение пары для 5.9 остаются непроверенными; это не признак удаления.

**Для будущей пробы.** Фиксировать операцию со связями и результат проверки отдельно от обратного соответствия пина. Ни описание переноса связей, ни запись происхождения не подтверждают копирование конкретного `DefaultObject`, выбор терма или итог исполнения. Следующий вопрос: отличить операции уровня `UEdGraphSchema` от переноса постоянных данных самого `UEdGraphPin`, отдельно по версиям. Запусков, изменений счётчиков и новых JSONL нет. Первый живой тест по-прежнему Possess после отдельного согласования.

<a id="bp-03-schema-vs-persistent-pin"></a>
### 19.12.2026 20:30 ЕКБ · BP-03 · Связи схемы и данные пина при обновлении

**UE 5.8 и 5.9: операции схемы.** Паспорта `UEdGraphSchema` [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphSchema?application_version=5.8) (118–121, 274–278) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphSchema) (119–122, 275–279) раздельно подтверждают одну и ту же публичную пару. `CopyPinLinks` создаёт связи на целевом пине без разрыва исходных и принимает `bIsIntermediateCopy`. `MovePinLinks` заменяет связи исходного пина связями целевого и принимает `bIsIntermediateMove` и `bNotifyLinkedNodes`. Оба принимают два `UEdGraphPin&` и возвращают `FPinConnectionResponse`. Это подтверждает методы базовой схемы в 5.9, но не отдельные обёртки `FKismetCompilerContext` из предыдущего черновика.

**UE 5.8 и 5.9: данные при обновлении узла.** Паспорта `UEdGraphPin` [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin) (91–92, 132–133) отдельно подтверждают `void CopyPersistentDataFromOldPin(const UEdGraphPin& SourcePin)` и `void MovePersistentDataFromOldPin(UEdGraphPin& SourcePin)`. Получатель — сам пин; назначение — перенос или копирование постоянных данных при обновлении узла. Паспорта не перечисляют переносимые поля или условия для `DefaultObject`, не устанавливают, какие связи переносятся этими методами и что вызывается на конкретном узле.

**Для будущей пробы.** Раздельно фиксировать связи до и после операции, сохранённый литерал и происхождение пина. Даже сохранённая связь после обновления узла не подтверждает сохранение литерала или выбор терма компилятором. В 21:30 свести с предыдущим черновиком, не подменяя декларации обёрток декларациями базовой схемы. Editor/MCP не запускались; JSONL и пилот 21/50 не менялись. Первым отдельным живым тестом остаётся Possess.

**Повторная сверка 19.12, 21:30 ЕКБ:** оба прохода перенесены в [карту охвата](COVERAGE.md#bp-03-link-vs-pin-data-reviewed). Состояние ссылок не доказывает перенос `DefaultObject`. Паспорта обёрток 5.9 остаются непроверенными; одинаковый URL показывал разные версии `PrecompileFunction`. Editor/MCP и JSONL не менялись.

<a id="bp-03-k2-pin-reconstruction"></a>
### 19.12.2026 22:30 ЕКБ · BP-03 · Сопоставление пинов и перенос при реконструкции K2

**UE 5.8.** [Паспорт UK2Node](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node?application_version=5.8), строки 289–310, показывает у защищённого `ReconstructSinglePin` два указателя `UEdGraphPin*` (новый и старый) и `ERedirectType`, результат `void`. Этот этап работает с уже сопоставленной парой и отвечает за перенос данных, связей и имени. [Отдельный паспорт сопоставления](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node/DoPinsMatchForReconstruction?application_version=5.8) объявляет виртуальный const-метод с двумя const-указателями и двумя индексами `int32`, результат `ERedirectType`. Описание допускает сопоставление переименованных пинов отдельным классом узла.

**UE 5.9.** [Паспорт UK2Node](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node), строки 289–310, подтверждает ту же пару деклараций; [отдельная страница сопоставления](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node/DoPinsMatchForReconstruction) открылась с заголовком 5.9 и показывает переопределения, в том числе для Make Struct, Select и Variable. Отдельная страница `ReconstructSinglePin` недоступна; сведения о нём взяты из таблицы класса, не из исходного тела.

**Граница.** Успешное сопоставление — не результат проверки `DefaultObject` или ручного литерала. Таблицы не указывают, какой redirect применяется конкретным узлом, какие поля переносятся и когда значение заменяется автодефолтом. На следующем документальном проходе отдельно сверить `ERedirectType` и доступные контракты перенаправления значений в обеих версиях. Для будущей изолированной пробы сравнить экземпляры одного узла с неизменённым и вручную изменённым значениями; наблюдать старый/новый пин, связи и значение результата отдельно. Никаких запусков Editor/MCP; счётчики и JSONL не менялись. Очерёдность отдельно согласуемых проб остаётся Possess, затем Split Vector.

<a id="bp-03-k2-redirect-type"></a>
### 19.12.2026 23:30 ЕКБ · BP-03 · Вид сопоставления и перенаправление значения

**UE 5.8.** [Отдельный паспорт `UK2Node::ERedirectType`](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node/ERedirectType?application_version=5.8), строки 14–31, перечисляет четыре варианта: `None` (пара не совпала), `Name` (имя совпало или перенаправлено, тип приемлем), `Value` (при перенаправлении пары требуется также перенаправить значение), `DefaultValue` (типы различаются и есть значение по умолчанию). Здесь короткие имена даны без общего префикса `ERedirectType_`.

**UE 5.9.** [Отдельно открытый паспорт 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node/ERedirectType) подтверждает тот же список и описания, без заявленного изменения. [Таблица `UK2Node` 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node) (299–315; [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node?application_version=5.8), те же строки) объявляет защищённый `ShouldRedirectParam(OldPinNames, NewPinName, NewPinNode) const → ERedirectType`: поиск соответствия в карте перенаправления параметров. `FixupPinDefaultValues()` описан отдельно как совместимость при загрузке, а не как результат вызова `ShouldRedirectParam`.

**Что это даёт каталогу.** Совпадение имени, необходимость преобразования значения, сохранённое значение и реально использованный литерал — разные наблюдения. Даже `DefaultValue` не говорит, какое из старого значения, автодефолта либо нового значения сохранится, и не доказывает перенос `DefaultObject`. Для будущей контрольной пары после реконструкции фиксировать состояние до, причину сопоставления только при фактическом наблюдении, состояние после и результат исполнения. В 00:30 повторно сверить с [паспортом реконструкции](#bp-03-k2-pin-reconstruction), сохранить открытые условия. Ни Editor, ни MCP не запускались; JSONL и счётчики прежние. Живой порядок Possess → Split Vector только по отдельному согласованию.

**Чистовая сверка 20.12, 00:30 ЕКБ:** два прохода сведены в [карту охвата](COVERAGE.md#bp-03-k2-reconstruction-reviewed). Паспорта обеих версий открылись; правила конкретного узла, сохранение ручного значения и перенос объекта не установлены. Живых наблюдений не добавлено.

<a id="bp-03-orphan-pin-evidence"></a>
### 20.12.2026 01:30 ЕКБ · BP-03 · Осиротевший пин не расширяет активную сигнатуру

**UE 5.8.** [UEdGraphPin](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin?application_version=5.8), строки 50, 74, 140–149: `bOrphanedPin` отмечает пин прежней версии узла, не нашедший соответствия при реконструкции. `bSavePinIfOrphaned` относится к сохранению такого пина, а не к факту отсутствия пары. Документированы методы установки/чтения и отдельный `AreOrphanPinsEnabled`. [UEdGraphNode 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphNode?application_version=5.8), строка 80: `bDisableOrphanPinSaving` на узле переопределяет режим сохранения как `SaveNone`. Поэтому один флаг пина не доказательство того, что он останется.

**UE 5.9.** [UEdGraphPin](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEdGraphPin) с заголовком 5.9 отдельно подтверждает оба поля и три метода. Страница `UEdGraphNode` без версии вернула 5.8; вариант с явной 5.9 не открылся. Переопределение на уровне узла пока подтверждено только в 5.8, не считается изменением или удалением в 5.9.

**Польза каталогу.** При наличии флага в снимке сохранять старый пин как отдельное наблюдение совместимости, не как активный вход/выход узла новой версии. Невидимость и осиротелость не считать синонимами. Если флаг не снят, состояние неизвестно; имя или сохранённое значение старого пина не подставлять вместо него. Наличие старого пина не доказывает возможность новой связи или исполнение. Далее документально сверить правила соединения/компиляции осиротевшего пина и поля двух сериализаторов. Editor/MCP не запускались, пилот 21/50, живой порядок Possess → Split Vector без изменений.
