// Ultra Chat stage 1 (CLAUDE-WUA-CHAT-S1-READONLY-UI-001): run the actual shipped client in the same deterministic
// DOM adapter as the operator and EVM tests (node:vm, no packages, no network, no project writes). Every server
// answer is a fixture; the page must render it as text, keep the read token to /ultra/chat/* only and never write.
'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, 'web_alarm/ui.py'), 'utf8');
const script = source.match(/<script>([\s\S]*?)<\/script>/)[1];

class Element {
  constructor(tag = 'div') {this.tag = tag; this.children = []; this.parentNode = null; this.attrs = {}; this.dataset = {}; this.style = {}; this.hidden = false; this.disabled = false; this.value = ''; this._text = '';}
  set textContent(value) {this.replaceChildren(); this._text = value == null ? '' : String(value);}
  get textContent() {return this._text + this.children.map(c => c.textContent).join('');}
  append(...children) {
    for (let child of children) {
      // DOM append converts null to a text node and MOVES existing nodes. A detached ID is not discoverable.
      if (!(child instanceof Element)) {const text = new Element('#text'); text.textContent = String(child); child = text;}
      if (child.parentNode) child.parentNode.children.splice(child.parentNode.children.indexOf(child), 1);
      child.parentNode = this; this.children.push(child);
    }
  }
  replaceWith(node) {
    const parent=this.parentNode;
    if(parent)parent.replaceChildren(...parent.children.map(child=>child===this?node:child));
  }
  prepend(...children) {this.replaceChildren(...children, ...this.children);}
  replaceChildren(...children) {this._text = ''; for (const child of this.children) child.parentNode = null; this.children = []; this.append(...children);}
  setAttribute(name, value) {this.attrs[name] = String(value);}
  getAttribute(name) {return this.attrs[name] ?? null;}
  removeAttribute(name) {delete this.attrs[name];}
  focus() {this.document.activeElement = this;}
}
const settle = async () => {for (let i = 0; i < 60; i++) await new Promise(setImmediate);};
const TOKEN = 'T'.repeat(43);
const HEADER = 'X-WebAlarm-Ultra-Chat-Token';
const cap = (extra = {}) => ({ultra_chat: {available: true, reason: null, scope: 'ultra_chat_read', header: HEADER, token: TOKEN, ...extra}});
const ws = (id, name, history = 'ok') => ({wa_workspace_id: id, display_name: name, history});
const chatItem = (id, title, status = 'ok') => status === 'ok' ? {chat_id: id, status, title, created_at: '2026-10-01T10:00:00+00:00'} : {chat_id: id, status};
const msg = (n, role, text, outcome, extra = {}) => ({message_id: 'msg_' + String(n).padStart(32, '0'), role, created_at: `2026-10-01T10:00:${String(n).padStart(2, '0')}+00:00`, text, outcome, ...extra});
const page = (messages, extra = {}) => ({wa_workspace_id: 'ws_a', chat_id: 'chat_a', chat: {chat_id: 'chat_a', title: 'Первый диалог'}, history_state: 'complete',
  excluded: {}, excluded_ids: [], total_messages: messages.length, outcome_source: 'run_index', messages, page: {limit: 50, returned: messages.length, has_more: false, next_before: null}, ...extra});
const MESSAGES_A = '/ultra/chat/workspaces/ws_a/chats/chat_a/messages?limit=50';

function harness({routes = {}, hash = null, storage = null, offline = false} = {}) {
  const h = {calls: [], routes: new Map(Object.entries(routes)), stored: [], replaced: []};
  const elements = {};
  const root = new Element('document'), stack = [root];
  const markup = source.slice(source.indexOf('<body'), source.indexOf('<script>'));
  for (const m of markup.matchAll(/<(\/?)([a-z0-9]+)\b[^>]*>/g)) {
    if (m[1]) {while (stack.length > 1 && stack.pop().tag !== m[2]) {} continue;}
    const e = new Element(m[2]); e.hidden = /\shidden(?:\s|>)/.test(m[0]);
    for (const [, name, value] of m[0].matchAll(/\s([a-z][a-z-]*)="([^"]*)"/g)) e.attrs[name] = value;
    e.disabled = /\sdisabled[\s>]/.test(m[0]);
    if (e.attrs.id) {e.id = e.attrs.id; elements[e.id] = e;}
    stack.at(-1).append(e);
    if (!['input', 'br', 'hr', 'img', 'meta', 'link'].includes(e.tag)) stack.push(e);
  }
  const all = () => {const nodes = []; const add = e => {nodes.push(e); e.children.forEach(add);}; add(root); return nodes;};
  const document = {hidden: false, activeElement: null, getElementById: id => all().find(e => e.id === id) || null, createElement: tag => {const e = new Element(tag); e.document = document; return e;}, querySelectorAll: () => []};
  document.body = all().find(e => e.tag === 'body');
  if (offline) document.body.setAttribute('data-stage5-offline', 'true');
  all().forEach(e => e.document = document);
  const defaults = url => {
    if (url === '/status') return {service: 'web_alarm_server', mode: 'server', api_version: 1};
    if (url === '/workspaces') return {workspaces: []};
    if (url === '/ui/tasks') return {active: [], completed: [], errors: []};
    if (url === '/ui/capabilities') return {folder_picker: {available: false, reason: 'disabled', token: null}};
    if (url === '/ui/ultra-chat/capability') return cap();
    if (url === '/ultra/connections/selection?role=chat') return {selection: {role: 'chat', state: 'SAVED', display_name: 'Модель А', model_id: 'a', provider_model_id: 'A', connection_id: 'api:p:a'}};
    if (url === '/ultra/chat/workspaces') return {state: 'ok', workspaces: [ws('ws_a', 'Проект А'), ws('ws_b', 'Проект Б')]};
    if (url === '/ultra/chat/workspaces/ws_a/chats') return {wa_workspace_id: 'ws_a', display_name: 'Проект А', state: 'ok', chats: [chatItem('chat_a', 'Первый диалог')], excluded: {}};
    if (url === MESSAGES_A) return page([msg(1, 'user', 'привет', 'request'), msg(2, 'assistant', 'ответ', 'completed', {model: 'Модель А'})]);
    return {httpError: true, status: 404, data: {error: {code: 'not_found', message: 'fixture has no route'}}};
  };
  const storageMap = storage || new Map();
  const context = {document, console, AbortController, crypto: require('node:crypto').webcrypto,
    setTimeout: (fn, ms) => {const t = setTimeout(fn, ms); t.unref(); return t;}, clearTimeout,
    setInterval: () => 0, Date, localStorage: {getItem: k => storageMap.get(k) ?? null, setItem: (k, v) => {h.stored.push([k, String(v)]); storageMap.set(k, String(v));}, removeItem: k => storageMap.delete(k)},
    window: {confirm: () => true, matchMedia: () => ({matches: false}), scrollTo: () => {}, addEventListener: () => {}},
    navigator: {locks: {request: async (k, o, fn) => fn({name: k})}, clipboard: {writeText: async () => {}}},
    fetch: async (url, opts) => {
      h.calls.push({url, method: opts.method || 'GET', headers: {...(opts.headers || {})}, body: opts.body});
      const route = h.routes.get(url);
      const value = route ? await route(opts) : defaults(url);
      if (value?.httpError) return {ok: false, status: value.status, json: async () => value.data};
      return {ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(value))};
    }};
  if (hash !== null) {
    context.location = {hash};
    context.history = {replaceState: (s, t, u) => h.replaced.push(u)};
  }
  h.context = vm.createContext(context);
  h.el = id => elements[id];
  h.all = all;
  h.run = code => vm.runInContext(code, h.context);
  h.chatCalls = () => h.calls.filter(c => c.url.startsWith('/ultra/chat/'));
  h.items = () => h.el('chatHistory').children;
  h.picks = id => id === 'chatWorkspaceList' ? h.el(id).children.map(g => g.children[0].children[0]) :
    id === 'chatList' ? h.el(id).children.map(row => row.children[0]) : h.el(id).children;
  vm.runInContext(script, h.context);
  return h;
}

const S5_TURN = '/ultra/chat/workspaces/ws_a/chats/chat_a/turns';
const S5_SCOPE = 'webAlarm.testTurn.ws_a.chat_a';
const S5_WRITE = 'X-WebAlarm-Ultra-Chat-Write-Token';
test('shutdown requires confirmation and sends one scoped POST', async () => {
  const routes={
    '/ui/ultra-chat/write-capability':()=>({ultra_chat_write:{available:true,header:S5_WRITE,token:'W'.repeat(43)}}),
    '/ui/shutdown':()=>({state:'STOPPING',scope:'THIS_INSTANCE'})
  };
  const h=harness({routes});await settle();
  h.context.window.confirm=()=>false;
  await h.el('shutdownWebAlarm').onclick();
  assert.equal(h.calls.filter(c=>c.url==='/ui/shutdown').length,0);
  h.context.window.confirm=()=>true;
  await h.el('shutdownWebAlarm').onclick();
  const posts=h.calls.filter(c=>c.url==='/ui/shutdown');
  assert.equal(posts.length,1);
  assert.equal(posts[0].method,'POST');
  assert.equal(posts[0].headers[S5_WRITE],'W'.repeat(43));
  assert.deepEqual(JSON.parse(posts[0].body),{confirmation:'SHUTDOWN WEB ALARM'});
  assert.match(h.el('shutdownResult').textContent,/вкладку можно закрыть/);
});
function offlineRoutes(routes = {}) {
  return {
    '/ui/ultra-chat/capability': () => ({...cap(), turn_test: {available: true, mode: 'TEST_OFFLINE',
      models: [{model_id: 'gigachat_2_pro', display_name: 'TEST Pro'}, {model_id: 'gigachat_ultra', display_name: 'TEST Ultra'}]}}),
    '/ui/ultra-chat/write-capability': () => ({ultra_chat_write: {available: true, header: S5_WRITE, token: 'W'.repeat(43)}}),
    [S5_TURN + '/latest']: () => ({turn: null, text: null}),
    ...routes,
  };
}
const offlineTurn = (body, state, extra = {}) => ({turn_id: 'turn_fixture', mode: 'TEST_OFFLINE', state,
  idempotency_key: body.idempotency_key, references: {model_ref: body.model_ref}, ...extra});

test('S5 UX manual check acknowledges pending and repeated unchanged status without POST', async () => {
  const h = harness({offline: true, routes: offlineRoutes()});
  await settle();
  const body = {idempotency_key: 'fixture_key_check', model_ref: 'gigachat_2_pro'};
  let release;
  h.routes.set(S5_TURN + '/latest', () => new Promise(resolve => {release = resolve}));
  const checking = h.el('chatTurnCheck').onclick();
  await settle();
  assert.match(h.el('chatTurnCheckResult')?.textContent ?? '', /Проверяем состояние/);
  assert.equal(h.el('chatTurnCheck').disabled, true);
  release({turn: offlineTurn(body, 'SUCCEEDED'), text: 'Проверка'});
  await checking;
  const first = h.el('chatTurnCheckResult').textContent;
  assert.match(first, /Проверка №1 завершена/);
  h.routes.set(S5_TURN + '/latest', () => ({turn: offlineTurn(body, 'SUCCEEDED'), text: 'Проверка'}));
  await h.el('chatTurnCheck').onclick();
  assert.match(h.el('chatTurnCheckResult').textContent, /Проверка №2 завершена/);
  assert.notEqual(first, h.el('chatTurnCheckResult').textContent);
  assert.equal(h.el('chatTurnCheck').disabled, false);
  assert.equal(h.calls.filter(c => c.method === 'POST').length, 0);
});

test('S5 UX manual check reports no request and a check error explicitly', async () => {
  const h = harness({offline: true, routes: offlineRoutes()});
  await settle();
  await h.el('chatTurnCheck').onclick();
  assert.match(h.el('chatTurnCheckResult')?.textContent ?? '', /нет отправленных запросов/);
  h.routes.set(S5_TURN + '/latest', () => {throw Error('synthetic lost GET')});
  await h.el('chatTurnCheck').onclick();
  assert.match(h.el('chatTurnCheckResult').textContent, /Не удалось проверить состояние запроса/);
  assert.equal(h.el('chatTurnCheck').disabled, false);
  assert.equal(h.calls.filter(c => c.method === 'POST').length, 0);
});

test('S5 recovery late check history cannot replace a newer send history', async () => {
  const body = {idempotency_key: 'fixture_prior_key', model_ref: 'gigachat_2_pro'};
  const h = harness({offline: true, routes: offlineRoutes({
    [S5_TURN + '/latest']: () => ({turn: offlineTurn(body, 'SUCCEEDED'), text: 'old'}),
    [S5_TURN]: opts => offlineTurn(JSON.parse(opts.body), 'SUCCEEDED'),
  })});
  await settle();
  let release, calls = 0;
  const newer = [msg(3, 'user', 'NEW QUESTION', 'request'), msg(4, 'assistant', 'NEW ANSWER', 'completed')];
  h.routes.set(MESSAGES_A, () => ++calls === 1 ? new Promise(resolve => {release = resolve}) : page(newer));
  const checking = h.el('chatTurnCheck').onclick();
  await settle();
  assert.equal(typeof release, 'function', 'the old GET history is held at a deterministic barrier');
  h.el('chatInput').value = 'NEW QUESTION';
  await h.el('chatSend').onclick();
  assert.match(h.el('chatHistory').textContent, /NEW ANSWER/);
  release(page([msg(1, 'user', 'OLD SNAPSHOT', 'no_answer')]));
  await checking;
  assert.match(h.el('chatHistory').textContent, /NEW ANSWER/);
  assert.doesNotMatch(h.el('chatHistory').textContent, /OLD SNAPSHOT/);
  assert.equal(h.calls.filter(c => c.method === 'POST').length, 1);
});

test('S5 recovery stale Turn GET cannot overwrite a newer POST result or restore its old key', async () => {
  const h = harness({offline: true, routes: offlineRoutes({[S5_TURN]: opts => offlineTurn(JSON.parse(opts.body), 'SUCCEEDED')})});
  await settle();
  let release;
  h.routes.set(S5_TURN + '/latest', () => new Promise(resolve => {release = resolve}));
  const checking = h.el('chatTurnCheck').onclick();
  await settle();
  h.el('chatInput').value = 'CURRENT';
  await h.el('chatSend').onclick();
  release({turn: offlineTurn({idempotency_key: 'obsolete_key_0001', model_ref: 'gigachat_2_pro'}, 'ATTEMPTING'), text: 'OBSOLETE'});
  await checking;
  assert.match(h.el('chatTurnStatus').textContent, /ответ сохранён/);
  assert.equal(h.el('chatInput').value, '');
  assert.equal(h.run('turnPending()'), null);
  assert.match(h.el('chatTurnCheckResult').textContent, /Проверка №1 завершена/);
});

test('S5 recovery reload retains the selected cancelled Chat instead of silently opening the newest Chat', async () => {
  const storage = new Map();
  const body = {idempotency_key: 'fixture_cancelled_key', model_ref: 'gigachat_2_pro', text: 'CANCELLED A'};
  const chatB = '/ultra/chat/workspaces/ws_a/chats/chat_b';
  const routes = offlineRoutes({
    '/ultra/chat/workspaces/ws_a/chats': () => ({state: 'ok', chats: [chatItem('chat_a', 'A'), chatItem('chat_b', 'B newest')], excluded: {}}),
    [chatB + '/messages?limit=50']: () => page([], {chat: {chat_id: 'chat_b', title: 'B newest'}}),
    [chatB + '/turns/latest']: () => ({turn: null, text: null}),
    [S5_TURN + '/latest']: () => ({turn: offlineTurn(body, 'UNKNOWN'), text: body.text}),
    [MESSAGES_A]: () => page([msg(1, 'user', body.text, 'unknown')]),
  });
  const first = harness({offline: true, storage, routes});
  await settle();
  await first.run('selectChat("chat_a")');
  assert.match(first.el('chatHistory').textContent, /CANCELLED A/);
  const reloaded = harness({offline: true, storage, routes});
  await settle();
  assert.equal(reloaded.run('chat.chat'), 'chat_a');
  assert.match(reloaded.el('chatHistory').textContent, /CANCELLED A/);
  await reloaded.run('selectChat("chat_b")');
  assert.doesNotMatch(reloaded.el('chatHistory').textContent, /CANCELLED A/);
  await reloaded.run('selectChat("chat_a")');
  assert.match(reloaded.el('chatHistory').textContent, /CANCELLED A/);
  assert.equal(reloaded.calls.filter(c => c.method === 'POST').length, 0);
});

test('S5 recovery obsolete history errors and older pages cannot damage a fresh same-chat snapshot', async () => {
  const h = harness({offline: true, routes: offlineRoutes()});
  await settle();
  let release;
  h.routes.set(MESSAGES_A, () => new Promise(resolve => {release = resolve}));
  const old = h.run('loadChatHistory(false)');
  await settle();
  h.routes.set(MESSAGES_A, () => page([msg(5, 'assistant', 'FRESH', 'completed')], {page: {has_more: true, next_before: 'msg_cursor'}}));
  await h.run('loadChatHistory(false)');
  release({httpError: true, status: 503, data: {error: {code: 'synthetic_old', message: 'OBSOLETE ERROR'}}});
  await old;
  assert.match(h.el('chatHistory').textContent, /FRESH/);
  assert.doesNotMatch(h.el('chatError').textContent, /OBSOLETE/);
  h.routes.set(MESSAGES_A + '&before=msg_cursor', () => new Promise(resolve => {release = resolve}));
  const older = h.run('loadChatHistory(true)');
  await settle();
  await h.run('loadChatHistory(false)');
  release(page([msg(1, 'user', 'OBSOLETE PAGE', 'request')]));
  await older;
  assert.doesNotMatch(h.el('chatHistory').textContent, /OBSOLETE PAGE/);
  assert.equal(h.run('chat.olderBusy'), false);
  assert.equal(h.el('chatOlder').disabled, false);
});

test('S5 recovery invalid stored selection is ignored and late check error preserves successful send', async () => {
  const storage = new Map([['webAlarm.testChatSelection', JSON.stringify({workspace: 'foreign', chat: 'foreign'})]]);
  const h = harness({offline: true, storage, routes: offlineRoutes({[S5_TURN]: opts => offlineTurn(JSON.parse(opts.body), 'SUCCEEDED')})});
  await settle();
  assert.equal(h.calls.some(c => c.url.includes('foreign')), false);
  let release;
  h.routes.set(S5_TURN + '/latest', () => new Promise(resolve => {release = resolve}));
  const checking = h.el('chatTurnCheck').onclick();
  await settle();
  h.el('chatInput').value = 'SUCCESS';
  await h.el('chatSend').onclick();
  release({httpError: true, status: 503, data: {error: {code: 'late_get', message: 'OLD ERROR'}}});
  await checking;
  assert.match(h.el('chatTurnStatus').textContent, /ответ сохранён/);
  assert.match(h.el('chatTurnCheckResult').textContent, /Проверка №1 завершена/);
  assert.doesNotMatch(h.el('chatTurnCheckResult').textContent, /Не удалось/);
});

test('S5 recovery cancellation refreshes the message badge before the delayed POST returns', async () => {
  let body, release, cancelled = false;
  const h = harness({offline: true, routes: offlineRoutes({
    [S5_TURN]: opts => {body = JSON.parse(opts.body);return new Promise(resolve => {release = resolve})},
    [S5_TURN + '/turn_fixture/cancel']: () => {cancelled = true;return offlineTurn(body, 'UNKNOWN')},
    [MESSAGES_A]: () => page([msg(1, 'user', 'DELAYED', cancelled ? 'unknown' : 'running')]),
  })});
  await settle();
  h.el('chatInput').value = 'DELAYED';
  const sending = h.el('chatSend').onclick();
  await settle();
  h.routes.set(S5_TURN + '/by-key/' + body.idempotency_key, () => offlineTurn(body, 'ATTEMPTING'));
  try {
    await h.el('chatTurnCancel').onclick();
    assert.match(h.el('chatHistory').textContent, /Исход неизвестен/);
    assert.doesNotMatch(h.el('chatHistory').textContent, /Выполняется/);
  } finally {release(offlineTurn(body, 'UNKNOWN'));await sending}
});

test('Stage 5 model choice applies to new requests and retry keeps the original key, text and model', async () => {
  const requests = [], routes = offlineRoutes({
    [S5_TURN]: opts => {
      const body = JSON.parse(opts.body);requests.push(body);
      if (requests.length === 1) throw Error('synthetic lost response');
      return offlineTurn(body, 'SUCCEEDED');
    },
  });
  const storage = new Map(), h = harness({routes, offline: true, storage});
  await settle();
  assert.equal(h.el('chatSend').disabled, false);
  assert.equal(h.el('viewOperator').hidden, true);
  assert.equal(h.el('viewEvm').hidden, true);
  h.el('chatInput').value = 'Первое сообщение';
  await h.el('chatSend').onclick();
  const pending = JSON.parse(storage.get(S5_SCOPE));
  assert.equal(pending.model, 'gigachat_2_pro');
  assert.equal(h.el('chatInput').readOnly, true);
  h.routes.set(S5_TURN + '/by-key/' + pending.key, () => ({httpError: true, status: 404, data: {error: {code: 'turn_not_found', message: 'not found'}}}));
  await h.el('chatModelPick').onclick();
  const options = h.el('chatModelMenu').children;
  assert.equal(options[1].getAttribute('role'), 'option');
  options[1].onclick();
  await h.el('chatSend').onclick();
  assert.deepEqual(requests[1], requests[0]);
  assert.equal(storage.has(S5_SCOPE), false);
  h.el('chatInput').value = 'Второе сообщение';
  await h.el('chatSend').onclick();
  assert.equal(requests[2].model_ref, 'gigachat_ultra');
  assert.notEqual(requests[2].idempotency_key, pending.key);
  assert.equal(h.calls.filter(c => c.url === S5_TURN).every(c => c.headers[S5_WRITE] === 'W'.repeat(43)), true);
  assert.equal(h.calls.some(c => c.url.startsWith('/ultra/connections') || c.url === '/workspaces'), false);
});

test('Stage 5 reopens durable UNKNOWN from the server without a new send', async () => {
  const body = {idempotency_key: 'fixture_key_00001', model_ref: 'gigachat_2_pro', text: 'Исходный текст'};
  const turn = offlineTurn(body, 'UNKNOWN', {usage: {total_tokens: 7}});
  const storage = new Map(), h = harness({offline: true, storage, routes: offlineRoutes({
    [S5_TURN + '/latest']: () => ({turn, text: body.text}),
    [S5_TURN + '/by-key/' + body.idempotency_key]: () => turn,
    [S5_TURN]: opts => {assert.deepEqual(JSON.parse(opts.body), body);return turn},
  })});
  await settle();
  assert.equal(h.calls.filter(c => c.url === S5_TURN).length, 0);
  assert.equal(h.el('chatInput').value, body.text);
  assert.equal(h.el('chatTurnCancel').disabled, true);
  assert.match(h.el('chatTurnStatus').textContent, /Исход неизвестен.*usage 7/);
  await h.el('chatSend').onclick();
  assert.equal(h.calls.filter(c => c.url === S5_TURN).length, 1);
  h.el('chatTurnNew').onclick();
  assert.equal(storage.has(S5_SCOPE), false);
  assert.equal(h.el('chatInput').readOnly, false);
});

test('Stage 5 Workspace creation sends a title to the TEST route without asking for a filesystem path', async () => {
  let created = false;
  const h = harness({offline: true, routes: offlineRoutes({
    '/ultra/chat/workspaces': opts => {
      if (opts.method === 'POST') {
        assert.deepEqual(JSON.parse(opts.body), {title: 'Synthetic TEST'});created = true;
        return {wa_workspace_id: 'ws_test', display_name: 'Synthetic TEST'};
      }
      return {state: 'ok', workspaces: created ? [ws('ws_test', 'Synthetic TEST', 'missing_history')] : []};
    },
    '/ultra/chat/workspaces/ws_test/chats': () => ({wa_workspace_id: 'ws_test', display_name: 'Synthetic TEST',
      state: 'unavailable', reason: 'missing_history', chats: [], excluded: {}}),
  })});
  await settle();
  await h.el('chatRegisterWorkspace').onclick();
  assert.equal(h.el('chatTestWorkspaceForm').hidden, false);
  h.el('chatTestWorkspaceTitle').value = 'Synthetic TEST';
  await h.el('chatTestWorkspaceForm').onsubmit({preventDefault: () => {}});
  assert.equal(created, true);
  assert.equal(h.el('chatNew').disabled, false);
  assert.equal(h.calls.some(c => c.url.includes('pick-workspace-folder')), false);
});

test('Stage 5 cancel stays accessible during send and late UNKNOWN never appears as success', async () => {
  let release, body, cancelled = false;
  const h = harness({offline: true, routes: offlineRoutes({
    [S5_TURN]: opts => {body = JSON.parse(opts.body);return new Promise(resolve => {release = resolve})},
    [S5_TURN + '/turn_fixture/cancel']: () => {cancelled = true;return offlineTurn(body, 'UNKNOWN')},
  })});
  await settle();
  h.el('chatInput').value = 'Отмена Web';
  const sending = h.el('chatSend').onclick();
  await settle();
  assert.equal(h.el('chatSend').disabled, true);
  assert.equal(h.el('chatTurnCancel').disabled, false);
  h.routes.set(S5_TURN + '/by-key/' + body.idempotency_key, () => offlineTurn(body, 'ATTEMPTING'));
  await h.el('chatTurnCancel').onclick();
  assert.equal(cancelled, true);
  assert.equal(h.el('chatTurnNew').disabled, true);
  release(offlineTurn(body, 'UNKNOWN', {usage: {total_tokens: 7}}));
  await sending;
  assert.match(h.el('chatTurnStatus').textContent, /Исход неизвестен.*usage 7/);
  assert.equal(h.el('chatTurnNew').disabled, false);
});

test('Workspace create uses native picker in Ultra Chat and registers folder with its name; never opens operator view', async () => {
  const h = harness({routes: {
    '/ui/capabilities': () => ({folder_picker: {available: true, token: 'P'.repeat(42)}}),
    '/ui/pick-workspace-folder': () => ({status: 'SELECTED', workspace_root: 'C:\\\\Synthetic\\\\Новая папка'}),
    '/workspaces': opts => ((opts.method || 'GET') === 'POST' ?
      {workspace: {workspace_id: 'ws_new', display_name: 'Новая папка', workspace_root: 'C:\\\\Synthetic\\\\Новая папка'}} :
      {workspaces: []}),
    '/ultra/chat/workspaces': () => ({state: 'ok', workspaces: [ws('ws_a', 'Проект А'), ws('ws_new', 'Новая папка')]}),
    '/ultra/chat/workspaces/ws_new/chats': () => ({wa_workspace_id: 'ws_new', display_name: 'Новая папка', state: 'unavailable', reason: 'missing_history', chats: [], excluded: {}})
  }}); await settle();
  await h.el('chatRegisterWorkspace').onclick(); await settle();
  assert.equal(h.el('layout').hidden, true);
  assert.equal(h.el('chatView').hidden, false);
  const posts = h.calls.filter(c => c.method === 'POST');
  assert.deepEqual(posts.map(p => p.url), ['/ui/pick-workspace-folder', '/workspaces']);
  assert.equal(posts[0].headers['X-WebAlarm-Folder-Token'], 'P'.repeat(42));
  assert.equal(JSON.parse(posts[1].body).display_name, 'Новая папка');
  assert.equal(h.el('chatWorkspaceList').textContent.includes('Новая папка'), true);
  assert.equal(h.run('chat.workspace'), 'ws_new');
});

test('cancelled or unavailable folder picker does not register a workspace or reveal secret paths', async () => {
  const cancelled = harness({routes: {'/ui/capabilities': () => ({folder_picker: {available: true, token: 'P'.repeat(42)}}),
    '/ui/pick-workspace-folder': () => ({status: 'CANCELLED'})}}); await settle();
  await cancelled.el('chatRegisterWorkspace').onclick(); await settle();
  assert.equal(cancelled.calls.some(c => c.url === '/workspaces' && c.method === 'POST'), false);
  const absent = harness(); await settle();
  await absent.el('chatRegisterWorkspace').onclick(); await settle();
  assert.equal(absent.el('chatError').hidden, false);
  assert.equal(absent.calls.some(c => c.url === '/workspaces' && c.method === 'POST'), false);
});

test('Workspace selection nests chats under expanded group; clicking the current Workspace collapses it without clearing selection', async () => {
  const h = harness(); await settle();
  assert.equal(h.el('chatWorkspaceList').children.length, 2);
  const first = h.el('chatWorkspaceList').children[0];
  assert.equal(first.dataset.active, 'true');
  assert.equal(first.children.length, 2, 'row and nested chat panel');
  assert.equal(first.children[0].children[0].getAttribute('aria-expanded'), 'true');
  assert.match(first.textContent, /Первый диалог/);
  await first.children[0].children[0].onclick(); await settle();
  assert.equal(h.el('chatWorkspaceList').children[0].children.length, 1, 'collapsed: no chat panel');
  assert.equal(h.run('chat.workspace'), 'ws_a');
  await h.picks('chatWorkspaceList')[0].onclick(); await settle();
  assert.equal(h.el('chatWorkspaceList').children[0].children.length, 2);
  assert.equal(h.el('chatHistory').textContent.includes('ответ'), true);
});

test('a failed catalog request hides raw server details and can be retried', async () => {
  const url = '/ultra/chat/workspaces';
  const h = harness({routes: {[url]: () => ({httpError: true, status: 500,
    data: {error: {message: 'Internal path C:/synthetic/private'}}})}});
  await settle();
  assert.equal(h.el('chatError').hidden, false);
  assert.doesNotMatch(h.el('chatError').textContent, /synthetic\/private/);
  h.routes.delete(url);
  await h.el('chatRefresh').onclick(); await settle();
  assert.equal(h.el('chatError').hidden, true);
  assert.match(h.el('chatHistory').textContent, /привет/);
});

test('U1 Ultra Chat opens by default and reads only: capability, Workspaces, history and the EVM badge', async () => {
  const h = harness(); await settle();
  assert.equal(h.el('chatView').hidden, false);
  assert.equal(h.el('layout').hidden, true);
  assert.equal(h.el('evmView').hidden, true);
  assert.deepEqual(['viewChat', 'viewOperator', 'viewEvm'].map(id => h.el(id).getAttribute('aria-pressed')), ['true', 'false', 'false']);
  assert.equal(h.el('showWorkspaces').hidden, true);
  const urls = h.calls.map(c => c.url);
  for (const url of ['/ui/ultra-chat/capability', '/ultra/chat/workspaces', '/ultra/chat/workspaces/ws_a/chats', MESSAGES_A, '/ultra/connections/selection?role=chat', '/status'])
    assert.ok(urls.includes(url), url);
  assert.equal(h.calls.filter(c => c.method !== 'GET').length, 0);
  assert.equal(urls.includes('/ultra/connections'), false, 'the EVM catalog is not read by the chat screen');
  assert.equal(h.el('chatTitle').textContent, 'Первый диалог');
  assert.equal(h.el('chatModel').textContent, 'Модель: Модель А');
  assert.equal(h.el('skipLink').getAttribute('href'), '#chatMain');
});

test('U2 the read token travels only in its own header to /ultra/chat/* and is stored nowhere', async () => {
  const h = harness(); await settle();
  assert.ok(h.chatCalls().length >= 3);
  for (const c of h.calls) {
    const withToken = c.headers[HEADER] === TOKEN;
    assert.equal(withToken, c.url.startsWith('/ultra/chat/'), c.url);
    assert.ok(!c.url.includes(TOKEN), 'token in a URL');
    assert.ok(!Object.keys(c.headers).some(k => k !== HEADER && String(c.headers[k]).includes(TOKEN)));
  }
  assert.ok(!h.stored.some(([k, v]) => v.includes(TOKEN) || k.includes(TOKEN)), 'token written to localStorage');
  assert.equal(h.context.document.cookie, undefined);
});

