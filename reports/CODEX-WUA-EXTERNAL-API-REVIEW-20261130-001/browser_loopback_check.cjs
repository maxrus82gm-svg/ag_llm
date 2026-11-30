// Drive only the isolated Chromium process started by the browser test.
const {setTimeout: pause} = require('node:timers/promises');

async function main() {
  const [port, page] = process.argv.slice(2);
  const origin = new URL(page).origin;
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(origin) || !/^\d+$/.test(port)) throw Error('loopback required');
  const tabs = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const endpoint = tabs.find(tab => tab.type === 'page')?.webSocketDebuggerUrl;
  if (!endpoint || !endpoint.startsWith(`ws://127.0.0.1:${port}/`)) throw Error('local Chromium page unavailable');
  const ws = new WebSocket(endpoint);
  await new Promise((resolve, reject) => {
    ws.addEventListener('open', resolve, {once: true});
    ws.addEventListener('error', reject, {once: true});
  });
  let sequence = 0;
  const pending = new Map();
  const call = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++sequence;
    pending.set(id, {resolve, reject});
    ws.send(JSON.stringify({id, method, params}));
  });
  ws.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (message.method === 'Fetch.requestPaused') {
      const {requestId, request} = message.params;
      const same = new URL(request.url).origin === origin;
      const params = same ? {requestId} : {requestId, errorReason: 'BlockedByClient'};
      call(same ? 'Fetch.continueRequest' : 'Fetch.failRequest', params).catch(() => {});
    }
    const operation = pending.get(message.id);
    if (operation) {
      pending.delete(message.id);
      if (message.error) operation.reject(Error(message.error.message));
      else operation.resolve(message.result);
    }
  });
  try {
    await call('Fetch.enable', {patterns: [{urlPattern: '*'}]});
    await call('Page.navigate', {url: page});
    for (let index = 0; index < 125; index++) {
      const state = await call('Runtime.evaluate', {
        expression: "document.getElementById('review-result')?.textContent",
        returnByValue: true,
      });
      const value = state.result.value;
      if (value && value !== 'PENDING') return value;
      await pause(100);
    }
    return 'FAIL browser proof timed out';
  } finally {
    call('Browser.close').catch(() => {});
    await pause(300);
    ws.close();
  }
}

main().then(verdict => {
  console.log(verdict);
  process.exitCode = verdict === 'PASS' ? 0 : 1;
}, () => {
  console.log('FAIL local browser session unavailable');
  process.exitCode = 1;
});
