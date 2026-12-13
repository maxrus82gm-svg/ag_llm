// Driver for a temporary Edge profile on the loopback test instance.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [profile,url,out,wire,message,pid,mid]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+\/#evm$/.test(url))throw Error('loopback required');
const child=spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',[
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
 const branch='.api-branch[data-profile="'+pid+'"]';
 const play=branch+' [data-connection*="'+mid+'"] .model-play';
 const button='el('+JSON.stringify(play)+')';
 async function make(){
  const {targetId}=await call('Target.createTarget',{url:'about:blank',newWindow:true});
  sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
  await call('Page.enable');
  await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1040,deviceScaleFactor:1,mobile:false});
  await call('Page.navigate',{url});
  return sessionId;
 }
 async function preview(id){
  sessionId=id;
  await wait('directory','return [...document.querySelectorAll("#treeOwner option")].some(o=>o.value==="main")');
  await dom('const sel=el("#treeOwner");if(sel.value!=="main"){sel.value="main";sel.dispatchEvent(new Event("change"))}');
  const b='el('+JSON.stringify(branch+' .branch-toggle')+')';
  await wait('provider','return !!'+b);
  await dom('const btn='+b+';if(btn.getAttribute("aria-expanded")!=="true")btn.click()');
  await wait('play','return '+button+'?.disabled===false');
  await dom(button+'.click()');
  await wait('preview','return !el("#evmCheckWindow").hidden && el("#checkScope").textContent.endsWith("ID  "+'+JSON.stringify(wire)+')&&el("#checkMessage").textContent==='+JSON.stringify(message)+'&&!el("#evmCheckSend").disabled');
 }
 async function close(id){
  sessionId=id;
  await dom('el("#evmCheckClose").click()');
  await wait('close','return el("#evmCheckWindow").hidden');
 }
 async function read(id,mode,item){
  sessionId=id;
  const [name,cls,value,previous,indicator]=item;
  const expr='const cur=el("#evmCheckOutput"),prev=el("#checkPrevious");return !el("#evmCheckWindow").hidden && cur.className==='+
    JSON.stringify("output "+cls)+'&&cur.textContent.includes('+JSON.stringify(value)+')&&'+
    (previous?'prev.textContent.includes('+JSON.stringify(previous)+')':'!prev.textContent');
  await wait(name+' '+mode,expr+'&&el("#evmCheckDot .api-dot")?.dataset.indicator==='+JSON.stringify(indicator),165);
  const state=await dom('return {indicator:el("#evmCheckDot .api-dot").dataset.indicator,last:el("#evmCheckLast").textContent,current:el("#evmCheckOutput").textContent,previous:el("#checkPrevious").textContent,style:el("#evmCheckOutput").className,clean:!(/SYNTHETIC-Trial|PRIVATE-PROVIDER-BODY/.test(document.body.innerText))}');
  if(!await dom('return el("#instanceResult").hidden'))throw Error("version mismatch");
  if(!state.clean||(cls!=='reply'&&state.current.includes('Ответ А')))throw Error('unsafe');
  console.log(JSON.stringify({name,mode,...state}));
  if(mode==='F5'||mode==='late-A'||mode==='B'){
    await pause(180);await shot(name+'-'+mode);
  }
  return state
 }
 const a=await make();await preview(a);
 sessionId=undefined;
 const b=await make();await preview(b);
 sessionId=a;await shot('preview');
 const rows=[['denied','error','401','Ответ А1','RED_CROSS'],
   ['timeout','info','неизвестен','Ответ А2','UNKNOWN'],['answer','reply','Ответ Б3','Ответ Б3','GREEN']];
 async function send(id,n){
   sessionId=id;step='send '+n;clicked=true;
   await dom('el("#evmCheckSend").click()');clicked=false;
   if(confirms!==n)throw Error('confirmation count');
 }
 async function stamp(n){
   const iso=fs.readFileSync(path.join(out,'turn'+n),'utf8');
   return dom('return new Date('+JSON.stringify(iso)+').toLocaleString("ru-RU")')
 }
 for(const [i,row] of rows.entries()){
   if(i){await close(a);await preview(a)}
   const older=i*2+1;
   await send(a,older);
   step='wait committed A';
   for(let j=0;j<320&&!fs.existsSync(path.join(out,'turn'+older));++j)await pause(100);
   if(!fs.existsSync(path.join(out,'turn'+older)))throw Error(step);
   await send(b,older+1);
   const interim=row.slice();
   if(i!==2)interim[3]=i?'Ответ А1':'';
   const before=await read(b,'B',interim);
   const bAt=await stamp(older+1),goodAt=await stamp(i===2?older+1:older);
   if(!before.current.includes(bAt))throw Error('missing B time');
   fs.writeFileSync(path.join(out,'release'+older),'ok',{flag:'wx'});
   sessionId=a;
   await wait('completed A','return performance.getEntriesByType("resource").filter(x=>x.name.endsWith("/check")).length>='+String(i+1),150);
   const sent=await read(a,'late-A',row);
   const other=await read(b,'peer',row);
   if(sent.current!==before.current||!sent.last.includes(goodAt)||!sent.previous.includes(goodAt))throw Error('incorrect time');
   await close(b);await preview(b);
   const opened=await read(b,'reopen',row);
   await close(b);
   await call('Page.reload',{ignoreCache:true});
   await pause(550);
   await preview(b);
   const fresh=await read(b,'F5',row);
   for(const state of [other,opened,fresh])if(JSON.stringify(sent)!==JSON.stringify(state))throw Error('different windows');
 }
 console.log('PASS EDGE OFFLINE windows=2 checks=6 reads=15 reloads=3 confirmations='+confirms);
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
