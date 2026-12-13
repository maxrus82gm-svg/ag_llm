# H81 · Как повторить исчезновение реплики

Воспроизведено 13–14.12.2026 на №801. Штатные 251 тест JS проходят без этого дополнительного сценария. Результаты с точными измерениями есть в [windows.json](windows.json).

## Быстрый тест

В изолированной копии №801 из корня проекта объединить `test_web_alarm_ultra_chat_ui.js`, перевод строки и [сценарий](older-page.js.txt) во временный файл `probe81.js` рядом с тестом. Исходный файл оставить без изменений. Выполнить `node --test --test-name-pattern=WEB52 probe81.js`. Команда обращается к штатному стенду с синтетическими маршрутами. Node 24.24.0, Linux, exit 1.

```json
{"timing":"before","echo":false,"status":false,"draft":true,"readOnly":true,"posts":1,"finalCopies":1}
{"timing":"after","echo":false,"status":false,"draft":true,"readOnly":true,"posts":1,"finalCopies":1}
```

Ожидаются `echo=true`, `status=true` для обоих порядков событий. Два раза получено false. Параметр timing задаёт положение нажатия «Показать ранее» относительно Enter. Ответ истории в обоих случаях приходит между Enter и подтверждением Turn.

## Контроль в Edge

Использовать [штатный изолированный стенд H81](../../reproduce.md) с синтетическими данными и MockTransport. Только в отдельной копии драйверов рядом с их sources.json в browser.py заменить `dict(name="large-cold")` на `dict(name="large-cold",accept=5)`. В edge.cjs перед веткой `if(c.accept){` добавить код ниже. Саму ветку заменить на `if(c.accept&&i!==2){` для раздельных снимков. Остальные условия, контроль RAW, имитация и ограничения сети сохраняются. Метка запуска run_edge.py — edgeOlderWEB52.

```js
   if (i===2) {
     await pause(300);
     const inspect = 'const list=el("#chatHistory");return {rows:list.childElementCount,user:list.innerText.includes('+JSON.stringify(input)+'),status:list.innerText.includes("\\u041e\\u0442\\u043f\\u0440\\u0430\\u0432\\u043b\\u044f\\u0435\\u0442\\u0441\\u044f"),readOnly:el("#chatInput").readOnly,older:!el("#chatOlder").hidden&&!el("#chatOlder").disabled,accepted:!!probe.ms.accepted,posts:probe.posts}';
     const start = await dom(inspect);
     console.log("H81_ENTER",JSON.stringify(start));
     if (!start.user||!start.status||!start.older||start.accepted) throw Error("precondition");
     await shot("before-older");
     await dom('el("#chatOlder").scrollIntoView();el("#chatOlder").click()');
     await wait("older response","return el('#chatHistory').childElementCount>"+start.rows+"&&!el('#chatOlder').disabled",24);
     await dom('el("#chatScroll").scrollTop=el("#chatScroll").scrollHeight');
     await pause(220);
     const end = await dom(inspect);
     console.log("H81_OLDER",JSON.stringify(end));
     if(end.accepted||end.posts!==1)throw Error("ordering");
     await shot("after-older");
   }
```

На стенде 222 старые записи и одна подтверждённая пара. Это измерительный запуск. Exit 0 означает, что драйвер завершил четыре запроса и проверил конечные сообщения. Критерий видимости оценивается по H81_ENTER и H81_OLDER. В обоих случаях до подтверждения ожидаются user=true, status=true, posts=1. Перед перерисовкой 51 элемент, после — 100 вместо 101. После возврата вниз в самом списке нет текста и метки. Финал в единственном экземпляре. Для постоянной регрессии дополнительно требовать оба признака до подтверждения и сверять ID после него.