test('U3 history renders server text as text, labels outcomes and never shows an old failure as an answer', async () => {
  const xss = '<img src=x onerror=alert(1)><script>alert(2)</script>';
  const h = harness({routes: {[MESSAGES_A]: () => page([
    msg(1, 'user', xss, 'request'),
    msg(2, 'assistant', 'RUN STATUS: FAILED\nRuntimeError: boom', 'failed', {model: 'Модель А', run_status: 'FAILED'}),
    msg(3, 'user', 'без ответа', 'no_answer'),
    msg(4, 'user', 'оборвалось', 'interrupted'),
    msg(5, 'assistant', 'давний ответ', 'legacy'),
    msg(6, 'system', 'служебное', 'service')])}});
  await settle();
  const items = h.items();
  assert.equal(items.length, 6);
  assert.equal(items[0].children[1].textContent, xss);
  assert.ok(h.all().every(e => !('innerHTML' in e)), 'markup was assigned');
  assert.equal(items[1].getAttribute('data-outcome'), 'failed');
  assert.match(items[1].textContent, /Ошибка выполнения/);
  assert.match(items[1].textContent, /не ответ модели/);
  assert.doesNotMatch(items[1].children[0].textContent, /Ultra|Модель А/);
  assert.match(items[2].textContent, /Ответ не сохранён/);
  assert.match(items[3].textContent, /Прервано · исход неизвестен/);
  assert.match(items[4].children[0].textContent, /^Ultra/);
  assert.match(items[5].children[0].textContent, /^Система/);
  assert.equal(items[0].getAttribute('data-role'), 'user');
});

test('U4 every data state is told apart: workspaces, chats and history', async () => {
  const h = harness({routes: {
    '/ultra/chat/workspaces': () => ({state: 'ok', workspaces: [ws('ws_a', 'Проект А'), ws('ws_n', 'Без истории', 'missing_history'),
      ws('ws_g', 'Пропал', 'missing_path'), ws('ws_l', 'Ссылка', 'unsafe_storage_link')]}),
    '/ultra/chat/workspaces/ws_a/chats': () => ({wa_workspace_id: 'ws_a', display_name: 'Проект А', state: 'ok', excluded: {foreign_identity: 2},
      chats: [chatItem('chat_a', 'Первый диалог'), chatItem('chat_d', null, 'damaged'), chatItem('chat_l', null, 'unsafe_storage_link')]}),
    [MESSAGES_A]: () => page([msg(1, 'user', 'есть', 'request')], {history_state: 'partial', excluded: {damaged: 2, foreign_identity: 1}, outcome_source: 'run_index_unavailable'}),
    '/ultra/chat/workspaces/ws_n/chats': () => ({wa_workspace_id: 'ws_n', display_name: 'Без истории', state: 'unavailable', reason: 'missing_history', chats: [], excluded: {}})}});
  await settle();
  const wsText = h.picks('chatWorkspaceList').map(b => b.textContent);
  assert.match(wsText[0], /История Ultra найдена/);
  assert.match(wsText[1], /нет истории Ultra/);
  assert.match(wsText[2], /Папка недоступна/);
  assert.match(wsText[3], /ссылка вместо папки/);
  const chats = h.picks('chatList');
  assert.deepEqual(chats.map(b => [b.getAttribute('data-status'), b.disabled]), [['ok', false], ['damaged', true], ['unsafe_storage_link', true]]);
  assert.match(chats[1].textContent, /Диалог повреждён/);
  assert.match(h.el('chatListState').textContent, /Диалогов: 3 · не показано посторонних записей: 2/);
  assert.equal(h.el('chatNotice').hidden, false);
  assert.match(h.el('chatNotice').textContent, /Показана не вся история: не показано записей — 3/);
  assert.match(h.el('chatNotice').textContent, /Журнал запусков недоступен/);
  h.picks('chatWorkspaceList')[1].onclick(); await settle();
  assert.match(h.el('chatListState').textContent, /В папке нет истории Ultra/);
  assert.equal(h.items().length, 0);
  for (const [state, extra, expected] of [['empty', {}, /нет сообщений/], ['too_large', {reason: 'history_too_large'}, /слишком большая.*не обрезана/s],
    ['unavailable', {reason: 'unsafe_storage_link'}, /История недоступна: Внутри хранилища Ultra ссылка/]]) {
    const one = harness({routes: {[MESSAGES_A]: () => ({...page([], {history_state: state, ...extra}), chat: undefined})}}); await settle();
    assert.match(one.el('chatNotice').textContent, expected, state);
    assert.equal(one.items().length, 0);
    assert.equal(one.el('chatTitle').textContent, 'Первый диалог', 'the title of an unreadable history comes from the list');
  }
  const empty = harness({routes: {'/ultra/chat/workspaces/ws_a/chats': () => ({wa_workspace_id: 'ws_a', display_name: 'Проект А', state: 'ok', chats: [], excluded: {}})}});
  await settle();
  assert.match(empty.el('chatListState').textContent, /нет сохранённых диалогов/);
  const none = harness({routes: {'/ultra/chat/workspaces': () => ({state: 'ok', workspaces: []})}}); await settle();
  assert.match(none.el('chatWorkspaceState').textContent, /Нет зарегистрированных Workspace/);
  const big = harness({routes: {[MESSAGES_A]: () => page([{...msg(1, 'user', null, 'request'), text: null, too_large_for_page: true, size_bytes: 9000000}])}});
  await settle();
  assert.match(big.items()[0].textContent, /слишком большое для одной страницы \(9000000 байт\)/);
});

test('U5 older pages are fetched with the cursor, prepended once, and the button hides at the start', async () => {
  const older = '/ultra/chat/workspaces/ws_a/chats/chat_a/messages?limit=50&before=' + msg(3, 'user', '', '').message_id;
  let release;
  const h = harness({routes: {
    [MESSAGES_A]: () => page([msg(3, 'user', 'три', 'request'), msg(4, 'assistant', 'четыре', 'completed')], {page: {limit: 50, returned: 2, has_more: true, next_before: msg(3, 'user', '', '').message_id}}),
    [older]: () => new Promise(resolve => {release = () => resolve(page([msg(1, 'user', 'один', 'request'), msg(2, 'assistant', 'два', 'completed')]));})}});
  const box = h.el('chatScroll');
  Object.defineProperty(box, 'scrollHeight', {get: () => h.el('chatHistory').children.length * 100});
  await settle();
  assert.equal(box.scrollTop, 200, 'a dialogue opens at its newest message');
  box.scrollTop = 0;  // the reader scrolled up to the oldest loaded message
  assert.equal(h.el('chatOlder').hidden, false);
  h.el('chatOlder').onclick(); h.el('chatOlder').onclick(); await settle();
  assert.equal(h.calls.filter(c => c.url === older).length, 1, 'a double click sent two page requests');
  release(); await settle();
  assert.deepEqual(h.items().map(i => i.children[1].textContent), ['один', 'два', 'три', 'четыре']);
  assert.equal(h.el('chatOlder').hidden, true);
  assert.equal(box.scrollTop, 200, 'the older page moved the reader away from the message they were on');
});

test('U6 after a server restart the page fetches one new capability and repeats once, then stops honestly', async () => {
  let attempts = 0;
  const h = harness({routes: {'/ultra/chat/workspaces': opts => (++attempts === 1 ? {httpError: true, status: 403, data: {error: {code: 'ultra_chat_token_invalid', message: 'x'}}}
    : {state: 'ok', workspaces: [ws('ws_a', 'Проект А')]})}});
  await settle();
  assert.equal(h.calls.filter(c => c.url === '/ui/ultra-chat/capability').length, 2);
  assert.equal(attempts, 2);
  assert.equal(h.el('chatError').hidden, true);
  const stuck = harness({routes: {'/ultra/chat/workspaces': () => ({httpError: true, status: 403, data: {error: {code: 'ultra_chat_token_invalid', message: 'x'}}})}});
  await settle();
  assert.equal(stuck.calls.filter(c => c.url === '/ultra/chat/workspaces').length, 2);
  assert.equal(stuck.calls.filter(c => c.url === '/ui/ultra-chat/capability').length, 2);
  assert.match(stuck.el('chatError').textContent, /Доступ к истории недействителен — обновите страницу/);
});

test('U7 an unavailable capability is explained and the other sections keep working', async () => {
  for (const [reason, expected] of [['disabled', /выключено при запуске сервера/], ['non_loopback_bind', /не на локальном адресе/]]) {
    const h = harness({routes: {'/ui/ultra-chat/capability': () => cap({available: false, reason, token: null}),
      '/ultra/connections': () => ({source: 'model_registry', network_calls: 0, columns: {api: {state: 'AVAILABLE', connections: []},
        mcp_agents: {state: 'NOT_CONNECTED', connections: []}, local_llm: {state: 'NOT_CONNECTED', connections: []}}, selection: {chat: {role: 'chat', state: 'NOT_SELECTED'}}})}});
    await settle();
    assert.match(h.el('chatAccess').textContent, expected);
    assert.equal(h.chatCalls().length, 0);
    h.el('viewOperator').onclick(); await settle();
    assert.equal(h.el('layout').hidden, false);
    h.el('viewEvm').onclick(); await settle();
    assert.equal(h.el('evmView').hidden, false);
    assert.equal(h.el('evmState').textContent, 'Реестр пуст');
  }
});

test('U8 the composer is visibly read-only and nothing is ever posted', async () => {
  const h = harness(); await settle();
  assert.equal(h.el('chatInput').disabled, true);
  assert.equal(h.el('chatSend').disabled, true);
  // Stage 2 (CLAUDE-WUA-CHAT-S2-SHARED-STORAGE-001): the composer still sends nothing; the note now names create/rename.
  assert.match(source, /<p id="chatComposerNote" class="muted">Отправка сообщений появится на следующем этапе\. Сейчас Чат Нейрополис читает сохранённую историю, создаёт и переименовывает диалоги\.<\/p>/);
  assert.equal(h.el('chatInput').getAttribute('aria-describedby'), 'chatComposerNote');
  let prevented = false;
  h.el('chatComposer').onsubmit({preventDefault: () => {prevented = true;}});
  assert.equal(prevented, true);
  h.el('chatRefresh').onclick(); await settle();
  h.picks('chatWorkspaceList')[1].onclick(); await settle();
  h.picks('chatWorkspaceList')[0].onclick(); await settle();
  assert.equal(h.calls.filter(c => c.method !== 'GET').length, 0);
});

const testTurnCap=()=>({...cap(),turn_test:{available:true,mode:'TEST'}});
const testTurnResult=(key,state='SUCCEEDED')=>({mode:'TEST',turn_id:'turn_'+'a'.repeat(64),idempotency_key:key,state,answer:state==='SUCCEEDED'?'TEST: сообщение принято.':null});
test('S3 TEST composer sends one stable key on double click and renders a saved reply', async()=>{
  let release;
  const wait=new Promise(resolve=>release=resolve);
  const h=harness({routes:{'/ui/ultra-chat/capability':testTurnCap,
    '/ui/ultra-chat/write-capability':()=>({ultra_chat_write:{available:true,header:'X-WebAlarm-Ultra-Chat-Write-Token',token:'W'.repeat(43)}}),
    '/ultra/chat/workspaces/ws_a/chats/chat_a/turns':async opts=>{await wait;return testTurnResult(JSON.parse(opts.body).idempotency_key)}}});
  await settle();assert.equal(h.el('chatSend').disabled,false);assert.match(h.el('chatComposerNote').textContent,/TEST/);
  h.el('chatInput').value='<script>сырой текст</script>';
  const pending=h.el('chatSend').onclick();h.el('chatSend').onclick();await settle();
  assert.equal(h.calls.filter(c=>c.url.endsWith('/turns')).length,1);
  const stored=h.stored.filter(([key])=>key.startsWith('webAlarm.testTurn.'));
  assert.equal(stored.length,1);assert.equal(stored[0][1].includes('сырой'),false);assert.equal(stored[0][1].includes('token'),false);
  release();await pending;await settle();assert.equal(h.el('chatInput').value,'');assert.match(h.el('chatTurnStatus').textContent,/сохранён/);
});
test('S3 lost reply retains key across reload; GET restores result without POST',async()=>{
  const storage=new Map();let originalKey;
  const routes={'/ui/ultra-chat/capability':testTurnCap,
    '/ui/ultra-chat/write-capability':()=>({ultra_chat_write:{available:true,header:'X-WebAlarm-Ultra-Chat-Write-Token',token:'W'.repeat(43)}}),
    '/ultra/chat/workspaces/ws_a/chats/chat_a/turns':opts=>{originalKey=JSON.parse(opts.body).idempotency_key;throw Error('lost reply')}};
  const first=harness({routes,storage});await settle();first.el('chatInput').value='не хранить в браузере';await first.el('chatSend').onclick();await settle();
  assert.equal(JSON.parse(storage.get('webAlarm.testTurn.ws_a.chat_a')).key,originalKey);
  routes['/ultra/chat/workspaces/ws_a/chats/chat_a/turns/by-key/'+originalKey]=()=>testTurnResult(originalKey);
  const second=harness({routes,storage});await settle();
  assert.equal(second.calls.filter(c=>c.method==='POST').length,0);assert.match(second.el('chatTurnStatus').textContent,/сохранён/);
});
test('S3 unknown outcome is visible, Enter sends, Shift+Enter and IME do not send',async()=>{
  const h=harness({routes:{'/ui/ultra-chat/capability':testTurnCap,
    '/ui/ultra-chat/write-capability':()=>({ultra_chat_write:{available:true,header:'X-WebAlarm-Ultra-Chat-Write-Token',token:'W'.repeat(43)}}),
    '/ultra/chat/workspaces/ws_a/chats/chat_a/turns':opts=>testTurnResult(JSON.parse(opts.body).idempotency_key,'UNKNOWN')}});
  await settle();h.el('chatInput').value='текст';let prevented=false;
  await h.el('chatInput').onkeydown({key:'Enter',shiftKey:true,preventDefault:()=>prevented=true});
  await h.el('chatInput').onkeydown({key:'Enter',isComposing:true,preventDefault:()=>prevented=true});
  assert.equal(h.calls.filter(c=>c.method==='POST').length,0);
  await h.el('chatInput').onkeydown({key:'Enter',preventDefault:()=>prevented=true});await settle();
  assert.equal(prevented,true);assert.match(h.el('chatTurnStatus').textContent,/неизвестен/);assert.equal(h.el('chatTurnNew').hidden,false);
  h.el('chatTurnNew').onclick();assert.equal(h.run('turnPending()'),null);
});

test('U9 sections switch both ways and #operator / #evm open a section directly', async () => {
  const h = harness({hash: ''}); await settle();
  h.el('viewOperator').onclick(); await settle();
  assert.deepEqual([h.el('chatView').hidden, h.el('layout').hidden, h.el('evmView').hidden], [true, false, true]);
  assert.equal(h.el('skipLink').getAttribute('href'), '#main');
  assert.equal(h.el('showTasks').hidden, false);
  h.el('viewChat').onclick(); await settle();
  assert.equal(h.el('chatView').hidden, false);
  assert.equal(h.context.document.activeElement, h.el('chatHeading'));
  assert.deepEqual(h.replaced, ['#operator', '#chat']);
  assert.equal(h.calls.filter(c => c.url === '/ui/ultra-chat/capability').length, 1, 'returning to the chat reloaded it');
  const operator = harness({hash: '#operator'}); await settle();
  assert.equal(operator.el('layout').hidden, false);
  assert.equal(operator.el('chatView').hidden, true);
  assert.equal(operator.calls.filter(c => c.url.startsWith('/ultra/') || c.url.startsWith('/ui/ultra')).length, 0);
  assert.equal(operator.context.document.activeElement, null, 'the initial view must not steal focus');
  const evm = harness({hash: '#evm'}); await settle();
  assert.equal(evm.el('evmView').hidden, false);
  assert.ok(evm.calls.some(c => c.url === '/ultra/connections'));
});

test('U10 a late answer for a Workspace that is no longer selected is ignored', async () => {
  let releaseA;
  const h = harness({routes: {
    '/ultra/chat/workspaces/ws_a/chats': () => new Promise(resolve => {releaseA = () => resolve({wa_workspace_id: 'ws_a', display_name: 'Проект А', state: 'ok', chats: [chatItem('chat_a', 'Первый диалог')], excluded: {}});}),
    '/ultra/chat/workspaces/ws_b/chats': () => ({wa_workspace_id: 'ws_b', display_name: 'Проект Б', state: 'ok', chats: [chatItem('chat_b', 'Диалог Б')], excluded: {}})}});
  await settle();
  h.picks('chatWorkspaceList')[1].onclick(); await settle();
  releaseA(); await settle();
  assert.deepEqual(h.picks('chatList').map(b => b.children[0].textContent), ['Диалог Б']);
  assert.equal(h.el('chatWorkspaceName').textContent, 'Проект Б');
  assert.equal(h.calls.filter(c => c.url.includes('/chats/chat_a/')).length, 0);
});

test('U11 malformed server answers show an error and invent nothing', async () => {
  const bad = [
    ['/ultra/chat/workspaces', {state: 'ok', workspaces: [{wa_workspace_id: 1}]}, 'chatWorkspaceList'],
    ['/ultra/chat/workspaces/ws_a/chats', {state: 'ok', chats: [{chat_id: 'chat_a', status: 'ok'}]}, 'chatList'],
    [MESSAGES_A, {...page([]), messages: [{message_id: 'm', role: 'robot', outcome: 'x', text: 't'}]}, 'chatHistory'],
    ['/ui/ultra-chat/capability', {ultra_chat: {available: true, header: 'X-Other', token: TOKEN}}, 'chatWorkspaceList']];
  for (const [url, answer, region] of bad) {
    const h = harness({routes: {[url]: () => answer}}); await settle();
    assert.equal(h.el('chatError').hidden, false, url);
    assert.equal(h.el(region).children.length, 0, url);
  }
});

test('U12 the EVM model badge tells every saved-choice state', async () => {
  for (const [selection, expected] of [[{state: 'SAVED', display_name: 'Модель Б'}, /^Модель: Модель Б$/], [{state: 'NOT_SELECTED'}, /не выбрана/],
    [{state: 'CORRUPT'}, /повреждён/], [{state: 'INVALID_REFERENCE'}, /недоступна/], [{state: 'REGISTRY_UNAVAILABLE'}, /Реестр моделей недоступен/]]) {
    const h = harness({routes: {'/ultra/connections/selection?role=chat': () => ({selection: {role: 'chat', ...selection}})}}); await settle();
    assert.match(h.el('chatModel').textContent, expected);
  }
  const broken = harness({routes: {'/ultra/connections/selection?role=chat': () => ({httpError: true, status: 503, data: {error: {code: 'x', message: 'y'}}})}});
  await settle();
  assert.match(broken.el('chatModel').textContent, /нет данных EVM/);
});

// ---- Stage 2 (CLAUDE-WUA-CHAT-S2-SHARED-STORAGE-001): create and rename through the separate write capability ----
const WTOKEN = 'W'.repeat(43);
const WHEADER = 'X-WebAlarm-Ultra-Chat-Write-Token';
const wcap = (extra = {}) => ({ultra_chat_write: {available: true, reason: null, scope: 'ultra_chat_write', header: WHEADER, token: WTOKEN, ...extra}});
const CHATS_A = '/ultra/chat/workspaces/ws_a/chats';
const RENAME_A = CHATS_A + '/chat_a/title';
const refused = (status, code) => ({httpError: true, status, data: {error: {code, message: 'refused by the fixture'}}});
const submit = h => h.el('chatNameForm').onsubmit({preventDefault() {}});

// A tiny stand-in for the server's chat list: GET lists, POST create appends (idempotent by chat_id, like the core).
function chatServer(initial = [chatItem('chat_a', 'Первый диалог')]) {
  const s = {chats: initial.map(c => ({...c})), posts: []};
  s.route = opts => {
    if ((opts.method || 'GET') === 'GET') return {wa_workspace_id: 'ws_a', display_name: 'Проект А', state: 'ok', chats: s.chats.map(c => ({...c})), excluded: {}};
    const body = JSON.parse(opts.body);
    s.posts.push({body, headers: {...opts.headers}});
    const known = s.chats.find(c => c.chat_id === body.chat_id);
    if (known) return {wa_workspace_id: 'ws_a', chat: known, created: false};
    const item = {chat_id: body.chat_id, status: 'ok', title: body.title || 'Чат ' + (s.chats.length + 1), created_at: '2026-10-31T10:00:00+00:00'};
    s.chats.push(item);
    return {wa_workspace_id: 'ws_a', chat: item, created: true};
  };
  return s;
}

test('U13 a dialogue is created only on Save, with a page-made chat_id and the write token alone; the list is re-read', async () => {
  const srv = chatServer();
  const h = harness({routes: {[CHATS_A]: srv.route, '/ui/ultra-chat/write-capability': () => wcap()}}); await settle();
  assert.equal(h.calls.some(c => c.url === '/ui/ultra-chat/write-capability'), false, 'no write capability is asked at load');
  assert.equal(h.el('chatNew').disabled, false);
  assert.equal(h.el('chatNameForm').hidden, true);
  h.el('chatNew').onclick();
  assert.equal(h.el('chatNameForm').hidden, false);
  assert.equal(h.el('chatNameInput').value, '');
  assert.equal(h.calls.filter(c => c.method !== 'GET').length, 0, 'opening the form writes nothing');
  h.el('chatNameInput').value = '  Новый план  ';
  await submit(h); await settle();
  assert.equal(srv.posts.length, 1);
  const [post] = srv.posts;
  assert.match(post.body.chat_id, /^chat_[0-9a-f]{32}$/);
  assert.deepEqual(Object.keys(post.body).sort(), ['chat_id', 'title']);
  assert.equal(post.body.title, 'Новый план');
  assert.equal(post.headers[WHEADER], WTOKEN);
  assert.equal(post.headers[HEADER], undefined, 'the read token never goes with a write');
  assert.equal(h.el('chatNameForm').hidden, true);
  assert.equal(h.calls.filter(c => c.url === CHATS_A && c.method === 'GET').length, 2, 'the list is re-read from the server');
  assert.deepEqual(h.picks('chatList').map(b => [b.textContent.split('Создан')[0], b.getAttribute('aria-current')]),
    [['Первый диалог', 'false'], ['Новый план', 'true']]);
  assert.ok(h.calls.some(c => c.url === `${CHATS_A}/${post.body.chat_id}/messages?limit=50`), 'the new dialogue is opened');
  // An empty title lets the server choose «Чат N»: the body then carries the chat_id only.
  h.el('chatNew').onclick(); await submit(h); await settle();
  assert.deepEqual(Object.keys(srv.posts[1].body), ['chat_id']);
  assert.notEqual(srv.posts[1].body.chat_id, post.body.chat_id, 'a new form is a new dialogue');
  for (const c of h.calls) {
    const read = c.headers[HEADER] === TOKEN, write = c.headers[WHEADER] === WTOKEN;
    assert.ok(!(read && write), 'never both tokens');
    if (write) assert.ok(c.method === 'POST' && c.url.startsWith('/ultra/chat/workspaces/'), c.url);
    if (read) assert.equal(c.method, 'GET', c.url);
    assert.ok(!c.url.includes(TOKEN) && !c.url.includes(WTOKEN), 'token in a URL');
  }
  assert.ok(!h.stored.some(([k, v]) => (k + v).includes(WTOKEN) || (k + v).includes(TOKEN)), 'a token written to localStorage');
});

test('U14 rename sends the title the user saw; a change made elsewhere is refused, re-read and replaced only on a second Save', async () => {
  let title = 'Первый диалог';
  const posts = [];
  const h = harness({routes: {'/ui/ultra-chat/write-capability': () => wcap(),
    [CHATS_A]: () => ({wa_workspace_id: 'ws_a', display_name: 'Проект А', state: 'ok', chats: [chatItem('chat_a', title)], excluded: {}}),
    [RENAME_A]: opts => {
      const body = JSON.parse(opts.body); posts.push({body, headers: {...opts.headers}});
      if (body.expected_title !== title) return refused(409, 'title_changed');
      title = body.title; return {wa_workspace_id: 'ws_a', chat: chatItem('chat_a', title)};
    }}});
  await settle();
  h.el('chatRename').onclick();
  assert.equal(h.el('chatNameInput').value, 'Первый диалог');
  h.el('chatNameInput').value = '   ';
  await submit(h); await settle();
  assert.equal(posts.length, 0, 'an empty title is not sent');
  assert.match(h.el('chatNameError').textContent, /не может быть пустым/);
  title = 'Переименован в Tk'; // another window renames the dialogue while this form is open
  h.el('chatNameInput').value = 'Из веба';
  await submit(h); await settle();
  assert.deepEqual(posts[0].body, {title: 'Из веба', expected_title: 'Первый диалог'});
  assert.equal(posts[0].headers[WHEADER], WTOKEN);
  assert.equal(title, 'Переименован в Tk', 'the newer title is not overwritten silently');
  assert.equal(h.el('chatNameForm').hidden, false, 'the form stays open with the typed title');
  assert.match(h.el('chatNameError').textContent, /уже изменено в другом окне/);
  assert.match(h.picks('chatList')[0].textContent, /Переименован в Tk/, 'the list shows what is stored now');
  await submit(h); await settle();
  assert.deepEqual(posts[1].body, {title: 'Из веба', expected_title: 'Переименован в Tk'});
  assert.equal(title, 'Из веба');
  assert.equal(h.el('chatNameForm').hidden, true);
  assert.match(h.picks('chatList')[0].textContent, /Из веба/);
});

test('U15 a lost answer is repeated with the same chat_id, and Save pressed again while saving sends nothing', async () => {
  const srv = chatServer();
  let release;
  const gate = new Promise(resolve => {release = resolve;});
  let attempt = 0;
  const h = harness({routes: {'/ui/ultra-chat/write-capability': () => wcap(), [CHATS_A]: async opts => {
    if ((opts.method || 'GET') === 'POST') {
      attempt += 1;
      if (attempt === 1) {srv.route(opts); throw new TypeError('Failed to fetch');} // stored, but the answer is lost
      await gate;
    }
    return srv.route(opts);
  }}});
  await settle();
  h.el('chatNew').onclick(); h.el('chatNameInput').value = 'Однажды';
  await submit(h); await settle();
  assert.match(h.el('chatNameError').textContent, /Не удалось подтвердить сохранение диалога/);
  assert.doesNotMatch(h.el('chatNameError').textContent, /Failed to fetch/);
  assert.equal(h.el('chatNameForm').hidden, false);
  const pending = submit(h);
  assert.equal(h.el('chatNew').disabled, true, 'actions are off while a change is saved');
  await submit(h); // a second press during the first
  release(); await pending; await settle();
  assert.equal(srv.posts.length, 2, 'one lost attempt and one repeat, nothing from the second press');
  assert.equal(srv.posts[1].body.chat_id, srv.posts[0].body.chat_id, 'the repeat is the same request');
  assert.equal(srv.chats.length, 2, 'one dialogue was created');
  assert.equal(h.el('chatNameForm').hidden, true);
});

test('U16 an unavailable write capability is explained and nothing is posted', async () => {
  for (const [reason, expected] of [['disabled', /выключены при запуске сервера/], ['non_loopback_bind', /не на локальном адресе/]]) {
    const srv = chatServer();
    const h = harness({routes: {[CHATS_A]: srv.route, '/ui/ultra-chat/write-capability': () => wcap({available: false, reason, token: null})}});
    await settle();
    h.el('chatNew').onclick(); h.el('chatNameInput').value = 'x';
    await submit(h); await settle();
    assert.match(h.el('chatNameError').textContent, expected, reason);
    assert.equal(h.calls.filter(c => c.method !== 'GET').length, 0, reason);
    assert.equal(h.el('chatHistory').children.length, 2, 'reading keeps working');
  }
});

test('U17 after a server restart one new write capability is fetched and the refused request repeated once', async () => {
  const srv = chatServer();
  let refusals = 1, capabilities = 0;
  const h = harness({routes: {'/ui/ultra-chat/write-capability': () => wcap({token: 'V'.repeat(42) + String(++capabilities)}),
    [CHATS_A]: opts => ((opts.method || 'GET') === 'POST' && refusals-- > 0 ? (srv.posts.push({body: JSON.parse(opts.body)}), refused(403, 'ultra_chat_write_token_invalid')) : srv.route(opts))}});
  await settle();
  h.el('chatNew').onclick(); h.el('chatNameInput').value = 'После перезапуска';
  await submit(h); await settle();
  assert.equal(capabilities, 2);
  assert.equal(srv.posts.length, 2);
  assert.equal(srv.posts[1].body.chat_id, srv.posts[0].body.chat_id);
  assert.equal(srv.chats.at(-1).title, 'После перезапуска');
  const stuck = harness({routes: {'/ui/ultra-chat/write-capability': () => wcap(), [CHATS_A]: opts => ((opts.method || 'GET') === 'POST' ? refused(403, 'ultra_chat_write_token_invalid') : chatServer().route(opts))}});
  await settle();
  stuck.el('chatNew').onclick(); await submit(stuck); await settle();
  assert.equal(stuck.calls.filter(c => c.method === 'POST').length, 2, 'one repeat, then an honest error');
  assert.equal(stuck.el('chatNameError').hidden, false);
});

test('U18 actions follow the selection: no history, no dialogue, Escape, Cancel and a Workspace switch', async () => {
  const srv = chatServer();
  const h = harness({routes: {[CHATS_A]: srv.route, '/ui/ultra-chat/write-capability': () => wcap(),
    '/ultra/chat/workspaces': () => ({state: 'ok', workspaces: [ws('ws_a', 'Проект А'), ws('ws_b', 'Без истории', 'missing_history')]}),
    '/ultra/chat/workspaces/ws_b/chats': () => ({wa_workspace_id: 'ws_b', display_name: 'Без истории', state: 'unavailable', reason: 'missing_history', chats: [], excluded: {}})}});
  await settle();
  assert.deepEqual([h.el('chatNew').disabled, h.el('chatRename').disabled], [false, false]);
  h.el('chatRename').onclick();
  assert.equal(h.el('chatNameForm').hidden, false);
  h.el('chatNameInput').onkeydown({key: 'Escape', preventDefault() {}});
  assert.equal(h.el('chatNameForm').hidden, true);
  h.el('chatNew').onclick(); h.el('chatNameCancel').onclick();
  assert.equal(h.el('chatNameForm').hidden, true);
  h.el('chatNew').onclick();
  h.picks('chatWorkspaceList')[1].onclick(); await settle();
  assert.equal(h.el('chatNameForm').hidden, true, 'a Workspace switch closes the form');
  assert.deepEqual([h.el('chatNew').disabled, h.el('chatRename').disabled], [false, true], 'missing history permits only an explicit first create');
  h.el('chatRename').onclick();
  assert.equal(h.el('chatNameForm').hidden, true);
  h.el('chatNew').onclick();
  assert.equal(h.el('chatNameForm').hidden, false);
  h.el('chatNameCancel').onclick();
  assert.equal(h.calls.filter(c => c.method !== 'GET').length, 0);
  // Server refusals are told in words, never as a bare code.
  for (const [code, expected] of [['workspace_busy', /занят другой записью/], ['workspace_unavailable', /нет доступной истории Ultra/],
    ['invalid_title', /длиннее 200 символов/], ['chats_limit_reached', /слишком много диалогов/], ['unsupported_version', /более новой версией/]]) {
    const one = harness({routes: {'/ui/ultra-chat/write-capability': () => wcap(),
      [CHATS_A]: opts => ((opts.method || 'GET') === 'POST' ? refused(409, code) : chatServer().route(opts))}});
    await settle();
    one.el('chatNew').onclick(); await submit(one); await settle();
    assert.match(one.el('chatNameError').textContent, expected, code);
  }
});

