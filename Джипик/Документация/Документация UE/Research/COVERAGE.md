# Карта охвата · стартовый черновик

| Группа | Темы | Состояние |
|---|---|---|
| API и автоматизация | Blueprint, C++, Python, Web API, редактор, MCP | Входы в [реестре](../Sources/README.md), полного охвата нет. |
| Основы | Actor, Component, Transform, Location, Rotation, Scale, Math, Interpolation, Gameplay Framework | Девять пробных ID, Transform. Масштаб отдельно: Get/Set Actor Scale 3D и Relative Scale на следующем проходе. |
| Симуляция | Physics, Collision, Animation, Control Rig, Niagara, AI, Navigation | В очереди. |
| Пространство и ассеты | PCG, Landscape, Water, World Partition, Asset Management | В очереди. |
| Представление | Materials, Rendering, UMG, Audio, Sequencer | В очереди. |
| Системы | Networking, Multiplayer, Optimization, Profiling | В очереди. |

## Полнота Blueprint — основной результат

Цель: собрать **всё доступное** по каждой версионной сборке и профилю плагинов: узлы вызовов и событий, макросы, интерфейсы, делегаты, действия компонентов и ассетов, подсистемы, отладку, специализации K2, отдельные палитры Animation/UMG/Editor, Niagara и инструменты автоматизации Blueprint. Не считать Python, C++ или MCP полным перечнем узлов. Transform — только контрольный пример.

1. **Веб-перечень:** [официальный Blueprint API 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI) предупреждает о неполноте. Для 5.8 повторно проверять заголовок каждой страницы, не заменять её страницей 5.9. Сохранять собственные описания и факты о пинах, ограничениях и применимости; доступную ссылку держать как происхождение даже при офлайн-поиске. Это не разрешение на зеркалирование.
2. **Путь к широкому покрытию:** [FBlueprintActionDatabase::GetAllActions в 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/BlueprintGraph/FBlueprintActionDatabase/GetAllActions) возвращает зарегистрированные действия редактора. Автоматический путь проверен позже на двух точных сборках (паспорта ниже); глобальная полнота не доказана. [Find Node References](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/BlueprintGraphReferences/FindNodeReferences) подтверждён как поиск в контексте графа, не как полный экспорт. Замерять отдельно покрытие базовой сборки, каждого открытого набора плагинов, типа графа/класса и контекстных пинов; недоступные среды и пользовательские плагины отмечать как непроверенные.
3. **Материалы для другой LLM:** исходные JSONL по версиям, идентификатор/название, категория, владелец, модуль или плагин, пины, назначение, ограничения, ссылка, версия и статус. Для одноимённых операций сохранять оба владельца. Добавить журнал охвата: что найдено, что имеет описание, чего нет в открытом источнике и что ожидает разрешённой локальной выгрузки. Импорт, сортировка, дедупликация и финальная БД остаются Астре.

**Стартовый широкий пакет:** [5.8](../UE_5.8/blueprint.jsonl), [5.9](../UE_5.9/blueprint.jsonl), девять записей по восьми направлениям; полный числитель/знаменатель пока не установлен.

## BP-03 · автоматическая инвентаризация, 16.12.2026

См. [паспорт состояния по версиям и всей матрице категорий](RegistryExporter/coverage.jsonl) и [схему запуска](RegistryExporter/README.md). Счётчики по целевым семействам `discovered/exported/verified/described` остаются неизвестными; реальные суммарные счётчики строк хранятся отдельно в паспортах. Ручные Blueprint/Transform карточки сохраняются отдельно и не включаются в счётчики выгрузки. В готовых manifest раскрывать по категории как минимум экспорт/неизвестную категорию, а отдельно публиковать фактически сверенные и описанные узлы после обогащения.

### Первый прогон зарегистрированных действий

[Паспорта BP-03](RegistryExporter/live-results.jsonl) подтверждают: 5.8.4 — 48 720 строк, 1 867 групп категорий; 5.9.0 — 58 085 строк, 2 168 групп. Сами распределения по подкатегориям находятся в локальных манифестах. Матрица [coverage.jsonl](RegistryExporter/coverage.jsonl) — список **целевых семейств**, её общий охват по графам и пинам пока не измерен: группы реестра и целевые семейства не сопоставлены. [Узкая живая проба](RegistryExporter/context-results.jsonl) покрывает 6 действий × 3 графовых контекста в каждой версии без выделенного соединительного пина; не переносить эти счётчики в общий охват. MCP 5.9: 121 набор, 2 375 входных схем; MCP 5.8 не запрашивался. Ручные карточки не суммировать с живым реестром.

