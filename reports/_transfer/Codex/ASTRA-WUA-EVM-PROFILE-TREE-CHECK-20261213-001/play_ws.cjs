// Driver for a temporary Edge profile on the loopback test instance.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [profile,url,out,wire,message]=process.argv.slice(2);
const child=spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',[
 '--headless=new','--disable-gpu','--disable-background-networking','--disable-sync',
 '--disable-component-update','--disable-extensions','--no-first-run','--no-default-browser-check',
 '--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
 '--window-size=1600,1300','--user-data-dir='+profile,'--remote-debugging-address=127.0.0.1','--remote-debugging-port=0','about:blank'
],{windowsHide:true,stdio:['ignore','ignore','pipe']});
child.stderr.pipe(process.stderr);let id=0,pending=new Map(),sessionId,step='edge',confirms=0,clicked=false;
const pause=t=>new Promise(r=>setTimeout(r,t));
const timer=setTimeout(()=>{console.log('deadline',step);child.kill();process.exit(2)},151000);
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
   const accept=clicked&&confirms===0&&p.type==='confirm'&&p.message.startsWith('Отправить одно тестовое сообщение модели ')&&
    p.message.endsWith(' через cloudru? Запрос может тарифицироваться. Автоматического повтора нет.');
   if(accept)confirms++;
   call('Page.handleJavaScriptDialog',{accept});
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
 for(let i=0;i<100&&!fs.existsSync(f);i++)await pause(100);
 const [port,addr]=fs.readFileSync(f,'utf8').trim().split(/\r?\n/);
 if(!/^\d+$/.test(port)||!addr.startsWith('/devtools/browser/'))throw Error('port');
 ws=new WebSocket('ws://127.0.0.1:'+port+addr);
 ws.onmessage=onmessage;
 await new Promise((ok,fail)=>{ws.onopen=ok;ws.onerror=fail});
 step='open tab';const {targetId}=await call('Target.createTarget',{url:'about:blank'});
 sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
 await call('Page.enable');await call('Page.navigate',{url});
 await wait('directory','return [...document.querySelectorAll("#treeOwner option")].some(o=>o.textContent.endsWith("Проверка"))');
 await dom('const sel=el("#treeOwner");sel.value=[...sel.options].find(o=>o.textContent.endsWith("Проверка")).value;sel.dispatchEvent(new Event("change"))');
 const branch='.api-branch[data-profile="cloudru-default"]';
 await wait('provider','return !!el(\''+branch+' .branch-toggle\')');
 await dom('const btn=el(\''+branch+' .branch-toggle\');if(btn.getAttribute("aria-expanded")!=="true")btn.click()');
 const play=branch+' [data-connection*="gigachat4_708b"] .model-play';
 await wait('play','return el(\''+play+'\')?.disabled===false');
 await dom('el(\''+play+'\').click()');
 await wait('preview','return el("#checkScope").textContent.endsWith("ID  "+'+JSON.stringify(wire)+')&&el("#checkMessage").textContent==='+JSON.stringify(message)+'&&!el("#evmCheckSend").disabled');
 await pause(300);
 await shot('preview');
 step='send';clicked=true;
 await dom('el("#evmCheckSend").click()');
 if(confirms!==1)throw Error('no confirmation');
 await wait('result','return el("#evmCheckSend").disabled&&el("#evmCheckOutput").textContent!=="Проверяем…"&&el("#evmCheckOutput").textContent.length>0',890);
 await pause(500);
 await shot('response');
 const reply=await dom('return el("#evmCheckOutput").classList.contains("reply")');
 console.log('preview_exact=true button=evmCheckSend confirms='+confirms+' reply='+reply);
 if(!reply)process.exitCode=1
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
