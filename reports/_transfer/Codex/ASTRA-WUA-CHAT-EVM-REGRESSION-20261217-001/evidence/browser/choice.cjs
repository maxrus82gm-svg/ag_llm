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

 const pro='gigachat_2_pro', max='gigachat_2_max';
 const startWindow=async()=>{
   const {targetId}=await call('Target.createTarget',{url:'about:blank',newWindow:true});
   sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
   await call('Page.enable');
   await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1040,deviceScaleFactor:1,mobile:false});
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'localStorage.setItem('+JSON.stringify(sel)+','+JSON.stringify(JSON.stringify({workspace:wid,chat:large}))+');window.attempts=[];const normal=fetch.bind(window);window.fetch=(url,options)=>{if(options?.method==="POST"&&new URL(url,location.href).pathname.endsWith("/turns"))window.attempts.push(JSON.parse(options.body).model_ref);return normal(url,options)};'});
   await call('Page.navigate',{url});
   await pause(450);
   await wait('ready '+targetId,'return document.readyState==="complete"&&!!el("#chatSend")&&chatTurn.model==="gigachat_2_pro"&&!chatTurn.checking&&!chat.historyRefresh');
   await wait('profile data','return !!apiSession.session');
   await dom('if(apiSession.owner!=="main")chooseApiProfile("main","",true)');
   await wait('profile','return apiSession.owner==="main"&&!apiSession.waiting');
   return sessionId;
 };
 const first=await startWindow(),second=await startWindow();
 console.log('VERSION',(await call('Browser.getVersion')).product);
 sessionId=first;
 const choose=async mid=>{
   await dom('if(!picker.open)el("#chatModelPick").click()');
   const selector='[data-model-id="'+mid+'"]';
   await wait('listed '+mid,'return !!el("#chatModelMenu").querySelector('+JSON.stringify(selector)+')');
   await dom('el("#chatModelMenu").querySelector('+JSON.stringify(selector)+').click()');
 };
 const verify=async (id,mid)=>{
   sessionId=id;
   await wait('model '+mid,'return !picker.busy&&chatTurn.model==='+JSON.stringify(mid)+'&&el("#chatModelPick").textContent.includes('+(mid===max?'"Max"':'"Pro"')+')');
 };
 await dom('const f=el("#chatInput");f.value="left intact";f.dispatchEvent(new Event("input",{bubbles:true}));');
 await choose(max);
 await wait('disk error','return !picker.busy&&el("#chatModelError").textContent.includes("не сохранён")');
 await verify(first,pro);
 if(await dom('return el("#chatInput").value')!=='left intact')throw Error('draft on fsync failure');
 await shot('failed-save');
 console.log('PASS fsync failure: Pro and draft');
 await choose(max);
 await verify(first,max);
 if(!await dom('return el("#chatModelError").textContent.includes("учёта")'))throw Error('separate ledger status');
 await shot('stored-max');
 await verify(second,max);
 const origin=await dom('return performance.timeOrigin');
 await call('Page.reload',{ignoreCache:true});
 await pause(450);
 await wait('second reload','return document.readyState==="complete"&&performance.timeOrigin!=='+origin+'&&!!el("#chatSend")&&chatTurn.model==="gigachat_2_max"');
 await verify(second,max);
 console.log('PASS accounting failure: both windows and F5 show Max');
 sessionId=first;
 await choose(pro);
 await verify(first,pro);
 await verify(second,pro);
 sessionId=first;
 await choose(max);
 await wait('pending Max','return picker.busy&&!el("#chatModelSaving").hidden');
 await dom('el("#chatInput").focus()');
 for(let i=0;i<3;i++){
   await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
   await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
 }
 await dom('el("#chatSend").click()');
 const pending=await dom('return {disabled:el("#chatSend").disabled,attempts:window.attempts.slice(),draft:el("#chatInput").value,model:chatTurn.model}');
 if(pending.attempts.length||pending.draft!=='left intact'||pending.model!==pro||!pending.disabled)throw Error('unsafe pre-confirmation');
 fs.writeFileSync(path.join(out,'release'),'ok',{flag:'wx'});
 await verify(first,max);
 await verify(second,max);
 sessionId=first;
 const done=await dom('return {model:chatTurn.model,draft:el("#chatInput").value,attempts:window.attempts.slice()}');
 if(done.attempts.length||done.draft!=='left intact')throw Error('implicit submit');
 await shot('confirmed');
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify({pending,done}),{flag:'wx'});
 console.log('PASS delayed Max: real Enter, double Enter, disabled button, no automatic POST');
}
test().catch(async err=>{try{console.log('driver state',await dom('return [apiSession.owner,chatTurn.model,el("#chatTurnCheckResult")?.innerText,el("#chatError")?.innerText,el("#chatModelMenu")?.innerText,el("#chatSend")?.disabled]'));await shot('driver')}catch{};console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
