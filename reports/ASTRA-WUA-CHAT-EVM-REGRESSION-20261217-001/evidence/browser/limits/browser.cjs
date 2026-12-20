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
 const check=(name,ok,extra)=>{if(!ok)throw Error(name+' '+JSON.stringify(extra)); console.log('PASS',name);proof[name]=extra||true};
 await dom('el("#studioSettings").open=true');
 await wait("settings menu",'return el("#studioSettings").open&&!el("#generalChats").hidden');
 await dom('el("#generalFilesTab").click()');
 check('files tab',await dom('return el("#generalChats").hidden&&!el("#generalFiles").hidden&&!!el("#studioChatSettings").querySelector("#studioChatStoragePick")'));
 await shot("general");
 check('settings tabs are on top',await dom('return ["#generalChatsTab","#generalFilesTab","#generalStorage"].every(selector=>{const node=el(selector),r=node.getBoundingClientRect();return r.width>0&&r.left>=0&&r.right<=innerWidth&&node.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))})'));
 await dom('el("#generalChatsTab").click();el("#studioSettings").open=false');
 await dom('el("#chatGear").click()');
 await wait('forecast','return !!limitState?.caps?.projection&&el("#chatPreferences").open');
 const stats=await dom('return {proj:limitState.caps.projection,gear:el("#chatGear").nextElementSibling.contains(el("#chatModelPick")),read:el("#chatWindowFields").hidden}');
 check('gear',stats.gear&&!stats.read&&stats.proj.included===2&&stats.proj.model_window===null,stats);
 await dom('el("#chatWindowTokens").value="1000000";el("#chatHistoryLimit").value="32";el("#chatAnswerTokens").value="5000";el("#chatPreferencesSave").click()');
 await wait('persist','return limitState?.caps?.projection?.selected_window===1000000&&limitState.caps.projection.reserve===5000');
 await shot('preferences');
 await dom('el("#chatPrefsClose").click()');
 const val=await dom('const f=el("#chatInput");f.value="к".repeat(510000);f.dispatchEvent(new Event("input"));el("#chatSend").click();const p=turnPending();const value=f.value.length;f.value="Новый черновик 🌱";f.dispatchEvent(new Event("input"));return {value,pending:p?.text?.length,readOnly:f.readOnly}');
 check('instant',val.value===0&&val.pending===510000&&!val.readOnly,val);
 await wait('large response','return !chatTurn.busy&&!turnPending()&&chat.viewport?.total===4',320);
 await wait('new draft still available','return el("#chatInput").value==="Новый черновик 🌱"');
 await dom('el("#chatGear").click()');
 await wait('count four','return limitState?.caps?.projection?.available===4');
 const origin=await dom('return performance.timeOrigin');
 await dom('el("#chatLimitRefresh").click()');
 await wait('usage','return !chat.historyRefresh&&!!limitState?.caps?.projection');
 await dom('el("#chatPrefsClose").click()');
 await call('Page.reload',{ignoreCache:true});await pause(480);
 await wait('profile restored','return typeof chat!=="undefined"&&performance.timeOrigin!=='+origin+'&&apiSession.owner==="main"&&!!limitState?.caps&&chat.viewport?.total===4');
 check('settings F5',await dom('return el("#chatInput").value==="Новый черновик 🌱"&&el("#chatWindowTokens").value==="1000000"&&el("#chatHistoryLimit").value==="32"&&el("#chatAnswerTokens").value==="5000"'));
 await fill('Запрос с отказом 429',true);
 await wait('near 429','return !chatTurn.busy&&el("#chatHistory").innerText.includes("429")');
 const origin2=await dom('return performance.timeOrigin');
 await call('Page.reload',{ignoreCache:true});await pause(520);
 await wait('429 after F5','return performance.timeOrigin!=='+origin2+'&&!!el("#chatHistory")?.innerText.includes("429")');
 await shot('refusal');
 await dom('showView("evm")');
 await wait('EVM access','return !!evm.cards&&!evm.saving');
 await dom('openConstructor(null,"more",false)');
 await wait('editor loaded','return !!apiDirectory()&&apiSession.owner==="main"&&!!editor.baseline&&!apiSession.waiting');
 await dom('selectTab("more");const f=el("#externalApiTimeout");f.focus();f.select()');
 const pt=await dom('const r=el("#externalApiTimeout").getBoundingClientRect();return {x:r.left+16,y:r.top+r.height/2}');
 await call("Input.dispatchMouseEvent",{type:'mousePressed',button:'left',clickCount:1,...pt});
 await call("Input.dispatchMouseEvent",{type:'mouseMoved',button:'left',buttons:1,x:8,y:10});
 await call("Input.dispatchMouseEvent",{type:'mouseReleased',button:'left',clickCount:1,x:8,y:10});
 check("drag outside",await dom('return !el("#evmSettingsWindow").hidden'));
 await call("Input.dispatchMouseEvent",{type:'mousePressed',button:'left',clickCount:1,x:6,y:6});
 await call("Input.dispatchMouseEvent",{type:'mouseReleased',button:'left',clickCount:1,x:6,y:6});
 check("backdrop",await dom('return !el("#evmSettingsWindow").hidden'));
 for(const [field,values] of [['externalApiTimeout',[4,5,120,121]],['evmSetDiagLimit',[199,200,4000,4001]]]){
   for(const [idx,value] of values.entries()){
     const valid=idx===1||idx===2;
     for(const key of ['Enter','Tab','blur']){
       await dom('const f=el("#'+field+'");f.focus();f.value="'+value+'";f.dispatchEvent(new Event("input"));'+(key==='blur'?'f.blur()':''));
       if(key!=='blur'){
         await call('Input.dispatchKeyEvent',{type:'keyDown',key,code:key,windowsVirtualKeyCode:key==='Enter'?13:9});
         await call('Input.dispatchKeyEvent',{type:'keyUp',key,code:key,windowsVirtualKeyCode:key==='Enter'?13:9});
       }
       const res=await dom('const f=el("#'+field+'");return [f.value,f.getAttribute("aria-invalid")]');
       check(field+' '+value+' '+key,res[0]===String(value)&&res[1]===String(!valid),res);
     }
   }
   await dom('const f=el("#'+field+'");f.value="'+(field==='externalApiTimeout'?30:1000)+'";f.dispatchEvent(new Event("input"));f.focus();f.blur()');
 }
 await shot('editor');
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(proof,null,2),{flag:'wx'});
 console.log('ACCEPT SETTINGS');
}
test().catch(async err=>{
 console.log('failed at',step,err.code||err.name,err.message);
 try{console.log('state',await dom('return [el("#chatLimitSource")?.textContent,el("#chatSend")?.disabled,el("#chatTurnStatus")?.textContent,limitState?.caps?.usage]'));await shot('failure')}catch{}
 process.exitCode=1
}).finally(async()=>{step='exit';sessionId=undefined;if(ws)call('Browser.close').catch(()=>{});await pause(1600);clearTimeout(timer);if(child.exitCode===null)child.kill()});
