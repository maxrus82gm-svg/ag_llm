// Measure the actual draft meter and JSON-size functions in both UI files.
const { readFileSync } = require('node:fs');
const { performance } = require('node:perf_hooks');
const { resolve } = require('node:path');
const vm = require('node:vm');

const work = resolve(process.argv[2]);
const value = 'Aя🌱"\\\n'.repeat(100000) + '\ud800';
const chars = Array.from(value).length;
const bytes = Buffer.byteLength(value);
const escaped = Buffer.byteLength(JSON.stringify(value)) - 2;
const details = [];
const models = ['gigachat_2_pro', 'gigachat_ultra', 'cloudru_synthetic'];
const order = ['before', 'smooth', 'smooth', 'before', 'before', 'smooth', 'smooth', 'before'];

function sample(build) {
  const ui = readFileSync(resolve(work, build, 'web_alarm/ui.py'), 'utf8');
  const stages = [
    ui.slice(ui.indexOf('function utf8Size('), ui.indexOf('function showLimitRows(')),
    ui.slice(ui.indexOf('function updateDraftMeter('), ui.indexOf('function explainWindow('))
  ];
  const entries = new Map();
  const elements = name => {
    if (!entries.has(name)) entries.set(name, {setAttribute() {}, open: false});
    return entries.get(name);
  };
  elements('chatInput').value = value;
  const chatTurn = {ordinary: true, model: models[0]};
  const caps = {standard: true, question_bytes: 20e6, http_bytes: 60e6, usage: {envelope: 73}};
  const limitState = {scope: 'same_chat', model: chatTurn.model, caps};
  let fullEncodes = 0;
  class MeasuredEncoder extends TextEncoder {
    encode(text) {
      if (text.length >= value.length) fullEncodes++;
      return super.encode(text);
    }
  }
  const context = vm.createContext({ TextEncoder: MeasuredEncoder, '$': elements, chatTurn, limitState,
    LIMIT_REASONS: {}, turnScope: () => 'same_chat',
    agentReadSelected: () => false, localStorage: {getItem: () => null} });
  vm.runInContext(stages.join('\n'), context);
  const measure = vm.runInContext('updateDraftMeter', context);
  const started = performance.now();
  const measured = [];
  for (let i=0;i<30;i++) {
    chatTurn.model = limitState.model = models[i%3];
    measured.push(measure());
  }
  const ms = performance.now()-started;
  if (!elements('chatByteCount').textContent.startsWith(chars+' симв.')) throw Error('changed character count');
  for(let i=0;i<measured.length;i++) {
    const m=measured[i];
    const expected=Buffer.byteLength(JSON.stringify({idempotency_key:'0'.repeat(36),text:value,model_ref:models[i%3]}));
    if(m.used!==bytes || m.http!==expected || m.request!==73+escaped || m.problem!==null) throw Error('changed byte budget');
  }
  return {build,redraws:measured.length,ms,fullEncodes};
}

for (const build of order) details.push(sample(build));
if(!details.filter(d=>d.build==='smooth').every(d=>d.fullEncodes===2)) throw Error('duplicate large draft encodings');
console.log(JSON.stringify({utf8:bytes,characters:chars,sizeofJson:escaped,details},null,2));