test('U19 a save refused after a Workspace switch closes its form there; a taken chat_id re-reads the list', async () => {
  const srv = chatServer();
  let release;
  const gate = new Promise(resolve => {release = resolve;});
  const h = harness({routes: {'/ui/ultra-chat/write-capability': () => wcap(),
    '/ultra/chat/workspaces/ws_b/chats': () => ({wa_workspace_id: 'ws_b', display_name: 'Проект Б', state: 'ok', chats: [], excluded: {}}),
    [CHATS_A]: async opts => {if ((opts.method || 'GET') === 'POST') {await gate; return refused(503, 'workspace_busy');} return srv.route(opts);}}});
  await settle();
  h.el('chatNew').onclick(); h.el('chatNameInput').value = 'В пути';
  const pending = submit(h); await settle();
  h.picks('chatWorkspaceList')[1].onclick(); await settle(); // another Workspace while the POST waits
  release(); await pending; await settle();
  assert.equal(h.el('chatNameForm').hidden, true, 'the form of the old Workspace is closed');
  assert.equal(h.el('chatNameError').hidden, true, 'its refusal is not shown over the new Workspace');
  assert.equal(h.el('chatWorkspaceName').textContent, 'Проект Б');
  assert.equal(h.picks('chatList').length, 0, 'nothing of the old Workspace is shown in the new one');
  let gets = 0;
  const taken = harness({routes: {'/ui/ultra-chat/write-capability': () => wcap(),
    [CHATS_A]: opts => ((opts.method || 'GET') === 'POST' ? refused(409, 'chat_id_conflict') : (gets++, chatServer().route(opts)))}});
  await settle();
  const before = gets;
  taken.el('chatNew').onclick(); await submit(taken); await settle();
  assert.match(taken.el('chatNameError').textContent, /идентификатор уже занят/);
  assert.equal(gets, before + 1, 'the list is re-read so a chat stored by a lost answer becomes visible');
});

test('Workspace pencil renames registry display name via write token and keeps the Ultra history, never the real path', async () => {
  const store = [ws('ws_a', 'Проект А'), ws('ws_b', 'Проект Б')];
  const posts = [];
  const h = harness({routes: {
    '/ultra/chat/workspaces': () => ({state: 'ok', workspaces: store.map(w => ({...w}))}),
    '/ui/ultra-chat/write-capability': () => wcap(),
    '/ultra/chat/workspaces/ws_a/title': opts => {
      const body = JSON.parse(opts.body); posts.push({body, headers: opts.headers});
      if (store[0].display_name !== body.expected_title) return refused(409, 'workspace_title_changed');
      store[0].display_name = body.title; return {wa_workspace_id: 'ws_a', display_name: body.title};
    }
  }}); await settle();
  const pencil = h.el('chatWorkspaceList').children[0].children[0].children[1];
  assert.match(pencil.getAttribute('aria-label'), /Переименовать Workspace/);
  pencil.onclick(); await settle();
  h.el('chatWorkspaceNameInput').value = 'Новая метка';
  await h.el('chatWorkspaceNameForm').onsubmit({preventDefault() {}}); await settle();
  assert.deepEqual(posts[0].body, {title:'Новая метка', expected_title:'Проект А'});
  assert.equal(posts[0].headers[WHEADER], WTOKEN);
  assert.equal(posts[0].headers[HEADER], undefined);
  assert.match(h.el('chatWorkspaceList').textContent, /Новая метка/);
  assert.equal(h.run('chat.workspace'), 'ws_a');
  assert.match(h.el('chatHistory').textContent, /ответ/);
});

test('LIVE RED: a confirmed registration after collapse must not be reported as creation failure', async () => {
  let registered = false;
  const h = harness({routes: {
    '/ui/capabilities': () => ({folder_picker: {available: true, token: 'P'.repeat(42)}}),
    '/ui/pick-workspace-folder': () => ({status: 'SELECTED', workspace_root: 'C:\\Synthetic\\Empty'}),
    '/workspaces': opts => opts.method === 'POST' ? (registered = true, {workspace: {workspace_id: 'ws_new'}}) : {workspaces: []},
    '/ultra/chat/workspaces': () => ({state: 'ok', workspaces: [ws('ws_a', 'Проект А'), ...(registered ? [ws('ws_new', 'Empty', 'missing_history')] : [])]}),
    '/ultra/chat/workspaces/ws_new/chats': () => ({state: 'unavailable', reason: 'missing_history', chats: [], excluded: {}})
  }}); await settle();
  await h.picks('chatWorkspaceList')[0].onclick(); // collapse removes the current panel from the document
  await h.el('chatRegisterWorkspace').onclick(); await settle();
  assert.equal(registered, true);
  assert.equal(h.calls.filter(c => c.url === '/workspaces' && c.method === 'POST').length, 1);
  assert.doesNotMatch(h.el('chatError').textContent, /Не удалось создать Workspace/);
  assert.match(h.el('chatListState').textContent, /нет истории Ultra/);
  assert.doesNotMatch(h.el('chatWorkspaceList').textContent, /null/);
});

test('LIVE RED: collapse and refresh keep all four nested nodes connected; never append literal null', async () => {
  const h = harness(); await settle();
  await h.picks('chatWorkspaceList')[0].onclick();
  h.run('chat.expanded=chat.workspace;renderChatWorkspaces()');
  assert.doesNotMatch(h.el('chatWorkspaceList').textContent, /null/);
  for (const id of ['chatWorkspaceNameForm', 'chatListState', 'chatList', 'chatNameForm']) {
    assert.equal(h.context.document.getElementById(id), h.el(id), id + ' remains in the document');
  }
});

test('LIVE RED: both pencils open connected forms after collapsing and reopening the Workspace', async () => {
  const h = harness(); await settle();
  await h.picks('chatWorkspaceList')[0].onclick();
  // A direct refresh was another real entry point to the detached panel.
  await h.el('chatRefresh').onclick(); await settle();
  const pencil = h.el('chatWorkspaceList').children[0].children[0].children[1];
  pencil.onclick(); await settle();
  assert.equal(h.context.document.getElementById('chatWorkspaceNameInput'), h.el('chatWorkspaceNameInput'));
  assert.equal(h.el('chatWorkspaceNameForm').hidden, false);
  h.el('chatWorkspaceNameCancel').onclick();
  h.el('chatList').children[0].children[1].onclick(); await settle();
  assert.equal(h.context.document.getElementById('chatNameInput'), h.el('chatNameInput'));
  assert.equal(h.el('chatNameForm').hidden, false);
});

test('LIVE RED: a dialogue pencil selects its own history before renaming; no stale messages from another dialogue', async () => {
  const h = harness({routes: {
    '/ultra/chat/workspaces/ws_a/chats': () => ({state: 'ok', chats: [chatItem('chat_a', 'Первый'), chatItem('chat_b', 'Второй')], excluded: {}}),
    '/ultra/chat/workspaces/ws_a/chats/chat_b/messages?limit=50': () => page([msg(3, 'user', 'История второго', 'request')], {chat_id: 'chat_b', chat: {title: 'Второй'}})
  }}); await settle();
  await h.el('chatList').children[0].children[1].onclick(); await settle();
  assert.equal(h.run('chat.chat'), 'chat_a');
  assert.match(h.el('chatHistory').textContent, /привет/);
  assert.doesNotMatch(h.el('chatHistory').textContent, /История второго/);
  assert.equal(h.el('chatNameInput').value, 'Первый');
});

test('LIVE registration separates confirmation from catalog/list/history failure, rejection and an unknown POST outcome', async () => {
  for (const failure of ['catalog', 'list', 'history', 'rejected', 'lost', 'malformed']) {
    let posted = false;
    const h = harness({routes: {
      '/ui/capabilities': () => ({folder_picker: {available: true, token: 'P'.repeat(42)}}),
      '/ui/pick-workspace-folder': () => ({status: 'SELECTED', workspace_root: 'C:\\Synthetic\\Empty'}),
      '/workspaces': opts => {
        if (opts.method !== 'POST') return {workspaces: []};
        posted = true;
        if (failure === 'rejected') return refused(400, 'invalid_workspace');
        if (failure === 'lost') throw Error('private transport details');
        return failure === 'malformed' ? {} : {workspace: {workspace_id: 'ws_new'}};
      },
      '/ultra/chat/workspaces': () => posted && failure === 'catalog' ? refused(500, 'private catalog error') :
        {state: 'ok', workspaces: [ws('ws_a', 'Проект А'), ...(posted ? [ws('ws_new', 'Empty')] : [])]},
      '/ultra/chat/workspaces/ws_new/chats': () => failure === 'list' ? refused(500, 'private list error') :
        {state: 'ok', chats: [chatItem('chat_new', 'Новый')], excluded: {}},
      '/ultra/chat/workspaces/ws_new/chats/chat_new/messages?limit=50': () => refused(500, 'private history error')
    }}); await settle();
    await h.el('chatRegisterWorkspace').onclick(); await settle();
    assert.equal(h.calls.filter(c => c.url === '/workspaces' && c.method === 'POST').length, 1, failure);
    assert.equal(h.el('chatError').hidden, false, failure);
    assert.doesNotMatch(h.el('chatError').textContent, /Не удалось создать Workspace|private/, failure);
    if (['rejected', 'lost', 'malformed'].includes(failure)) {
      assert.match(h.el('chatError').textContent, failure === 'rejected' ? /отклонил регистрацию/ : /подтвердить регистрацию/, failure);
      assert.equal(h.el('chatWorkspaceResult').hidden, true);
    } else {
      assert.match(h.el('chatWorkspaceResult').textContent, /Workspace подключён/);
      assert.match(h.el('chatError').textContent, /загрузить данные/);
    }
    assert.equal(h.el('chatRegisterWorkspace').disabled, false);
  }
});

test('LIVE empty, single and multiple dialogue trees survive repeated collapse, refresh and Workspace switches', async () => {
  for (const count of [0, 1, 3]) {
    const items = Array.from({length: count}, (_, n) => chatItem('chat_' + n, 'Диалог ' + n));
    const h = harness({routes: {
      '/ultra/chat/workspaces/ws_a/chats': () => ({state: 'ok', chats: items, excluded: {}}),
      '/ultra/chat/workspaces/ws_b/chats': () => ({state: 'unavailable', reason: 'missing_history', chats: [], excluded: {}}),
      ...Object.fromEntries(items.map(c => ['/ultra/chat/workspaces/ws_a/chats/' + c.chat_id + '/messages?limit=50', () => page([])]))
    }}); await settle();
    for (let cycle = 0; cycle < 3; cycle++) {
      assert.equal(h.picks('chatList').length, count);
      await h.picks('chatWorkspaceList')[0].onclick();
      await h.el('chatRefresh').onclick(); await settle();
      assert.equal(h.picks('chatWorkspaceList')[0].getAttribute('aria-expanded'), 'false', 'refresh respects collapse');
      assert.equal(h.run('chat.workspace'), 'ws_a');
      await h.picks('chatWorkspaceList')[1].onclick(); await settle();
      assert.match(h.el('chatListState').textContent, /нет истории Ultra/);
      assert.equal(h.picks('chatList').length, 0);
      await h.picks('chatWorkspaceList')[0].onclick(); await settle();
      assert.equal(h.picks('chatWorkspaceList')[0].getAttribute('aria-current'), 'true');
      assert.doesNotMatch(h.el('chatWorkspaceList').textContent, /null|undefined/);
      for (const id of ['chatWorkspaceNameForm', 'chatListState', 'chatList', 'chatNameForm']) assert.ok(h.context.document.getElementById(id));
    }
  }
});

test('LIVE Workspace rename conflict refreshes the label and keeps the typed title for an explicit second Save', async () => {
  let title = 'Проект А';
  const posts = [];
  const h = harness({routes: {
    '/ui/ultra-chat/write-capability': () => wcap(),
    '/ultra/chat/workspaces': () => ({state: 'ok', workspaces: [ws('ws_a', title)]}),
    '/ultra/chat/workspaces/ws_a/title': opts => {
      const body = JSON.parse(opts.body); posts.push(body);
      if (posts.length === 1) {title = 'Из другого окна'; return refused(409, 'workspace_title_changed');}
      if (body.expected_title !== title) return refused(409, 'workspace_title_changed');
      title = body.title; return {wa_workspace_id: 'ws_a', display_name: title};
    }
  }}); await settle();
  h.el('chatWorkspaceList').children[0].children[0].children[1].onclick();
  h.el('chatWorkspaceNameInput').value = 'Моя метка';
  await h.el('chatWorkspaceNameForm').onsubmit({preventDefault() {}}); await settle();
  assert.equal(title, 'Из другого окна');
  assert.match(h.el('chatWorkspaceList').textContent, /Из другого окна/);
  assert.equal(h.el('chatWorkspaceNameInput').value, 'Моя метка');
  assert.equal(h.el('chatWorkspaceNameForm').hidden, false);
  assert.match(h.el('chatWorkspaceNameError').textContent, /Сохранить/);
  await h.el('chatWorkspaceNameForm').onsubmit({preventDefault() {}}); await settle();
  assert.equal(posts[1].expected_title, 'Из другого окна');
  assert.equal(title, 'Моя метка');
  assert.equal(h.el('chatWorkspaceName').textContent, 'Моя метка', 'the selected Workspace header refreshes too');
  assert.equal(h.el('chatWorkspaceNameForm').hidden, true);
  h.el('chatWorkspaceList').children[0].children[0].children[1].onclick();
  assert.equal(h.el('chatWorkspaceNameInput').value, 'Моя метка');
});

test('LIVE both rename forms keep server errors as safe text and can be cancelled and reopened', async () => {
  const h = harness({routes: {
    '/ui/ultra-chat/write-capability': () => wcap(),
    '/ultra/chat/workspaces/ws_a/title': () => refused(500, '<img src=x onerror=alert(1)>'),
    '/ultra/chat/workspaces/ws_a/chats/chat_a/title': () => refused(500, '<script>alert(1)</script>')
  }}); await settle();
  h.el('chatWorkspaceList').children[0].children[0].children[1].onclick();
  h.el('chatWorkspaceNameInput').value = '<b>Workspace</b>';
  await h.el('chatWorkspaceNameForm').onsubmit({preventDefault() {}}); await settle();
  assert.equal(h.el('chatWorkspaceNameForm').hidden, false);
  assert.equal(h.el('chatWorkspaceNameSave').disabled, false);
  assert.doesNotMatch(h.el('chatWorkspaceNameError').textContent, /<img|onerror/);
  h.el('chatWorkspaceNameCancel').onclick();
  await h.el('chatList').children[0].children[1].onclick();
  h.el('chatNameInput').value = '<b>Диалог</b>';
  await submit(h); await settle();
  assert.equal(h.el('chatNameForm').hidden, false);
  assert.equal(h.el('chatNameSave').disabled, false);
  assert.doesNotMatch(h.el('chatNameError').textContent, /<script/);
  h.el('chatNameCancel').onclick();
  await h.el('chatList').children[0].children[1].onclick();
  assert.equal(h.el('chatNameInput').value, 'Первый диалог');
  assert.ok(h.all().every(e => !('innerHTML' in e)));
});

test('LIVE a failed Workspace-conflict readback never claims the list was refreshed', async () => {
  let conflict = false;
  const h = harness({routes: {
    '/ui/ultra-chat/write-capability': () => wcap(),
    '/ultra/chat/workspaces': () => conflict ? refused(500, 'readback failed') : {state: 'ok', workspaces: [ws('ws_a', 'Проект А')]},
    '/ultra/chat/workspaces/ws_a/title': () => {conflict = true; return refused(409, 'workspace_title_changed');}
  }}); await settle();
  h.el('chatWorkspaceList').children[0].children[0].children[1].onclick();
  h.el('chatWorkspaceNameInput').value = 'Моя метка';
  await h.el('chatWorkspaceNameForm').onsubmit({preventDefault() {}}); await settle();
  assert.doesNotMatch(h.el('chatWorkspaceNameError').textContent, /Список обновлён/);
  assert.match(h.el('chatWorkspaceNameError').textContent, /не удалось|Не удалось/);
  assert.equal(h.el('chatWorkspaceNameInput').value, 'Моя метка');
  assert.equal(h.el('chatWorkspaceNameForm').hidden, false);
});

test('LIVE a late plus-click for another Workspace cannot open an editor in the new selection', async () => {
  let release;
  const delayed = new Promise(resolve => {release = resolve;});
  const h = harness({routes: {
    '/ultra/chat/workspaces/ws_b/chats': async () => {await delayed; return {state: 'ok', chats: [], excluded: {}};}
  }}); await settle();
  h.el('chatWorkspaceList').children[1].children[0].children[2].onclick(); await settle();
  await h.picks('chatWorkspaceList')[0].onclick(); await settle();
  release(); await settle();
  assert.equal(h.run('chat.workspace'), 'ws_a');
  assert.equal(h.el('chatNameForm').hidden, true, 'the delayed action belongs to ws_b only');
});

test('AMENDMENT first chat: missing_history allows plus, asks for explicit create, then refreshes identity and tree', async () => {
  const srv = chatServer([]);
  let initialized = false;
  const h = harness({routes: {
    '/ui/ultra-chat/write-capability': () => wcap(),
    '/ultra/chat/workspaces': () => ({state: 'ok', workspaces: [ws('ws_a', 'Новая папка', initialized ? 'ok' : 'missing_history')]}),
    [CHATS_A]: opts => {
      if (opts.method === 'POST') {initialized = true; return srv.route(opts);}
      return initialized ? srv.route(opts) : {state: 'unavailable', reason: 'missing_history', chats: [], excluded: {}};
    }
  }}); await settle();
  const plus = () => h.el('chatWorkspaceList').children[0].children[0].children[2];
  assert.equal(plus().disabled, false, 'a registered new folder must allow its first dialogue');
  await plus().onclick(); await settle();
  assert.equal(h.el('chatNameForm').hidden, false);
  assert.equal(h.el('chatInitializeNotice').hidden, false);
  assert.match(h.el('chatInitializeNotice').textContent, /хранилище Ultra.*создано|создано.*хранилище Ultra/);
  assert.match(h.el('chatNameSave').textContent, /Создать первый диалог/);
  assert.equal(h.calls.filter(c => c.method === 'POST').length, 0, 'opening the form never initializes');
  h.el('chatNameCancel').onclick();
  assert.equal(h.calls.filter(c => c.method === 'POST').length, 0, 'cancel never initializes');
  await plus().onclick(); await settle();
  h.routes.set(CHATS_A + '/' + h.run('chatEdit.pendingId') + '/messages?limit=50', () => page([]));
  await submit(h); await settle();
  assert.equal(srv.posts[0].body.initialize_workspace, true);
  assert.equal(srv.posts[0].headers[WHEADER], WTOKEN);
  assert.equal(srv.posts[0].headers[HEADER], undefined);
  assert.equal(h.run('chat.workspaces[0].history'), 'ok', 'catalog reread is required after initialization');
  assert.equal(h.run('chat.chat'), srv.chats[0].chat_id);
  assert.match(h.el('chatWorkspaceList').textContent, /Чат 1/);
  assert.equal(h.el('chatNameForm').hidden, true);
  assert.equal(h.el('chatError').hidden, true);
  assert.equal(plus().disabled, false);
  await plus().onclick(); await settle();
  assert.equal(h.el('chatInitializeNotice').hidden, true);
  await submit(h); await settle();
  assert.equal(srv.posts[1].body.initialize_workspace, undefined, 'ordinary creates keep the existing strict path');
  assert.equal(srv.chats.length, 2);
  assert.doesNotMatch(h.el('chatWorkspaceList').textContent, /nullnull/);
});

test('AMENDMENT first chat: only ok and missing_history enable creation; unsafe states remain read-only', async () => {
  for (const history of ['missing_path', 'not_directory', 'invalid_metadata', 'unsupported_version', 'unsafe_storage_link', 'unreadable', 'foreign_identity']) {
    const h = harness({routes: {
      '/ultra/chat/workspaces': () => ({state: 'ok', workspaces: [ws('ws_a', 'Недоступный', history)]}),
      [CHATS_A]: () => ({state: 'unavailable', reason: history, chats: [], excluded: {}})
    }}); await settle();
    assert.equal(h.el('chatWorkspaceList').children[0].children[0].children[2].disabled, true, history);
    await h.picks('chatWorkspaceList')[0].onclick(); await settle();
    h.el('chatNew').onclick();
    assert.equal(h.el('chatNameForm').hidden, true, history);
    assert.equal(h.calls.filter(c => c.method === 'POST').length, 0, history);
  }
});

test('AMENDMENT first chat: a lost reply keeps the pending id and consent; retry creates no second dialogue', async () => {
  const srv = chatServer([]);
  let initialized = false, posts = 0;
  const h = harness({routes: {
    '/ui/ultra-chat/write-capability': () => wcap(),
    '/ultra/chat/workspaces': () => ({state: 'ok', workspaces: [ws('ws_a', 'Новая папка', initialized ? 'ok' : 'missing_history')]}),
    [CHATS_A]: opts => {
      if (opts.method === 'POST') {
        initialized = true;
        const result = srv.route(opts);
        if (++posts === 1) throw Error('lost reply');
        return result;
      }
      return initialized ? srv.route(opts) : {state: 'unavailable', reason: 'missing_history', chats: [], excluded: {}};
    }
  }}); await settle();
  h.el('chatWorkspaceList').children[0].children[0].children[2].onclick(); await settle();
  const id = h.run('chatEdit.pendingId');
  h.routes.set(CHATS_A + '/' + id + '/messages?limit=50', () => page([]));
  await submit(h); await settle();
  assert.match(h.el('chatNameError').textContent, /Не удалось подтвердить/);
  assert.equal(h.el('chatNameForm').hidden, false);
  assert.equal(srv.chats.length, 1);
  await submit(h); await settle();
  assert.equal(srv.posts.length, 2);
  assert.equal(srv.posts[0].body.chat_id, id);
  assert.equal(srv.posts[1].body.chat_id, id);
  assert.equal(srv.posts[0].body.initialize_workspace, true);
  assert.equal(srv.posts[1].body.initialize_workspace, true);
  assert.equal(srv.chats.length, 1);
  assert.equal(h.run('chat.workspaces[0].history'), 'ok');
  assert.equal(h.el('chatNameForm').hidden, true);
  assert.equal(h.el('chatError').hidden, true);
});


test('per-chat usage: nested reasoning is displayed separately from total and marked synthetic', () => {
  const h=harness({offline:true});h.run("chat.workspace='ws_a';chat.chat='chat_a'");
  const u={available:true,synthetic:true,attempts:1,complete:true,known:{prompt_tokens:7,completion_tokens:5,reasoning_tokens:3,total_tokens:12},missing:{prompt_tokens:0,completion_tokens:0,reasoning_tokens:0,total_tokens:0},last:{usage:{prompt_tokens:7,completion_tokens:5,reasoning_tokens:3,total_tokens:12}}};
  h.run('renderChatUsage('+JSON.stringify(u)+')');
  assert.match(h.el('chatUsage').textContent,/синтетические/);assert.match(h.el('chatUsage').textContent,/Вход: 7/);
  assert.match(h.el('chatUsage').textContent,/Выход: 5/);assert.match(h.el('chatUsage').textContent,/внутри выхода.*3/);
  assert.match(h.el('chatUsage').textContent,/Всего: 12/);assert.doesNotMatch(h.el('chatUsage').textContent,/Всего: 15/);
});
test('per-chat usage: missing stays UNKNOWN and clearing selection removes prior totals', () => {
  const h=harness({offline:true});h.run("chat.workspace='ws_a';chat.chat='chat_a'");
  h.run('renderChatUsage({available:true,attempts:1,complete:false,known:{total_tokens:0},missing:{total_tokens:1},last:{usage:{}}})');
  assert.match(h.el('chatUsage').textContent,/Всего: UNKNOWN/);assert.match(h.el('chatUsage').textContent,/не полностью/);
  h.run("chat.chat='chat_b';clearChatHistory('B')");assert.doesNotMatch(h.el('chatUsage').textContent,/Всего: 0/);
  assert.match(h.el('chatUsage').textContent,/UNKNOWN/);
});


function preferencesHarness(store,extra={}){
  const settings='/ultra/chat/workspaces/ws_a/chats/chat_a/settings';
  const routes=offlineRoutes({
    '/ui/ultra-chat/capability':()=>({...cap(),turn_test:{available:true,mode:'TEST_OFFLINE',chat_preferences:true,models:[{model_id:'gigachat_2_pro',display_name:'TEST Pro'}]}}),
    [settings]:opts=>{if(opts.method==='POST')store.value=JSON.parse(opts.body);return {settings:store.value,applied_to_provider:false,automatic_compression:false}},...extra});
  const h=harness({offline:true,routes});h.run("chat.workspace='ws_a';chat.chat='chat_a';chatTurn.preferencesEnabled=true");return h;
}
test('per-chat preferences: save/reopen and model switch retain values without applying provider caps',async()=>{
 const store={value:{compression_threshold_tokens:250000,answer_tokens:10000}};
 const h=preferencesHarness(store);await h.run('loadChatPreferences()');
 assert.equal(h.el('chatContextTokens').value,'250000');assert.equal(h.el('chatAnswerTokens').value,'10000');
 h.el('chatContextTokens').value='123456';h.el('chatAnswerExtended').onclick();await h.el('chatPreferencesSave').onclick();
 assert.deepEqual(store.value,{compression_threshold_tokens:123456,answer_tokens:20000});
 h.run("chatTurn.model='gigachat_ultra';renderTurnComposer()");assert.equal(h.el('chatAnswerTokens').value,'20000');
 const reopened=preferencesHarness(store);await reopened.run('loadChatPreferences()');assert.equal(reopened.el('chatContextTokens').value,'123456');
 assert.match(reopened.el('chatPreferencesStatus').textContent,/не применены/);
 const posts=h.calls.filter(c=>c.method==='POST').length;assert.ok(posts>0);
 h.el('chatAnswerTokens').value='0';await h.el('chatPreferencesSave').onclick();assert.match(h.el('chatPreferencesStatus').textContent,/положительные/);
 assert.equal(h.calls.filter(c=>c.method==='POST').length,posts);
 assert.equal(store.value.answer_tokens,20000);
});
test('per-chat preferences: delayed response from old chat cannot overwrite new chat inputs',async()=>{
 let release;const late=new Promise(resolve=>release=resolve);
 const store={value:{compression_threshold_tokens:250000,answer_tokens:10000}};
 const h=preferencesHarness(store,{'/ultra/chat/workspaces/ws_a/chats/chat_a/settings':()=>late,
 '/ultra/chat/workspaces/ws_a/chats/chat_b/settings':()=>({settings:{compression_threshold_tokens:987,answer_tokens:654}})});
 const old=h.run('loadChatPreferences()');await settle();h.run("chat.epoch++;chat.chat='chat_b';clearChatHistory('B')");
 await h.run('loadChatPreferences()');release({settings:store.value});await old;
 assert.equal(h.el('chatContextTokens').value,'987');assert.equal(h.el('chatAnswerTokens').value,'654');
});

test('per-chat preferences: ordinary history refresh preserves unsaved preference edits',async()=>{
 const store={value:{compression_threshold_tokens:250000,answer_tokens:10000}};
 const h=preferencesHarness(store,{[MESSAGES_A]:()=>page([])});await h.run('loadChatPreferences()');
 h.el('chatAnswerTokens').value='9876';await h.run('loadChatHistory(false)');
 assert.equal(h.el('chatAnswerTokens').value,'9876');
 assert.equal(h.calls.filter(c=>c.url==='/ultra/chat/workspaces/ws_a/chats/chat_a/settings'&&c.method==='GET').length,1);
});

function ordinaryRoutes(available=true, extra={}) {
  return {...offlineRoutes(),
    '/ui/ultra-chat/capability':()=>({...cap(),turn_test:{available,mode:'ORDINARY',
      execution_mode:available?'OFFLINE_APPLICATION':'HOLD',real_available:false,chat_preferences:true,
      models:[{model_id:'gigachat_2_pro',display_name:'GigaChat Pro'}]}}),
    '/ultra/chat/workspaces/ws_a/chats/chat_a/model':()=>({model_ref:'gigachat_2_pro',persisted:true}),
    '/ultra/chat/workspaces/ws_a/chats/chat_a/settings':()=>({settings:{compression_threshold_tokens:250000,answer_tokens:10000}}),
    [S5_TURN+'/latest']:()=>({turn:null,text:null}),...extra};
}

test('ordinary accepted turn clears only its sent draft and never replays UNKNOWN',async()=>{
  const storage=new Map(),h=harness({routes:ordinaryRoutes(),storage});await settle();
  const request={idempotency_key:'a'.repeat(32),model_ref:'gigachat_2_pro'};
  const result={...offlineTurn(request,'ATTEMPTING'),mode:'ORDINARY'};
  const scope=h.run('turnScope()');
  storage.set(scope,JSON.stringify({key:request.idempotency_key,model:request.model_ref,text:'sent'}));
  h.el('chatInput').value='sent';h.el('chatInput').oninput();
  h.run('showTurn('+JSON.stringify(result)+')');
  assert.equal(h.el('chatInput').value,'');
  assert.equal(h.el('chatInput').readOnly,false);
  h.el('chatInput').value='next draft';h.el('chatInput').oninput();
  h.run("clearChatHistory('Back')");
  assert.equal(h.el('chatInput').value,'next draft');
  h.run('showTurn('+JSON.stringify({...result,state:'UNKNOWN'})+')');
  assert.equal(h.el('chatSend').disabled,true);
  h.run('showTurn('+JSON.stringify({...result,state:'SUCCEEDED'})+')');
  assert.equal(h.el('chatInput').value,'next draft');
});

test('ordinary Turn POST has no browser-wide deadline and another chat can still compose',async()=>{
  let release;
  const h=harness({routes:ordinaryRoutes(true,{[S5_TURN]:opts=>new Promise(resolve=>{
    const request=JSON.parse(opts.body);
    release=()=>resolve({...offlineTurn(request,'SUCCEEDED'),mode:'ORDINARY'});
  })})});await settle();
  await h.run('loadChatWriteAccess()');
  const timers=[],original=h.context.setTimeout;
  h.context.setTimeout=(fn,ms)=>{timers.push(ms);return original(fn,ms)};
  h.el('chatInput').value='slow';const sent=h.el('chatSend').onclick();
  await settle();
  const deadlines=timers.slice();
  h.run("chat.epoch++;chat.chat='chat_other';clearChatHistory('Other')");
  const otherBusy=h.run('chatTurn.busy');
  release();await sent;
  assert.ok(!deadlines.includes(15000),'the Turn POST must not arm the generic API deadline');
  assert.equal(otherBusy,false);
});

test('ordinary progress and final messages share a scroll viewport and preserve a reader position',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  const box=h.el('chatScroll');
  assert.ok(box,'the chat must have a shared scroll viewport');
  box.scrollHeight=1800;box.clientHeight=400;box.scrollTop=500;
  const progress={execution_mode:'COLIBRI_STANDARD',state:'ATTEMPTING',reasoning:'thinking',partial_answer:'streamed'};
  h.run('renderColibriProgress('+JSON.stringify(progress)+')');
  assert.equal(h.el('chatColibriProgress').parentNode,box);
  assert.equal(h.el('chatHistory').parentNode,box);
  assert.equal(box.scrollTop,500);
  box.scrollTop=1400;
  h.run('renderColibriProgress('+JSON.stringify(progress)+')');
  assert.equal(box.scrollTop,1800);
});

