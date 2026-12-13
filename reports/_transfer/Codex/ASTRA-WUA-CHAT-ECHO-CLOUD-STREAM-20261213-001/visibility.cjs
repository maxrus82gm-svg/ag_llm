// Driver for a temporary Edge profile on the loopback test instance.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [profile,url,out,wid,small,large,config,baseline]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+\/#chat$/.test(url))throw Error('loopback required');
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
 const sel = 'webAlarm.ordinaryChatSelection';
 async function page(cid){
   const {targetId}=await call('Target.createTarget',{url:'about:blank',newWindow:true});
   sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
   await call('Page.enable');
   await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1040,deviceScaleFactor:1,mobile:false});
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'localStorage.setItem('+JSON.stringify(sel)+','+JSON.stringify(JSON.stringify({workspace:wid,chat:cid}))+')'});
   await call('Page.navigate',{url});
   await wait('cloud model','return el("#chatSend")&&!el("#chatSend").disabled&&el("#chatModel").textContent.includes("GigaChat")',150);
   await pause(500);
 }
 await page(small);
 const a=sessionId,mid=config,owner=large,selModel='[data-model-id="'+mid+'"]';
 await dom('const f=el("#chatInput");f.value="Новый черновик";f.dispatchEvent(new Event("input"));el("#chatModelPick").click()');
 sessionId=undefined;
 const {targetId}=await call('Target.createTarget',{url:'about:blank',newWindow:true});
 const b=sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
 await call('Page.enable');
 await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1040,deviceScaleFactor:1,mobile:false});
 await call('Page.navigate',{url:url.replace('#chat','#evm')});
 const pickProfile=id=>'const pick=el("#treeOwner");pick.value="'+id+'";pick.dispatchEvent(new Event("change"))';
 const card='.api-branch .ccard[data-connection*="'+mid+'"]';
 const chk=card+' .api-quick input';
 const click=async selector=>dom('el('+JSON.stringify(selector)+').click()');
 await wait("directory",'return el("#treeOwner")?.innerText.includes("Личный")');
 await dom(pickProfile(owner));
 await wait("branch",'return !!el('+JSON.stringify(card)+')');
 await click('.api-branch .branch-toggle');
 await click(card+' .copen');
 await wait('quick','return el('+JSON.stringify(chk)+')?.checked');
 await dom('el('+JSON.stringify(chk)+').scrollIntoView({block:"center"})');
 await shot("visible");
 async function observe(name,listed,disabled,hidden){
   sessionId=a;
   await pause(450);
   await dom('if(el("#chatModelMenu").hidden)el("#chatModelPick").click()');
   const get='return ({note:el("#chatComposerNote").innerText,pick:el("#chatModel").textContent,disabled:el("#chatSend").disabled,listed:!!el('+JSON.stringify(selModel)+'),draft:el("#chatInput").value==="Новый черновик"})';
   let state;
   for(let i=0;i<45;i++){
     state=await dom(get);
     if(state.listed===listed&&state.disabled===disabled&&(!hidden||baseline==="1"||state.note.includes("по-прежнему")))break;
     await pause(130)
   }
   console.log("VIS",name,JSON.stringify(state));
   await shot(name);
   if(state.listed!==listed||state.disabled!==disabled||!state.draft||(!disabled&&!state.pick.includes('GigaChat')))throw Error(name);
   if(baseline!=="1"&&state.note.includes("по-прежнему")!==hidden)throw Error('message '+name);
   sessionId=b
 }
 await observe("before",true,false,false);
 await click(chk);
 await wait('saved','return el('+JSON.stringify(chk)+')?.checked===false&&!el('+JSON.stringify(chk)+').disabled');
 await shot("tree");
 await observe("hidden",false,false,true);
 await dom(pickProfile("main"));await observe("profile",false,false,false);
 await dom(pickProfile(owner));await observe("again",false,false,true);
 await dom('const c=el('+JSON.stringify(card)+');if(c.querySelector(".copen").getAttribute("aria-expanded")==="false")c.querySelector(".copen").click()');
 await click(card+' .mcard-actions [aria-pressed=true]');
 await observe("disabled",false,true,false);
 if(baseline!=="1"){
   await click(card+' .mcard-actions [aria-pressed=false]');
   await observe("enabled",false,false,true);
   sessionId=a;
   await click('#chatModelMenu [data-model-id]');
   await wait("saved another model",'return el("#chatModel").textContent.includes("37B-A3")&&!el("#chatSend").disabled');
   await click('#chatModelPick');
   await wait('another visible','return !!el("#chatModelMenu [data-model-id]")');
   const choice=await dom('return {hiddenAbsent:!el('+JSON.stringify(selModel)+'),draft:el("#chatInput").value==="Новый черновик",other:el("#chatModel").textContent.includes("37B-A3")}');
   console.log("OTHER",JSON.stringify(choice));
   if(!choice.hiddenAbsent||!choice.draft||!choice.other)throw Error('reselection');
   await shot('other');
   sessionId=b;
   await click(chk);
   sessionId=a;
   await wait('returned to list','return !!el('+JSON.stringify(selModel)+')&&el("#chatModel").textContent.includes("37B-A3")');
   await shot("returned");
   console.log("PASS restored visibility without automatic switch");
 }
 console.log('PASS 2 windows no messages');
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
