// Monitor the selected sidebar row and the message surface independently.
// A navigation gets a new observer. Do not copy any message or draft text.
function monitorChatFrames(){
  const state=window.frameAudit={frames:0,losses:[],observed:{sidebar:0,history:0},changes:[]};
  let active,prior,reason='load',seen=false;
  const observe=()=>{
    if(typeof chat==='undefined'||!chat.chat)return;
    const sc=document.querySelector('#chatScroll');
    if(!sc||!sc.clientHeight)return;
    const id=chat.chat;
    const list=Array.from(document.querySelectorAll('[data-chat-id]'));
    const row=list.find(n=>n.getAttribute('data-chat-id')===id);
    const sidebar=!!row&&row.getClientRects().length>0;
    const bounds=sc.getBoundingClientRect();
    const rows=Array.from(document.querySelectorAll('#chatHistory [data-message]'));
    const current=rows.find(n=>{
      const r=n.getBoundingClientRect();
      return r.bottom>bounds.top&&r.top<bounds.bottom;
    });
    const history=!!current;
    if(active!==id){active=id;seen=false;prior=null;reason='selection'}
    const fact={time:Math.round(performance.now()),id,reason,top:sc.scrollTop,
      first:current?.dataset.message,offset:current?current.getBoundingClientRect().top-bounds.top:null,
      sidebar,history};
    if(prior!==sidebar+'/'+history){
      state.changes.push(fact);
      prior=sidebar+'/'+history;
    }
    state.frames++;
    if(sidebar)state.observed.sidebar++;
    if(history)state.observed.history++;
    if(seen&&(!sidebar||!history)&&!document.hidden)state.losses.push(fact);
    if(sidebar&&history)seen=true;
  };
  document.addEventListener('DOMContentLoaded',()=>{
    for(const id of ['chatHistory','chatList','chatPersonalList','chatModelPick','chatColibriPartial']){
      const node=document.getElementById(id);
      if(node)new MutationObserver(()=>{reason=id}).observe(node,{childList:true,subtree:true,characterData:true});
    }
    function frame(){observe();requestAnimationFrame(frame)}
    requestAnimationFrame(frame);
  });
}