test('ordinary GigaChat presents the exact safe admission reason and retains an unaccepted draft',async()=>{
  const h=harness({routes:ordinaryRoutes(true,{[S5_TURN]:()=>({httpError:true,status:403,data:{error:{
    code:'ordinary_real_hold',message:'GigaChat: account_owner_live',details:{reason:'account_owner_live'}
  }}})})});
  await settle();
  h.el('chatInput').value='my draft';h.el('chatInput').oninput();
  await h.el('chatSend').onclick();
  assert.equal(h.el('chatTurnStatus').textContent,h.run("providerReason('account_owner_live')"));
  assert.equal(h.el('chatInput').value,'my draft');
  assert.equal(h.run('turnPending()'),null);
});

test('Studio chat folder settings use the existing picker with separate read and write capabilities',async()=>{
  const route='/ultra/chat/sidebar/storage',folder='C:\\Мои новые чаты';
  let saved='C:\\WebAlarmWorkspace';
  const routes=ordinaryRoutes(true,{
    '/ui/capabilities':()=>({folder_picker:{available:true,token:'F'.repeat(43)}}),
    '/ui/pick-workspace-folder':()=>({status:'SELECTED',workspace_root:folder}),
    [route]:opts=>{if(opts.method==='POST')saved=JSON.parse(opts.body).folder;return {folder:saved}}
  });
  const capability=routes['/ui/ultra-chat/capability'];
  routes['/ui/ultra-chat/capability']=()=>{const result=capability();result.turn_test.chat_storage_settings=true;return result};
  const h=harness({routes});await settle();
  h.el('studioChatSettings').open=true;await h.el('studioChatSettings').ontoggle();
  assert.match(h.el('studioChatStoragePath').textContent,/WebAlarmWorkspace/);
  await h.el('studioChatStoragePick').onclick();
  assert.equal(h.el('studioChatStoragePath').textContent,folder);
  assert.equal(h.calls.find(c=>c.url==='/ui/pick-workspace-folder').headers['X-WebAlarm-Folder-Token'],'F'.repeat(43));
  assert.equal(h.calls.find(c=>c.url===route&&c.method==='POST').headers[HEADER],undefined);
  assert.equal(h.calls.find(c=>c.url===route&&c.method==='GET').headers[HEADER],TOKEN);
});

test('approved REAL labels and unavailable account model remain distinct from TEST',async()=>{
  const routes=ordinaryRoutes(true);
  const capability=routes['/ui/ultra-chat/capability'];
  routes['/ui/ultra-chat/capability']=()=>{const c=capability();c.turn_test.execution_mode='REAL';
    c.turn_test.models[0].availability='AVAILABLE';return c};
  const h=harness({routes});await settle();
  assert.equal(h.el('chatInput').placeholder,'Сообщение GigaChat');
  assert.match(h.el('chatComposerNote').textContent,/серверный допуск/);
  h.run('showTurn('+JSON.stringify({...offlineTurn({idempotency_key:'a'.repeat(32),model_ref:'gigachat_2_pro'},'FAILED'),
    mode:'ORDINARY',execution_mode:'REAL',diagnostic_code:'provider_http_429'})+')');
  assert.match(h.el('chatTurnStatus').textContent,/GigaChat/);
  assert.match(h.el('chatTurnStatus').textContent,/provider_http_429/);
  assert.doesNotMatch(h.el('chatTurnStatus').textContent,/TEST/);
  h.run("chatTurn.models[0].availability='UNAVAILABLE';renderTurnComposer()");
  assert.equal(h.el('chatSend').disabled,true);
  assert.match(h.el('chatComposerNote').textContent,/недоступна/);
});
test('STANDARD Ordinary sends selected model without local-test refs through normal page',async()=>{
  const h=harness({routes:ordinaryRoutes(true,{[S5_TURN]:opts=>({...offlineTurn(JSON.parse(opts.body),'SUCCEEDED'),mode:'ORDINARY'})})});
  await settle();assert.equal(h.context.document.body.getAttribute('data-stage5-offline'),null);
  assert.equal(h.el('chatInput').disabled,false);assert.match(h.el('chatModel').textContent,/GigaChat Pro/);
  h.el('chatInput').value='H35 text';await h.el('chatSend').onclick();
  const sent=JSON.parse(h.calls.find(c=>c.url===S5_TURN&&c.method==='POST').body);
  assert.equal(sent.model_ref,'gigachat_2_pro');assert.equal(sent.text,'H35 text');
  assert.equal(Object.keys(sent).sort().join(','),'idempotency_key,model_ref,text');
  assert.equal(h.run('turnScope()'),'webAlarm.ordinaryTurn.ws_a.chat_a');
});
test('STANDARD HOLD keeps per-chat model/preferences but sends nothing',async()=>{
  const h=harness({routes:ordinaryRoutes(false)});await settle();
  assert.equal(h.el('chatInput').disabled,false);assert.equal(h.el('chatSend').disabled,true);
  assert.match(h.el('chatComposerNote').textContent,/GigaChat отключён/);
  assert.equal(h.el('chatPreferences').hidden,false);assert.match(h.el('chatUsage').textContent,/UNKNOWN/);
  h.el('chatInput').value='forged enabled';await h.el('chatSend').onclick();
  assert.equal(h.calls.filter(c=>c.method==='POST').length,0);
});
test('STANDARD model selection saves to this chat and is restored after page recreation',async()=>{
  let stored=null;
  const model='/ultra/chat/workspaces/ws_a/chats/chat_a/model';
  const routes=ordinaryRoutes(false,{[model]:opts=>{if(opts.method==='POST')stored=JSON.parse(opts.body);return {model_ref:stored?.model_ref||'gigachat_2_pro',persisted:!!stored}}});
  const storage=new Map();const h=harness({routes,storage});await settle();
  await h.el('chatModelPick').onclick();await h.el('chatModelMenu').children[0].onclick();
  assert.equal(stored.model_ref,'gigachat_2_pro');
  assert.equal(h.calls.filter(c=>c.method==='POST')[0].url,model);
  const reopened=harness({routes,storage});await settle();
  assert.equal(reopened.run('chatTurn.model'),'gigachat_2_pro');
  assert.equal(reopened.calls.filter(c=>c.method==='POST').length,0);
});
test('STANDARD delayed per-chat model cannot replace the next chat selection',async()=>{
  let release;const model='/ultra/chat/workspaces/ws_a/chats/chat_a/model';
  const h=harness({routes:ordinaryRoutes(false)});await settle();
  h.routes.set(model,()=>new Promise(resolve=>release=resolve));
  const pending=h.run('loadChatModel()');await settle();
  h.run("chat.epoch++;chat.chat='chat_b';chatTurn.model=null");
  release({model_ref:'gigachat_2_pro'});await pending;
  assert.equal(h.run('chatTurn.model'),null);
});

test('STANDARD local and API choices remain one accessible grouped picker',async()=>{
  const local='tgt_'+'a'.repeat(64),model='/ultra/chat/workspaces/ws_a/chats/chat_a/model';
  let selected=local;
  const routes=ordinaryRoutes(true,{
    '/ui/ultra-chat/capability':()=>({...cap(),turn_test:{available:true,mode:'ORDINARY',
      execution_mode:'HOLD',colibri_standard:true,chat_preferences:true,
      models:[{model_id:'gigachat_2_pro',display_name:'GigaChat Pro',availability:'UNVERIFIED'},
        {model_id:local,display_name:'Shared model',is_local:true,manager_name:'Manager 1',
         slot_id:'slot-2',execution_mode:'CUDA',decode_tokens_per_second:null,
         availability:'AVAILABLE'}]}}),
    [model]:opts=>{if(opts.method==='POST')selected=JSON.parse(opts.body).model_ref;
      return {model_ref:selected,persisted:true,enrolled:true}}});
  const h=harness({routes});await settle();
  assert.match(h.el('chatModelPick').textContent,/Manager 1 \/ slot-2 · CUDA · — tok\/s/);
  await h.el('chatModelPick').onclick();
  h.run('chatTurn.models.reverse();renderModelOptions(false)');
  const buttons=h.el('chatModelMenu').children;
  assert.equal(buttons.length,2);
  assert.equal(buttons[0].getAttribute('data-group-start'),'API');
  assert.equal(buttons[1].getAttribute('data-group-start'),'Локальные LLM');
  assert.match(buttons[1].getAttribute('aria-label'),/Локальные LLM: Shared model/);
  assert.equal(h.calls.filter(c=>c.method==='POST').length,0);
  assert.match(h.el('chatComposerNote').textContent,/запрос отправляется выбранной локальной модели/);
});

test('STANDARD picker follows filtered capability while retaining a disabled saved choice',async()=>{
  const local='tgt_'+'b'.repeat(64),model='/ultra/chat/workspaces/ws_a/chats/chat_a/model';
  let cloudEnabled=false;
  const routes=ordinaryRoutes(true,{
    '/ui/ultra-chat/capability':()=>({...cap(),turn_test:{available:true,mode:'ORDINARY',
      execution_mode:'OFFLINE_APPLICATION',chat_preferences:true,models:[
        {model_id:'gigachat_2_pro',display_name:'GigaChat Pro',availability:'AVAILABLE'},
        {model_id:local,display_name:'Local',is_local:true,availability:'AVAILABLE'},
        ...(cloudEnabled?[{model_id:'cloudru_gigachat4_708b',display_name:'Cloud.ru',provider_id:'cloudru',availability:'AVAILABLE'}]:[])]}}),
    [model]:()=>({model_ref:'cloudru_gigachat4_708b',persisted:true,enabled:cloudEnabled})});
  const h=harness({routes});await settle();
  assert.equal(h.run('chatTurn.model'),'cloudru_gigachat4_708b');
  assert.equal(h.el('chatSend').disabled,true);
  assert.match(h.el('chatModel').textContent,/отключена в EVM/);
  await h.el('chatModelPick').onclick();
  assert.deepEqual(h.el('chatModelMenu').children.map(b=>b.getAttribute('data-model-id')),
    ['gigachat_2_pro',local]);
  assert.equal(h.calls.filter(c=>c.method==='POST').length,0);
  cloudEnabled=true;await h.run('loadChatAccess()');
  assert.equal(h.el('chatModelMenu').children.filter(b=>b.getAttribute('data-model-id')==='cloudru_gigachat4_708b').length,1);
  assert.equal(h.calls.filter(c=>c.method==='POST').length,0);
});

test('STANDARD picker shows an empty catalog after EVM disables the last model',async()=>{
  let models=[{model_id:'gigachat_2_pro',display_name:'GigaChat Pro',availability:'AVAILABLE'}];
  const capability=()=>({...cap(),turn_test:{available:true,mode:'ORDINARY',
    execution_mode:'OFFLINE_APPLICATION',chat_preferences:true,models}});
  const h=harness({routes:ordinaryRoutes(true,{'/ui/ultra-chat/capability':capability})});await settle();
  await h.el('chatModelPick').onclick();
  assert.equal(h.el('chatModelMenu').children.length,1);
  models=[];await h.run('loadChatAccess()');
  assert.equal(h.el('chatModelMenu').children.length,1);
  assert.equal(h.el('chatModelMenu').children[0].tag,'p');
  assert.match(h.el('chatModelMenu').textContent,/Нет моделей для выбора/);
  assert.equal(h.el('chatModelPick').disabled,true);
  assert.equal(h.el('chatSend').disabled,true);
  assert.match(h.el('chatModel').textContent,/отключена в EVM/);
  models=[{model_id:'gigachat_2_pro',display_name:'GigaChat Pro',availability:'AVAILABLE'}];
  await h.run('loadChatAccess()');
  assert.deepEqual(h.el('chatModelMenu').children.map(b=>b.getAttribute('data-model-id')),['gigachat_2_pro']);
  const fresh=harness({routes:ordinaryRoutes(true,{'/ui/ultra-chat/capability':()=>({...cap(),turn_test:{
    available:true,mode:'ORDINARY',execution_mode:'OFFLINE_APPLICATION',chat_preferences:true,models:[]}}),
    '/ultra/chat/workspaces/ws_a/chats/chat_a/model':()=>({model_ref:null,persisted:false})})});
  await settle();
  assert.equal(fresh.el('chatModelPick').disabled,true);
  assert.equal(fresh.el('chatSend').disabled,true);
  assert.match(fresh.el('chatModel').textContent,/Нет моделей для выбора/);
  assert.equal(fresh.calls.filter(c=>c.method==='POST').length,0);
});

// TEST model state is server-owned Chat metadata; recreating this harness is F5.
function testModelRoutes(store, extra={}) {
  const routes=offlineRoutes({
    '/ui/ultra-chat/capability':()=>({...cap(),turn_test:{available:true,mode:'TEST_OFFLINE',
      chat_model_preferences:true,models:[{model_id:'gigachat_2_pro',display_name:'TEST Pro'},
      {model_id:'gigachat_3_lightning',display_name:'TEST Lightning'},
      {model_id:'gigachat_ultra',display_name:'TEST Ultra'}]}}),
    '/ultra/chat/workspaces/ws_a/chats':()=>({state:'ok',chats:[chatItem('chat_a','A'),chatItem('chat_b','B')],excluded:{}}),
    '/ultra/chat/workspaces/ws_a/chats/chat_b/messages?limit=50':()=>page([]),
    '/ultra/chat/workspaces/ws_a/chats/chat_b/turns/latest':()=>({turn:null,text:null}),
  });
  for(const cid of ['chat_a','chat_b']){
    const url='/ultra/chat/workspaces/ws_a/chats/'+cid+'/model';
    routes[url]=opts=>{if(opts.method==='POST')store.set(cid,JSON.parse(opts.body).model_ref);
      return {model_ref:store.get(cid)||'gigachat_2_pro',persisted:store.has(cid)}};
  }
  return {...routes,...extra};
}
async function pickTestModel(h, index){await h.el('chatModelPick').onclick();await h.el('chatModelMenu').children[index].onclick();}
test('TEST model choice: two chats restore their own selection after switching and F5',async()=>{
  const store=new Map(),storage=new Map(),routes=testModelRoutes(store);
  const h=harness({offline:true,storage,routes});await settle();
  await h.run("selectChat('chat_a')");
  await pickTestModel(h,1);
  await h.run("selectChat('chat_b')");await pickTestModel(h,2);
  await h.run("selectChat('chat_a')");
  assert.equal(h.run('chatTurn.model'),'gigachat_3_lightning','A must restore Lightning instead of page-global Ultra');
  const reopened=harness({offline:true,storage,routes});await settle();
  assert.equal(reopened.run('chatTurn.model'),'gigachat_3_lightning','F5 restores A');
  await reopened.run("selectChat('chat_b')");
  assert.equal(reopened.run('chatTurn.model'),'gigachat_ultra');
  assert.deepEqual([...store],[['chat_a','gigachat_3_lightning'],['chat_b','gigachat_ultra']]);
  assert.equal(h.calls.some(c=>c.url.startsWith('/ultra/connections')),false);
});
test('TEST model choice: F5 alone restores Lightning from durable state',async()=>{
  const store=new Map(),storage=new Map(),routes=testModelRoutes(store);
  const h=harness({offline:true,storage,routes});await settle();await h.run("selectChat('chat_a')");await pickTestModel(h,1);
  const reopened=harness({offline:true,storage,routes});await settle();
  assert.equal(reopened.run('chatTurn.model'),'gigachat_3_lightning');
});
test('TEST model errors: failed save never claims the new choice and reselect repairs it',async()=>{
  const store=new Map(),url='/ultra/chat/workspaces/ws_a/chats/chat_a/model';
  const routes=testModelRoutes(store),normal=routes[url];let fail=true;
  routes[url]=opts=>{if(opts.method==='POST'&&fail)throw Error('synthetic storage failure');return normal(opts)};
  const h=harness({offline:true,routes});await settle();await h.run("selectChat('chat_a')");
  await pickTestModel(h,1);
  assert.equal(store.has('chat_a'),false);assert.equal(h.run('chatTurn.model'),null);
  assert.equal(h.el('chatSend').disabled,true);assert.equal(h.el('chatModelError').hidden,false);
  assert.match(h.el('chatModelError').textContent,/не подтверждён/);
  fail=false;await h.el('chatModelMenu').children[1].onclick();
  assert.equal(h.run('chatTurn.model'),'gigachat_3_lightning');assert.equal(h.el('chatSend').disabled,false);
});
test('TEST model errors: corrupt or missing catalog choice is explicit, never a silent default',async()=>{
  for(const reply of [{model_ref:'removed'}, {httpError:true,status:409,data:{error:{code:'test_chat_model_invalid'}}}]){
    const routes=testModelRoutes(new Map(),{'/ultra/chat/workspaces/ws_a/chats/chat_a/model':()=>reply});
    const h=harness({offline:true,routes});await settle();await h.run("selectChat('chat_a')");
    assert.equal(h.run('chatTurn.model'),null);assert.equal(h.el('chatSend').disabled,true);
    assert.equal(h.el('chatModelError').hidden,false);assert.match(h.el('chatModelError').textContent,/не восстановлена/);
  }
});
test('TEST model race: late GET from A cannot replace B and loading blocks a new send',async()=>{
  const store=new Map([['chat_b','gigachat_ultra']]),routes=testModelRoutes(store);
  const h=harness({offline:true,routes});await settle();let release;
  h.routes.set('/ultra/chat/workspaces/ws_a/chats/chat_a/model',()=>new Promise(resolve=>release=resolve));
  const old=h.run("selectChat('chat_a')");await settle();
  assert.equal(h.el('chatSend').disabled,true);assert.equal(h.el('chatModelPick').disabled,true);
  h.el('chatInput').value='not yet';await h.el('chatSend').onclick();
  assert.equal(h.calls.some(c=>c.url===S5_TURN&&c.method==='POST'),false);
  await h.run("selectChat('chat_b')");release({model_ref:'gigachat_3_lightning'});await old;
  assert.equal(h.run('chatTurn.model'),'gigachat_ultra');
});
test('TEST model race: late save for A cannot select a model in B',async()=>{
  const store=new Map([['chat_b','gigachat_ultra']]),routes=testModelRoutes(store);
  const h=harness({offline:true,routes});await settle();await h.run("selectChat('chat_a')");let release;
  const url='/ultra/chat/workspaces/ws_a/chats/chat_a/model',normal=routes[url];
  h.routes.set(url,opts=>opts.method==='POST'?new Promise(resolve=>release=()=>resolve(normal(opts))):normal(opts));
  const saving=pickTestModel(h,1);await settle();await h.run("selectChat('chat_b')");release();await saving;
  assert.equal(h.run('chatTurn.model'),'gigachat_ultra');
  assert.equal(h.el('chatModelMenu').hidden,true,'an old chat picker must not stay open over B');
  assert.equal(store.get('chat_a'),'gigachat_3_lightning');
});
test('TEST model replay: saved next model does not change pending key text or model',async()=>{
  const sent=[],store=new Map(),routes=testModelRoutes(store,{[S5_TURN]:opts=>{
    const body=JSON.parse(opts.body);sent.push(body);if(sent.length===1)throw Error('synthetic lost reply');return offlineTurn(body,'SUCCEEDED');
  }});
  const h=harness({offline:true,routes});await settle();await h.run("selectChat('chat_a')");
  h.el('chatInput').value='original';await h.el('chatSend').onclick();
  const pending=h.run('turnPending()');
  h.routes.set(S5_TURN+'/by-key/'+pending.key,()=>({httpError:true,status:404,data:{error:{code:'turn_not_found'}}}));
  await pickTestModel(h,2);await h.el('chatSend').onclick();
  assert.deepEqual(sent[1],sent[0]);assert.equal(store.get('chat_a'),'gigachat_ultra');
  h.el('chatInput').value='next';await h.el('chatSend').onclick();assert.equal(sent[2].model_ref,'gigachat_ultra');
});
test('TEST model new base: browser selection does not import another server preference',async()=>{
  const storage=new Map(),store=new Map(),h=harness({offline:true,storage,routes:testModelRoutes(store)});
  await settle();await h.run("selectChat('chat_a')");await pickTestModel(h,1);
  const fresh=harness({offline:true,storage,routes:testModelRoutes(new Map())});await settle();
  assert.equal(fresh.run('chatTurn.model'),'gigachat_2_pro');
});


function approvedPersonalRoutes(defaultModel='gigachat_ultra') {
  let stored=defaultModel;
  const model='/ultra/chat/workspaces/ws_a/chats/chat_a/model';
  const routes=ordinaryRoutes(true);
  routes['/ui/ultra-chat/capability']=()=>({...cap(),turn_test:{
    available:true,mode:'ORDINARY',execution_mode:'REAL',
    real_available:true,chat_preferences:true,personal_workspace_id:'ws_a',
    live_workspace_id:'ws_a',
    models:[
      {model_id:'gigachat_2',display_name:'GigaChat-2',availability:'AVAILABLE'},
      {model_id:'gigachat_ultra',display_name:'GigaChat 3 Ultra',availability:'NOT_APPROVED'},
    ]}});
  routes[model]=opts=>{
    if(opts.method==='POST')stored=JSON.parse(opts.body).model_ref;
    return {model_ref:stored,persisted:true};
  };
  return {routes,model,saved:()=>stored};
}

test('REAL blocked model -> allowed model re-enables send without refreshing',async()=>{
  const f=approvedPersonalRoutes(),h=harness({routes:f.routes});
  await settle();
  assert.equal(h.run('chatTurn.model'),'gigachat_ultra');
  assert.equal(h.el('chatSend').disabled,true);
  assert.match(h.el('chatComposerNote').textContent,/пока не разрешена/);
  await h.el('chatModelPick').onclick();
  assert.equal(h.el('chatModelMenu').children[1].disabled,true,'unapproved model must not be selectable');
  assert.match(h.el('chatModelMenu').children[1].textContent,/ожидает проверки/);
  await h.el('chatModelMenu').children[1].onclick();
  assert.equal(f.saved(),'gigachat_ultra','blocked option click cannot POST model preference');
  await h.el('chatModelMenu').children[0].onclick();
  assert.equal(f.saved(),'gigachat_2');
  assert.equal(h.run('chatTurn.model'),'gigachat_2');
  assert.equal(h.el('chatSend').disabled,false,'allowed model must clear previous UI block');
  assert.match(h.el('chatComposerNote').textContent,/серверный допуск/);
  assert.equal(h.el('chatModelError').hidden,true);
});

test('REAL old late model GET cannot re-block a newer approved choice',async()=>{
  const f=approvedPersonalRoutes(),h=harness({routes:f.routes});
  await settle();
  let release;
  h.routes.set(f.model,opts=>opts.method!=='POST'
    ? new Promise(resolve=>{release=resolve})
    : f.routes[f.model](opts));
  const outdated=h.run('loadChatModel()');
  await settle();
  await h.el('chatModelPick').onclick();
  await h.el('chatModelMenu').children[0].onclick();
  release({model_ref:'gigachat_ultra',persisted:true});
  await outdated;
  assert.equal(h.run('chatTurn.model'),'gigachat_2');
  assert.equal(h.el('chatSend').disabled,false);
});

test('REAL shared provider permits registered Workspace with own confirmed model and Turn',async()=>{
  const f=approvedPersonalRoutes('gigachat_2'),h=harness({routes:f.routes});
  const b='/ultra/chat/workspaces/ws_b/chats/chat_b';
  let stored='gigachat_2',enrolled=false;
  h.routes.set(b+'/model',opts=>{
    if(opts.method==='POST'){stored=JSON.parse(opts.body).model_ref;enrolled=true;}
    return {model_ref:stored,persisted:enrolled,enrolled};
  });
  h.routes.set(b+'/turns',opts=>({...offlineTurn(JSON.parse(opts.body),'SUCCEEDED'),
    mode:'ORDINARY',execution_mode:'REAL'}));
  h.routes.set(b+'/turns/latest',()=>({turn:null,text:null}));
  await settle();
  assert.equal(h.el('chatSend').disabled,false);
  h.run("chat.epoch++;chat.workspace='ws_b';chat.chat='chat_b';chatTurn.model=null;renderTurnComposer()");
  assert.equal(h.el('chatSend').disabled,true,'model must reload for new Workspace');
  await h.run('loadChatModel()');
  assert.equal(h.el('chatSend').disabled,false,'first explicit send can enroll a clean Workspace');
  await h.el('chatModelPick').onclick();
  await h.el('chatModelMenu').children[0].onclick();
  assert.equal(enrolled,true);
  assert.equal(h.el('chatInput').disabled,false);
  assert.equal(h.el('chatSend').disabled,false);
  h.el('chatInput').value='Send from registered Workspace';
  await h.el('chatSend').onclick();
  assert.equal(h.chatCalls().filter(c=>c.url===b+'/turns'&&c.method==='POST').length,1);
  assert.equal(h.run('turnScope()'),'webAlarm.ordinaryTurn.ws_b.chat_b');
  h.run("chat.epoch++;chat.workspace='ws_a';chat.chat='chat_a';chatTurn.model=null;renderTurnComposer()");
  await h.run('loadChatModel()');
  assert.equal(h.run('chatTurn.model'),'gigachat_2');
  assert.equal(h.el('chatSend').disabled,false);
});

test('STANDARD HOLD creates first personal chat without LIVE or Workspace picker',async()=>{
  let registered=false;
  const routes=ordinaryRoutes(false);
  routes['/ui/ultra-chat/capability']=()=>({...cap(),turn_test:{
    available:false,mode:'ORDINARY',execution_mode:'HOLD',chat_preferences:true,
    personal_workspace_id:registered?'ws_personal':null,
    models:[{model_id:'gigachat_2_pro',display_name:'GigaChat Pro'}]}});
  routes['/ultra/chat/workspaces']=()=>({state:'ok',workspaces:[
    ws('ws_a','Проект А'),ws('ws_b','Проект Б'),...(registered?[ws('ws_personal','Личные чаты')]:[])]});
  routes['/ultra/chat/personal']=opts=>{
    assert.equal(opts.method,'POST');assert.deepEqual(JSON.parse(opts.body),{});
    registered=true;return {wa_workspace_id:'ws_personal',created:true};
  };
  routes['/ultra/chat/workspaces/ws_personal/chats']=()=>({state:'ok',
    chats:[chatItem('chat_first','Первый диалог')],excluded:{}});
  routes['/ultra/chat/workspaces/ws_personal/chats/chat_first/messages?limit=50']=()=>page([],{
    wa_workspace_id:'ws_personal',chat_id:'chat_first',chat:{chat_id:'chat_first',title:'Первый диалог'}});
  routes['/ultra/chat/workspaces/ws_personal/chats/chat_first/turns/latest']=()=>({turn:null,text:null});
  routes['/ultra/chat/workspaces/ws_personal/chats/chat_first/model']=()=>({model_ref:'gigachat_2_pro',persisted:false});
  routes['/ultra/chat/workspaces/ws_personal/chats/chat_first/settings']=()=>({settings:{compression_threshold_tokens:250000,answer_tokens:10000}});
  const h=harness({routes});await settle();
  assert.equal(h.el('chatPersonalNew').hidden,false);
  assert.equal(h.el('chatPersonalList').children.length,0);
  assert.equal(h.el('chatWorkspaceList').children.length,2);
  await h.el('chatPersonalNew').onclick();await settle();
  assert.equal(h.run('chat.workspace'),'ws_personal');
  assert.equal(h.el('chatPersonalList').children.length,1);
  assert.equal(h.el('chatWorkspaceList').children.length,2);
  assert.equal(h.el('chatSend').disabled,true);
  assert.deepEqual(h.chatCalls().filter(c=>c.method==='POST').map(c=>c.url),['/ultra/chat/personal']);
});

test('Personal chat button creates direct chat without a Workspace picker or provider send',async()=>{
  const f=approvedPersonalRoutes('gigachat_2');
  const h=harness({routes:f.routes});
  await settle();
  assert.equal(h.run('chat.workspace'),'ws_a');
  assert.equal(h.el('chatPersonalNew').hidden,false,'registered personal chat is available directly');
  let created=null;
  h.routes.set('/ultra/chat/workspaces/ws_a/chats',opts=>{
    if(opts.method==='POST'){
      const body=JSON.parse(opts.body);
      created=body.chat_id;
      assert.equal(body.initialize_workspace,undefined,'personal chat is already enrolled');
      h.routes.set('/ultra/chat/workspaces/ws_a/chats/'+created+'/messages?limit=50',()=>page([]));
      h.routes.set('/ultra/chat/workspaces/ws_a/chats/'+created+'/model',()=>({model_ref:'gigachat_2',persisted:true}));
      h.routes.set('/ultra/chat/workspaces/ws_a/chats/'+created+'/settings',
        ()=>({settings:{compression_threshold_tokens:250000,answer_tokens:10000}}));
      h.routes.set('/ultra/chat/workspaces/ws_a/chats/'+created+'/turns/latest',()=>({turn:null,text:null}));
      return {chat:{chat_id:created,title:'Чат 2'}};
    }
    return {state:'ok',chats:created?[chatItem('chat_a','Первый диалог'),chatItem(created,'Чат 2')]:[chatItem('chat_a','Первый диалог')],excluded:{}};
  });
  await h.el('chatPersonalNew').onclick();
  assert.match(created||'',/^chat_[0-9a-f]{32}$/);
  assert.equal(h.run('chat.chat'),created);
  const posts=h.chatCalls().filter(x=>x.method==='POST');
  assert.equal(posts.length,1);
  assert.equal(posts[0].url,'/ultra/chat/workspaces/ws_a/chats');
});

test('REAL starts in personal chats even when previous selection was a technical Workspace',async()=>{
  const f=approvedPersonalRoutes('gigachat_2');
  const storage=new Map([['webAlarm.ordinaryChatSelection',JSON.stringify({workspace:'ws_b',chat:'chat_old'})]]);
  const h=harness({routes:f.routes,storage});await settle();
  assert.equal(h.run('chat.workspace'),'ws_a','first REAL view must prefer the approved personal scope');
  assert.equal(h.el('chatPersonalNew').hidden,false);
  assert.equal(h.el('chatSend').disabled,false);
});

test('Colibri composer resize and copy are local-only; message metrics reflect saved values', async () => {
  const storage=new Map([['webAlarm.chatInputHeight.v1','240']]);
  const h=harness({storage});await settle();
  assert.equal(h.el('chatInput').style.height,'240px');
  h.el('chatComposerGrip').onkeydown({key:'ArrowUp',preventDefault(){}});
  assert.equal(h.el('chatInput').style.height,'256px');
  assert.equal(storage.get('webAlarm.chatInputHeight.v1'),'256');
  const item=h.run("chatMessage({message_id:'msg_visual',role:'assistant',outcome:'completed',text:'<literal>',metrics:{usage:{prompt_tokens:12,completion_tokens:3,total_tokens:15},elapsed_seconds:1.5,synthetic:false}})");
  let copied;h.context.navigator.clipboard.writeText=async v=>{copied=v};
  await item.children[2].children[0].onclick();
  assert.equal(copied,'<literal>');
  assert.equal(item.children[2].children[1].textContent,'Скопировано');
  assert.match(item.children[3].textContent,/1\.50 с.*12.*3.*15/);
  assert.equal(h.run("chatMessage({message_id:'old',role:'assistant',outcome:'legacy',text:'old'}).children.length"),3);
  assert.equal(h.run("chatMessage({message_id:'large',role:'assistant',outcome:'legacy',too_large_for_page:true,size_bytes:100}).children.length"),2);
});

