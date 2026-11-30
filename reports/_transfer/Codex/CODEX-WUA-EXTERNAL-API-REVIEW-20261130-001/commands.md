# Запуски и подтверждение результатов

Среда — Windows, Python 3.12.10 из штатной `.venv`, Node 22.20.0. Исходные срезы собраны из локальных Git-объектов. Снимок WEB40 включает восемь staged production/test файлов, прочитанных по точным SHA-256 и blob. Полный staged diff и два снимка index/diff оставлены в task-local scratch.

При запуске `offline_runner.py` из `candidate`, `baseline` или `fixed` переменная `CODEX_REVIEW_SANDBOX` указывает на отдельный абсолютный путь внутри `_ultra_agent_test/CODEX_EXTERNAL_API_REVIEW_20261130`. TEMP/TMP/TMPDIR используют одну disposable директорию. APPDATA/LOCALAPPDATA и профили отделены. Python audit hook запрещает внешний socket/DNS. Основной S2 устанавливает собственный pinned guard и проверяет точный manifest. Node VM-тесты используют подменённый fetch. HTTP-тесты слушают только loopback на ephemeral port. Встречающиеся в логах URL api.giga.chat от срабатываний httpx MockTransport синтетические.

| Запуск | Результат | Evidence |
|---|---|---|
| Baseline GPT, `python -B -X utf8 test_rt002_s2_budget_policy.py` | Exit 1, 73 run, 72 PASS, 1 FAIL, 0 ERROR/SKIP | `s2-baseline-{console,tests,result,graph}` |
| Original WEB40, тот же S2 runner | Exit 1, 72 PASS, 1 FAIL, 0 ERROR/SKIP | `s2-candidate-{console,tests,result,graph}` |
| S1 STATIC, baseline и original WEB40 | Exit 0 и 1, 16/16 и 14/16 | `s1-baseline.log`, `s1-static-candidate.log` |
| Original WEB40, `test_web_alarm_external_api` | Exit 0, 7/7 | `external-author-replay.log` |
| Original WEB40, 12 адресных независимых проверок без новых Windows path fixtures | Exit 1, 10 PASS, 2 FAIL | `original-probes.log` |
| Fixed S1 STATIC CI helper | Exit 0, 16/16 | `s1-verified.log` |
| Fixed S2 штатный runner с дополнительной изоляцией | Exit 0, 73/73, 0 ERROR/SKIP, issues=[] | `s2-verified-{console,tests,result,graph}` |
| Fixed affected Python | Exit 0, 119/119 | `python-final.log` |
| Fixed STANDARD OFFLINE/launcher | Exit 0, 83/83 | `standard-context.log` |
| Fixed JavaScript | Exit 0, 217/217 | `ui-verified.log` |
| Fixed independent API and S2 audit | Exit 0, 14/14 | `independent.log` |
| Fixed Stage5 TEST | Exit 0, 1/1 | `test-profile.log` |
| Fixed N01–N08 | Exit 0, восемь expected RED, исходные oracle PASS | `negatives.log` |
| Physical Chromium instrumentation | Изолированные Chrome/Edge не подключили DevTools. Для UI18 NOT RUN. | `browser-initial.log`, `browser.log`, `browser-edge.log`, `browser-recheck.log` |

Штатные команды из disposable tree (`REPORT` — проверенный путь этого пакета):

```text
python -B -X utf8 REPORT/offline_runner.py script reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py
python -B -X utf8 REPORT/offline_runner.py script test_rt002_s2_budget_policy.py
python -B -X utf8 REPORT/offline_runner.py tests test_web_alarm_external_api test_web_alarm_model_cards test_web_alarm_ultra_connections test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests test_web_alarm_colibri_standard_wiring.StandardWiringTests test_web_alarm_ordinary_application test_web_alarm_agent_chat.AgentChatTests test_web_alarm_ultra_chat.DataTests.test_d8_adapter_imports_no_transport_and_core_errors_never_reach_the_browser test_wua_666_gates
python -B -X utf8 REPORT/offline_runner.py tests test_web_alarm_launcher test_web_alarm_standard_live test_web_alarm_live_bootstrap test_web_alarm_gigachat_multimodel test_web_alarm_gigachat_live_control
python -B -X utf8 REPORT/offline_runner.py tests test_independent_external_api.IndependentExternalApiTests
python -B -X utf8 REPORT/offline_runner.py tests test_negative_controls.NegativeControls
node --test test_web_alarm_evm_ui.js test_web_alarm_ultra_chat_ui.js test_web_alarm_operator_ui.js
```

Ранние логи `*-initial.log` и `fixed-*.log` сохранены. При разработке патча первая попытка создания ACL вызвала ошибку Windows wrapper, затем создание нового каталога потребовало отсутствующий родитель. Исправления подтверждены повторным round-trip и проверкой DACL. Первые широкие запуски обнаружили два дефекта тестового стенда. Агентский дочерний процесс выбирал TMPDIR, отличный от TEMP родителя. В source snapshot не попал tracked launcher fixture. Пути профиля выровнены, три tracked launch-файла добавлены в срез после проверки Git blob. Финальные запуски прошли штатными селекторами. Эти повторные запуски не суммируются.

S1 FULL по историческим RAW, оригинальный hosted-лог 46305856800 и CI итогового кандидата не запускались/не проверялись. Для S1 доступен отдельный source-only результат. Hosted шаги и path filters проверены по исходникам.

В переносимых диагностических логах путь Windows-профиля пользователя заменён на `<USERPROFILE>` при наличии. Оригиналы с такой заменой сохранены в локальной task-only директории.
