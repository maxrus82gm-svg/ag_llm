# ENV-CONTRACT-01 · Контракт Colibri в копии

В `D7ManagedReadOnlyTests.test_standard_recovers_saved_binding_without_creating_absent_lock` первый стек показал `ReadOnlyCatalogTests.setUp` → `Colibri Bridge Contract.__init__` → `BridgeFault: contract_unavailable`. Скопированы были Python и JSON, а контракт читает также `web_alarm/colibri_contract_v1/openapi.yaml` с побайтовой проверкой.

В полной копии добавлен исходный YAML. Повтор проверки чтения привязки и полный набор Colibri STANDARD завершились 18 из 18. Хеши общих исходников в обеих копиях совпали.

Локальные журналы `py-chat.log`, `py-chat-junction.log` и `py-chat-contract.log`.