test('Compact sidebar creates personal and empty Workspace directly, renders all nested lists, archives by ID', async()=>{
  let personal=null, workspaces=[], pendingId=null;
  const personalId='ws_'+'1'.repeat(32);
  const base='/ultra/chat/sidebar';
  const routes=offlineRoutes({
    '/ui/ultra-chat/capability':()=>({...cap(),turn_test:{available:true,mode:'TEST_OFFLINE',compact_sidebar:true,
      chat_model_preferences:true,personal_workspace_id:personal&&personalId,
      models:[{model_id:'gigachat_2_pro',display_name:'TEST Pro'}]}}),
    [base]:()=>({state:'ok',workspaces:[...(personal?[personal]:[]),...workspaces],personal_workspace_id:personal&&personalId}),
    [base+'/personal']:opts=>{
      const body=JSON.parse(opts.body);
      assert.deepEqual(Object.keys(body),['chat_id']);
      const c=chatItem(body.chat_id,'Новый чат');
      personal={...ws(personalId,'Личные чаты'),personal:true,chats:[c],hidden_chats:[]};
      install(personal);return {wa_workspace_id:personalId,chat:c};
    },
    [base+'/workspace']:opts=>{
      const body=JSON.parse(opts.body);
      const w={...ws(body.workspace_id,'Новый Workspace','missing_history'),folder:null,chats:[],hidden_chats:[]};
      workspaces.push(w);install(w);return {wa_workspace_id:w.wa_workspace_id};
    },
    [base+'/chat']:opts=>{
      const body=JSON.parse(opts.body), w=workspaces.find(w=>w.wa_workspace_id===body.workspace_id);
      const c=chatItem(body.chat_id,'Новый чат'); pendingId=body.chat_id;w.chats.push(c);w.history='ok';install(w);
      return {wa_workspace_id:w.wa_workspace_id,chat:c};
    },
    [base+'/archive']:opts=>{
      const body=JSON.parse(opts.body), w=[personal,...workspaces].find(w=>w.wa_workspace_id===body.workspace_id);
      if(body.chat_id){w.hidden_chats.push(body.chat_id);w.chats=w.chats.filter(c=>c.chat_id!==body.chat_id)}
      else workspaces=workspaces.filter(x=>x!==w);
      return {archived:true};
    },
    [base+'/folder']:opts=>{
      const body=JSON.parse(opts.body);assert.equal(body.folder,null);
      const w=workspaces.find(w=>w.wa_workspace_id===body.workspace_id);
      w.folder='TEST · folder';return {folder:w.folder};
    }
  });
  let h;
  function install(w){
    const a='/ultra/chat/workspaces/'+w.wa_workspace_id+'/chats';
    h.routes.set(a,()=>({state:'ok',chats:w.chats,excluded:{}}));
    for(const c of w.chats){
      const b=a+'/'+c.chat_id;
      h.routes.set(b+'/messages?limit=50',()=>page([], {wa_workspace_id:w.wa_workspace_id,chat_id:c.chat_id,chat:c}));
      h.routes.set(b+'/model',()=>({model_ref:'gigachat_2_pro',persisted:true}));
      h.routes.set(b+'/turns/latest',()=>({turn:null,text:null}));
    }
  }
  h=harness({offline:true,routes});await settle();
  assert.equal(h.el('chatPersonalNew').hidden,false);
  await h.el('chatPersonalNew').onclick();await settle();
  assert.equal(h.run('chat.workspace'),personalId);
  assert.equal(h.run('chat.chat'),personal.chats[0].chat_id);
  assert.equal(h.el('chatInput').disabled,false);
  assert.equal(h.run('chatTurn.testModelLoaded'),true);
  assert.equal(h.chatCalls().filter(c=>c.method==='POST'&&c.url.endsWith('/turns')).length,0);
  assert.equal(h.el('chatNameForm').hidden,true);
  await h.el('chatRegisterWorkspace').onclick();await settle();
  assert.equal(h.el('chatTestWorkspaceForm').hidden,true);
  assert.equal(h.el('chatWorkspaceList').children.length,1);
  assert.equal(h.el('chatPersonalList').children.length,1,'personal chat remains visible when another workspace selected');
  let group=h.el('chatWorkspaceList').children[0];
  assert.equal(group.children[0].children.length,4);
  assert.match(group.children[1].textContent,/Папка не выбрана/);
  await group.children[1].children[0].onclick();await settle();
  group=h.el('chatWorkspaceList').children[0];
  assert.match(group.children[1].textContent,/TEST · folder/);
  await group.children[0].children[3].onclick();await settle();
  assert.equal(h.run('chat.chat'),pendingId);
  assert.equal(h.el('chatNameForm').hidden,true);
  assert.equal(h.el('chatList').children.length,1);
  const collapsedGroup=h.el('chatWorkspaceList').children[0];
  const footer=collapsedGroup.children.at(-1),nested=collapsedGroup.children.at(-2);
  const activeId=h.run('chat.chat'),activeEpoch=h.run('chat.epoch'),beforeCalls=h.calls.length;
  footer.onclick();
  assert.equal(footer.getAttribute('aria-expanded'),'false');
  assert.equal(nested.hidden,true);assert.equal(h.run('chat.chat'),activeId);
  assert.equal(h.run('chat.epoch'),activeEpoch);assert.equal(h.calls.length,beforeCalls);
  assert.equal(h.el('chatPersonalList').hidden,false);
  assert.equal(h.el('chatWorkspaceList').hidden,false);
  // Creating in a collapsed Workspace reopens that card automatically.
  await collapsedGroup.children[0].children[3].onclick();await settle();
  assert.equal(h.el('chatWorkspaceList').children[0].children.at(-1).getAttribute('aria-expanded'),'true');
  assert.equal(h.el('chatList').children.length,2);
  // Keep the old scenario's single visible row for its subsequent archive checks.
  await h.el('chatList').children[0].children[2].onclick();await settle();
  assert.equal(h.el('chatList').children.length,1);
  assert.equal(h.el('chatList').children[0].children.length,4);
  const expanded=h.el('chatList').children[0].children[3];
  assert.equal(expanded.getAttribute('aria-expanded'),'false');
  expanded.onclick();await settle();
  assert.equal(h.el('chatList').children[0].children[3].getAttribute('aria-expanded'),'true');
  h.el('chatList').children[0].children[3].onclick();await settle();
  assert.equal(h.el('chatPersonalList').children.length,1);
  await h.el('chatList').children[0].children[2].onclick();await settle();
  assert.equal(h.el('chatList').children.length,0);
  group=h.el('chatWorkspaceList').children[0];
  await group.children[0].children[2].onclick();await settle();
  assert.equal(h.el('chatWorkspaceList').children.length,0);
  assert.equal(h.el('chatPersonalList').children.length,2,'active personal list and editor dock');
});

test('Compact sections independently collapse and persist; inline rename Enter/Escape is scoped and never selects another chat',async()=>{
  const p='ws_personal',w='ws_project',a='chat_personal',b='chat_project';
  const personal={...ws(p,'Личные чаты'),personal:true,chats:[chatItem(a,'Личный')],hidden_chats:[]};
  const project={...ws(w,'Проект'),folder:null,chats:[chatItem(b,'Проектный')],hidden_chats:[]};
  const storage=new Map(),data=[personal,project],routes=offlineRoutes({
    '/ui/ultra-chat/capability':()=>({...cap(),turn_test:{available:true,mode:'TEST_OFFLINE',compact_sidebar:true,
      personal_workspace_id:p,models:[{model_id:'gigachat_2_pro',display_name:'TEST Pro'}]}}),
    '/ultra/chat/sidebar':()=>({state:'ok',workspaces:data,personal_workspace_id:p})
  });
  for(const entry of data){
    const id=entry.wa_workspace_id,c=entry.chats[0],base='/ultra/chat/workspaces/'+id;
    routes[base+'/chats']=()=>({state:'ok',chats:entry.chats,excluded:{}});
    routes[base+'/chats/'+c.chat_id+'/messages?limit=50']=()=>page([], {wa_workspace_id:id,chat_id:c.chat_id,chat:c});
    routes[base+'/chats/'+c.chat_id+'/turns/latest']=()=>({turn:null,text:null});
    routes[base+'/chats/'+c.chat_id+'/title']=opts=>{
      const body=JSON.parse(opts.body);assert.equal(body.expected_title,c.title);c.title=body.title;return {wa_workspace_id:id,chat:c}
    };
    routes[base+'/title']=opts=>{
      const body=JSON.parse(opts.body);assert.equal(body.expected_title,entry.display_name);entry.display_name=body.title;
      return {wa_workspace_id:id,display_name:body.title}
    };
  }
  const h=harness({offline:true,routes,storage});await settle();
  const input=()=>h.context.document.getElementById('compactInlineName');
  const key=(k)=>({key:k,preventDefault(){},stopPropagation(){}});
  const posts=()=>h.chatCalls().filter(c=>c.method==='POST');
  const active=h.run('chat.chat'),epoch=h.run('chat.epoch'),history=h.el('chatHistory').textContent;
  const group=()=>h.el('chatWorkspaceList').children[0];
  const projectRow=()=>group().children[2].children[0];
  const before=h.calls.length;
  const card=group(),cardToggle=card.children.at(-1),cardRows=card.children.at(-2);
  assert.equal(cardToggle.getAttribute('aria-expanded'),'true');
  cardToggle.onclick();assert.equal(cardRows.hidden,true);
  assert.equal(h.el('chatPersonalList').hidden,false);
  assert.equal(h.calls.length,before);
  assert.equal(h.run('chat.epoch'),epoch);
  h.el('chatPersonalToggle').onclick();
  assert.equal(h.el('chatPersonalList').hidden,true);
  assert.equal(h.el('chatWorkspaceList').hidden,false);
  h.el('chatWorkspaceToggle').onclick();
  assert.equal(h.el('chatWorkspaceList').hidden,true);
  assert.equal(h.el('chatWorkspaceState').hidden,true);
  assert.equal(h.el('chatWorkspaceToggle').getAttribute('aria-expanded'),'false');
  assert.equal(h.run('chat.chat'),active);assert.equal(h.run('chat.epoch'),epoch);
  assert.equal(h.el('chatHistory').textContent,history);
  assert.equal(h.calls.length,before,'collapse never requests network');
  const again=harness({offline:true,routes,storage});await settle();
  assert.equal(again.el('chatPersonalList').hidden,true);assert.equal(again.el('chatWorkspaceList').hidden,true);
  assert.equal(again.el('chatWorkspaceList').children[0].children.at(-1).getAttribute('aria-expanded'),'false');
  assert.equal(again.el('chatWorkspaceList').children[0].children.at(-2).hidden,true);
  h.el('chatPersonalToggle').onclick();h.el('chatWorkspaceToggle').onclick();
  assert.equal(cardRows.hidden,true,'section disclosure does not expand its cards');
  cardToggle.onclick();assert.equal(cardRows.hidden,false);
  assert.equal(h.el('chatPersonalNew').textContent,'+ Новый чат');assert.equal(h.el('chatRegisterWorkspace').textContent,'+');
  // Rename an inactive Workspace without changing active chat.
  await group().children[0].children[1].onclick();
  assert.equal(input().value,'Проект');assert.equal(h.el('chatWorkspaceNameForm').hidden,true);
  input().value='Новый проект';input().oninput();await input().onkeydown(key('Enter'));
  assert.equal(project.display_name,'Новый проект');assert.equal(input(),null);assert.equal(h.run('chat.chat'),active);
  // Nested inactive chat uses the same mechanism; Escape writes nothing.
  await projectRow().children[1].onclick();
  input().value='Не сохранять';input().oninput();input().onkeydown(key('Escape'));
  assert.equal(project.chats[0].title,'Проектный');assert.equal(posts().length,1);
  await projectRow().children[1].onclick();
  input().value='Проект 42';input().oninput();await input().onkeydown(key('Enter'));
  assert.equal(project.chats[0].title,'Проект 42');assert.equal(h.run('chat.chat'),active);
  // Active personal title commits without changing message selection or showing old form.
  await h.el('chatList').children[0].children[1].onclick();
  assert.equal(input().value,'Личный');assert.equal(h.el('chatNameForm').hidden,true);
  input().value='  ';input().oninput();await input().onkeydown(key('Enter'));
  assert.equal(posts().length,2);assert.match(h.el('chatError').textContent,/Введите название/);
  input().value='Личный 1';input().oninput();await input().onkeydown(key('Enter'));
  assert.equal(h.el('chatTitle').textContent,'Личный 1');
  assert.equal(h.run('chat.chat'),active);assert.equal(h.run('chat.epoch'),epoch);
  assert.equal(posts().length,3);assert.equal(input(),null);
  const endpoint='/ultra/chat/workspaces/'+w+'/chats/'+b+'/title';
  const normal=h.routes.get(endpoint);
  await projectRow().children[1].onclick();
  input().value='Мой вариант';input().oninput();
  project.chats[0].title='Другое окно';
  h.routes.set(endpoint,()=>refused(409,'title_changed'));
  await input().onkeydown(key('Enter'));
  assert.equal(posts().length,4);assert.equal(project.chats[0].title,'Другое окно');
  assert.equal(input().value,'Мой вариант');
  assert.match(h.el('chatError').textContent,/Другое окно/);
  h.routes.set(endpoint,normal);
  await input().onkeydown(key('Enter'));
  assert.equal(posts().length,5);assert.equal(project.chats[0].title,'Мой вариант');
  assert.equal(input(),null);assert.equal(h.run('chat.chat'),active);assert.equal(h.run('chat.epoch'),epoch);
});


test('Agent READ mode is explicit, scoped, frozen in retry and renders tool results as text',async()=>{
  const storage=new Map();let body;
  const routes=ordinaryRoutes(true,{
    [S5_TURN]:opts=>{body=JSON.parse(opts.body);return {...offlineTurn(body,'SUCCEEDED'),
      mode:'ORDINARY',execution_mode:'AGENT_READ_OFFLINE',tools:[{name:'read_file',status:'RESULT',
        result:{content:'<script>untrusted file</script>'}}]}}
  });
  const h=harness({routes,storage});await settle();
  assert.equal(h.el('chatAgentMode').getAttribute('aria-pressed'),'false');
  assert.equal(h.el('chatAgentTools').hidden,true);
  h.el('chatAgentMode').onclick();
  assert.equal(h.el('chatAgentMode').getAttribute('aria-pressed'),'true');
  assert.equal(h.calls.filter(c=>c.method==='POST').length,0,'mode alone issues no grant/request');
  h.el('chatInput').value='Read approved file';await h.el('chatSend').onclick();await settle();
  assert.equal(body.agent_mode,'READ');
  assert.deepEqual(Object.keys(body).sort(),['agent_mode','idempotency_key','model_ref','text']);
  assert.match(h.el('chatTurnStatus').textContent,/Агент: ответ сохранён/);
  assert.equal(h.el('chatAgentTools').hidden,false);
  assert.match(h.el('chatAgentTools').textContent,/<script>untrusted file<\/script>/);
  assert.equal(h.el('chatAgentTools').children.length,0,'file content never becomes markup');
  const reopened=harness({routes,storage});await settle();
  assert.equal(reopened.el('chatAgentMode').getAttribute('aria-pressed'),'true');
  reopened.run("chat.chat='chat_b';renderTurnComposer()");
  assert.equal(reopened.el('chatAgentMode').getAttribute('aria-pressed'),'false');
  assert.equal(reopened.el('chatAgentTools').hidden,true);
  assert.equal(reopened.el('chatAgentTools').textContent,'');
});

test('Agent rejection shows explicit denial and does not grant permissions',async()=>{
  const h=harness({routes:ordinaryRoutes(true,{[S5_TURN]:()=>refused(403,'agent_permission_required')})});
  await settle();h.el('chatAgentMode').onclick();h.el('chatInput').value='read';
  await h.el('chatSend').onclick();await settle();
  assert.match(h.el('chatTurnStatus').textContent,/нет разрешения на READ/);
  assert.equal(h.run('turnPending()'),null);
});

test('Ordinary paints a single provisional bubble before POST, reconciles by RAW id and keeps a newer draft',async()=>{
  for(const local of [false,true]){
    let release,request;
    const h=harness({routes:ordinaryRoutes(true,{[S5_TURN]:opts=>new Promise(resolve=>{
      request=JSON.parse(opts.body);release=resolve;
    })})});await settle();
    if(local)h.run("chatTurn.colibri=true;chatTurn.model='tgt_example';chatTurn.models=[{model_id:'tgt_example',display_name:'Local',is_local:true,availability:'AVAILABLE'}];renderTurnComposer()");
    const field=h.el('chatInput'),hist=h.el('chatHistory');
    field.value='unique <probe>';field.oninput();
    const enter=()=>field.onkeydown({key:'Enter',preventDefault(){}});
    const flight=enter();enter();
    assert.match(hist.textContent,/unique <probe>/);
    assert.match(hist.textContent,/Отправляется/);
    await settle();assert.ok(release);
    assert.equal(h.calls.filter(c=>c.method==='POST'&&c.url===S5_TURN).length,1);
    const user=msg(91,'user','unique <probe>','request');
    const active={...offlineTurn(request,'ATTEMPTING'),mode:'ORDINARY',user_message_id:user.message_id,
      execution_mode:local?'COLIBRI_STANDARD':'CLOUDRU_REAL',partial_answer:'Начало 🌱',reasoning:'private'};
    h.run('showTurn('+JSON.stringify(active)+',true)');
    assert.equal(h.el('chatColibriPartial').textContent,'Начало 🌱');
    if(!local)assert.equal(h.el('chatColibriReasoning').textContent,'');
    assert.equal(field.readOnly,false);
    field.value='next draft';field.oninput();
    h.routes.set(MESSAGES_A,()=>page([user,msg(92,'assistant','Complete','completed')]));
    release({...active,state:'SUCCEEDED',answer:'Complete',partial_answer:null});await flight;
    assert.equal(hist.textContent.split('unique <probe>').length,2);
    assert.doesNotMatch(hist.textContent,/Отправляется/);
    assert.equal(field.value,'next draft');
    assert.equal(h.el('chatColibriPartial').hidden,true);
    assert.equal(h.el('chatColibriProgress').hidden,!local);
    assert.equal(h.el('chatColibriReasoning').textContent,local?'private':'');
  }
});
test('Ordinary preflight refusal restores original text, no ghost success or pending bubble',async()=>{
  const h=harness({routes:ordinaryRoutes(true,{[S5_TURN]:()=>({httpError:true,status:400,data:{error:{code:'invalid_turn_request'}}})})});
  await settle();
  h.el('chatInput').value='fix me';h.el('chatInput').oninput();
  const flight=h.el('chatSend').onclick();
  assert.match(h.el('chatHistory').textContent,/Отправляется/);
  await flight;
  assert.equal(h.el('chatInput').value,'fix me');assert.equal(h.el('chatInput').readOnly,false);
  assert.equal(h.run('turnPending()'),null);
  assert.doesNotMatch(h.el('chatHistory').textContent,/fix me|Отправляется/);
});
test('Cloud partial belongs only to its active Turn and never survives timeout or cancellation',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  const show=fields=>h.run('renderColibriProgress('+JSON.stringify({execution_mode:'CLOUDRU_REAL',state:'ATTEMPTING',partial_answer:'часть',reasoning:'private',...fields})+')');
  const box=h.el('chatScroll');box.scrollHeight=2000;box.clientHeight=450;box.scrollTop=510;
  show({});assert.equal(h.el('chatColibriPartial').textContent,'часть');assert.equal(box.scrollTop,510);
  assert.equal(h.el('chatColibriReasoning').textContent,'');
  for(const bad of [{state:'UNKNOWN'},{state:'SUCCEEDED'},{state:'FAILED'},{cancel_requested:true},{execution_mode:'REAL'}]){
    show(bad);assert.equal(h.el('chatColibriProgress').hidden,true);
  }
});
test('Hidden Cloud choice remains selected, distinguishes profile, removal, access and list membership',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  h.run("chatTurn.models=[{provider_id:'cloudru',model_id:'cloudru_1',display_name:'Chosen 4',availability:'AVAILABLE'}];chatTurn.executionMode='REAL';chatTurn.model='cloudru_1';apiSession.owner='personal';apiSession.directory={models:{cloudru_1:{chat:false,blueprints:true,overview:true,profile_id:'p',enabled:true}},profiles:{p:{api_profile:'personal',enabled:true,provider_id:'cloudru'}},providers:{cloudru:{display_name:'Cloud.ru'}}};renderTurnComposer()");
  const note=()=>h.el('chatComposerNote').textContent;
  assert.match(note(),/Chosen 4.*скрыт.*Cloud\.ru/);
  assert.equal(h.el('chatSend').disabled,false);
  h.run("renderModelOptions(false)");assert.doesNotMatch(h.el('chatModelMenu').textContent,/Chosen/);
  assert.ok(h.run("apiModelVisible(chatTurn.models[0],'blueprints')&&apiModelVisible(chatTurn.models[0],'overview')"));
  for(const code of ["chatTurn.available=false","chatTurn.accessUnconfirmed=true","apiSession.directory.profiles.p.enabled=false"]){
    h.run(code+";renderTurnComposer()");assert.doesNotMatch(note(),/по-прежнему/);
    h.run("chatTurn.available=true;chatTurn.accessUnconfirmed=false;apiSession.directory.profiles.p.enabled=true");
  }
  h.run("apiSession.owner='other';renderTurnComposer()");assert.doesNotMatch(note(),/по-прежнему/);
  h.run("apiSession.owner='personal';chatTurn.models[0].availability='NOT_APPROVED';renderTurnComposer()");
  assert.equal(h.el('chatSend').disabled,true);assert.doesNotMatch(note(),/по-прежнему/);
  h.run("chatTurn.models=[];renderTurnComposer()");assert.equal(h.el('chatSend').disabled,true);
  assert.equal(h.run('chatTurn.model'),'cloudru_1');
  assert.equal(h.calls.filter(c=>c.method==='POST').length,0);
});

test('Ordinary windows share an accepted key through F5, preserve two equal messages and ignore stale completion',async()=>{
  const storage=new Map(),orig=harness({routes:ordinaryRoutes(),storage});await settle();
  const scope=orig.run('turnScope()'),req={idempotency_key:'e'.repeat(32),model_ref:'gigachat_2_pro'};
  const a=msg(15,'user','repeat','interrupted'),b=msg(16,'user','repeat','interrupted');
  const current={...offlineTurn(req,'ATTEMPTING'),mode:'ORDINARY',execution_mode:'CLOUDRU_REAL',
    user_message_id:b.message_id,assistant_message_id:'resp',partial_answer:'only running'};
  const pending={key:req.idempotency_key,text:'repeat',model:req.model_ref};
  storage.set(scope,JSON.stringify(pending));storage.set(scope+'.draft','repeat');
  const routes=ordinaryRoutes(true,{[S5_TURN+'/by-key/'+pending.key]:()=>current,[MESSAGES_A]:()=>page([a,b])});
  orig.routes.set(S5_TURN+'/by-key/'+pending.key,()=>current);
  orig.routes.set(MESSAGES_A,()=>page([a,b]));
  orig.run("syncChatPending({key:turnScope(),newValue:localStorage.getItem(turnScope())})");
  await settle();
  assert.equal(orig.el('chatColibriPartial').textContent,'only running');
  assert.equal(orig.items().length,2);
  orig.el('chatInput').value='after';orig.el('chatInput').oninput();
  const other=harness({routes,storage});await settle();
  assert.equal(other.el('chatInput').value,'after');
  assert.equal(other.items().length,2);
  assert.match(other.items()[0].textContent,/Прервано/);
  assert.match(other.items()[1].textContent,/Выполняется/);
  assert.doesNotMatch(other.items()[1].textContent,/Прервано/);
  assert.equal(other.el('chatFirstVisible').textContent,'Первый текст на экране —');
  assert.equal(other.el('chatSend').disabled,true);
  const old={...current,state:'SUCCEEDED',idempotency_key:'d'.repeat(32),answer:'stale answer'};
  other.run('showTurn('+JSON.stringify(old)+')');
  assert.equal(other.run('turnPending().key'),pending.key);
  assert.doesNotMatch(other.el('chatHistory').textContent,/stale answer/);
  const unknown={...current,state:'UNKNOWN',partial_answer:null};
  other.run('showTurn('+JSON.stringify(unknown)+')');
  await other.el('chatSend').onclick();
  other.el('chatTurnNew').onclick();
  assert.equal(other.el('chatInput').value,'after');
  orig.run("syncChatPending({key:turnScope(),newValue:null})");
  await settle();
  assert.equal(orig.el('chatColibriProgress').hidden,true);
  for(const h of [orig,other])assert.equal(h.calls.filter(c=>c.method==='POST'&&c.url===S5_TURN).length,0);
});
test('Ordinary model denial removes only matching preview, access and provider changes never assert permission',async()=>{
  for(const code of ['cloudru_hold','ordinary_model_not_allowed','ultra_chat_write_token_invalid']){
    const h=harness({routes:ordinaryRoutes(true,{[S5_TURN]:()=>({httpError:true,status:403,data:{error:{code}}})})});await settle();
    const f=h.el('chatInput');f.value='please keep';f.oninput();
    await h.el('chatSend').onclick();
    assert.equal(f.value,'please keep');assert.equal(f.readOnly,false);
    assert.equal(h.run('turnPending()'),null);
    assert.doesNotMatch(h.el('chatHistory').textContent,/please keep/);
  }
});

// H82: the POST and the page GET have independent, deterministic completion points.
const previousPage = MESSAGES_A + '&before=msg_cursor';
const withCursor = (messages, cursor='msg_cursor') => page(messages, {
  page:{limit:50, returned:messages.length, has_more:true, next_before:cursor}
});
const echoIds = h => h.items().map(n=>n.getAttribute('data-message'));
const echoPosts = h => h.calls.filter(c=>c.method==='POST'&&c.url===S5_TURN).length;
const rejectedTurn = code => ({httpError:true,status:code==='turn_not_found'?404:400,data:{error:{code}}});

async function pendingPage({olderFirst=false, button=false, storage=new Map()}={}){
  const item=msg(10,'user','earlier','request'), user=msg(11,'user','outgoing','request');
  const answer=msg(12,'assistant','response','completed');
  let submit,body,more;
  const h=harness({storage,routes:ordinaryRoutes(true,{
    [MESSAGES_A]:()=>withCursor([item]),
    [previousPage]:()=>new Promise(resolve=>{more=resolve}),
    [S5_TURN]:opts=>new Promise(resolve=>{body=JSON.parse(opts.body);submit=resolve})
  })});
  await settle();
  const field=h.el('chatInput'), box=h.el('chatScroll');
  Object.defineProperty(box,'scrollHeight',{get:()=>h.items().length*100});
  box.clientHeight=80;
  const older=()=>h.el('chatOlder').onclick();
  const start=olderFirst?older():null;
  if(olderFirst){await settle();assert.ok(more)}
  field.value=user.text;field.oninput();
  const enter=()=>field.onkeydown({key:'Enter',preventDefault(){}});
  const flight=button?h.el('chatSend').onclick():enter();
  if(!button)enter();
  assert.match(h.el('chatHistory').textContent,/outgoing.*Отправляется|Отправляется.*outgoing/);
  const loaded=olderFirst?start:older();
  await settle();
  assert.ok(more&&submit);
  const turn=(state,extra={})=>({...offlineTurn(body,state),mode:'ORDINARY',execution_mode:'CLOUDRU_REAL',
    user_message_id:user.message_id,assistant_message_id:answer.message_id,...extra});
  const lookup=S5_TURN+'/by-key/'+body.idempotency_key;
  h.routes.set(lookup,()=>rejectedTurn('turn_not_found'));
  const complete=async()=>{
    h.routes.set(MESSAGES_A,()=>page([item,user,answer]));
    submit(turn('SUCCEEDED',{answer:answer.text}));await flight;
  };
  return {h,storage,field,box,body,flight,submit,more,loaded,turn,complete,lookup,item,user,answer};
}
for(const olderFirst of [true,false]){
  test('H82 '+(olderFirst?'A1 page before Enter':'A2 Enter before page')+' keeps exactly one pending message and reading position until RAW',async()=>{
    const {h,field,box,body,loaded,more,complete,item,user,answer}=await pendingPage({olderFirst});
    const old=msg(9,'user','same page','request'),tmp='pending-'+body.idempotency_key;
    assert.deepEqual(echoIds(h),[item.message_id,tmp]);
    box.scrollTop=13;
    more(page([old]));await loaded;
    const state={echo:h.items().some(n=>n.textContent.includes(user.text)),status:h.el('chatHistory').textContent.includes('Отправляется…'),
      draft:field.value===''&&h.run('turnPending().text')===user.text,readOnly:field.readOnly,posts:echoPosts(h),ids:echoIds(h),scrollTop:box.scrollTop,
      durable:h.run('chat.messages.length'),accepted:!!h.run('turnPending().accepted')};
    await complete();
    const final=echoIds(h);
    assert.deepEqual(final,[item.message_id,user.message_id,answer.message_id]);
    assert.equal(echoPosts(h),1);
    assert.equal(h.run('turnPending()'),null);
    assert.doesNotMatch(h.el('chatHistory').textContent,/Отправляется/);
    console.log(olderFirst?'A1':'A2',JSON.stringify({...state,ids:state.ids.map(x=>x===tmp?'pending':x),finalCopies:final.filter(x=>x===user.message_id).length}));
    assert.deepEqual(state,{echo:true,status:true,draft:true,readOnly:false,posts:1,ids:[old.message_id,item.message_id,tmp],
      scrollTop:113,durable:2,accepted:false});
  });
}

test('H82 button, several pages with equal text and a refresh before admission never persist a preview',async()=>{
  const {h,more,loaded,user,body,item,field,complete}=await pendingPage({button:true});
  const first=msg(8,'user',user.text,'interrupted'),second=msg(7,'user',user.text,'request');
  const tmp='pending-'+body.idempotency_key;
  const old=h.items().at(-1);
  more(withCursor([first],'next'));await loaded;
  h.routes.set(MESSAGES_A+'&before=next',()=>page([second]));
  await h.el('chatOlder').onclick();
  assert.deepEqual(echoIds(h),[second.message_id,first.message_id,item.message_id,tmp]);
  assert.ok(h.items().at(-1)===old,'preserve the same echo element');
  assert.equal(h.run('chat.messages.length'),3);
  assert.equal(h.el('chatOlder').hidden,true);
  await h.el('chatRefresh').onclick();
  assert.deepEqual(echoIds(h),[item.message_id,tmp]);
  assert.match(h.items().at(-1).textContent,/Отправляется/);
  assert.equal(field.readOnly,false);
  await complete();assert.equal(echoPosts(h),1);
});

test('H82 a fresh history can precede POST receipt and include the actual RAW plus an identical older message',async()=>{
  const {h,more,loaded,lookup,turn,user,field,complete}=await pendingPage();
  const other=msg(90,'user',user.text,'interrupted');
  const actual={...user,outcome:'interrupted'};
  h.routes.set(MESSAGES_A,()=>withCursor([other,actual],'older'));
  h.routes.set(lookup,()=>turn('ATTEMPTING',{partial_answer:'stream'}));
  await h.run('loadChatHistory(false)');
  more(page([msg(1,'user','late','request')]));await loaded;
  assert.deepEqual(echoIds(h),[other.message_id,user.message_id]);
  assert.match(h.items()[0].textContent,/Прервано/);
  assert.doesNotMatch(h.items()[1].textContent,/Прервано/);
  await h.el('chatTurnCheck').onclick();
  field.value='next draft';field.oninput();
  h.routes.set(MESSAGES_A+'&before=older',()=>page([msg(2,'user',user.text,'request')]));
  await h.el('chatOlder').onclick();
  assert.equal(h.items().length,3);
  assert.equal(echoIds(h).filter(id=>id===user.message_id).length,1);
  assert.equal(h.el('chatColibriPartial').textContent,'stream');
  await complete();assert.equal(field.value,'next draft');assert.equal(echoPosts(h),1);
});

test('H82 ACCEPTING exposes identity without clearing the draft or duplicating the RAW even across pagination',async()=>{
  const {h,more,loaded,lookup,turn,user,field,complete}=await pendingPage();
  const actual={...user,outcome:'request'};
  h.routes.set(MESSAGES_A,()=>withCursor([actual]));
  h.routes.set(lookup,()=>turn('ACCEPTING'));
  await h.el('chatTurnCheck').onclick();
  more(page([]));await loaded;
  h.run('showTurn('+JSON.stringify(turn('ACCEPTING'))+',true)');
  assert.deepEqual(echoIds(h),[user.message_id]);
  assert.equal(field.readOnly,false);assert.equal(field.value,'');assert.equal(h.run('turnPending().text'),user.text);
  assert.equal(!!h.run('turnPending().accepted'),false);
  await complete();assert.equal(field.value,'');
});

