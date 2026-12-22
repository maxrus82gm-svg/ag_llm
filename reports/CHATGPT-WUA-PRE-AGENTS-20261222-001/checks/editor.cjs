// STANDARD. Only dedicated local test data and fresh profiles.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [wid,url,pid,mid,wire,other,phase]=process.argv.slice(2);
const box=process.env.CODEX_REVIEW_SANDBOX;
if(!box||!['fields','lists'].includes(phase)||!['chrome','edge'].includes(wid))throw Error('fixture');
const profile=path.join(box,phase);
if(fs.existsSync(profile))throw Error('fresh profile required');
if(!/^http:\/\/127\.0\.0\.1:\d+\/#evm$/.test(url))throw Error('loopback required');
const child=spawn(wid==='chrome'?'C:/Program Files/Google/Chrome/Application/chrome.exe':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',[
 '--headless=new','--disable-gpu','--disable-background-networking','--disable-sync',
 '--disable-component-update','--disable-extensions','--no-first-run','--no-default-browser-check',
 '--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
 '--window-size=1600,1300','--user-data-dir='+profile,'--remote-debugging-address=127.0.0.1','--remote-debugging-port=0','about:blank'
],{windowsHide:true,stdio:['ignore','ignore','pipe']});
let ws,id=0,sessionId,step='start';
const pending=new Map();
const pause=t=>new Promise(r=>setTimeout(r,t));
const timer=setTimeout(()=>{console.log('deadline',step);child.kill();process.exit(2)},220000);
function call(method,params={},session=sessionId){
 return new Promise((ok,fail)=>{
   const n=++id;
   pending.set(n,{ok,fail});
   ws.send(JSON.stringify({id:n,method,params,sessionId:session}))
 })
}
const reads=new Map();
function onmessage({data}){
  const payload=JSON.parse(data);
  const p=payload.params;
  if(payload.method==='Network.requestWillBeSent'&&p.request.url.startsWith('http://127.0.0.1:')){
    const path=new URL(p.request.url).pathname;
    reads.set(p.requestId,[p.request.method,path,p.timestamp]);
  }
  if(payload.method==='Network.loadingFailed'||payload.method==='Network.loadingFinished'){
    const r=reads.get(p.requestId);
    if(r&&p.errorText)console.log('CLIENT_END',...r,p.timestamp,p.errorText);
    reads.delete(p.requestId);
  }
  const task=pending.get(payload.id);
  if(task){pending.delete(payload.id);payload.error?task.fail(new Error('protocol')):task.ok(payload.result)}
}
child.on('exit',()=>{if(step!=='exit'){console.log('exit at',step);process.exit(3)}});
async function dom(expression){
 const x=await call('Runtime.evaluate',{awaitPromise:true,expression:'(async()=>{const el=s=>document.querySelector(s),MID='+JSON.stringify(mid)+',PID='+JSON.stringify(pid)+',WIRE='+JSON.stringify(wire)+';'+expression+'})()',returnByValue:true});
 if(x.exceptionDetails)throw Error(x.exceptionDetails.exception?.description?.split('\n')[0]||'DOM');
 return x.result.value
}
async function wait(name,expression,n=100){
 step=name;
 for(let i=0;i<n;i++){if(await dom(expression))return;await pause(150)}
 throw Error(name)
}
async function test(){
 const f=path.join(profile,'DevToolsActivePort');
 for(let i=0;i<220&&!fs.existsSync(f);i++)await pause(100);
 const [port,addr]=fs.readFileSync(f,'utf8').trim().split(/\r?\n/);
 if(!/^\d+$/.test(port)||!addr.startsWith('/devtools/browser/'))throw Error('port');
 ws=new WebSocket('ws://127.0.0.1:'+port+addr);
 ws.onmessage=onmessage;
 await new Promise((ok,fail)=>{ws.onopen=ok;ws.onerror=fail});
 console.log('BROWSER',wid,(await call('Browser.getVersion')).product);
 const click=id=>dom('el("#'+id+'").click()');
 const input=(id,value)=>dom('const f=el("#'+id+'");f.focus();f.value='+JSON.stringify(String(value))+';f.dispatchEvent(new Event("input",{bubbles:true}))');
 const ready='!apiSession.waiting&&!externalApiBusy&&!editor.following';
 const active='!el("#evmSettingsWindow").hidden&&editor.profile===PID&&externalApiState';
 async function check(tag,expression){
   step=tag;
   if(!await dom('return !!('+expression+')'))throw Error(tag);
   console.log('OK',tag)
 }
 async function owner(name){
   await dom('const f=el("#treeOwner");f.value="'+name+'";f.dispatchEvent(new Event("change"))');
   await wait('owner '+name,'return '+ready+'&&apiSession.owner==="'+name+'"')
 }
 async function tab(){
   const {targetId}=await call('Target.createTarget',{url:'about:blank'});
   sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
   await call('Network.enable');await call('Page.enable');await call('Page.bringToFront');
   await call('Page.navigate',{url});
   await wait('directory','return !!document.querySelector("#treeOwner option[value=main]")');
   await check('second profile available','[...el("#treeOwner").options].some(o=>o.value==='+JSON.stringify(other)+')');
   return sessionId
 }
 async function open(which='conn'){
   await dom('await openConstructor(null,"'+which+'",false,PID)');
   await wait('editor '+which,'return !!('+active+'&&'+ready+'&&evm.tab==="'+which+'")')
 }
 async function save(id='externalApiSave'){
   const old=await dom('return editor.revision');
   await click(id);
   await wait('store '+id,'return !externalApiBusy&&!editor.dirty&&editor.revision==='+Number(old+1));
   await pause(200)
 }
 const a=await tab();
 await owner('main');
 if(phase==='fields'){
 await open();
 const rect=await dom('const r=el("#externalApiName").getBoundingClientRect();return {x:r.left+12,y:r.top+r.height/2}');
 const mouse=(type,p,buttons)=>call('Input.dispatchMouseEvent',{type,button:'left',buttons,clickCount:1,...p});
 const bg={x:5,y:8};
 await mouse('mousePressed',rect,1);await mouse('mouseMoved',bg,1);await mouse('mouseReleased',bg,0);
 await check('drag outside',active);
 await mouse('mousePressed',bg,1);await mouse('mouseReleased',bg,0);
 await check('background',active);
 await click('evmTabMore');
 const time='externalApiTimeout',limit='evmSetDiagLimit';
 await input(time,31);await input(time,30);
 await check('undo','!editor.dirty');
 await input(limit,1001);await input(time,31);await input(time,30);
 await click('externalApiCancel');await check('other edit retained','editor.dirty&&el("#apiDecision").open');
 await click('apiStay');await input(limit,1000);
 await check('reverted both','!editor.dirty');
 for(const [field,low,high] of [[time,5,120],[limit,200,4000]]){
   for(const v of [low-1,low,high+1,high]){
     const good=v>=low&&v<=high;
     await input(field,v);
     const invalid='el("#'+field+'").getAttribute("aria-invalid")==="true"';
     const exact='Number(el("#'+field+'").value)==='+v;
     const error='[String('+low+'),String('+high+')].every(x=>el("#evmSetError").textContent.replace(/\\s/g,"").includes(x))';
     for(const [key,num] of [['Enter',13],['Tab',9]]){
       for(const type of ['keyDown','keyUp'])await call('Input.dispatchKeyEvent',{type,key,code:key,windowsVirtualKeyCode:num});
       await check(field+' '+key+' '+v,exact+'&&'+(good?'!('+invalid+')':'('+invalid+')&&'+error));
     }
     await dom('el("#'+field+'").focus();el("#'+field+'").blur()');
     if(good)await save();else await click('externalApiSave');
     await check(field+' save '+v,exact+'&&'+(good?'!editor.dirty':'editor.dirty&&'+error))
   }
 }
 await input(time,30);await input(limit,1000);await save();
 await click('externalApiCancel');await check('explicit close','el("#evmSettingsWindow").hidden');
 const b=await tab();
 await wait('second main','return apiSession.owner==="main"&&!apiSession.waiting');
 for(const [title,action] of [['Stay','apiStay'],['Discard','apiDiscard'],['No disk','apiDecisionSave'],['Saved once','apiDecisionSave']]){
   sessionId=b;await open();await input('externalApiName',title);await click('evmTabMore');
   sessionId=a;await owner(other);
   sessionId=b;await wait('decision '+title,'return el("#apiDecision").open');
   await click(action);
   const keep=title==='Stay'||title==='No disk';
   await wait('finish '+title,'return '+ready+'&&!el("#apiDecision").open&&apiSession.owner==="'+(keep?'main':other)+'"');
   await check(title,'evm.tab==="more"&&editor.dirty==='+keep+(keep?'&&el("#externalApiName").value==='+JSON.stringify(title):'')+(title==='No disk'?'&&!!el("#evmSetError").textContent':''));
   await click('externalApiCancel');if(keep)await click('apiDiscard');
   await wait('closed','return el("#evmSettingsWindow").hidden');
   sessionId=a;await check('peer '+title,'apiSession.owner==='+JSON.stringify(other));
   await owner('main');
   sessionId=b;await wait('main again','return apiSession.owner==="main"&&'+ready);
 }
 await open();
 await check('saved in source','el("#externalApiName").value==="Saved once"');
 await input('externalApiName','Verified profile');await save();await click('externalApiCancel');
 console.log('PASS fields',wid);return
 }
 await wait('cards','return !!cardData(MID)&&!!entryOf(cardData(MID).connection_id)');
 await dom('toggleFavorite(cardData(MID).connection_id)');
 await wait('favorite saved','return !evm.viewSaving&&favorites().includes(cardData(MID).connection_id)');
 const state='const c=cardData(MID),m=apiSession.directory.models[MID],p=apiSession.directory.profiles[PID],nodes=[...document.querySelectorAll("[data-connection]")].filter(x=>x.dataset.connection===c.connection_id&&x.hasAttribute("data-section"));';
 async function inspect(name,mask,enabled=true){
   step=name;
   await wait('sync '+name,'return !!cardData(MID)&&apiSession.directory?.profiles?.[PID]?.enabled==='+enabled+'&&'+ready);
   const val=await dom(state+'return {mask:[m.chat,m.blueprints,m.overview],fav:favorites().includes(c.connection_id),verified:isVerified(c.api),reason:c.api.reason,sections:nodes.map(n=>n.dataset.section),icons:nodes.map(n=>n.querySelector("[data-api]")?.dataset.api),params:m.params_billion??null,cardParams:c.params_billion??null}');
   console.log('VIEWS',name,JSON.stringify(val));
   if(!val.fav||JSON.stringify(val.mask)!==JSON.stringify(mask)||Boolean(val.sections.includes("favorites"))!==mask[2]||Boolean(val.sections.includes("api"))!==mask[2])throw Error('visibility '+name);
   if(mask[2]&&(new Set(val.icons).size!==1||!val.icons[0]))throw Error('indicators');
   if(val.params!==val.cardParams||(!enabled&&val.reason!=="MODEL_DISABLED"))throw Error('card '+name);
   if(['initial','hidden','restored'].includes(name)&&!val.verified)throw Error('lost verification '+name);
   await open('model');
   if(val.verified)await check('editor confirmed '+name,'!!el("#apiRows .api-ok")');
   const flags=await dom('const row=[...el("#apiRows").children].find(r=>r.querySelector(".api-title")?.title===WIRE);return [...row.querySelectorAll("input")].slice(1).map(i=>i.checked)');
   if(JSON.stringify(flags)!==JSON.stringify(mask))throw Error('flags '+name);
   await click('externalApiCancel');
   await dom('await showView("chat");await openPicker()');
   await wait('picker','return !picker.busy&&chatTurn.models.length>0');
   const chat=await dom('const f=[...el("#chatModelMenu").querySelectorAll("[data-model-id]")].find(n=>n.dataset.modelId===MID);return {shown:!!f,disabled:f?.disabled,icon:f?.querySelector("[data-api]")?.dataset.api}');
   if(name==='initial'){
     await dom('[...el("#chatModelMenu").querySelectorAll("[data-model-id]")].find(n=>n.dataset.modelId===MID).click()');
     await wait('selected','return chatTurn.model===MID&&!picker.busy');
     await input('chatInput','New message');
     await pause(300)
   }
   if(name==='hidden'){
     await check('retained selection','chatTurn.model===MID&&el("#chatInput").value==="New message"');
     await check('visibility note','el("#chatComposerNote").textContent.includes("скрыта из списка")')
   }
   await dom('closePicker(false);await showView("blueprint");await window.UltraBlueprint.open();el("#bpAdd").click()');
   await pause(350);
   const bp=await dom('return [...el("#bpExecutor").options].filter(o=>o.value.includes(MID)||o.textContent.includes(WIRE)||o.textContent.includes("37B")).map(o=>({disabled:o.disabled}))');
   console.log("LISTS",name,JSON.stringify({chat,bp}));
   if(Boolean(bp.length)!==mask[1]||!enabled&&bp.some(o=>!o.disabled))throw Error('Blueprint '+name);
   if(chat.shown&&chat.icon!==val.icons[0])throw Error('chat indicator '+name);
   if((enabled&&chat.shown!==mask[0])||(!enabled&&chat.shown&&!chat.disabled))throw Error('chat list '+name);
   await dom('await showView("evm")');
   await wait('return to EVM','return !!cardData(MID)&&!evm.loading');
 }
 async function set(mask){
   await open('model');
   for(let i=0;i<3;i++)await dom('const row=[...el("#apiRows").children].find(r=>r.querySelector(".api-title")?.title===WIRE),f=row.querySelectorAll("input")['+(i+1)+'];if(f.checked!=='+mask[i]+')f.click()');
   await save();await click('externalApiCancel')
 }
 async function reload(){
   const old=await dom('return performance.timeOrigin');
   await call('Page.reload',{ignoreCache:true});await pause(600);
   await wait('reload','return performance.timeOrigin!=='+old+'&&!!document.querySelector("#treeOwner option[value=main]")&&apiSession.owner==="main"&&!apiSession.waiting&&!!cardData(MID)')
 }
 const all=[true,true,true],hidden=[false,false,false];
 await inspect('initial',all);
 await set(hidden);await reload();await inspect('hidden',hidden);
 await set(all);await reload();await inspect('restored',all);
 for(const enabled of [false,true]){
   await open();await save('externalApiToggle');await click('externalApiCancel');await reload();
   await inspect(enabled?'enabled':'disabled',all,enabled)
 }
 console.log('PASS editor',wid);
}
test().catch(err=>{console.error('failed at',step,err);process.exitCode=1}).finally(async()=>{
  console.log('CLIENT_CLOSE',...reads.values());step='exit';sessionId=undefined;
 if(ws)call('Browser.close',{}).catch(()=>{});
 clearTimeout(timer);
 if(child.exitCode===null){const cleanup=setTimeout(()=>child.kill(),3000);child.once('exit',()=>clearTimeout(cleanup))}

});
