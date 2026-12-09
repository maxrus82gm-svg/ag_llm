# Дельта №36.4 / №36.5

09.12.2026 · Astra · авторские OFFLINE-проверки · независимая приёмка WEB47 ожидается.

| Selector | Постоянный oracle | RED → GREEN |
|---|---|---|
| `test_readonly_recovery.ReadOnlyRecoveryTests.test_capability_creates_no_store_lock` | Два GET capability со снимком файлов и каталогов | FAIL → PASS |
| `test_d7_negative_controls.D7NegativeControls.test_N01` … `test_N05` | Начальный PASS и ожидаемый отказ при контролируемом нарушении каждого из пяти инвариантов | N01 baseline FAIL → 5 ожидаемых RED; исходные оракулы сохранены |
| `test_web_alarm_ultra_chat.DataTests.test_d7_every_get_leaves_storage_and_workspaces_unchanged` | Полное сравнение хранилища и тестовых Workspace после HTTP GET | FAIL → PASS |
| `test_web_alarm_ultra_chat.D7ManagedReadOnlyTests.test_fresh_standard_gets_do_not_create_binding_lock` | Два обхода четырёх GET, состояние NOT_CONNECTED, снимок равен исходному | FAIL → PASS |
| `test_web_alarm_ultra_chat.D7ManagedReadOnlyTests.test_standard_recovers_saved_binding_without_creating_absent_lock` | Профиль без lock восстанавливается, две модели, только READ-запросы, байты без изменений | FAIL → PASS |
| `test_web_alarm_ultra_chat.D7ManagedReadOnlyTests.test_binding_reader_reuses_existing_lock_without_write_open` | При занятом lock reader ждёт до таймаута. После освобождения читает через rb, файл остаётся без изменений | FAIL → PASS |
| `test_web_alarm_ultra_chat.D7ManagedReadOnlyTests.test_first_binding_writer_invalidates_old_lockless_snapshot` | Первый писатель удаляет привязку через штатный Delete. Reader видит смену состояния и отказывает в публикации | FAIL → PASS, отдельная мутация RED |

[Точный тестовый blob и зависимости](source_manifest.json) · [Команды, среда, объём и журналы](commands.md). Исторические файлы N01–N05 и H68 входят в исходный набор; отпечатки их оригинальных байтов берутся из `tested` манифеста H68, указанного в source manifest. Новый постоянный класс добавлен в существующий HTTP-тест. Новые ограничения TEMP-BLOCK не вводились. В №36.5 следующий этап D7 — independent OFFLINE exact source после сверки H68. External API остаётся отдельной задачей.