test('H82 equal text from a different Turn never replaces our pending key, even after refresh',async()=>{
  const {h,more,loaded,user,body,lookup,complete}=await pendingPage();
  const other=msg(35,'user',user.text,'request');
  h.routes.set(MESSAGES_A,()=>withCursor([other]));
  h.routes.set(lookup,()=>rejectedTurn('turn_not_found'));
  await h.run('loadChatHistory(false)');more(page([]));await loaded;
  assert.deepEqual(echoIds(h),[other.message_id,'pending-'+body.idempotency_key]);
  assert.match(h.items()[1].textContent,/Отправляется/);
  assert.equal(h.run('chat.messages.length'),1);
  await complete();
});

test('H82 a terminal POST outruns a delayed page and a stale read of the same key',async()=>{
  const {h,more,loaded,lookup,user,answer,turn,complete,item}=await pendingPage();
  let resolve;
  h.routes.set(lookup,()=>new Promise(r=>{resolve=r}));
  const status=h.el('chatTurnCheck').onclick();await settle();
  assert.ok(resolve);await complete();
  more(page([msg(3,'user','old','request')]));resolve(turn('ATTEMPTING',{partial_answer:'late'}));
  await Promise.all([loaded,status]);
  assert.deepEqual(echoIds(h),[item.message_id,user.message_id,answer.message_id]);
  assert.equal(h.el('chatColibriProgress').hidden,true);
  assert.equal(h.run('turnPending()'),null);
  assert.equal(echoPosts(h),1);
});

test('H82 page in flight across chat and Workspace switches cannot leak, return recovers the original key',async()=>{
  const {h,more,loaded,body,user,complete}=await pendingPage();
  const wsB='/ultra/chat/workspaces/ws_b/chats',base=wsB+'/chat_a';
  h.routes.set(wsB,()=>({wa_workspace_id:'ws_b',state:'ok',chats:[chatItem('chat_a','Other')]}));
  h.routes.set(base+'/messages?limit=50',()=>page([msg(4,'user','foreign','request')],{wa_workspace_id:'ws_b'}));
  h.routes.set(base+'/model',()=>({model_ref:'gigachat_2_pro',persisted:true}));
  h.routes.set(base+'/turns/latest',()=>({turn:null}));
  await h.run("selectChat('chat_empty')");
  assert.doesNotMatch(h.el('chatHistory').textContent,/outgoing/);
  await h.run("selectChatWorkspace('ws_b')");
  more(page([msg(5,'user','late','request')]));await loaded;
  assert.equal(h.run('turnPending()'),null);
  assert.match(h.el('chatHistory').textContent,/foreign/);
  assert.doesNotMatch(h.el('chatHistory').textContent,/outgoing|late/);
  await h.run("selectChatWorkspace('ws_a')");
  assert.equal(h.run('turnPending().key'),body.idempotency_key);
  assert.match(h.el('chatHistory').textContent,/Отправляется/);
  await complete();
  assert.equal(echoIds(h).filter(id=>id===user.message_id).length,1);
  assert.equal(echoPosts(h),1);
});

test('H82 pre-admission refusal during pagination restores editing and a late page cannot restore a ghost',async()=>{
  const {h,more,loaded,flight,submit,user,field}=await pendingPage();
  submit(rejectedTurn('invalid_turn_request'));await flight;
  more(page([msg(4,'user','previous','request')]));await loaded;
  assert.equal(field.value,user.text);assert.equal(field.readOnly,false);
  assert.equal(h.run('turnPending()'),null);
  assert.doesNotMatch(h.el('chatHistory').textContent,/outgoing|Отправляется/);
  assert.equal(h.el('chatSend').disabled,false);assert.equal(echoPosts(h),1);
});

test('H82 F5 / second window before acceptance, paging, UNKNOWN and dismissal never automatically POST',async()=>{
  const {h,storage,more,loaded,flight,submit,lookup,body,turn,item,user}=await pendingPage();
  const other=harness({storage,routes:ordinaryRoutes(true,{
    [MESSAGES_A]:()=>withCursor([item]),
    [previousPage]:()=>page([msg(3,'user','previous','request')]),
    [lookup]:()=>rejectedTurn('turn_not_found')
  })});await settle();
  await other.el('chatOlder').onclick();
  assert.equal(echoIds(other).at(-1),'pending-'+body.idempotency_key);
  assert.match(other.el('chatHistory').textContent,/Отправляется/);
  const unknown=turn('UNKNOWN');
  h.routes.set(MESSAGES_A,()=>page([user]));
  submit(unknown);await flight;more(page([]));await loaded;
  other.routes.set(lookup,()=>unknown);other.routes.set(MESSAGES_A,()=>page([user]));
  other.run('syncChatPending({key:turnScope(),newValue:localStorage.getItem(turnScope())})');await settle();
  assert.deepEqual(echoIds(other),[user.message_id]);
  assert.match(other.el('chatTurnStatus').textContent,/неизвестен/);
  other.el('chatInput').value='fresh';other.el('chatInput').oninput();other.el('chatTurnNew').onclick();
  h.run('syncChatPending({key:turnScope(),newValue:null})');await settle();
  assert.equal(other.el('chatInput').value,'fresh');
  assert.equal(echoPosts(other),0);assert.equal(echoPosts(h),1);
});

test('H82 cancellation with late history and POST retains one RAW and all of the new draft',async()=>{
  const {h,more,loaded,lookup,turn,submit,flight,field,user}=await pendingPage();
  const cancel=turn('CANCELLED',{cancel_requested:true});
  h.routes.set(lookup,()=>turn('ATTEMPTING'));
  h.routes.set(S5_TURN+'/turn_fixture/cancel',()=>cancel);
  h.routes.set(MESSAGES_A,()=>page([{...user,outcome:'cancelled'}]));
  await h.el('chatTurnCancel').onclick();
  field.value='after cancel';field.oninput();
  more(page([]));submit(turn('ATTEMPTING',{partial_answer:'late'}));await Promise.all([loaded,flight]);
  assert.deepEqual(echoIds(h),[user.message_id]);
  assert.equal(field.value,'after cancel');assert.equal(h.run('turnPending()'),null);
  assert.equal(h.el('chatColibriProgress').hidden,true);assert.equal(echoPosts(h),1);
  assert.equal(h.calls.filter(c=>c.method==='POST'&&c.url.endsWith('/cancel')).length,1);
});

test('H82 paging requested during terminal refresh uses the new cursor and never discards the receipt',async()=>{
  const {h,more,loaded,user,answer,turn,submit,flight,item}=await pendingPage();
  let resolve;
  more(withCursor([msg(9,'user','row','request')],'old'));await loaded;
  h.routes.set(MESSAGES_A,()=>new Promise(r=>{resolve=r}));
  h.routes.set(MESSAGES_A+'&before=old',()=>page([msg(7,'user','obsolete','request')]));
  h.routes.set(MESSAGES_A+'&before=fresh',()=>page([item]));
  submit(turn('SUCCEEDED',{answer:answer.text}));await settle();
  assert.ok(resolve);
  const pageClick=h.el('chatOlder').onclick();await settle();
  resolve(withCursor([user,answer],'fresh'));await Promise.all([pageClick,flight]);
  assert.deepEqual(echoIds(h),[item.message_id,user.message_id,answer.message_id]);
  assert.equal(h.run('chat.messages.length'),3);
  assert.doesNotMatch(h.el('chatHistory').textContent,/Отправляется|Принято|obsolete/);
  assert.equal(echoPosts(h),1);
});

test('H82 late by-key while refreshing must not restore pending or stale data after a terminal revision',async()=>{
  const {h,more,loaded,lookup,turn,complete,item,user,answer}=await pendingPage();
  let release;
  h.routes.set(MESSAGES_A,()=>page([msg(98,'user','stale','request')]));
  h.routes.set(lookup,()=>new Promise(r=>{release=r}));
  const read=h.run('loadChatHistory(false)');await settle();
  assert.match(h.el('chatHistory').textContent,/Отправляется/);
  assert.ok(release);
  await complete();
  release(turn('ATTEMPTING',{partial_answer:'obsolete'}));more(page([]));await Promise.all([read,loaded]);
  assert.deepEqual(echoIds(h),[item.message_id,user.message_id,answer.message_id]);
  assert.equal(h.el('chatColibriProgress').hidden,true);
  assert.equal(h.run('turnPending()'),null);assert.equal(echoPosts(h),1);
});

test('H82 failed or foreign lookup cannot bind a candidate RAW to the pending key',async()=>{
  const {h,more,loaded,lookup,body,turn,complete,item,user,field}=await pendingPage();
  h.routes.set(MESSAGES_A,()=>page([user]));
  for(const reply of [turn('ATTEMPTING',{idempotency_key:'foreign'}),rejectedTurn('access_denied')]){
    h.routes.set(lookup,()=>reply);
    await h.run('loadChatHistory(false)');
    assert.deepEqual(echoIds(h),[item.message_id,'pending-'+body.idempotency_key]);
    assert.equal(field.readOnly,false);
    assert.ok(h.el('chatError').textContent);
  }
  more(page([]));await loaded;await complete();assert.equal(echoPosts(h),1);
});

test('H82 accepted state keeps equal older messages and the reader when the final page overlaps',async()=>{
  const {h,box,more,loaded,turn,user,item,answer,submit,flight}=await pendingPage();
  const pre=msg(8,'user',user.text,'interrupted');
  more({...withCursor([pre],'previous'),total_messages:3});await loaded;
  box.scrollTop=14;
  h.run('showTurn('+JSON.stringify(turn('ATTEMPTING',{partial_answer:'stream'}))+',true)');
  h.routes.set(MESSAGES_A,()=>({...withCursor([item,user,answer],item.message_id),total_messages:5}));
  submit(turn('SUCCEEDED',{answer:answer.text}));await flight;
  assert.deepEqual(echoIds(h),[pre.message_id,item.message_id,user.message_id,answer.message_id]);
  assert.equal(h.run('chat.page.next_before'),'previous');
  assert.equal(box.scrollTop,14);
  assert.equal(h.items().filter(n=>n.textContent.includes(user.text)).length,2);
  assert.equal(echoPosts(h),1);
});

test('H82 stale not-found cannot reinsert an already joined RAW after another window accepts the same key',async()=>{
  const {h,storage,more,loaded,user,body,lookup,complete}=await pendingPage();
  let resolve;
  h.routes.set(lookup,()=>new Promise(r=>{resolve=r}));
  const read=h.el('chatTurnCheck').onclick();await settle();
  const scope=h.run('turnScope()');
  storage.set(scope,JSON.stringify({...h.run('turnPending()'),accepted:true,userId:user.message_id}));
  h.routes.set(MESSAGES_A,()=>page([user]));
  await h.run('loadChatHistory(false)');
  resolve(rejectedTurn('turn_not_found'));more(page([]));await Promise.all([read,loaded]);
  assert.deepEqual(echoIds(h),[user.message_id]);
  assert.doesNotMatch(h.el('chatHistory').textContent,/Отправляется/);
  assert.equal(h.run('turnPending().key'),body.idempotency_key);
  await complete();assert.equal(echoPosts(h),1);
});

test('H82 a live status received after pagination corrects only the interrupted label of its own RAW',async()=>{
  const {h,more,loaded,user,turn,lookup,complete}=await pendingPage();
  const twin=msg(29,'user',user.text,'interrupted');
  h.routes.set(lookup,()=>turn('READY'));
  h.routes.set(MESSAGES_A,()=>page([twin,{...user,outcome:'interrupted'}]));
  await h.el('chatTurnCheck').onclick();more(page([]));await loaded;
  h.run('showTurn('+JSON.stringify(turn('ATTEMPTING',{partial_answer:'stream'}))+',true)');
  assert.deepEqual(echoIds(h),[twin.message_id,user.message_id]);
  assert.match(h.items()[0].textContent,/Прервано/);
  assert.match(h.items()[1].textContent,/Выполняется/);
  assert.doesNotMatch(h.items()[1].textContent,/Прервано/);
  await complete();
});

test('H82 a broken overlap or partial refresh must discard an unverifiable prefix',async()=>{
  for(const partial of [true,false]){
    const {h,more,loaded,turn,user,item,answer,submit,flight,box}=await pendingPage();
    more({...withCursor([msg(6,'user','removed','request'),msg(8,'user','anchor','request')]),total_messages:4});
    await loaded;box.scrollTop=13;
    const records=[msg(8,'user','anchor','request'),partial?item:msg(30,'user','different','request'),user,answer];
    h.routes.set(MESSAGES_A,()=>({...withCursor(records,'new'),history_state:partial?'partial':'complete',total_messages:6}));
    submit(turn('SUCCEEDED',{answer:answer.text}));await flight;
    assert.deepEqual(echoIds(h),records.map(r=>r.message_id));
    assert.equal(h.run('chat.page.next_before'),'new');
  }
});

// H83: a fresh document has no previous page to fall back on. Keep the POST unresolved in window A.
const lookupFailure=(status=503,code='turn_storage_unavailable')=>({httpError:true,status,data:{error:{code}}});
async function reopenPending(a,messages,replies){
  const calls=[];
  const h=harness({storage:a.storage,routes:ordinaryRoutes(true,{
    [MESSAGES_A]:()=>withCursor(messages),
    [a.lookup]:()=>{const r=replies[calls.length];calls.push(r);return r}
  })});
  await settle();
  assert.deepEqual(calls,replies);
  assert.equal(echoPosts(h)+echoPosts(a.h),1);
  return h;
}

for(const second of [404,503]){
  test('H83 '+(second===404?'A1':'A2')+' F5 retains the whole page and its cursor during 503 then '+second,async()=>{
    const a=await pendingPage(),key=a.body.idempotency_key;
    const history=Array.from({length:50},(_,i)=>msg(100+i,'user','old '+i,'request'));
    const h=await reopenPending(a,history,[lookupFailure(),second===404?rejectedTurn('turn_not_found'):lookupFailure()]);
    const scope=h.run('turnScope()'),input=h.el('chatInput');
    const rawIds=history.map(m=>m.message_id);
    const fact={oldVisible:echoIds(h).filter(id=>rawIds.includes(id)).length,
      older:!h.el('chatOlder').hidden&&!h.el('chatOlder').disabled,title:h.el('chatTitle').textContent,
      draft:input.value===''&&JSON.parse(a.storage.get(scope)).text===a.user.text&&!a.storage.get(scope+'.draft'),locked:input.readOnly,
      pending:h.run('turnPending().key')===key&&!h.run('turnPending().accepted'),posts:echoPosts(a.h)+echoPosts(h)};
    console.log('H83 before manual refresh',second,JSON.stringify(fact));
    assert.deepEqual(fact,{oldVisible:50,older:true,title:'Первый диалог',draft:true,locked:false,pending:true,posts:1});
    assert.deepEqual(echoIds(h),[...rawIds,'pending-'+key]);
    assert.ok(history.every((m,i)=>h.items()[i].textContent.includes(m.text)));
    assert.equal(h.run('chat.page.next_before'),'msg_cursor');
    assert.equal(h.el('chatError').textContent,'');
    assert.match(h.el('chatTurnCheckResult').textContent,second===404?/ещё не найден/:/проверить|недоступн/);
    const earlier=msg(99,'user','earlier page','request');
    h.routes.set(previousPage,()=>page([earlier]));
    await h.el('chatOlder').onclick();
    assert.deepEqual(echoIds(h),[earlier.message_id,...rawIds,'pending-'+key]);
    assert.match(h.items().at(-1).textContent,/Отправляется/);
    a.more(page([]));await a.loaded;await a.complete();
    h.routes.set(MESSAGES_A,()=>page([a.user,a.answer]));
    h.run('syncChatPending({key:turnScope(),newValue:null})');await settle();
    assert.deepEqual(echoIds(h),[a.user.message_id,a.answer.message_id]);
    assert.equal(echoPosts(h)+echoPosts(a.h),1);
  });
}

test('H83 RAW ahead of receipt: two unreadable lookups never duplicate, confirm or assign either twin',async()=>{
  const a=await pendingPage(),twin=msg(20,'user',a.user.text,'interrupted');
  const history=[twin,{...a.user,outcome:'interrupted'}],ids=history.map(m=>m.message_id);
  const h=await reopenPending(a,history,[lookupFailure(),lookupFailure()]);
  assert.deepEqual(echoIds(h),ids);
  assert.equal(h.run('chat.liveUser'),null);
  assert.equal(h.run('turnPending().userId'),undefined);
  assert.equal(h.el('chatInput').value,'');assert.equal(h.run('turnPending().text'),a.user.text);
  assert.equal(h.el('chatInput').readOnly,false);
  assert.ok(h.items().every(n=>n.textContent.includes('Прервано')));
  h.routes.set(a.lookup,()=>a.turn('ATTEMPTING',{partial_answer:'stream'}));
  await h.el('chatTurnCheck').onclick();
  assert.deepEqual(echoIds(h),ids);
  assert.equal(h.run('turnPending().userId'),a.user.message_id);
  assert.match(h.items()[0].textContent,/Прервано/);
  assert.match(h.items()[1].textContent,/Выполняется/);
  assert.equal(h.el('chatColibriPartial').textContent,'stream');
  h.el('chatInput').value='fresh';h.el('chatInput').oninput();
  a.more(page([]));await a.loaded;await a.complete();
  h.routes.set(MESSAGES_A,()=>page([...history,a.answer]));
  h.run('syncChatPending({key:turnScope(),newValue:null})');await settle();
  assert.deepEqual(echoIds(h),[...ids,a.answer.message_id]);
  assert.equal(h.el('chatInput').value,'fresh');
  assert.equal(echoPosts(h)+echoPosts(a.h),1);
});

test('H83 a different Turn with identical text is preserved while status recovers and after acceptance',async()=>{
  const a=await pendingPage(),twin=msg(90,'user',a.user.text,'request');
  const h=await reopenPending(a,[twin],[lookupFailure(),lookupFailure()]);
  assert.deepEqual(echoIds(h),[twin.message_id]);
  assert.equal(h.run('turnPending().userId'),undefined);
  assert.equal(h.run('chat.liveUser'),null);
  h.routes.set(a.lookup,()=>rejectedTurn('turn_not_found'));
  await h.el('chatTurnCheck').onclick();
  assert.deepEqual(echoIds(h),[twin.message_id,'pending-'+a.body.idempotency_key]);
  assert.equal(h.el('chatInput').readOnly,false);
  h.routes.set(a.lookup,()=>a.turn('ATTEMPTING'));
  h.routes.set(MESSAGES_A,()=>page([twin,a.user]));
  await h.el('chatTurnCheck').onclick();
  assert.deepEqual(echoIds(h),[twin.message_id,a.user.message_id]);
  assert.equal(h.run('turnPending().userId'),a.user.message_id);
  a.more(page([]));await a.loaded;await a.complete();
  assert.equal(echoPosts(h)+echoPosts(a.h),1);
});

test('H83 access, invalid lookup and genuine history failures cannot enter temporary recovery',async()=>{
  const a=await pendingPage(),{h,lookup,item,user,body}=a;
  const first=[item.message_id,'pending-'+body.idempotency_key];
  h.routes.set(MESSAGES_A,()=>page([user]));
  for(const reply of [lookupFailure(403,'turn_storage_unavailable'),lookupFailure(403,'turn_not_found'),
    lookupFailure(503,'access_denied'),a.turn('ATTEMPTING',{idempotency_key:'foreign'}),
    a.turn('ATTEMPTING',{mode:'TEST'}),a.turn('invalid'),a.turn('READY',{turn_id:''}),
    a.turn('READY',{references:{model_ref:'other'}}),a.turn('READY',{user_message_id:''})]){
    h.routes.set(lookup,()=>reply);
    await h.run('loadChatHistory(false)');
    assert.deepEqual(echoIds(h),first);
    if(reply.status===403)assert.match(h.el('chatError').textContent,/не разрешил/);
    else assert.ok(h.el('chatError').textContent);
    assert.equal(h.run('turnPending().accepted'),undefined);
  }
  let reads=0;
  h.routes.set(lookup,()=>{reads++;return lookupFailure()});
  for(const bad of [lookupFailure(),lookupFailure(403,'access_denied'),{...page([user]),messages:null},
    page([user],{chat_id:'foreign'}),page([user],{wa_workspace_id:'ws_b'}),page([user,user])]){
    h.routes.set(MESSAGES_A,()=>bad);
    await h.run('loadChatHistory(false)');
    assert.deepEqual(echoIds(h),first);
    assert.ok(h.el('chatError').textContent);
    assert.equal(reads,0);
  }
  a.more(page([]));await a.loaded;await a.complete();assert.equal(echoPosts(h),1);
});

test('H83 malformed status after temporary lookup cannot clear the draft or impersonate a receipt',async()=>{
  const a=await pendingPage(),h=await reopenPending(a,[a.item],[lookupFailure(),a.turn('READY',{user_message_id:null})]);
  for(const result of [a.turn('ATTEMPTING',{references:null}),a.turn('READY',{idempotency_key:'other'}),
    a.turn('READY',{references:{model_ref:'other'}}),a.turn('SUCCEEDED',{user_message_id:a.answer.message_id})]){
    assert.equal(h.run('turnPending()?.userId'),undefined);
    assert.equal(h.el('chatInput').readOnly,false);
    h.routes.set(a.lookup,()=>result);
    await h.el('chatTurnCheck').onclick();
    assert.equal(h.el('chatInput').value,'');assert.equal(h.run('turnPending().text'),a.user.text);
    assert.equal(h.run('turnPending()?.key'),a.body.idempotency_key);
    assert.equal(h.run('turnPending().accepted'),undefined);
    assert.match(h.el('chatTurnCheckResult').textContent,/Не удалось/);
  }
  a.more(page([]));await a.loaded;await a.complete();assert.equal(echoPosts(h)+echoPosts(a.h),1);
});

test('H83 late lookup failure cannot overwrite a newer page or escape a chat switch',async()=>{
  const a=await pendingPage(),{h,lookup,item,user}=a;
  let release;
  h.routes.set(lookup,()=>new Promise(r=>{release=r}));
  h.routes.set(MESSAGES_A,()=>page([user]));
  const stale=h.run('loadChatHistory(false)');await settle();
  assert.ok(release);
  h.routes.set(MESSAGES_A,()=>withCursor([item],'newer'));
  await h.run('loadChatHistory(false)');
  release(lookupFailure());await stale;
  assert.equal(h.run('chat.page.next_before'),'newer');
  assert.equal(echoIds(h)[0],item.message_id);
  assert.equal(h.el('chatTurnCheckResult').textContent,'');
  release=null;h.routes.set(MESSAGES_A,()=>page([user]));
  const old=h.run('loadChatHistory(false)');await settle();
  assert.ok(release);
  await h.run("selectChat('chat_empty')");
  const before=h.el('chatHistory').textContent,check=h.el('chatTurnCheckResult').textContent;
  release(lookupFailure());await old;
  assert.equal(h.el('chatHistory').textContent,before);
  assert.equal(h.el('chatTurnCheckResult').textContent,check);
  assert.doesNotMatch(before,/outgoing/);
  a.more(page([]));await a.loaded;await a.complete();assert.equal(echoPosts(h),1);
});

test('H83 receipt in shared storage outruns 503, retaining the new draft, one RAW and no stale error',async()=>{
  const a=await pendingPage(),{h,lookup,user,field}=a;
  let release;
  h.routes.set(lookup,()=>new Promise(r=>{release=r}));
  h.routes.set(MESSAGES_A,()=>page([user]));
  const load=h.run('loadChatHistory(false)');await settle();assert.ok(release);
  h.run('showTurn('+JSON.stringify(a.turn('ATTEMPTING',{partial_answer:'next'}))+',true)');
  field.value='not sent';field.oninput();
  release(lookupFailure());await load;
  assert.deepEqual(echoIds(h),[user.message_id]);
  assert.equal(h.el('chatTurnCheckResult').textContent,'');
  assert.equal(h.el('chatError').textContent,'');
  assert.equal(h.el('chatColibriPartial').textContent,'next');
  a.more(page([]));await a.loaded;await a.complete();
  assert.equal(field.value,'not sent');assert.equal(echoPosts(h),1);
});

test('H83 missed intermediate storage event: final removal clears only the consumed draft and stale status',async()=>{
  const a=await pendingPage(),h=await reopenPending(a,[a.item],[lookupFailure(),lookupFailure()]);
  a.more(page([]));await a.loaded;await a.complete();
  h.routes.set(MESSAGES_A,()=>page([a.item,a.user,a.answer]));
  h.run('syncChatPending({key:turnScope(),newValue:null})');await settle();
  assert.equal(h.el('chatInput').value,'');
  assert.equal(h.el('chatTurnCheckResult').textContent,'');
  assert.deepEqual(echoIds(h),[a.item.message_id,a.user.message_id,a.answer.message_id]);
  assert.equal(echoPosts(h)+echoPosts(a.h),1);
});

test('H83 late unavailable read during ACCEPTING cannot duplicate an already published user RAW',async()=>{
  const a=await pendingPage(),{h,lookup,user,field}=a;
  let release;
  h.routes.set(lookup,()=>new Promise(r=>{release=r}));
  h.routes.set(MESSAGES_A,()=>page([user]));
  const load=h.run('loadChatHistory(false)');await settle();assert.ok(release);
  h.run('showTurn('+JSON.stringify(a.turn('ACCEPTING'))+',true)');
  release(lookupFailure());await load;
  assert.deepEqual(echoIds(h),[user.message_id]);
  assert.equal(field.readOnly,false);
  assert.equal(field.value,'');assert.equal(h.run('turnPending().text'),user.text);
  assert.equal(h.run('turnPending().accepted'),undefined);
  assert.equal(h.el('chatError').textContent,'');
  a.more(page([]));await a.loaded;await a.complete();
  assert.equal(echoPosts(h),1);
});

test('H83 genuine history refusal on reopen survives a temporary status error',async()=>{
  const a=await pendingPage();
  const h=harness({storage:a.storage,routes:ordinaryRoutes(true,{
    [MESSAGES_A]:()=>lookupFailure(403,'access_denied'),[a.lookup]:()=>lookupFailure()
  })});await settle();
  assert.match(h.el('chatError').textContent,/не разрешил/);
  assert.deepEqual(echoIds(h),[]);
  assert.equal(h.el('chatOlder').hidden,true);
  assert.equal(h.el('chatInput').value,'');assert.equal(h.run('turnPending().text'),a.user.text);
  assert.equal(h.el('chatInput').readOnly,false);
  assert.equal(echoPosts(h),0);
  a.more(page([]));await a.loaded;await a.complete();assert.equal(echoPosts(a.h),1);
});

test('H83 a foreign by-key reply may not trigger a cancellation or a second POST',async()=>{
  const a=await pendingPage(),{h,lookup}=a;
  h.routes.set(lookup,()=>a.turn('ATTEMPTING',{turn_id:'somebody_else',idempotency_key:'foreign'}));
  await h.run('cancelTurn()');
  assert.equal(h.calls.filter(c=>c.method==='POST'&&c.url.endsWith('/cancel')).length,0);
  assert.equal(h.run('turnPending().key'),a.body.idempotency_key);
  assert.equal(h.el('chatInput').value,'');assert.equal(h.run('turnPending().text'),a.user.text);
  a.more(page([]));await a.loaded;await a.complete();assert.equal(echoPosts(h),1);
});

test('H83 UNKNOWN recovered by a read after temporary failure never causes a new submit',async()=>{
  const a=await pendingPage(),h=await reopenPending(a,[a.item],[lookupFailure(),lookupFailure()]);
  const result=a.turn('UNKNOWN');
  h.routes.set(a.lookup,()=>result);
  h.routes.set(MESSAGES_A,()=>page([a.item,a.user]));
  await h.el('chatTurnCheck').onclick();
  await h.el('chatTurnCheck').onclick();
  assert.match(h.el('chatTurnStatus').textContent,/неизвестен/);
  assert.deepEqual(echoIds(h),[a.item.message_id,a.user.message_id]);
  assert.equal(h.run('turnPending().key'),a.body.idempotency_key);
  assert.equal(h.el('chatSend').disabled,true);
  a.h.routes.set(MESSAGES_A,()=>page([a.item,a.user]));
  a.more(page([]));await a.loaded;a.submit(result);await a.flight;
  assert.equal(echoPosts(h)+echoPosts(a.h),1);
});

test('H83 a returned user ID cannot designate the assistant or a different user payload in the snapshot',async()=>{
  const a=await pendingPage(),{h,item,user,body,lookup}=a;
  h.routes.set(lookup,()=>a.turn('ATTEMPTING'));
  for(const candidate of [{...user,role:'assistant'},{...user,text:'someone else'}]){
    h.routes.set(MESSAGES_A,()=>page([msg(61,'user','unrelated','request'),candidate]));
    await h.run('loadChatHistory(false)');
    assert.deepEqual(echoIds(h),[item.message_id,'pending-'+body.idempotency_key]);
    assert.ok(h.el('chatError').textContent);
    assert.equal(h.run('turnPending().userId'),undefined);
  }
  a.more(page([]));await a.loaded;await a.complete();assert.equal(echoPosts(h),1);
});

test('H83 ambiguous oversized RAW and a timed-out lookup keep the real page, pending key and separate immutable pending text',async()=>{
  const a=await pendingPage(),{h,user,lookup}=a;
  h.routes.set(lookup,()=>{throw Object.assign(Error('aborted'),{name:'AbortError'})});
  h.routes.set(MESSAGES_A,()=>withCursor([{...user,text:null,too_large_for_page:true,size_bytes:900000}]));
  await h.run('loadChatHistory(false)');
  assert.deepEqual(echoIds(h),[user.message_id]);
  assert.equal(h.el('chatOlder').hidden,false);
  assert.equal(h.el('chatError').textContent,'');
  assert.match(h.el('chatTurnCheckResult').textContent,/временно недоступно/);
  assert.equal(h.run('turnPending().userId'),undefined);
  assert.equal(h.el('chatInput').readOnly,false);
  a.more(page([]));await a.loaded;await a.complete();assert.equal(echoPosts(h),1);
});