// Driver for a temporary Edge profile on the loopback test instance.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [profile,url,out,wid,small,large,config,baseline]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+\/#chat$/.test(url))throw Error('loopback required');
const child=spawn(out.includes('Chrome')?'C:/Program Files/Google/Chrome/Application/chrome.exe':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',[
 '--headless=new','--disable-gpu','--disable-background-networking','--disable-sync',
 '--disable-component-update','--disable-extensions','--no-first-run','--no-default-browser-check',
 '--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
 '--window-size=1600,1300','--user-data-dir='+profile,'--remote-debugging-address=127.0.0.1','--remote-debugging-port=0','about:blank'
],{windowsHide:true,stdio:['ignore','ignore','pipe']});
child.stderr.pipe(process.stderr);let id=0,pending=new Map(),sessionId,step='edge',confirms=0,clicked=false;
const pause=t=>new Promise(r=>setTimeout(r,t));
const timer=setTimeout(()=>{console.log('deadline',step);child.kill();process.exit(2)},220000);
function call(method,params={},session=sessionId){
 return new Promise((ok,fail)=>{
   const n=++id;
   pending.set(n,{ok,fail});
   ws.send(JSON.stringify({id:n,method,params,sessionId:session}))
 })
}
let ws;
function onmessage({data}){
  const payload=JSON.parse(data);
  if(payload.method==='Page.javascriptDialogOpening'){
   const p=payload.params;
   const accept=clicked&&confirms<6&&p.type==='confirm'&&p.message.startsWith('Отправить одно тестовое сообщение модели ')&&
    p.message.endsWith(' через cloudru? Запрос может тарифицироваться. Автоматического повтора нет.');
   if(accept)confirms++;
   call('Page.handleJavaScriptDialog',{accept},payload.sessionId);
  }
  const task=pending.get(payload.id);
  if(task){pending.delete(payload.id);payload.error?task.fail(new Error('protocol')):task.ok(payload.result)}
}
child.on('exit',()=>{if(step!=='exit'){console.log('exit at',step);process.exit(3)}});
async function dom(expression){
 const x=await call('Runtime.evaluate',{expression:'(()=>{const el=s=>document.querySelector(s);'+expression+'})()',returnByValue:true});
 if(x.exceptionDetails)throw Error('DOM');
 return x.result.value
}
async function wait(name,expression,n=100){
 step=name;
 for(let i=0;i<n;i++){if(await dom(expression))return;await pause(150)}
 throw Error(name)
}
async function shot(name){
 const image=await call('Page.captureScreenshot',{format:'png'});
 fs.writeFileSync(path.join(out,name+'.png'),Buffer.from(image.data,'base64'),{flag:'wx'})
}
async function test(){
 const f=path.join(profile,'DevToolsActivePort');
 for(let i=0;i<220&&!fs.existsSync(f);i++)await pause(100);
 const [port,addr]=fs.readFileSync(f,'utf8').trim().split(/\r?\n/);
 if(!/^\d+$/.test(port)||!addr.startsWith('/devtools/browser/'))throw Error('port');
 ws=new WebSocket('ws://127.0.0.1:'+port+addr);
 ws.onmessage=onmessage;
 await new Promise((ok,fail)=>{ws.onopen=ok;ws.onerror=fail});
 const sel = 'webAlarm.ordinaryChatSelection';
 const {targetId}=await call('Target.createTarget',{url:'about:blank'});
 sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
 await call('Page.enable');
 await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1040,deviceScaleFactor:1,mobile:false});
 const init='localStorage.setItem('+JSON.stringify(sel)+','+JSON.stringify(JSON.stringify({workspace:wid,chat:large}))+');'+
 'const nativeFetch85=fetch.bind(window);window.fetch=(url,o)=>{if(o?.method==="POST"&&new URL(url,location.href).pathname.endsWith("/turns"))sessionStorage.count=Number(sessionStorage.count||0)+1;return nativeFetch85(url,o)}';
 await call('Page.addScriptToEvaluateOnNewDocument',{source:init});
 await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+monitorChatFrames.toString()+')()'});
 await call('Page.navigate',{url});
 console.log('EDGE',(await call('Browser.getVersion')).product);
 await wait('initial', 'return el("#chatSend")&&!el("#chatSend").disabled&&!!apiSession.session');
 await dom('chooseApiProfile("main","",true)');
 await wait('profile', 'return apiSession.owner==="main"&&!apiSession.waiting');
 const count=()=>dom('return Number(sessionStorage.count)');
 async function send(input){
   await dom('const f=el("#chatInput");f.value='+JSON.stringify(input)+';f.dispatchEvent(new Event("input"));f.dispatchEvent(new KeyboardEvent("keydown",{key:"Enter",bubbles:true,cancelable:true}));');
 }
 const ready=rows=>'return !!el("#chatHistory")&&el("#chatHistory").childElementCount==='+rows+'&&!chatTurn.busy&&!!apiSession.owner&&!apiSession.waiting';
 const limited=()=>dom('return el("#chatHistory").firstElementChild.innerText.includes("Сообщение сохранено. Провайдер ограничил запрос (HTTP 429). Ответ модели не получен")');
  async function select(mid){
   await dom('window.openPickerAt=performance.now();el("#chatModelPick").click()');
   const selector='[data-model-id="'+mid+'"]';
   await wait('select '+mid,'return !!el("#chatModelMenu").querySelector('+JSON.stringify(selector)+')&&!el("#chatModelMenu").querySelector('+JSON.stringify(selector)+').disabled',35);
   await dom('const b=el("#chatModelMenu").querySelector('+JSON.stringify(selector)+');window.switchTiming={click:performance.now()};'+
     'b.onclick().then(()=>{window.switchTiming.confirmed=performance.now()})');
   await wait('model saved','return chatTurn.model==='+JSON.stringify(mid)+'&&!picker.busy&&!!window.switchTiming?.confirmed');
   const timing=await dom("const v=performance.getEntriesByType('resource').filter(x=>new URL(x.name).pathname.endsWith('/model')&&x.startTime>=window.openPickerAt);return {total:window.switchTiming.confirmed-window.openPickerAt, click:window.switchTiming.confirmed-window.switchTiming.click, menu:window.switchTiming.click-window.openPickerAt,http:v.map(x=>x.duration)}");
   console.log('SWITCH_TIME',JSON.stringify({mid,...timing}));
 }
 async function refresh(n,mid){
   const old=await dom("return performance.timeOrigin");
   console.log('F5 command ms',Date.now());
   console.log('VISIBILITY',JSON.stringify(await dom('return frameAudit')));
   await call('Page.reload',{ignoreCache:true});
   await pause(450);
   await wait('reload '+mid,'return performance.timeOrigin!=='+old+'&&!!el("#chatModelPick")&&el("#chatHistory").childElementCount==='+n+'&&!!apiSession.owner&&!apiSession.waiting&&chatTurn.model==='+JSON.stringify(mid));
   await pause(200);
 }
 await send("Ограничение 85");
 await wait('429 settled',ready(1));
 const proof={limited:await limited()};
 await shot('limited');
 await select('gigachat_ultra');
 await refresh(1,'gigachat_ultra');
 proof.reopen=await limited();
 await shot('reopen');
 if(await count()!==1)throw Error('repeated post on reload');
 await select(small);
 await send("Второй вопрос 85");
 await wait('success',ready(3));
 await select('gigachat_ultra');
 await refresh(3,'gigachat_ultra');
 proof.ids=await dom('return [...el("#chatHistory").children].map(n=>n.dataset.message)');
 proof.posts=await count();
 proof.model=await dom('return chatTurn.model');
 proof.rates=await dom('return [...el("#chatHistory").children].filter(n=>n.innerText.includes("HTTP 429")).length');
 if(proof.posts!==2||proof.rates!==(proof.limited?1:0))throw Error('post or reason count');
 await shot('success');
 // Repeated same-provider and cross-provider selections in a single chat.
 const draft=out.includes('LongDraft')?'Aя🌱"\\\n'.repeat(100000):"synthetic draft kept during model changes";
 await dom('const f=el("#chatInput");f.value='+JSON.stringify(draft)+';f.dispatchEvent(new Event("input",{bubbles:true}))');
 for(const mid of ['gigachat_2_pro','gigachat_ultra',small,'gigachat_ultra','gigachat_2_pro','gigachat_ultra',small,'gigachat_ultra']){
   await select(mid);
   if(await dom('return el("#chatInput").value')!==draft)throw Error('draft lost during model switch');
 }
 if(await count()!==2)throw Error('model switch initiated a Turn');

 proof.visibility=await dom('return frameAudit');
 console.log('VISIBILITY',JSON.stringify(proof.visibility));
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(proof,null,2)+'\n',{flag:'wx'});
 console.log('SWITCH',JSON.stringify(proof));
}
test().catch(async err=>{try{console.log('driver state',await dom('return [apiSession.owner,chatTurn.model,el("#chatTurnCheckResult")?.innerText,el("#chatError")?.innerText,el("#chatModelMenu")?.innerText,el("#chatSend")?.disabled]'));await shot('driver')}catch{};console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
