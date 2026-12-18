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
### BP-03 · Set: Make Set, Add, Contains Item · 18.12.2026, 16:30 ЕКБ · черновик по первоисточникам

- **Make Set:** [API 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeSet?application_version=5.8) и [API 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_MakeSet) подтверждают редакторский `UK2Node_MakeSet` в BlueprintGraph, наследник `UK2Node_MakeContainer`, с интерфейсом добавления пинов. Это конструктор множества, не переменная Setter, не Make Array и не операция библиотечного Add. Обе страницы называют выход в описании GetOutputPinName «array»; это противоречит назначению класса и не подтверждает тип пина. Прямой паспорт Blueprint, фактическое меню, подписи пинов и типизацию экземпляра не подтвердил. Проверяемый вызов-кандидат: Make Set → типизированная переменная Set<Name>, дальше операции от её пина.
- **Add:** [Blueprint 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Set/Add) подтверждает Exec In, wildcard Target Set и New Item, только Exec Out. Передать переменную множества и один элемент её типа, читать переменную после Out. Не путать с Add Items (пакет из массива) и Add массива (не подставлять выход индекса). [API 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary?application_version=5.8) и [API 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary) отдельно подтверждают `UBlueprintSetLibrary::Set_Add`, `Utilities|Set`, BlueprintCallable/CustomThunk, void. `int32` в декларации с метаданными SetParam не означает ограничение Blueprint на Integer; const в декларации CustomThunk не отменяет описанную операцию над множеством. Прямой паспорт 5.8 не открыт.
- **Contains Item:** [Blueprint 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Set/ContainsItem) подтверждает wildcard Target Set и Item to Find → Boolean Return Value, без Exec. Отдать Boolean на Branch, если нужно только проверить наличие; не обещать выдачу позиции или самого элемента. Те же [API 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary) подтверждают `Set_Contains` / BlueprintPure / CustomThunk. Паспорт Blueprint 5.8 не открыт: для него опора на API, а не на переписанную карточку 5.9. Идентифицировать по контейнеру и библиотеке, не по надписи Contains Item.
- **Контроль для поиска Астры, UE 5.9:** «Как получить копию для индексного обхода Set?» → [Get Item By Index](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary/Set_GetItemByIndex), порядок вставки не гарантирован. «В dotted-списке вижу ProbeSet[3]; можно запросить ProbeSet[0]?» → нет, [List Object Property Names](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/ToolsetLibrary/ListObjectPropertyNames?lang=en-US) показывает число элементов, а не допустимый индекс в пути. Не переносить между поверхностями строковый результат Blueprint, массив строк [C++](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ToolsetRegistryEditor/UToolsetLibrary/ListObjectPropertyNames?lang=en-US) или описанную глубину Python по умолчанию (1). MCP-имя и JSON-схема не сверены; нет доказательства непрерывного диапазона индексов обхода или поведения за пределами.
- **После Possess:** в обоих изолированных билдах вызвать меню с Set<Name>, Array<Name> и Map<Name, Integer> и разделить выдачу меню, соединение и исполнение. Для Set проверить Make Set с повтором A, Add существующего A и нового B, Contains существующего/отсутствующего. Снять фактические типы, значения пинов, количество элементов; декларации не считать живым наблюдением. Версионная дельта не установлена; запусков UE/MCP и изменений счётчиков не было.

<a id="bp-03-set-remove-items-clear"></a>
### BP-03 · Set Remove, Remove Items и Clear · 18.12.2026, 17:33 ЕКБ · на сверке

- **Remove — один элемент.** [Паспорт Blueprint 5.8](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/Set/Remove): Exec In, wildcard Target Set и Item; Exec Out и Boolean Return Value. True означает фактическое удаление, False — равного элемента не было. [Set_Remove 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary/Set_Remove?application_version=5.8) и [Set_Remove 5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary/Set_Remove) независимо подтверждают семантику bool и имя операции. Прямой паспорт Blueprint 5.9 не подтвердился: URL без версии на проверке вернул 5.8.
- **Remove Items — список значений для удаления.** [Паспорт Blueprint 5.8](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/Set/RemoveItems?lang=en-US): Exec In, wildcard Target Set и Items; только Exec Out. Items — массив элементов, не второе множество и не индексы. [UBlueprintSetLibrary 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UBlueprintSetLibrary) фиксируют Set_RemoveItems с входом массива и void. Не переносить Boolean от Remove на пакетный вызов: Exec Out не сообщает, сколько значений было найдено или удалено. Прямой паспорт Blueprint 5.9 не подтвердился.
- **Clear — удалить всё.** [Паспорт Blueprint 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Utilities/Set/Clear) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/Set/Clear) показывают Exec In и wildcard Target Set → Exec Out, без входа Item и без выходного набора/флага. Те же две версии API подтверждают Set_Clear, void. Для ветвления по результату очистки использовать последующее чтение того же набора, а не Exec как флаг.
- **Откуда вызывать.** Все три в Blueprint Set Library, категория Utilities → Set; по API обеих версий BlueprintCallable/CustomThunk. Для первого поиска начать с пина переменной Set<Name>, подать Name в Remove либо Array<Name> в Remove Items; для Clear достаточно целевой переменной. Это кандидат контекста, не наблюдение меню. Формальные const и int32 в декларации CustomThunk не доказывают ни неизменность целевого множества при Blueprint-вызове, ни ограничение пинов только типом Integer.
- **После Possess, в обеих сборках.** Из исходного {A,B,C}: Remove B, затем повторно Remove B (по документации ожидаются true, затем false); в отдельной копии Remove Items [A,A,Z] и с пустым массивом (проверить итоговое множество и отсутствие флага); Clear для заполненного и пустого Set. Снимать меню, совместимость пинов и исполнение отдельно. Дельта 5.8→5.9 не установлена, UE/MCP не запускались, счётчики не менялись.