// H84: a rejected fetch has no HTTP response. Hold A's POST until B has measured all three views.
const history84=()=>Array.from({length:50},(_,i)=>msg(100+i,i%2?'assistant':'user','old row '+i+'.',i%2?'completed':'request'));
const offline84=()=>{throw new TypeError('Failed to fetch')};
const missing84=()=>rejectedTurn('turn_not_found');
async function open84(a,rows,failures){
  let reads=0;
  const h=harness({storage:a.storage,routes:ordinaryRoutes(true,{
    [MESSAGES_A]:()=>withCursor(rows),
    [a.lookup]:()=>{const reply=failures[reads++]||missing84;return reply()}
  })});
  await settle();
  assert.equal(reads,2);
  return h;
}
function snapshot84(h,a,rows){
  const key=a.body.idempotency_key,scope=h.run('turnScope()'),input=h.el('chatInput');
  const ids=echoIds(h).filter(id=>id!=='pending-'+key);
  return {old:ids.length,order:ids.length===rows.length&&rows.every((m,i)=>m.message_id===ids[i]&&h.items()[i].textContent.includes(m.text)),
    title:h.el('chatTitle').textContent,older:!h.el('chatOlder').hidden&&!h.el('chatOlder').disabled&&h.run('chat.page?.next_before')==='msg_cursor',
    draft:input.value===''&&JSON.parse(a.storage.get(scope)).text===a.user.text&&!a.storage.get(scope+'.draft'),locked:input.readOnly,
    pending:h.run('turnPending().key')===key&&!h.run('turnPending().accepted')&&!h.run('turnPending().userId'),
    posts:[echoPosts(a.h),echoPosts(h)],copies:echoIds(h).filter(id=>id==='pending-'+key).length};
}
async function finish84(a,h){
  a.more(page([]));await a.loaded;await a.complete();
  h.routes.set(MESSAGES_A,()=>page([a.user,a.answer]));
  h.run('syncChatPending({key:turnScope(),newValue:null})');await settle();
  assert.deepEqual(echoIds(h),[a.user.message_id,a.answer.message_id]);
  assert.equal(echoPosts(h)+echoPosts(a.h),1);
}
for(const [id,pair] of [
  ['A1 connection then 404',[offline84,missing84]],
  ['A2 consecutive fetch rejections',[offline84,()=>{throw new TypeError('Соединение прервано')}]],
  ['A3 connection then HTTP 503',[offline84,()=>lookupFailure()]],
  ['A4 HTTP 503 then connection',[()=>lookupFailure(),offline84]]
]){
  test('H84 '+id+' retains all 50 messages without refresh',async()=>{
    const a=await pendingPage(),rows=history84(),h=await open84(a,rows,pair);
    const initial=snapshot84(h,a,rows),status=h.el('chatTurnCheckResult').textContent,error=h.el('chatError').textContent;
    await h.el('chatTurnCheck').onclick();
    const manual=snapshot84(h,a,rows);
    await h.el('chatRefresh').onclick();
    const refresh=snapshot84(h,a,rows);
    console.log('H84 '+id.slice(0,2),JSON.stringify({initial,manual,refresh,status,error}));
    const expected={old:50,order:true,title:'Первый диалог',older:true,draft:true,locked:false,pending:true,posts:[1,0],copies:1};
    assert.deepEqual(refresh,expected);
    assert.deepEqual(initial,expected);
    assert.deepEqual(manual,expected);
    assert.equal(error,'');
    assert.match(status,id.startsWith('A1')?/ещё не найден/:/временно недоступно/);
    await finish84(a,h);
    assert.equal(h.el('chatInput').value,'');
  });
}

test('H84 A5 restored GET confirms the original Turn and preserves a later draft through completion',async()=>{
  const a=await pendingPage(),rows=history84();
  const h=await open84(a,rows,[offline84,offline84]);
  assert.equal(snapshot84(h,a,rows).old,50);
  h.routes.set(a.lookup,()=>a.turn('ATTEMPTING',{partial_answer:'restored stream'}));
  h.routes.set(MESSAGES_A,()=>withCursor([...rows.slice(1),a.user]));
  await h.el('chatTurnCheck').onclick();
  assert.equal(h.run('turnPending().userId'),a.user.message_id);
  assert.equal(h.el('chatInput').value,'');
  assert.equal(h.el('chatInput').readOnly,false);
  assert.match(h.el('chatColibriPartial').textContent,/restored stream/);
  assert.equal(h.items().filter(n=>n.textContent.includes(a.user.text)).length,1);
  h.el('chatInput').value='new text in B';h.el('chatInput').oninput();
  await finish84(a,h);
  assert.equal(h.el('chatInput').value,'new text in B');
  assert.equal(a.storage.get(h.run('turnScope()')+'.draft'),'new text in B');
});

for(const ahead of [true,false]){
  test('H84 '+(ahead?'A6 own RAW already saved':'A7 identical text of another Turn')+' is never guessed during a connection loss',async()=>{
    const a=await pendingPage(),other=msg(25,'user',a.user.text,'interrupted');
    const pageRows=ahead?[other,{...a.user,outcome:'interrupted'}]:[other];
    const h=await open84(a,pageRows,[offline84,offline84]);
    assert.deepEqual(echoIds(h),pageRows.map(m=>m.message_id));
    assert.equal(h.run('turnPending().userId'),undefined);
    assert.equal(h.run('chat.liveUser'),null);
    assert.equal(h.el('chatInput').readOnly,false);
    assert.match(h.el('chatTurnCheckResult').textContent,/временно недоступно/);
    if(!ahead){
      await h.el('chatTurnCheck').onclick();
      assert.deepEqual(echoIds(h),[other.message_id,'pending-'+a.body.idempotency_key]);
    }
    h.routes.set(a.lookup,()=>a.turn('ATTEMPTING'));
    h.routes.set(MESSAGES_A,()=>page([other,a.user]));
    await h.el('chatTurnCheck').onclick();
    assert.deepEqual(echoIds(h),[other.message_id,a.user.message_id]);
    assert.equal(h.run('turnPending().userId'),a.user.message_id);
    assert.match(h.items()[0].textContent,/Прервано/);
    await finish84(a,h);
  });
}

test('H84 A8 late network rejection cannot cross the epoch into another chat',async()=>{
  const a=await pendingPage(),{h}=a;
  let reject;
  h.routes.set(MESSAGES_A,()=>withCursor([a.user]));
  h.routes.set(a.lookup,()=>new Promise((_,fail)=>{reject=fail}));
  const read=h.run('loadChatHistory(false)');await settle();assert.ok(reject);
  await h.run("selectChat('chat_empty')");
  const state=()=>['chatHistory','chatTitle','chatError','chatTurnCheckResult'].map(n=>h.el(n).textContent);
  const snapshot=state();
  reject(new TypeError('Failed to fetch'));await read;
  assert.deepEqual(state(),snapshot);
  assert.equal(h.run('turnPending()'),null);
  a.more(page([]));await a.loaded;await a.complete();
  assert.equal(echoPosts(h),1);
});

async function failedProjection84(a){
  const {h,item,user,body}=a;
  h.routes.set(MESSAGES_A,()=>page([user]));
  await h.run('loadChatHistory(false)');
  assert.deepEqual(echoIds(h),[item.message_id,'pending-'+body.idempotency_key]);
  assert.ok(h.el('chatError').textContent);
  assert.doesNotMatch(h.el('chatTurnCheckResult').textContent,/временно недоступно/);
  assert.equal(h.run('turnPending().accepted'),undefined);
  assert.equal(h.el('chatInput').value,'');assert.equal(h.run('turnPending().text'),user.text);
  assert.equal(h.el('chatInput').readOnly,false);
  assert.equal(echoPosts(h),1);
}

test('H84 A9 a TypeError in application code or a synchronous call failure is not a network rejection',async()=>{
  const a=await pendingPage(),{h}=a;
  const get=h.run('chatGet'),fetch=h.context.fetch;
  h.context.chatGet=offline84;
  await failedProjection84(a);
  h.context.chatGet=get;
  h.context.fetch=offline84;
  await failedProjection84(a);
  h.context.fetch=fetch;
  h.routes.set(a.lookup,()=>a.turn('READY'));
  h.run("const savedValidation=TURN_STATES.includes;TURN_STATES.includes=()=>{throw new TypeError('Failed to fetch')}");
  await failedProjection84(a);
  h.run("TURN_STATES.includes=savedValidation");
  a.more(page([]));await a.loaded;await a.complete();
});

test('H84 A10 failures after headers, including TypeError from json(), never enable temporary fallback',async()=>{
  const a=await pendingPage(),{h}=a;
  const fetch=h.context.fetch;
  for(const err of [new SyntaxError('unexpected EOF'),new TypeError('Failed to fetch'),Object.assign(Error(),{name:'AbortError'})]){
    let decoded=0;
    h.context.fetch=async (url,options)=>url===a.lookup?{ok:true,status:200,json:async()=>{decoded++;throw err}}:fetch(url,options);
    await failedProjection84(a);
    assert.equal(decoded,1);
  }
  h.context.fetch=fetch;
  a.more(page([]));await a.loaded;await a.complete();
});

test('H84 expired read capability permits one retry, still scoped to the by-key transport',async()=>{
  const a=await pendingPage(),{h,lookup,user}=a;
  let reads=0;
  h.routes.set(MESSAGES_A,()=>page([user]));
  h.routes.set(lookup,()=>++reads===1?lookupFailure(403,'ultra_chat_token_invalid'):offline84());
  await h.run('loadChatHistory(false)');
  assert.equal(reads,2);
  assert.deepEqual(echoIds(h),[user.message_id]);
  assert.match(h.el('chatTurnCheckResult').textContent,/временно недоступно/);
  assert.equal(h.run('turnPending().userId'),undefined);
  a.more(page([]));await a.loaded;await a.complete();
  assert.equal(echoPosts(h),1);
});

test('H84 failed access renewal must not be mistaken for transport loss on the protected GET',async()=>{
  const a=await pendingPage(),{h}=a;
  const capability='/ui/ultra-chat/capability',normal=h.routes.get(capability);
  let renewals=0;
  h.routes.set(a.lookup,()=>lookupFailure(403,'ultra_chat_token_invalid'));
  for(const name of ['TypeError','AbortError']){
    h.run("chat.token='T'.repeat(43)");
    h.routes.set(capability,()=>{renewals++;throw Object.assign(Error('refresh failed'),{name})});
    await failedProjection84(a);
    assert.equal(h.run('chat.token'),null);
  }
  assert.equal(renewals,2);
  h.routes.set(capability,normal);
  a.more(page([]));await a.loaded;await a.complete();
});

test('H84 network failure of messages itself remains a history error and does not consult the key',async()=>{
  const a=await pendingPage(),{h}=a;
  let lookups=0;
  h.routes.set(MESSAGES_A,offline84);
  h.routes.set(a.lookup,()=>{lookups++;return missing84()});
  const old=echoIds(h);
  await h.run('loadChatHistory(false)');
  assert.equal(lookups,0);
  assert.deepEqual(echoIds(h),old);
  assert.ok(h.el('chatError').textContent);
  assert.equal(h.el('chatTurnCheckResult').textContent,'');
  a.more(page([]));await a.loaded;await a.complete();
});

test('H84 a late rejected read cannot overwrite a concurrent same-key acceptance and the new draft',async()=>{
  const a=await pendingPage(),{h,field,user}=a;
  let reject;
  h.routes.set(a.lookup,()=>new Promise((_,fail)=>{reject=fail}));
  h.routes.set(MESSAGES_A,()=>page([user]));
  const load=h.run('loadChatHistory(false)');await settle();assert.ok(reject);
  h.run('showTurn('+JSON.stringify(a.turn('ATTEMPTING',{partial_answer:'part'}))+',true)');
  field.value='later';field.oninput();
  reject(new TypeError('network lost'));await load;
  assert.deepEqual(echoIds(h),[user.message_id]);
  assert.equal(h.el('chatError').textContent,'');
  assert.equal(h.el('chatTurnCheckResult').textContent,'');
  assert.equal(h.el('chatColibriPartial').textContent,'part');
  a.more(page([]));await a.loaded;await a.complete();
  assert.equal(field.value,'later');assert.equal(echoPosts(h),1);
});

test('H84 a rejected poll is bounded in a reopened window and never schedules a submit',async()=>{
  const a=await pendingPage(),h=await open84(a,[a.item],[offline84,offline84]);
  h.run('clearColibriProgressTimer()');
  const pending=new Map();let sequence=0,reads=0;
  h.context.setTimeout=(fn,ms)=>{pending.set(++sequence,{fn,ms});return sequence};
  h.context.clearTimeout=id=>pending.delete(id);
  h.routes.set(a.lookup,()=>{reads++;return offline84()});
  await h.el('chatTurnCheck').onclick();
  for(let n=0;n<12&&pending.size;n++){
    assert.equal(pending.size,1);
    const [id,timer]=pending.entries().next().value;
    assert.ok(timer.ms===400||timer.ms===750);
    pending.delete(id);await timer.fn();
  }
  assert.equal(reads,9);
  assert.equal(pending.size,0);
  assert.equal(h.el('chatInput').readOnly,false);
  assert.equal(h.run('turnPending().key'),a.body.idempotency_key);
  assert.equal(echoPosts(h),0);
  await finish84(a,h);
});

test('H84 structured HTTP rejection and malformed data cannot impersonate a fetch failure',async()=>{
  const a=await pendingPage(),{h}=a;
  for(const bad of [lookupFailure(403,'access_denied'),lookupFailure(403,'turn_storage_unavailable'),
    lookupFailure(503,'unknown'),{},null,a.turn('READY',{idempotency_key:'foreign'}),
    a.turn('READY',{references:{model_ref:'wrong'}}),a.turn('BAD_STATE')]){
    h.routes.set(a.lookup,()=>bad);
    await failedProjection84(a);
  }
  for(const err of [Error('Failed to fetch'),{name:'TypeError'},Object.assign(new TypeError('denied'),{httpStatus:403,serverRejected:true})]){
    h.routes.set(a.lookup,()=>{throw err});
    await failedProjection84(a);
  }
  a.more(page([]));await a.loaded;await a.complete();
});

test('H84 ordinary explicit recovery cannot submit after transport loss or conflicting HTTP code/status',async()=>{
  const a=await pendingPage(),h=await open84(a,[a.item],[missing84,missing84]);
  h.routes.set(S5_TURN,()=>a.turn('ACCEPTING'));
  let reads=0;
  for(const reply of [offline84,()=>lookupFailure(403,'turn_not_found'),()=>lookupFailure(503,'turn_acceptance_incomplete')]){
    h.routes.set(a.lookup,()=>{reads++;return reply()});
    await h.el('chatSend').onclick();
    assert.equal(echoPosts(h),0);
    assert.equal(h.run('turnPending().key'),a.body.idempotency_key);
  }
  assert.equal(reads,3);
  await finish84(a,h);
});

test('H84 explicit retry still permits a real 409 incomplete acceptance with the original payload',async()=>{
  const a=await pendingPage(),h=await open84(a,[a.item],[missing84,missing84]);
  const incomplete=()=>lookupFailure(409,'turn_acceptance_incomplete');
  h.routes.set(a.lookup,incomplete);
  await h.run('loadChatHistory(false)');
  assert.equal(h.el('chatError').textContent,'');
  assert.equal(echoPosts(h),0);
  h.routes.set(S5_TURN,()=>a.turn('ACCEPTING'));
  await h.el('chatSend').onclick();
  assert.equal(echoPosts(h),1);
  assert.deepEqual(JSON.parse(h.calls.find(c=>c.method==='POST'&&c.url===S5_TURN).body),a.body);
  assert.equal(h.el('chatInput').readOnly,false);
  a.more(page([]));await a.loaded;await a.complete();
});

test('H84 general api preserves GET, POST, HTTP errors, rejection identity and pre-fetch serialization failures',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  const path='/fixture/contract',err=new TypeError('Failed to fetch');
  h.routes.set(path,()=>{throw err});
  for(const call of ["api('/fixture/contract')","api('/fixture/contract',{method:'POST',body:{a:1}})","chatGet('/fixture/contract')","chatPost('/fixture/contract',{a:1})"]){
    await assert.rejects(h.run(call),e=>e===err&&!h.run('temporaryTurnLookup')(e));
  }
  assert.deepEqual(h.calls.filter(c=>c.url===path).map(c=>c.method),['GET','POST','GET','POST']);
  h.routes.set(path,()=>lookupFailure(403,'access_denied'));
  await assert.rejects(h.run("api('/fixture/contract')"),e=>e.serverRejected&&e.httpStatus===403&&e.code==='access_denied');
  const count=h.calls.length;
  await assert.rejects(h.run("api('/fixture/contract',{method:'POST',body:{big:1n}})"),e=>e.name==='TypeError'&&!h.run('temporaryTurnLookup')(e));
  assert.equal(h.calls.length,count);
  h.routes.set(path,opts=>({method:opts.method||'GET',body:opts.body||'',cache:opts.cache}));
  assert.equal((await h.run("api('/fixture/contract')")).method,'GET');
  const written=await h.run("api('/fixture/contract',{method:'POST',body:{a:1}})");
  assert.equal(written.method,'POST');assert.equal(written.body,'{"a":1}');assert.equal(written.cache,'no-store');
});

test('H84 by-key errors cannot be borrowed from an unsuccessful capability renewal',async()=>{
  const a=await pendingPage(),{h}=a;
  const path='/ui/ultra-chat/capability',normal=h.routes.get(path);
  h.routes.set(a.lookup,()=>lookupFailure(403,'ultra_chat_token_invalid'));
  for(const reply of [lookupFailure(),missing84(),lookupFailure(409,'turn_acceptance_incomplete')]){
    h.run("chat.token='T'.repeat(43)");
    h.routes.set(path,()=>reply);
    await failedProjection84(a);
    assert.equal(h.run('chat.token'),null);
  }
  h.routes.set(path,normal);
  a.more(page([]));await a.loaded;await a.complete();
});

test('H84 invalid renewed header is not a network loss when Fetch rejects its options',async()=>{
  const a=await pendingPage(),{h}=a;
  const path='/ui/ultra-chat/capability',normal=h.routes.get(path),fetch=h.context.fetch;
  h.routes.set(a.lookup,()=>lookupFailure(403,'ultra_chat_token_invalid'));
  h.routes.set(path,()=>({...normal(),...cap({token:TOKEN+'\ninvalid'})}));
  h.context.fetch=async (url,options)=>{
    if(url===a.lookup)new Headers(options.headers);
    return fetch(url,options);
  };
  await failedProjection84(a);
  h.context.fetch=fetch;h.routes.set(path,normal);
  a.more(page([]));await a.loaded;await a.complete();
});

test('H84 real 404 still permits deliberate recovery with the same key and payload',async()=>{
  const a=await pendingPage(),h=await open84(a,[a.item],[missing84,missing84]);
  h.routes.set(S5_TURN,()=>a.turn('ACCEPTING'));
  assert.equal(echoPosts(h),0);
  await h.el('chatSend').onclick();
  assert.equal(echoPosts(h),1);
  assert.deepEqual(JSON.parse(h.calls.find(c=>c.method==='POST'&&c.url===S5_TURN).body),a.body);
  a.more(page([]));await a.loaded;await a.complete();
});

test('H84 DOM network and timeout rejections recover while unrelated fetch errors stay visible',async()=>{
  const a=await pendingPage(),{h}=a;
  for(const name of ['NetworkError','TimeoutError']){
    const failure=new DOMException('fixture',name);
    h.routes.set(a.lookup,()=>{throw failure});
    const rows=[msg(name==='TimeoutError'?65:64,'user',name,'request')];
    h.routes.set(MESSAGES_A,()=>withCursor(rows));
    await h.run('loadChatHistory(false)');
    assert.deepEqual(echoIds(h),[rows[0].message_id,'pending-'+a.body.idempotency_key]);
    assert.match(h.el('chatTurnCheckResult').textContent,/временно недоступно/);
    assert.equal(h.el('chatError').textContent,'');
  }
  h.routes.set(a.lookup,()=>{throw new DOMException('fixture','SecurityError')});
  await h.el('chatTurnCheck').onclick();
  assert.match(h.el('chatTurnCheckResult').textContent,/Не удалось/);
  assert.equal(echoPosts(h),1);
  a.more(page([]));await a.loaded;await a.complete();
});

function virtualPage(start,total=2000,version='raw-a',count=50){
  const rows=Array.from({length:Math.min(count,total-start)},(_,i)=>msg(start+i,'assistant','Row '+(start+i),'completed'));
  return page(rows,{total_messages:total,page:{offset:start,version,limit:50,returned:rows.length,
    has_more:start>0,next_before:start>0?rows[0].message_id:null}});
}
async function virtualChat(){
  const h=harness({routes:ordinaryRoutes(true,{[MESSAGES_A]:()=>virtualPage(1950)})});
  const box=h.el('chatScroll');
  Object.assign(box,{clientHeight:600,clientWidth:840,scrollTop:0});
  Object.defineProperty(box,'scrollHeight',{get:()=>2000*140});
  await settle();
  return h;
}
test('older page delivered before the scroll event keeps the actual reading position',async()=>{
  const h=await virtualChat(), box=h.el('chatScroll');
  const top=h.run('chat.viewport.y[1990]+17');
  box.scrollTop=top;
  h.run('startChatViewport('+JSON.stringify(virtualPage(1900))+',true,null,false)');
  assert.equal(box.scrollTop,top);
  assert.equal(h.run('chat.viewport.anchor.id'),msg(1990).message_id);
  assert.equal(h.run('chat.viewport.rows.size'),100);
});
test('virtual history requests a distant slice directly, keeps the tail and discards a late page',async()=>{
  const h=await virtualChat();
  assert.ok(h.items().length>0&&h.items().length<30);
  assert.equal(h.items().at(-1).getAttribute('data-message'),msg(1999).message_id);
  const request=MESSAGES_A+'&offset=500';
  h.routes.set(request,()=>virtualPage(500));
  await h.run('loadChatRange(chat.viewport,500)');await settle();
  assert.equal(h.run('chat.viewport.rows.get(500).text'),'Row 500');
  assert.equal(h.run('chat.viewport.rows.get(1999).text'),'Row 1999');
  assert.deepEqual(h.chatCalls().filter(x=>x.url.includes('&offset')).map(x=>x.url),[request]);
  let release;
  h.routes.set(MESSAGES_A+'&offset=250',()=>new Promise(resolve=>release=resolve));
  const stale=h.run('loadChatRange(chat.viewport,250)');await settle();
  h.run('++chat.epoch;clearChatHistory("Другой диалог")');
  release(virtualPage(250));await stale;
  assert.equal(h.items().length,0);
  assert.equal(h.el('chatHistory').style.paddingTop,'');
});
test('virtual history rejects a foreign page and never splices a changed version',async()=>{
  const h=await virtualChat();
  const before=h.run('chat.viewport');
  h.routes.set(MESSAGES_A+'&offset=250',()=>({...virtualPage(250),chat_id:'foreign'}));
  await h.run('loadChatRange(chat.viewport,250)');
  assert.equal(before.rows.has(250),false);
  assert.ok(h.el('chatError').textContent);
  h.routes.set(MESSAGES_A+'&offset=100',()=>virtualPage(100,2000,'raw-b'));
  h.routes.set(MESSAGES_A,()=>virtualPage(1950,2000,'raw-b'));
  await h.run('loadChatRange(chat.viewport,100)');await settle();
  assert.equal(before.rows.has(100),false);
  assert.equal(h.run('chat.viewport.version'),'raw-b');
});
test('virtual history on access denial preserves only the mounted snapshot and cannot expose other pages',async()=>{
  const h=await virtualChat(),before=echoIds(h);
  h.routes.set(MESSAGES_A+'&offset=400',()=>lookupFailure(403,'access_denied'));
  await h.run('loadChatRange(chat.viewport,400)');
  assert.deepEqual(echoIds(h),before);
  assert.equal(h.run('chat.viewport'),null);
  assert.equal(h.run('chat.messages.length'),before.length);
  assert.equal(h.el('chatFind').hidden,true);
  assert.equal(h.el('chatOlder').hidden,true);
  assert.match(h.el('chatError').textContent,/не разрешил/);
});
test('a recovered draft is distinct from a saved answer, remains copyable, and is scoped to the request',async()=>{
  const {h,turn,more,loaded,complete}=await pendingPage();
  const event=turn('ATTEMPTING',{execution_mode:'REAL',partial_answer:'фрагмент',recovery_status:'unsaved',confirmed_bytes:4});
  const show=props=>h.run('showTurn('+JSON.stringify({...event,...props})+',true)');
  show({});
  assert.match(h.el('chatRecovery').textContent,/Часть ответа пока не сохранена/);
  show({state:'UNKNOWN',draft_answer:'часть 🌱',recovery_status:'confirmed',confirmed_bytes:15});
  assert.match(h.el('chatColibriPartialLabel').textContent,/Прерванный ответ.*черновик/);
  assert.equal(h.el('chatColibriPartial').textContent,'часть 🌱');
  let copied;h.context.navigator.clipboard.writeText=async t=>{copied=t};
  await h.el('chatCopyPartial').onclick();
  assert.equal(copied,'часть 🌱');
  assert.equal(h.items().filter(n=>n.textContent.includes('часть')).length,0);
  h.run('renderColibriProgress('+JSON.stringify({...event,state:'UNKNOWN',idempotency_key:'foreign',draft_answer:'не моё'})+')');
  assert.equal(h.el('chatColibriProgress').hidden,true);
  more(page([]));await loaded;await complete();
});
test('shutdown explains outstanding writes and leaves recovery controls enabled',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  for(const [code,re] of [['chat_recovery_pending',/Дождитесь/],['chat_recovery_unsaved',/скопируйте/i]]){
    h.routes.set('/ui/shutdown',()=>lookupFailure(409,code));
    await h.el('shutdownWebAlarm').onclick();
    assert.match(h.el('shutdownResult').textContent,re);
    assert.equal(h.el('shutdownWebAlarm').disabled,false);
  }
});

// H85. Observe the actual Ordinary controls, including transitions while A's POST is still open.
for(const mode of ['PROTOCOL_TEST','REAL','CLOUDRU_REAL']){
  test('H85 '+mode+' renders only public content before completion and clears it on a terminal error',async()=>{
    const a=await pendingPage(),{h,turn,more,loaded,submit,flight}=a;
    const event=turn('ATTEMPTING',{execution_mode:mode,reasoning:'private',partial_answer:'Начало 🌱'});
    h.run('showTurn('+JSON.stringify(event)+',true)');
    assert.equal(h.el('chatColibriPartial').textContent,'Начало 🌱');
    assert.equal(h.el('chatColibriProgress').hidden,false);
    assert.equal(h.el('chatColibriReasoning').textContent,'');
    assert.equal(h.items().filter(n=>n.textContent.includes('Начало')).length,0);
    h.run('showTurn('+JSON.stringify({...event,cancel_requested:true})+',true)');
    assert.equal(h.el('chatColibriProgress').hidden,true);
    more(page([]));await loaded;
    submit({...event,state:'FAILED',diagnostic_code:'provider_http_429'});await flight;
    assert.equal(h.el('chatColibriPartial').textContent,'');
    assert.equal(echoPosts(h),1);
  });
}
test('H85 confirmed 429 belongs only to its own saved user message, also after reload',async()=>{
  const text='Сообщение сохранено. Провайдер ограничил запрос (HTTP 429). Ответ модели не получен';
  const user={...msg(21,'user','old','no_answer'),diagnostic_code:'provider_http_429'};
  const other=msg(22,'user','old','no_answer');
  const assistant={...msg(23,'assistant','ok','completed'),diagnostic_code:'provider_http_429'};
  const options={storage:new Map(),routes:ordinaryRoutes(true,{[MESSAGES_A]:()=>page([user,other,assistant])})};
  for(let i=0;i<2;i++){
    const h=harness(options);await settle();
    assert.ok(h.items()[0].textContent.includes(text));
    assert.doesNotMatch(h.items()[0].textContent,/Ответ не сохранён/);
    assert.match(h.items()[1].textContent,/Ответ не сохранён/);
    assert.doesNotMatch(h.items()[1].textContent+h.items()[2].textContent,/429/);
    assert.equal(echoPosts(h),0);
  }
});
test('H85 switch after admission preserves the next draft and explains how to check the old model',async()=>{
  const {h,turn,more,loaded,complete,field}=await pendingPage();
  h.run('showTurn('+JSON.stringify(turn('ATTEMPTING',{execution_mode:'REAL'}))+',true)');
  field.value='следующий ввод';field.oninput();
  const models=[{model_id:'gigachat_2_pro',display_name:'Pro',provider_id:'gigachat',availability:'AVAILABLE'},
    {model_id:'gigachat_ultra',display_name:'GigaChat 3 Ultra',provider_id:'gigachat',availability:'AVAILABLE'}];
  h.routes.set('/ui/ultra-chat/capability',()=>({...cap(),turn_test:{available:true,mode:'ORDINARY',execution_mode:'REAL',models}}));
  h.run("Object.assign(apiSession,{owner:'owner',waiting:false,directory:{profiles:{connected:{api_profile:'owner',provider_id:'gigachat',enabled:true}},models:{gigachat_2_pro:{profile_id:'connected',chat:true},gigachat_ultra:{profile_id:'connected',chat:true}}}})");
  await h.run("loadChatAccess()");
  h.routes.set('/ultra/chat/workspaces/ws_a/chats/chat_a/model',()=>({model_ref:'gigachat_ultra',persisted:true,enrolled:true}));
  await h.el('chatModelPick').onclick();
  await h.el('chatModelMenu').children.find(n=>n.getAttribute('data-model-id')==='gigachat_ultra').onclick();
  assert.equal(h.run('chatTurn.model'),'gigachat_ultra');
  assert.match(h.el('chatComposerNote').textContent,/другой модели.*Проверить состояние запроса/);
  assert.equal(h.el('chatTurnCheck').disabled,false);
  assert.equal(h.el('chatSend').disabled,true);
  more(page([]));await loaded;await complete();
  assert.equal(field.value,'следующий ввод');assert.equal(echoPosts(h),1);
  assert.equal(h.el('chatSend').disabled,false);
});
test('H85 ordinary single connected model does not require an EVM generation or reuse its result',async()=>{
  for(const checked of [false,true]){
    const h=harness({routes:ordinaryRoutes()});await settle();
    h.run("chatTurn.executionMode='REAL';Object.assign(chatTurn.models[0],{provider_id:'gigachat',availability:'AVAILABLE',checked:"+checked+"});renderTurnComposer()");
    h.routes.set(S5_TURN,opts=>({...offlineTurn(JSON.parse(opts.body),'FAILED'),mode:'ORDINARY',execution_mode:'REAL',user_message_id:'msg_confirmed',diagnostic_code:'provider_http_429'}));
    h.el('chatInput').value='send';await h.el('chatSend').onclick();
    assert.equal(echoPosts(h),1);
    assert.match(h.el('chatTurnStatus').textContent,/HTTP 429/);
  }
});
test('H85 cursor follows only the verified key and appends exactly once after a failed poll',async()=>{
  const {h,lookup,turn,complete,more,loaded}=await pendingPage();
  const timers=new Map();let sequence=0;
  h.context.setTimeout=(fn,ms)=>{timers.set(++sequence,{fn,ms});return sequence};
  h.context.clearTimeout=id=>timers.delete(id);
  const poll=async()=>{
    const entry=[...timers].find(([,v])=>v.ms<1000);
    assert.ok(entry);timers.delete(entry[0]);await entry[1].fn();await settle();
  };
  const page1=turn('ATTEMPTING',{execution_mode:'REAL',partial_answer:'a🌱',progress_cursor:2});
  const page2={...page1,partial_answer:'b',progress_from:2,progress_cursor:3};
  let calls=0;
  h.routes.set(lookup,()=>page1);
  h.routes.set(lookup+'?progress=2',()=>{if(!calls++)throw new TypeError('network');return page2});
  h.routes.set(lookup+'?progress=3',()=>({...page2,progress_from:1,partial_answer:'wrong'}));
  h.run('pollColibriProgress(turnBase(),turnScope(),turnPending().key)');
  await poll();assert.equal(h.el('chatColibriPartial').textContent,'a🌱');
  await poll();assert.equal(h.el('chatColibriPartial').textContent,'a🌱');
  await poll();assert.equal(h.el('chatColibriPartial').textContent,'a🌱b');
  await poll();assert.equal(h.el('chatColibriPartial').textContent,'a🌱b');
  assert.equal(calls,2);assert.equal(echoPosts(h),1);
  more(page([]));await loaded;await complete();
});

test('H85 direct partial requires the active request, its actual direct model and a non-agent Turn',async()=>{
  const {h,turn,more,loaded,complete}=await pendingPage();
  const valid=turn('ATTEMPTING',{execution_mode:'REAL',partial_answer:'only direct'});
  const show=bad=>h.run('renderColibriProgress('+JSON.stringify({...valid,...bad})+')');
  show({});assert.equal(h.el('chatColibriPartial').textContent,'only direct');
  for(const bad of [{mode:'TEST_OFFLINE'},{idempotency_key:'other'},{user_message_id:null},
      {references:{model_ref:'cloudru_gigachat4_708b'}},{references:{model_ref:'gigachat_ultra'}},
      {execution_mode:'AGENT_READ_OFFLINE'}]){
    show(bad);assert.equal(h.el('chatColibriProgress').hidden,true);
  }
  more(page([]));await loaded;await complete();
});

