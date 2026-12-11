# Дельта накопительного реестра для координатора

Профиль №37 этап 4, внешние API, EVM, Ordinary Turn. Кандидат подготовлен для независимой проверки. Общий №36.4 ведёт координатор. Воспроизведение использует существующие unittest, HTTP/DPAPI fixtures и Node DOM harness. Параметры всех запусков сохранены в [commands.md](commands.md).

| Постоянный селектор | Проверяемый результат |
|---|---|
| test_web_alarm_api_constructor.ConstructorTests.test_definitions_and_protocols | Сервер публикует схемы OAuth и DPAPI. Несовместимый протокол отклоняется без записи. |
| test_web_alarm_api_constructor.ConstructorTests.test_independent_profiles_one_key_many_models_and_no_disclosure | Две модели одного профиля используют один защищённый файл. Второй профиль того же провайдера имеет другой файл. Открытая выдача очищена от ключа и идентификатора credential. |
| test_web_alarm_api_constructor.ConstructorTests.test_native_alias_restart_and_server_owned_oauth | Имя переживает создание нового экземпляра API. Маршрут, ID и версия исполнения сохраняются. Передача API-ключа нативному OAuth отклоняется. |
| test_web_alarm_api_constructor.ConstructorTests.test_legacy_read_migrate_replay_stale_write_and_secret | Старый singleton читается без записи. Явное сохранение переносит привязку один раз, сохраняет служебную ссылку, тайм-аут, ключ и неизвестные поля. Устаревший запрос отклоняется. |
| test_web_alarm_api_constructor.ConstructorTests.test_refused_edits_are_atomic | Отказ при недопустимых URL, ID, привязке или отражении ключа. Ошибка записи после подготовки ротации сохраняет предыдущее состояние. |
| test_web_alarm_api_constructor.ConstructorTests.test_all_native_models_share_oauth_profiles_preserve_ids_and_names | Все шесть нативных моделей получают свои подписи на общем серверном профиле и возвращаются в общий селектор после повторного открытия. |
| test_web_alarm_api_constructor.ConstructorTests.test_concurrent_cas_retains_winner_and_one_key | Два писателя на одной ревизии дают 200 и 409. В хранилище один зафиксированный профиль и один ключ. |
| test_web_alarm_api_constructor.ConstructorTests.test_other_profile_changes_and_model_toggle_fence_old_pin | Операции второго профиля не влияют на первый. Выключение и повторное включение модели инвалидируют прежнюю привязку. |
| test_web_alarm_api_constructor.ConstructorTests.test_templates_for_saved_manual_wires_outlive_profile_without_grant | Шаблон зарегистрированного ручного wire ID сохраняется после удаления профиля. Его наличие не выдаёт полномочия. |
| test_web_alarm_ordinary_application.CloudRuApplicationTests.test_constructor_catalog_is_read_only_scoped_and_filtered | Штатный loopback HTTP, write token, адресный профиль, один GET /models. Выдача фильтрует недопустимые и повторные ID и отражённый синтетический ключ. После чтения отправка остаётся закрытой на исходном OFFLINE-допуске. |
| test_web_alarm_ordinary_application.CloudRuApplicationTests.test_constructor_label_snapshots_old_raw_wire_replay_and_new_turn | Две разные подписи в истории, одно и то же wire model ID, неизменные старые файлы, идемпотентный повтор, точные 24 суммарных токена на двух синтетических ответах. |

Обновлены E13–E15, E20, E28 и проверки External API в test_web_alarm_evm_ui.js. Стенды теперь предоставляют фактическую схему общего маршрута. Сохранились проверки маски, удаления с подтверждением, write token, дублирующей отправки, черновиков, конфликта ревизий, фокуса, шаблонов и запрета передачи ключа в OAuth. E20 проверяет сохранность повреждённого защищённого хранилища и блокирование записи общей формой. Исторический серверный контракт нативной карточки продолжает проверяться прежним Python-набором. Добавлены проверки недопуска при ошибках чтения и выбора ещё одной модели из результата каталога. Синтетический провайдер с двумя протоколами использует тот же компонент.

Для независимой приёмки доступны исходный RED и отдельное воспроизведение прежнего сообщения при реальном синтетическом HTTP 409. Защитные мутации H70 и S1/S2 по-прежнему проверяют фактический отказ. Все значения эталонов зафиксированы в патче и проходят сравнение со старым AST. [Сводка AST](evidence/ast-review.json)
