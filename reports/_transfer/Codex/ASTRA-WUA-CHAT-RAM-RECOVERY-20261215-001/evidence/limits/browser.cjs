// Driver for a temporary Edge profile on the loopback test instance.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [profile,url,out,wid,first,second,browser]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+\/#chat$/.test(url))throw Error('loopback required');
const child=spawn(browser==='chrome'?'C:/Program Files/Google/Chrome/Application/chrome.exe':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',[
 '--headless=new','--disable-gpu','--disable-background-networking','--disable-sync',
 '--disable-component-update','--disable-extensions','--no-first-run','--no-default-browser-check',
 '--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
 '--window-size=1600,1300','--user-data-dir='+profile,'--remote-debugging-address=127.0.0.1','--remote-debugging-port=0','about:blank'
],{windowsHide:true,stdio:['ignore','ignore','pipe']});
child.stderr.pipe(process.stderr);let id=0,pending=new Map(),sessionId,step='edge',confirms=0,clicked=false;
const pause=t=>new Promise(r=>setTimeout(r,t));
const timer=setTimeout(()=>{console.log('deadline',step);child.kill();process.exit(2)},175000);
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
   const accept=false;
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
async function wait(name,expression,n=180){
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
 await call('Page.addScriptToEvaluateOnNewDocument',{source:'if(!localStorage.webAlarmSelectionSeed){localStorage.setItem("webAlarm.ordinaryChatSelection",'+JSON.stringify(JSON.stringify({workspace:wid,chat:first}))+');localStorage.webAlarmSelectionSeed="set"}'});
 await call('Page.navigate',{url});
 const proof={browser,version:(await call('Browser.getVersion')).product};
 await wait('initial', 'return el("#chatSend")&&!el("#chatSend").disabled&&!!apiSession.session&&!!limitState');
 await dom('chooseApiProfile("main","",true)');
 await wait('profile', 'return apiSession.owner==="main"&&!apiSession.waiting');
 const fill=(text,send=false)=>dom('const f=el("#chatInput");f.value='+JSON.stringify(text)+';f.dispatchEvent(new Event("input"));'+(send?'el("#chatSend").click()':''));
 const use=()=>dom('return {used:limitState?.caps.usage,max:limitState?.caps.request.max_request_bytes,source:limitState?.caps.source,meter:el("#chatByteCount").textContent}');
 await dom('el("#chatPreferences summary").click();el("#chatLimits summary").click()');
 await wait('limits before refusal','return limitState?.caps.usage?.assistant===2049&&el("#chatLimitRows").textContent.includes("превышение 1")');
 await dom('el("#chatLimits").scrollIntoView({block:"start"})');
 proof.before=await use();await shot('limits');
 await fill('я'.repeat(1022)+'🌱x',true);
 await wait('local size','return el("#chatTurnStatus").textContent.includes("Вопрос слишком длинный")');
 proof.long=(await use()).meter;
 await fill('?',true);
 await wait('rejection','return !chatTurn.busy&&!el("#chatInput").readOnly&&el("#chatTurnStatus").textContent.includes("2049/2048")');
 proof.rejection=await dom('return el("#chatTurnStatus").textContent');
 await shot('refusal');
 await fill('Новый черновик 🌱');
 await dom('el("#chatModelPick").click()');
 await wait('picker','return !!el("#chatModelMenu [data-model-id=gigachat_ultra]")&&!el("#chatModelMenu [data-model-id=gigachat_ultra]").disabled');
 await dom('el("#chatModelMenu [data-model-id=gigachat_ultra]").click()');
 await wait('new model','return limitState?.caps.model==="gigachat_ultra"&&limitState.caps.request.max_request_bytes===4096&&limitState.caps.usage?.assistant===2049');
 proof.model=await use();
 const old=await dom('return performance.timeOrigin');
 await call('Page.reload',{ignoreCache:true});await pause(800);
 await wait('F5','return performance.timeOrigin!=='+old+'&&!!el("#chatInput")&&el("#chatInput").value==="Новый черновик 🌱"&&limitState?.caps.model==="gigachat_ultra"');
 proof.F5=await use();
 await dom('[...document.querySelectorAll("#chatPersonalList .chat-pick")].find(el=>el.textContent.includes("Соседний чат")).click()');
 await wait('neighbor','return chat.chat==='+JSON.stringify(second)+'&&limitState?.caps.source==="Cloud.ru"&&!el("#chatInput").value&&!el("#chatSend").disabled');
 await dom('el("#chatPreferences summary").click();el("#chatLimits summary").click()');
 await wait('neighbor limits','return limitState?.caps.usage?.assistant===0&&limitState.caps.request.max_request_bytes===8192');
 proof.neighbor=await use();
 await fill('Синтетический 503',true);
 await wait('provider error','return !chatTurn.busy&&el("#chatHistory").innerText.includes("HTTP 503")');
 proof.unavailable=await dom('return el("#chatTurnStatus").textContent');
 await shot('provider503');
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(proof,null,2)+'\n',{flag:'wx'});
 console.log('LIMITS',JSON.stringify(proof))
}
test().catch(async err=>{
 console.log('failed at',step,err.code||err.name);
 try{console.log('state',await dom('return [el("#chatLimitSource")?.textContent,el("#chatSend")?.disabled,el("#chatTurnStatus")?.textContent,limitState?.caps?.usage]'));await shot('failure')}catch{}
 process.exitCode=1
}).finally(async()=>{step='exit';sessionId=undefined;if(ws)call('Browser.close').catch(()=>{});await pause(1600);clearTimeout(timer);if(child.exitCode===null)child.kill()});