const limitPath='/ultra/chat/workspaces/ws_a/chats/chat_a/settings';
function limitFixture(changes={}){
  return {settings:{compression_threshold_tokens:250000,answer_tokens:10000},limits:{
    model:'gigachat_2_pro',source:'STANDARD',http_bytes:4096,question_bytes:2048,system_bytes:2048,
    request:{max_request_bytes:4096,max_message_bytes:2048,max_messages:32,max_output_tokens:128},
    ...changes}};
}
test('Limits: UTF-8 bytes and JSON POST are distinct, both guarded before a new key',async()=>{
  const h=harness({routes:ordinaryRoutes(true,{[limitPath]:()=>limitFixture()})});await settle();
  const field=h.el('chatInput'),meter=h.el('chatByteCount');
  for(const n of [2047,2048,2049]){
    field.value='я'.repeat(1021)+'🌱'+'x'.repeat(n-2046);field.oninput();
    assert.match(meter.textContent,new RegExp(n+' / 2048'));
    assert.equal(meter.getAttribute('data-warning'),String(n===2049));
  }
  await h.el('chatSend').onclick();
  assert.equal(echoPosts(h),0);assert.equal(h.run('turnPending()'),null);
  assert.match(h.el('chatTurnStatus').textContent,/Модели не отправлено/);
  field.value='\x01'.repeat(700);field.oninput();
  assert.match(meter.textContent,/HTTP POST/);
  await h.el('chatSend').onclick();assert.equal(echoPosts(h),0);
  assert.equal(h.run('readChatDraft()'),field.value);
});
test('Limits: context refusal releases editing and keeps a more recent draft across F5',async()=>{
  let release;
  const storage=new Map(),routes=ordinaryRoutes(true,{
    [limitPath]:()=>limitFixture(),[S5_TURN]:()=>new Promise(resolve=>{release=resolve})});
  const h=harness({routes,storage});await settle();
  const field=h.el('chatInput');field.value='?';field.oninput();
  const flight=h.el('chatSend').onclick();await settle();
  storage.set(h.run('chatDraftKey()'),'черновик 🌱');
  release({httpError:true,status:400,data:{error:{code:'limit_assistant',details:{reason:'2049/2048'}}}});
  await flight;
  assert.equal(field.readOnly,false);
  assert.match(h.el('chatTurnStatus').textContent,/Предыдущий ответ.*2049\/2048/);
  assert.equal(h.run('turnPending()'),null);assert.equal(field.value,'черновик 🌱');
  let copied;h.context.navigator.clipboard.writeText=async t=>{copied=t};
  await h.el('chatCopyDraft').onclick();assert.equal(copied,field.value);
  h.context.window.confirm=()=>false;
  await h.el('chatContinueNew').onclick();assert.equal(echoPosts(h),1);
  const reopened=harness({routes,storage});await settle();
  assert.equal(reopened.el('chatInput').value,'черновик 🌱');assert.equal(echoPosts(reopened),0);
});
test('Limits: model change discards stale measurement, retaining unsaved preferences',async()=>{
  const modelPath=limitPath.replace('settings','model');
  let selected='gigachat_2_pro',stale;
  const routes=ordinaryRoutes(true,{
    '/ui/ultra-chat/capability':()=>({...cap(),turn_test:{mode:'ORDINARY',available:true,chat_preferences:true,
      execution_mode:'OFFLINE_APPLICATION',models:[{model_id:'gigachat_2_pro',display_name:'Pro'},
        {model_id:'gigachat_ultra',display_name:'Ultra'}]}}),
    [modelPath]:opts=>{if(opts.method==='POST')selected=JSON.parse(opts.body).model_ref;return {model_ref:selected,persisted:true}},
    [limitPath]:()=>limitFixture({model:selected}),
    [limitPath+'?limits=1']:()=>selected==='gigachat_2_pro'?new Promise(resolve=>{stale=resolve}):
      limitFixture({model:selected,usage:{messages:34,files:32,bytes:999,envelope:600}})});
  const h=harness({routes});await settle();
  h.el('chatAnswerTokens').value='777';
  h.el('chatPreferences').open=true;h.el('chatLimits').open=true;
  h.el('chatLimits').ontoggle();await settle();
  await h.el('chatModelPick').onclick();await settle();
  await h.el('chatModelMenu').children.find(b=>b.getAttribute('data-model-id')==='gigachat_ultra').onclick();await settle();
  stale(limitFixture({usage:{messages:2,files:0,bytes:0}}));await settle();
  assert.match(h.el('chatLimitSource').textContent,/Ultra/);
  assert.match(h.el('chatLimitRows').textContent,/занято 34.*превышение 2/);
  assert.match(h.el('chatByteCount').textContent,/Слишком много сообщений/);
  assert.equal(h.el('chatAnswerTokens').value,'777');
  assert.equal(echoPosts(h),0);
});
test('Limits: provider 503 belongs to the confirmed user RAW, not a local status error',async()=>{
  const a=msg(1,'user','old','no_answer',{diagnostic_code:'provider_http_503'});
  const h=harness({routes:ordinaryRoutes(true,{[MESSAGES_A]:()=>page([a])})});await settle();
  assert.match(h.items()[0].textContent,/Провайдер получил запрос.*HTTP 503/);
});

test('Limits: metadata errors are distinct from transport errors, without reflecting server content',async()=>{
  const refusal=()=>({httpError:true,status:400,data:{error:{code:'limit_metadata',message:'private',details:{reason:'private'}}}});
  const routes=ordinaryRoutes(true,{[limitPath]:opts=>opts.method==='POST'?refusal():limitFixture(),
    [S5_TURN]:refusal});
  const h=harness({routes});await settle();
  await h.el('chatPreferencesSave').onclick();
  assert.match(h.el('chatPreferencesStatus').textContent,/Метаданные/);
  h.el('chatInput').value='?';h.el('chatInput').oninput();await h.el('chatSend').onclick();
  assert.match(h.el('chatTurnStatus').textContent,/Модели не отправлено.*Метаданные/);
  assert.doesNotMatch(h.el('chatTurnStatus').textContent,/private/);
  assert.equal(h.el('chatInput').value,'?');assert.equal(h.run('turnPending()'),null)
});

test('Recovery pressure refuses admission without losing the input or replaying on reload',async()=>{
  const storage=new Map();
  const routes=ordinaryRoutes(true,{[S5_TURN]:()=>({httpError:true,status:409,
    data:{error:{code:'recovery_buffer_full'}}})});
  const h=harness({routes,storage});await settle();
  h.el('chatInput').value='ещё 🌱';h.el('chatInput').oninput();await h.el('chatSend').onclick();
  assert.match(h.el('chatTurnStatus').textContent,/Модели не отправлено.*пока не сохранена/);
  assert.equal(h.run('turnPending()'),null);
  const next=harness({routes,storage});await settle();
  assert.equal(next.el('chatInput').value,'ещё 🌱');
  assert.equal(echoPosts(next),0);
});

test('Copy an earlier unsaved tail only from its own verified attempt',async()=>{
  const id='turn_'+'d'.repeat(64),user=msg(1,'user','old','interrupted',{
    recovery_status:'unsaved',draft_turn_id:id});
  let owner=user.message_id,copied='';
  const h=harness({routes:ordinaryRoutes(true,{[MESSAGES_A]:()=>page([user,msg(2,'user','new','request')]),
    [S5_TURN+'/'+id]:()=>({state:'UNKNOWN',turn_id:id,user_message_id:owner,draft_answer:'first 98 next 2'})})});
  await settle();
  h.context.navigator.clipboard.writeText=async t=>{copied=t};
  assert.match(h.items()[0].textContent,/Часть ответа пока не сохранена/);
  assert.doesNotMatch(h.items()[1].textContent,/Часть ответа/);
  const copy=h.items()[0].children.find(n=>n.textContent==='Копировать черновик ответа');
  await copy.onclick();assert.equal(copied,'first 98 next 2');
  copied='';owner=msg(2).message_id;
  await copy.onclick();assert.equal(copied,'');assert.equal(echoPosts(h),0);
});


test('WEB56 / active local stream cannot inherit a cloud account warning',async()=>{
  for(const mode of ['CPU','CUDA']){
    const h=harness({routes:ordinaryRoutes()});await settle();
    const id='tgt_'+'a'.repeat(64);
    h.run("chatTurn.executionMode='REAL';chatTurn.colibri=true;chatTurn.colibriStandard=true;chatTurn.available=true;chatTurn.model='"+id+"';chatTurn.models=[{model_id:chatTurn.model,is_local:true,manager_name:'A',slot_id:'2',execution_mode:'"+mode+"',availability:'AVAILABLE',display_name:'Qwen'}];renderTurnComposer()");
    assert.match(h.el('chatModelPick').textContent,new RegExp('A / 2 · '+mode+' · — tok/s'));
    assert.equal(h.el('chatSend').disabled,false);
    h.run("localStorage.setItem(turnScope(),JSON.stringify({key:'k',model:chatTurn.model,text:'q',detached:true}));chatTurn.busy=true;Object.assign(chatTurn.models[0],{local_status:'BUSY',availability:'UNAVAILABLE'});renderTurnComposer()");
    assert.match(h.el('chatComposerNote').textContent,/следующему запросу/);
    assert.doesNotMatch(h.el('chatComposerNote').textContent,/каталоге аккаунта/);
    h.run("localStorage.removeItem(turnScope());chatTurn.busy=false;renderTurnComposer()");
    assert.equal(h.el('chatSend').disabled,true);
    assert.match(h.el('chatComposerNote').textContent,/слот занят/);
    h.run("Object.assign(chatTurn.models[0],{availability:'AVAILABLE',local_status:'READY'});renderTurnComposer()");
    assert.equal(h.el('chatSend').disabled,false);
  }
});
test('WEB56 / scroll distance of one pixel is manual, no magnetic tail',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  for(const distance of [0,1,12,32,33,85])
    assert.equal(h.run('chatAtBottom({clientHeight:100,scrollHeight:1000,scrollTop:'+(900-distance)+'})'),distance===0);
});
test('WEB56 / new draft during rejection survives and previous question can be recovered explicitly',async()=>{
  let end;
  const h=harness({routes:ordinaryRoutes(true,{[S5_TURN]:()=>new Promise(resolve=>{end=resolve})})});
  await settle();
  const field=h.el('chatInput');
  field.value='one';field.oninput();
  const flight=h.el('chatSend').onclick();await settle();
  assert.equal(field.value,'');assert.equal(field.readOnly,false);
  assert.equal(h.run('turnPending().text'),'one');
  field.value='new draft';field.oninput();
  end({httpError:true,status:400,data:{error:{code:'limit_window',details:{reason:'129/128'}}}});
  await flight;await settle();
  assert.equal(field.value,'new draft');assert.equal(h.run('turnPending()'),null);
  assert.equal(h.el('chatRecoverQuestion').hidden,false);
  h.el('chatRecoverQuestion').onclick();
  assert.equal(field.value,'one\nnew draft');
  assert.equal(h.run('readChatDraft()'),field.value);
  assert.equal(echoPosts(h),1);
});

test('WEB56 / the technical details show tokens, never the serialized size as input',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  h.run("showLimitRows({standard:true,request:{max_request_bytes:5000000,max_output_tokens:128},projection:{input:400,reserve:128,window:1000},usage:{wire:4500000}}, {request:4500000})");
  const rows=h.el('chatLimitRows').textContent;
  assert.match(rows,/1000 токенов.*занято 528.*осталось 472/);
  assert.match(rows,/5000000 байт.*занято 4500000/);
  assert.doesNotMatch(rows,/байты передачи|4500127/);
});

test('STANDARD opens from the current compact sidebar, keeps project links and rechecks the message page',async()=>{
  let linked=true,ordinaryList=0;
  const routes=ordinaryRoutes(), access=routes['/ui/ultra-chat/capability'];
  routes['/ui/ultra-chat/capability']=()=>{const info=access();info.turn_test.compact_sidebar=true;return info};
  routes['/ultra/chat/sidebar']=()=>({state:'ok',personal_workspace_id:'ws_a',workspaces:[
    {...ws('ws_a','Личные чаты'),personal:true,chat_state:'ok',hidden_chats:['hidden'],
      chats:[{...chatItem('chat_a','Личный'),linked_workspaces:linked?['ws_b']:[]}]},
    {...ws('ws_b','Проект'),chat_state:'ok',chats:[],hidden_chats:[]}]});
  routes['/ultra/chat/workspaces/ws_a/chats']=()=>{ordinaryList++;return {state:'ok',chats:[chatItem('chat_a','Личный')],excluded:{}}};
  const h=harness({routes});await settle();
  assert.equal(h.run('chat.chat'),'chat_a');
  assert.equal(h.run('chat.chats[0].linked_workspaces?.[0]'),'ws_b');
  assert.equal(ordinaryList,0);
  assert.equal(h.calls.filter(c=>c.url===MESSAGES_A).length,1);
  linked=false;
  await h.run('loadChatWorkspaces()');
  assert.equal(h.run('chat.chats[0].linked_workspaces?.length'),0);
  assert.equal(ordinaryList,0);
  assert.equal(h.calls.filter(c=>c.url===MESSAGES_A).length,2);
  assert.equal(h.calls.filter(c=>c.method==='POST').length,0);
});
test('STANDARD still reads the chat list for an older or incomplete compact response',async()=>{
  const routes=ordinaryRoutes(), access=routes['/ui/ultra-chat/capability'];
  routes['/ui/ultra-chat/capability']=()=>{const info=access();info.turn_test.compact_sidebar=true;return info};
  routes['/ultra/chat/sidebar']=()=>({state:'ok',personal_workspace_id:'ws_a',workspaces:[
    {...ws('ws_a','Личные чаты'),personal:true,chats:[],hidden_chats:[]}]});
  const h=harness({routes});await settle();
  assert.equal(h.calls.filter(c=>c.url==='/ultra/chat/workspaces/ws_a/chats').length,1);
  assert.equal(h.run('chat.chat'),'chat_a');
  assert.equal(h.calls.filter(c=>c.url===MESSAGES_A).length,1);
});

test('STANDARD peer completion keeps the accepted question visible until the committed history arrives',async()=>{
  const a=await pendingPage(),{h,item,user,answer,storage,field}=a;
  a.more(page([]));await a.loaded;
  h.run('showTurn('+JSON.stringify(a.turn('ATTEMPTING',{partial_answer:'stream'}))+',true)');
  const scope=h.run('turnScope()');
  field.value='subsequent draft';field.oninput();
  assert.equal(h.run('turnPending().accepted'),true);
  assert.deepEqual(echoIds(h),[item.message_id,user.message_id]);
  let release;
  h.routes.set(MESSAGES_A,()=>new Promise(resolve=>{release=resolve}));
  storage.delete(scope);
  h.run('syncChatPending({key:turnScope(),newValue:null})');
  await settle();
  assert.ok(release);
  const during=echoIds(h);
  release(page([item,user,answer]));
  await settle();
  await a.complete();
  assert.deepEqual(during,[item.message_id,user.message_id]);
  assert.deepEqual(echoIds(h),[item.message_id,user.message_id,answer.message_id]);
  assert.equal(echoPosts(h),1);
  assert.equal(field.value,'subsequent draft');
  assert.equal(storage.get(scope+'.draft'),'subsequent draft');
});

test('STANDARD shows the pending model save and waits for durable confirmation before changing the selected model',async()=>{
  let finish;
  const url='/ultra/chat/workspaces/ws_a/chats/chat_a/model';
  const routes=ordinaryRoutes(true,{[url]:opts=>opts.method==='POST'?
    new Promise(resolve=>{finish=resolve}):{model_ref:'gigachat_2_pro',persisted:true}});
  const access=routes['/ui/ultra-chat/capability'];
  routes['/ui/ultra-chat/capability']=()=>{
    const result=access();
    result.turn_test.models.push({model_id:'gigachat_ultra',display_name:'GigaChat Ultra'});
    return result;
  };
  const h=harness({routes});await settle();
  h.el('chatInput').value='следующий вопрос';h.el('chatInput').oninput();
  await h.el('chatModelPick').onclick();
  const link=h.el('chatModelMenu').children.find(x=>x.getAttribute('data-model-id')==='gigachat_ultra');
  const save=link.onclick();await settle();
  assert.equal(h.run('chatTurn.model'),'gigachat_2_pro');
  assert.equal(h.el('chatModelPick').getAttribute('aria-busy'),'true');
  assert.match(h.el('chatModelSaving').textContent,/Сохраняем выбор/);
  finish({model_ref:'gigachat_ultra',persisted:true,enrolled:true});await save;
  assert.equal(h.run('chatTurn.model'),'gigachat_ultra');
  assert.equal(h.el('chatModelPick').getAttribute('aria-busy'),null);
  assert.equal(h.el('chatModelSaving').textContent,'');
  assert.equal(h.el('chatModelError').textContent,'');
  assert.equal(h.el('chatInput').value,'следующий вопрос');
});

test('Repainting a long draft or switching models reuses its UTF-8 and JSON sizes',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  const draft=('Aя🌱"\\\n').repeat(20000)+'\ud800';
  const limit={standard:true,question_bytes:2e6,http_bytes:3e6,usage:{envelope:13}};
  const field=h.el('chatInput');
  field.value=draft;
  h.context.syntheticDraft=draft;
  h.context.syntheticLimits=limit;
  let largeEncodes=0;
  h.context.TextEncoder=class {
    encode(value){
      if(value.length>100000)largeEncodes++;
      return Buffer.from(value,'utf8');
    }
  };
  const expected=model=>Buffer.byteLength(JSON.stringify({idempotency_key:'0'.repeat(36),text:draft,model_ref:model}),'utf8');
  for(const model of ['gigachat_2_pro','gigachat_ultra','cloudru_other_for_size']){
    h.run('chatTurn.model='+JSON.stringify(model));
    for(let i=0;i<4;i++){
      const stats=h.run('draftMeasure(syntheticDraft,syntheticLimits)');
      assert.equal(stats.used,Buffer.byteLength(draft,'utf8'));
      assert.equal(stats.http,expected(model));
      assert.equal(stats.request,13+Buffer.byteLength(JSON.stringify(draft),'utf8')-2);
      assert.equal(stats.problem,null);
      h.run('updateDraftMeter()');
    }
  }
  assert.equal(largeEncodes,2);
  assert.match(h.el('chatByteCount').textContent,new RegExp('^'+Array.from(draft).length+' симв[.]'));
  h.context.syntheticDraft=draft+'я';
  assert.equal(h.run('draftMeasure(syntheticDraft,syntheticLimits).used'),Buffer.byteLength(draft,'utf8')+2);
  assert.equal(largeEncodes,4);
});


async function web56ModelPicker(){
  const url='/ultra/chat/workspaces/ws_a/chats/chat_a/model';
  const sent=[];
  let finish, saved='gigachat_2_pro', enrolled=true;
  const routes=ordinaryRoutes(true,{
    [url]:opts=>opts.method==='POST'?new Promise(resolve=>{
      finish=ready=>{
        saved=JSON.parse(opts.body).model_ref;enrolled=ready;
        resolve({model_ref:saved,persisted:true,enabled:true,enrolled});
      };
    }):{model_ref:saved,persisted:true,enrolled},
    [S5_TURN]:opts=>{
      const body=JSON.parse(opts.body);sent.push(body);
      return {...offlineTurn(body,'SUCCEEDED'),mode:'ORDINARY'};
    }
  });
  const access=routes['/ui/ultra-chat/capability'];
  routes['/ui/ultra-chat/capability']=()=>{
    const r=access();r.turn_test.models.push({model_id:'gigachat_2_max',display_name:'GigaChat Max'});return r;
  };
  const h=harness({routes});await settle();
  const field=h.el('chatInput');
  field.value='следующий вопрос 🌱';field.oninput();
  await h.el('chatModelPick').onclick();
  const button=h.el('chatModelMenu').children.find(e=>e.getAttribute('data-model-id')==='gigachat_2_max');
  const saving=button.onclick();await settle();
  return {h,field,sent,saving,button,finish,routes,url};
}

for(const kind of ['Enter','double Enter','button']){
  test('WEB56 no stale model during a delayed save: '+kind,async()=>{
    const {h,sent,field,saving,button,finish,url}=await web56ModelPicker();
    const enter=()=>field.onkeydown({key:'Enter',preventDefault(){}});
    assert.match(h.el('chatModelSaving').textContent,/Сохраняем/);
    await button.onclick();
    if(kind==='button')await h.el('chatSend').onclick();
    else {enter();if(kind==='double Enter')enter()}
    await settle();
    assert.equal(h.calls.filter(c=>c.method==='POST'&&c.url===url).length,1);
    assert.deepEqual(sent,[]);
    assert.equal(field.value,'следующий вопрос 🌱');
    finish(true);await saving;
    assert.equal(h.run('chatTurn.model'),'gigachat_2_max');
    await enter();await settle();
    assert.deepEqual(sent.map(r=>r.model_ref),['gigachat_2_max']);
    assert.equal(sent[0].text,'следующий вопрос 🌱');
  });
}

test('WEB56 saved selection with accounting unavailable survives reload and another window',async()=>{
  const {h,field,saving,finish,routes,sent}=await web56ModelPicker();
  finish(false);await saving;
  for(const instance of [h,harness({routes}),harness({routes})]){
    await settle();
    assert.equal(instance.run('chatTurn.model'),'gigachat_2_max');
    assert.match(instance.el('chatModelPick').textContent,/Max/);
    assert.match(instance.el('chatModelError').textContent,/учёт|учета|учёта/i);
    assert.doesNotMatch(instance.el('chatModelError').textContent,/не сохранён/);
  }
  assert.equal(field.value,'следующий вопрос 🌱');
  assert.deepEqual(sent,[]);
});

test('WEB56 changed consent can be confirmed from chat without sending the draft',async()=>{
  const f=approvedPersonalRoutes('gigachat_2');
  const old=f.routes['/ui/ultra-chat/capability'];
  let grants=0;
  f.routes['/ui/ultra-chat/capability']=()=>{
    const c=old();
    if(!grants)Object.assign(c.turn_test,{execution_mode:'HOLD',real_available:false,
      provider_state:'BLOCKED',provider_reason:'consent_policy_changed'});
    return c;
  };
  f.routes['/ultra/chat/live/start']=opts=>{grants++;return {state:'ACTIVE'}};
  const h=harness({routes:f.routes});await settle();
  const field=h.el('chatInput');field.value='сохранить';field.oninput();
  const action=h.el('chatReconnect');
  assert.ok(action&&!action.hidden);
  assert.match(h.el('chatReconnectReason').textContent,/услови/);
  h.context.window.confirm=()=>false;
  await action.onclick();
  assert.equal(grants,0);
  h.context.window.confirm=()=>true;
  await action.onclick();
  assert.equal(grants,1);
  assert.equal(field.value,'сохранить');
  assert.equal(h.calls.filter(c=>c.method==='POST'&&c.url===S5_TURN).length,0);
  assert.equal(action.hidden,true);
});

test('WEB56 general settings tabs keep folder picker in header',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  const settings=h.el('studioSettings');
  assert.ok(settings);
  assert.equal(h.el('studioChatStoragePick').parentNode.parentNode,h.el('studioChatSettings'));
  settings.open=true;settings.ontoggle();
  assert.equal(h.el('generalChats').hidden,false);
  h.el('generalFilesTab').onclick();
  assert.equal(h.el('generalChats').hidden,true);
  assert.equal(h.el('generalFiles').hidden,false);
});



test('WEB56 a late list must not remove the refreshed dialog or its visible messages',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  const url='/ultra/chat/workspaces/ws_a/chats';
  let release;
  h.routes.set(url,()=>new Promise(resolve=>{release=resolve}));
  const slow=h.run('loadChatList()');await settle();
  h.routes.set(url,()=>({state:'ok',chats:[chatItem('chat_a','Первый диалог')],excluded:{}}));
  await h.run('loadChatList()');
  release({state:'ok',chats:[],excluded:{}});await slow;
  assert.equal(h.run('chat.chat'),'chat_a');
  assert.equal(h.el('chatList').children.length,1);
  assert.match(h.el('chatHistory').textContent,/привет/);
  h.routes.set(url,()=>lookupFailure());
  await h.run('loadChatList()');
  assert.equal(h.el('chatList').children.length,1);
  assert.match(h.el('chatHistory').textContent,/привет/);
});

test('WEB56 stale workspace snapshots cannot replace the active chat after a new successful refresh',async()=>{
  const h=harness({routes:ordinaryRoutes()});await settle();
  let resolve;
  h.routes.set('/ultra/chat/workspaces',()=>new Promise(r=>{resolve=r}));
  const flight=h.run('loadChatWorkspaces()');await settle();
  h.routes.delete('/ultra/chat/workspaces');
  await h.run('loadChatWorkspaces()');
  resolve({state:'ok',workspaces:[]});await flight;
  assert.equal(h.run('chat.chat'),'chat_a');
  assert.match(h.el('chatHistory').textContent,/ответ/);
});

test('WEB56 replacing a delayed model GET must not replace the newer selection or the draft',async()=>{
  const {h,saving,finish,field,routes,url}=await web56ModelPicker();
  finish(true);await saving;
  let resolve;
  h.routes.set(url,()=>new Promise(r=>{resolve=r}));
  const old=h.run('receiveChatSelection(turnScope())');await settle();
  h.routes.set(url,()=>({model_ref:'gigachat_2_max',persisted:true,enrolled:true}));
  await h.run('receiveChatSelection(turnScope())');
  resolve({model_ref:'gigachat_2_pro',persisted:true,enrolled:true});await old;
  assert.equal(h.run('chatTurn.model'),'gigachat_2_max');
  assert.equal(field.value,'следующий вопрос 🌱');
  assert.equal(h.calls.filter(c=>c.method==='POST'&&c.url===S5_TURN).length,0);
});



test('WEB56 failed fsync leaves Pro and the next draft in place',async()=>{
  const url='/ultra/chat/workspaces/ws_a/chats/chat_a/model';
  const routes=ordinaryRoutes(true,{[url]:opts=>opts.method==='POST'?
    lookupFailure(503,'ordinary_model_unavailable'):{model_ref:'gigachat_2_pro',persisted:true,enrolled:true}});
  const access=routes['/ui/ultra-chat/capability'];
  routes['/ui/ultra-chat/capability']=()=>{
    const r=access();r.turn_test.models.push({model_id:'gigachat_2_max',display_name:'Max'});return r;
  };
  const h=harness({routes});await settle();
  h.el('chatInput').value='оставить';h.el('chatInput').oninput();
  await h.el('chatModelPick').onclick();
  await h.el('chatModelMenu').children.find(b=>b.getAttribute('data-model-id')==='gigachat_2_max').onclick();
  assert.equal(h.run('chatTurn.model'),'gigachat_2_pro');
  assert.match(h.el('chatModelError').textContent,/не сохранён/);
  assert.equal(h.el('chatInput').value,'оставить');
  assert.equal(h.calls.filter(c=>c.method==='POST'&&c.url===S5_TURN).length,0);
});



test('WEB56 a thumb jump into an unloaded page wins over an older non-follow resize anchor',async()=>{
  const h=await virtualChat(), box=h.el('chatScroll');
  let frame;
  h.context.window.requestAnimationFrame=callback=>{frame=callback};
  box.scrollTop=h.run('chat.viewport.y[1993]+8');
  h.run('paintChatRows(chat.viewport);queueChatPaint(chat.viewport,true)');
  assert.equal(h.run('chat.viewport.anchor.follow'),false);
  assert.equal(h.run('chat.viewport.anchor.index'),1993);
  const target=h.run('chat.viewport.y[1240]+3');
  box.scrollTop=target;
  h.routes.set(MESSAGES_A+'&offset=1240',()=>virtualPage(1240));
  frame();await settle();
  assert.equal(h.run('chat.viewport.rows.has(1240)'),true);
  assert.equal(h.run('chat.viewport.anchor.index'),1240);
  assert.equal(box.scrollTop,target);
  assert.equal(h.calls.filter(c=>c.url.includes('offset=1240')).length,1);
});


test('H91 sends at the tail even when clearing the composer alters its height',async()=>{
  for(const distance of [0,1,85]){
    let finish;
    const h=harness({routes:ordinaryRoutes(true,{[S5_TURN]:opts=>new Promise(resolve=>{
      finish=()=>resolve({...offlineTurn(JSON.parse(opts.body),'SUCCEEDED'),mode:'ORDINARY'});
    })})});
    await settle();
    const box=h.el('chatScroll'),field=h.el('chatInput');
    field.value='one';field.oninput();
    box.scrollHeight=1800;box.scrollTop=1400-distance;
    Object.defineProperty(box,'clientHeight',{configurable:true,get:()=>field.value?400:350});
    const request=h.el('chatSend').onclick();
    await settle();
    try{
      assert.equal(h.run('turnPending().text'),'one');
      assert.equal(field.value,'');
      assert.equal(box.scrollTop,distance?1400-distance:1800,'retain follow decision made before detaching the question');
    }finally{
      h.run('clearColibriProgressTimer()');
      finish();await request;
    }
  }
});

test('H91 drains new fragments without a polling gap and backs off on an empty delta',async()=>{
  const {h,lookup,turn}=await pendingPage();
  const timers=new Map();let sequence=0;
  h.context.setTimeout=(fn,ms)=>{timers.set(++sequence,{fn,ms});return sequence};
  h.context.clearTimeout=id=>timers.delete(id);
  const poll=async()=>{
    const entry=[...timers].find(([,v])=>v.ms<1000);
    assert.ok(entry);timers.delete(entry[0]);await entry[1].fn();await settle();
  };
  const page=turn('ATTEMPTING',{execution_mode:'REAL',partial_answer:'ответ',progress_cursor:2});
  h.routes.set(lookup,()=>page);
  h.routes.set(lookup+'?progress=2',()=>({...page,progress_from:2,partial_answer:''}));
  h.run('pollColibriProgress(turnBase(),turnScope(),turnPending().key)');
  await poll();
  assert.equal(timers.get(h.run('colibriProgressTimer')).ms,0);
  await poll();
  assert.ok(timers.get(h.run('colibriProgressTimer')).ms>0);
  assert.equal(h.el('chatColibriPartial').textContent,'ответ');
  h.run('clearColibriProgressTimer()');
});

test('H91 status reflow clamps the tail twice without impersonating a one-pixel manual scroll',async()=>{
  const h=await virtualChat(), box=h.el('chatScroll');
  let frame;
  h.context.window.requestAnimationFrame=cb=>{frame=cb};
  box.clientHeight=557;box.scrollTop=279443;
  h.run('Object.assign(chat.viewport,{paintedTop:279443,scrolling:false,queued:false,pendingAnchor:null,anchor:{index:1999,offset:0,follow:true}})');
  // The browser clamps scrollTop while the composer shrinks, then a late
  // status expands it again. The delayed scroll arrives after both resizes.
  box.clientHeight=566;box.scrollTop=279434;
  h.run('renderTurnComposer()');
  box.clientHeight=499;
  assert.equal(h.run('chatAtBottom($("chatScroll"))'),true);
  h.run('queueChatPaint(chat.viewport,true)');
  frame();await settle();
  assert.equal(h.run('chat.viewport.anchor.follow'),true);
  box.scrollTop=box.scrollHeight-box.clientHeight;
  h.run('chat.viewport.paintedTop=$("chatScroll").scrollTop');
  box.scrollTop--;
  h.run('renderTurnComposer()');
  assert.equal(h.run('chatAtBottom($("chatScroll"))'),false);
});
