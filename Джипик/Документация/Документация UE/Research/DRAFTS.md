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

<a name="bp-03-interface-call-variants"></a>
**BP-03 · 17.12.2026 · проход 09:30 ЕКБ · интерфейс: контракт, реализация и вызов**<br>
**Результат.** Blueprint Interface определяет имя функции и типизированные входы/выходы без тела ([5.8](https://dev.epicgames.com/documentation/unreal-engine/blueprint-interface-in-unreal-engine?application_version=5.8), [5.9](https://dev.epicgames.com/documentation/unreal-engine/blueprint-interface-in-unreal-engine)). Реализация принадлежит Blueprint, который добавил или унаследовал интерфейс. Раздел о вызовах Epic для [5.8](https://dev.epicgames.com/documentation/unreal-engine/implementing-blueprint-interfaces-in-unreal-engine?application_version=5.8#call-interface-functions) и [5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/implementing-blueprint-interfaces-in-unreal-engine#call-interface-functions) различает три формы: `Object` для объекта известного класса, реализующего интерфейс; `Interface` для ссылки соответствующего интерфейсного типа; `Message` для общей объектной ссылки. Если получатель не поддерживает интерфейс, последний вызов не сообщает об этом ошибкой. Поэтому для LLM нельзя объединять три формы в один рецепт по совпадению имени; существование строки не доказывает, что сработает нужная реализация.<br>
**Граница доказательства.** В [API 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_Message?application_version=5.8) `UK2Node_Message` наследует `UK2Node_CallFunction`. Открытая страница класса без параметра в этот проход тоже помечена 5.8, класс 5.9 по ней не подтверждён. Не назначать системные классы формам Object/Interface по одному названию. Схемы пинов и доступность в меню не измерялись.<br>
**Дальше.** После Possess и отдельного разрешения сравнить одну условную функцию `GetStatus` с выходом в интерфейсе, реализацию у тестового Actor и три формы вызова с типами Target. Раздельно записать декларацию, принадлежность реализации, форму вызова, схему/контекст меню и наблюдаемые пины; совместимость и успешный вызов не выводить из меню. Не считать каждую реализацию новым встроенным узлом. Редактор, MCP и экспортёр не запускались.

<a name="bp-03-dispatcher-actions"></a>
**BP-03 · 17.12.2026 · проход 10:30 ЕКБ · Event Dispatcher: свойство, операции и обработчики**<br>
**Результат.** Руководства Epic ([5.8](https://dev.epicgames.com/documentation/unreal-engine/event-dispatchers-in-unreal-engine?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/event-dispatchers-in-unreal-engine)) описывают один диспетчер с объявленными входами, который вызывает подписанные обработчики. Не сводить создаваемый по сигнатуре обработчик, подписку и вызов к одной записи. В Blueprint класса для собственного диспетчера Target подставляется как Self; в Level Blueprint документация указывает ссылку на экземпляр. Для каждой операции записывать фактический Target и отдельно учитывать контекст графа. Без подписок вызов не активирует обработчик; повторное выполнение Bind для того же обработчика не создаёт вторую подписку по руководствам о привязке ([5.8](https://dev.epicgames.com/documentation/unreal-engine/binding-and-unbinding-events-in-unreal-engine?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/binding-and-unbinding-events-in-unreal-engine)). `Unbind All Events` может затронуть обработчики и из Blueprint класса, и из Level Blueprint; перед рекомендацией для LLM явно отметить область удаления, не выводить её из подписи пина.<br>
**Опора для экспорта.** В обеих версиях API `UK2Node_BaseMCDelegate` ([5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_BaseMCDelegate?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_BaseMCDelegate)) публикует `DelegateReference`, `GetProperty`, `GetDelegateSignature` и `GetDelegatePin`. `UK2Node_AddDelegate` в [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_AddDelegate?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_AddDelegate) наследует этот класс. Это даёт кандидата для связи операции со свойством и сигнатурой, но не гарантирует стабильный ID или совпадение шаблона и экземпляра. [API 5.8 для `UK2Node_CallDelegate`](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_CallDelegate?application_version=5.8) показывает выделение пинов из входов функции; точная страница класса для 5.9 не подтверждена, хотя руководство 5.9 описывает вызов.<br>
**Дальше.** После Possess и отдельного разрешения сравнить два одноимённых синтетических диспетчера разных классов, один с параметром. Отдельно записать владельца свойства, сигнатуру, Bind/Call/Unbind как операции, обработчик как связанное событие, фактическое меню и пины при Self и при внешнем Target. Область реального удаления подписок не проверялась. Unreal, MCP и экспортёр не запускались.

<a id="bp-03-variable-scope"></a>
### BP-03 · Get/Set: переменная, область видимости и пины экземпляра · 17.12.2026

**Сверено по Epic, без запуска.** В руководствах [5.8](https://dev.epicgames.com/documentation/unreal-engine/blueprint-variables-in-unreal-engine?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/blueprint-variables-in-unreal-engine) Get читает значение, Set записывает его при выполнении по проводу Exec; оба узла добавляются для выбранной переменной, например из My Blueprint. В рекомендациях [5.8](https://dev.epicgames.com/documentation/unreal-engine/blueprint-best-practices-in-unreal-engine?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/blueprint-best-practices-in-unreal-engine?lang=en-US) переменная класса и локальная переменная функции имеют разную область: локальная не видна другим функциям и Event Graph. Доступ из другого Blueprint не следует из одного имени поля. API редактора `UK2Node_VariableGet` ([5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_VariableGet?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_VariableGet)) документирует `SetPurity` с перераспределением Exec-пинов; это не доказывает, что переключение доступно для каждого типа переменной. `UK2Node_VariableSet` ([5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_VariableSet?application_version=5.8) / [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_VariableSet)) — отдельный класс операции.

**Пробел экспортёра.** Общий проход пишет класс узла, владельца действия и подпись spawner; даже выбранный шаблон не пишет отдельную разрешённую ссылку на переменную ([код №927](https://github.com/maxrus82gm-svg/ag_llm/blob/93a1726057e7a26e4ba36f2dfadab474462fc8fd/%D0%94%D0%B6%D0%B8%D0%BF%D0%B8%D0%BA/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F%20UE/Research/RegistryExporter/Source/GipikUERegistry/Private/GipikUERegistry.cpp#L150-L209)). [UK2Node_Variable 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/UK2Node_Variable?application_version=5.8) и [FMemberReference 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMemberReference?application_version=5.8) дают кандидаты для нормализации: ссылка, имя, класс владельца, локальная область и GUID при наличии. Подробные API этих двух типов именно с заголовком 5.9 отдельно не подтверждены. Предложение для карты охвата: раздельно учитывать операцию Get/Set, объявление переменной и наблюдение размещённого узла (граф, режим, реальные пины и тип). Класс узла или подпись действия в одиночку не доказывает доступность локальной переменной; GUID пока не считать стабильным между сборками.

**Проверка после Possess, только при отдельном разрешении:** в каждом изолированном тестовом проекте создать переменную класса и по одной одноимённой локальной в двух функциях. Сохранить результаты меню и `My Blueprint` в Event Graph и обеих функциях, сравнить разрешение ссылки и пины Get/Set. Отдельно взять объектную переменную и снять пины обычного Get и варианта с Exec только если редактор его предлагает. Проверить отличия интерфейса без объявления различий версий до фактического прогона. Новых выгрузок, счётчиков и изменений схемы базы нет.
