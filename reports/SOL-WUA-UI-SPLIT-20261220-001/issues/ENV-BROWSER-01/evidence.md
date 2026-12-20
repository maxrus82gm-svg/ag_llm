# ENV-BROWSER-01 · Запуск Chromium

Первый запуск Chrome завершился на `crash server failed to launch, self-terminating`. Edge не создал `DevToolsActivePort`, в начале лога были ошибки Windows AppContainer и поиска Local AppData. Вне ограничений Codex оставалось предупреждение `DevTools remote debugging requires a non-default data directory` при заданном `--user-data-dir`.

Стенд H92 передаёт переменные Windows Shell браузеру. После восстановления этого шага браузеры заработали. Код сервера и guard использовали одноразовые профили и каталоги. Запросы с внешними адресами направлялись на закрытый loopback-прокси. Оба браузера прошли все сценарии после адресного исправления проверки из UI-EVM-01.

Первые стеки и журналы сохранены в локальных каталогах `browser/` и `browser-host/`. Прогоны после диагностики находятся в `browser-shell/` и `browser-shell-2/`.