### Поверхности за пределами обычного Blueprint Event Graph

Документальная повторная сверка 16.12.2026, без запуска редактора: примеры ниже не добавляют строк в счётчики выгрузки.

<a name="bp-03-umg-palette"></a>
**UMG Designer.** В [5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UMGEditor/FWidgetTemplateBlueprintClass?application_version=5.8) шаблон может указывать на ещё не загруженный Widget Blueprint. [IsUsableWidgetClass](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UMGEditor/FWidgetBlueprintEditorUtils?application_version=5.8) имеет варианты для класса и метаданных ассета. В [5.9](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UMGEditor/UWidgetBlueprintEditorSubsystem/GetWidgetClassInfo) запрашиваются данные **одного** класса; это не выгрузка всей палитры и не доказательство добавления в 5.9. Проверка: один нативный виджет и один тестовый Widget Blueprint до загрузки/после открытия. Записать происхождение, категорию и видимость в Designer; событие в Event Graph считать отдельно.

<a name="bp-03-animation-transition"></a>
**Анимация.** [Руководства 5.8](https://dev.epicgames.com/documentation/unreal-engine/transition-rules-in-unreal-engine?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/transition-rules-in-unreal-engine) отдельно описывают узлы правил перехода. Контроль: `Current State Time`, время текущего состояния в секундах; само правило выдаёт логическое условие. API 5.8 различает [машину состояний](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Editor/AnimGraph/UAnimationStateMachineSchema) (базовая схема UEdGraphSchema, отдельный сбор меню), [позу состояния](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/AnimGraph/UAnimationStateGraphSchema) и [правило перехода](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/AnimGraph/UAnimationTransitionSchema) (схема K2). Точные классы 5.9 не подтверждены. Проверка: в одном тестовом Animation Blueprint каждой сборки раздельно снять меню Event Graph, машины состояний, позы и правила. Зафиксировать происхождение пункта в меню, класс схемы и пины реально размещённого узла. Отсутствие в контексте не означает удаления в версии.

<a name="bp-03-niagara-scope"></a>
**Niagara.** [Scratch Pad 5.8](https://dev.epicgames.com/documentation/unreal-engine/niagara-scratch-pad-modules-in-unreal-engine?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/niagara-scratch-pad-modules-in-unreal-engine): локальный модуль принадлежит системе или эмиттеру, не виден как отдельный ассет; самостоятельный Niagara Module Script учитывать отдельно. В Niagara-графе `Map Get` читает, а `Map Set` пишет в Niagara Parameter Map, не в Blueprint Map. [API 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/NiagaraEditor/FNiagaraCompilationGraphBridge) подтверждает `UNiagaraGraph` и `UNiagaraNodeParameterMapGet`; API 5.9 и полнота меню не проверены. Контроль после разрешения: в каждой сборке один локальный модуль и отдельный ассет из него; отдельно записать группу стека, владельца/видимость и фактические пины `Map Get` для выбранного параметра. Не смешивать стек, внутренний граф и действия K2.

<a name="bp-03-rigvm-surfaces"></a>
**Control Rig / RigVM.** В руководствах [5.8](https://dev.epicgames.com/documentation/unreal-engine/control-rig-forwards-solve-and-backwards-solve-in-unreal-engine?application_version=5.8) и [5.9](https://dev.epicgames.com/documentation/unreal-engine/control-rig-forwards-solve-and-backwards-solve-in-unreal-engine) `Forwards Solve` ведёт от контролов к скелету, `Backwards Solve` — обратно. Это режим исполнения, не подтверждение видимости пункта меню. В API 5.8 [URigVMGraph::GetNodes](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/RigVMDeveloper/URigVMGraph?application_version=5.8) перечисляет узлы уже открытого графа, [URigVMPin::GetCPPType](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/RigVMDeveloper/URigVMPin) даёт C++-тип пина. Точный API 5.9 и способ полного перечисления меню не подтверждены. Контроль после разрешения: меню отдельного тестового Rig Graph без выделения и от типизированного пина, плюс пины размещённого узла; записать направление события и плагины, без Sequencer/bake. Не суммировать эти наблюдения с реестром K2.
