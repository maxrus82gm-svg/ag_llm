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
 async function page(cid){
   const {targetId}=await call('Target.createTarget',{url:'about:blank',newWindow:true});
   sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
   await call('Page.enable');
   await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1040,deviceScaleFactor:1,mobile:false});
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'localStorage.setItem('+JSON.stringify(sel)+','+JSON.stringify(JSON.stringify({workspace:wid,chat:cid}))+')'});
   await call('Page.navigate',{url});
   await wait('cloud model','return el("#chatSend")&&el("#chatModel").textContent.includes("GigaChat")',150);
   await pause(500);
 }
 await page(small);
 const a=sessionId;
 await dom('const f=el("#chatInput");f.value="Cross window 81";f.dispatchEvent(new Event("input"));for(let i=0;i<2;i++)f.dispatchEvent(new KeyboardEvent("keydown",{key:"Enter",bubbles:true,cancelable:true}))');
 await wait("immediate",'return el("#chatHistory").innerText.includes("Отправляется")');
 sessionId=undefined;
 await page(small);
 const b=sessionId;
 const pendingEcho='return el("#chatHistory")?.innerText.includes("Отправляется")&&el("#chatHistory").innerText.split("Cross window 81").length===2&&!el("#chatInput").readOnly&&!el("#chatInput").value&&turnPending()?.text==="Cross window 81"';
 await wait("before acceptance in B",pendingEcho,18);
 const firstLoad=await dom("return performance.timeOrigin");
 console.log('F5 command ms',Date.now());await call('Page.reload',{ignoreCache:true});
 await wait("F5 before acceptance",pendingEcho+"&&performance.timeOrigin!=="+firstLoad,20);
 await shot("preAcceptance");
 console.log("PASS peer F5 before acceptance, detached pending text, single pending bubble");
 const partial='return el("#chatColibriPartial")?.innerText.includes("Начало")&&el("#chatHistory")?.innerText.split("Cross window 81").length===2';
 await wait("partial window B",partial);
 await shot("peer");
 sessionId=a;await wait("partial window A",partial);
 await dom('const f=el("#chatInput");f.value="draft after accept";f.dispatchEvent(new Event("input"))');
 sessionId=b;
 console.log('F5 command ms',Date.now());await call('Page.reload',{ignoreCache:true});
 await wait('F5 during stream',partial+'&&el("#chatInput").value==="draft after accept"');
 await wait('live RAW status','return el("#chatHistory").innerText.includes("Выполняется")&&!el("#chatHistory").innerText.includes("Прервано")');
 console.log("PASS live status overrides inferred interruption only on current user RAW");
 await shot("during");
 console.log("PASS peer partial, one user, new draft on F5");
 for(const id of [a,b]){
    sessionId=id;
    await wait("final",'return el("#chatHistory").innerText.includes("закончено")&&!el("#chatSend").disabled');
    // Let the history read following the live projection finish before closing Edge.
    await wait("persisted terminal pair",'const r=performance.getEntriesByType("resource").filter(e=>new URL(e.name).pathname.endsWith("/messages"));return r.length>=2&&performance.now()-r.at(-1).responseEnd>350&&el("#chatHistory").childElementCount===2&&!!el("#chatHistory").lastElementChild.querySelector(".msg-metrics")');
    console.log("history responses",await dom('return performance.getEntriesByType("resource").filter(e=>new URL(e.name).pathname.endsWith("/messages")).length'));
    const fact=await dom('return {user:el("#chatHistory").innerText.split("Cross window 81").length-1,answer:el("#chatHistory").innerText.split("закончено").length-1,draft:el("#chatInput").value==="draft after accept",clear:el("#chatColibriProgress").hidden}');
    console.log("WINDOW",id===a?"A":"B",JSON.stringify(fact));
    if(fact.user!==1||fact.answer!==1||!fact.draft||!fact.clear)throw Error('recovery');
 }
 await shot("after");
 console.log('PASS double Enter, two windows, F5 during gap, one final');
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
