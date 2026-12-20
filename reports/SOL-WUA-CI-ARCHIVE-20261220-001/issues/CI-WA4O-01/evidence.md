# CI-WA4O-01 · Каталог доказательств Smoke

Первый локальный запуск `wa4o-focused` остановился до тестов с `ValueError: WA4-A test evidence must stay inside the disposable Python temp directory`. Локальная команда передала путь рядом с TEMP. Штатный runner правильно отказал.

Для повтора выход перенесён внутрь TEMP этой изолированной копии. Команды, селекторы и проверяющий код Smoke сохранены. Первый журнал находится в `wa4o-focused.log`, результат повтора в `wa4o-focused-repeat.log`.

Повтор выполнил 29 тестов, 28 PASS и 1 FAIL. `DemoLauncherTests.test_launcher_starts_local_fixture_and_serves_ui_without_browser` вернул `Operator panel HTML not served`. Лаунчер ищет `<title>Web Alarm Workspace</title>`. Страница отдаёт заголовок «Студия Нейрополис».

Адресные запуски на исходной и итоговой копиях воспроизвели тот же FAIL. SHA-256 собранной страницы совпал, а тест, лаунчер и код страницы совпали побайтово. Доказательства в `wa4o-title-old.log`, `wa4o-title-new.log` и `wa4o-preexisting.json`. Изменение этой проверки выходит за пределы переноса.
