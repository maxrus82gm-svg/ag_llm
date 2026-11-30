# Матрица интерфейса и негативных контролей

| ID | Проверка | Результат и источник |
|---|---|---|
| UI01 | Кнопка в колонке API | PASS, DOM source и EVM JS. |
| UI02 | Открытие формы | PASS, GET, существующий JS oracle. |
| UI03 | Закрытие без сохранения | PASS, новый EVM JS сценарий, POST не требуется. |
| UI04 | Маскированный ввод | PASS, type=password, существующий EVM JS. |
| UI05 | Очистка после сохранения, отказа и отмены | PASS, EVM JS включая добавленный сценарий. |
| UI06 | Ответ сервера с ошибкой | PASS, JS 409 и HTTP 403/405/413/415. |
| UI07 | Повторная отправка | PASS, deferred POST в EVM JS, один запрос. |
| UI08 | Сохранение | PASS, синтетический HTTP POST + DPAPI. |
| UI09 | Появление седьмой карточки | PASS, каталог API и ModelCards в Python. |
| UI10 | Восстановление | PASS, новый экземпляр API поверх той же disposable папки в Python. |
| UI11 | Ротация | PASS, Python DPAPI round-trip/CAS/rollback. |
| UI12 | Удаление с подтверждением | PASS, симуляции подтверждения и отмены в JS, серверное удаление и очистка в Python. |
| UI13 | Исходные шесть моделей | PASS, сравнение точных проекций до добавления и после удаления. |
| UI14 | Избранное и порядок | PASS, существующая EVM regression и отдельные файлы view/settings. |
| UI15 | Нет статуса готовности генерации | PASS, API false, disabled, nonselectable, check/enable denied. |
| UI16 | Повреждённый профиль | PASS, DPAPI corrupt, invalid schema/ID, UI error и readback. |
| UI17 | STANDARD и TEST | PASS, локальный STANDARD endpoint, stage5 TEST GET/POST 404, launcher suite. |
| UI18 | Компактность и доступность в реальном браузере | NOT RUN, изолированные Chrome и Edge не дошли до страницы. Проверены связи label/input, masked input и состояния в JS. |

| ID | Мутация только в тестовом процессе | Ожидаемый и полученный RED |
|---|---|---|
| N01 | Пропустить проверку capability | Write oracle обнаруживает 200 вместо 403. |
| N02 | Записать синтетический canary без защиты | Storage oracle находит canary в файле. |
| N03 | Поместить canary в ответ | HTTP oracle обнаруживает значение. |
| N04 | Подставить текущую ревизию вместо переданной | Stale oracle выявляет отсутствие 409. |
| N05 | Удалить старый blob до commit | Rollback oracle обнаруживает потерю файла. |
| N06 | Выдать enabled для Cloud.ru | Generation oracle обнаруживает true. |
| N07 | Принять произвольный provider URL | Oracle обнаруживает отсутствие отказа. |
| N08 | Добавить запрещённую policy-зависимость в AST fixture | S2 граф возвращает PRODUCTION_REACHES_POLICY. |

Точные выводы и нулевое количество ожидаемых ошибок оболочки в `evidence/negatives.log`. Каждый oracle сначала запускается на неизменённой копии и затем в новом disposable профиле с временной in-process мутацией.
