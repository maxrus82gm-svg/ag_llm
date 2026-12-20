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
    const block=document.querySelector('#chatColibriProgress');
    const on=n=>{const r=n?.getBoundingClientRect();return !!r&&r.width>0&&r.height>0&&r.bottom>bounds.top&&r.top<bounds.bottom};
    const stream=on(block)&&!block.hidden&&['chatColibriPartial','chatColibriReasoning'].some(id=>{
        const item=document.getElementById(id);
        return on(item)&&!!item.innerText.trim();
    });
    const stage=window.flowStage||'start';
    const loading=!!chat.historyRefresh;
    const generation=chat.epoch;
    if(active!==id){active=id;seen=false;prior=null;reason='selection'}
    const fact={time:Math.round(performance.now()),id,reason,top:sc.scrollTop,
      first:current?.dataset.message,offset:current?current.getBoundingClientRect().top-bounds.top:null,
      sidebar,history,stream,stage,loading,generation,mounted:rows.length};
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
 await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+monitorChatFrames.toString()+')()'});
 await call('Page.navigate',{url});
 const proof={browser,version:(await call('Browser.getVersion')).product};
 await wait('initial', 'return el("#chatSend")&&!el("#chatSend").disabled&&!!apiSession.session&&!!limitState');
 await dom('chooseApiProfile("main","",true)');
 await wait('profile', 'return apiSession.owner==="main"&&!apiSession.waiting');
 const fill=(text,send=false)=>dom('const f=el("#chatInput");f.value='+JSON.stringify(text)+';f.dispatchEvent(new Event("input"));'+(send?'el("#chatSend").click()':''));
 const [local,cloud]=process.argv.slice(-2);
 const check=(name,ok,extra)=>{if(!ok)throw Error(name+' '+JSON.stringify(extra)); console.log('PASS',name);proof[name]=extra||true};
 const select=async id=>{
   await dom('window.openAt=performance.now();el("#chatModelPick").click()');
   const selector='[data-model-id="'+id+'"]';
   await wait('model available '+id.slice(0,8),'return !!el("#chatModelMenu").querySelector('+JSON.stringify(selector)+')&&!el("#chatModelMenu").querySelector('+JSON.stringify(selector)+').disabled');
   await dom('const b=el("#chatModelMenu").querySelector('+JSON.stringify(selector)+');window.switchTiming={click:performance.now()};'+
     'b.onclick().then(()=>{window.switchTiming.confirmed=performance.now()})');
   await wait('model saved','return chatTurn.model==='+JSON.stringify(id)+'&&!picker.busy&&!!window.switchTiming?.confirmed');
   const timing=await dom("const v=performance.getEntriesByType('resource').filter(x=>new URL(x.name).pathname.endsWith('/model')&&x.startTime>=window.openAt);return {total:window.switchTiming.confirmed-window.openAt, click:window.switchTiming.confirmed-window.switchTiming.click, menu:window.switchTiming.click-window.openAt,http:v.map(x=>x.duration)}");
   console.log('SWITCH_TIME',JSON.stringify({route:id===local?'local':'api',...timing}));
   return timing;

 };
 const reload=async tag=>{
   const old=await dom('return performance.timeOrigin');
   console.log('VISIBILITY',JSON.stringify(await dom('return frameAudit')));
   await call('Page.reload',{ignoreCache:true});await pause(600);
   await wait(tag,'return performance.timeOrigin!=='+old+'&&el("#chatColibriPartial")?.textContent.includes("Qwen")&&el("#chatInput").value==="Дальше"&&chat.viewport?.total===3',115);
 };
 await fill('API start',true);
 await wait('API posted','return !chatTurn.busy&&!turnPending()&&chat.viewport?.total===2&&!!el("#chatHistory").innerText.includes("Cloud first")');
 proof.toLocal=await select(local);
 await fill('Local request',true);
 await wait('partial and reasoning','return el("#chatColibriPartial")?.textContent.includes("Qwen")&&!el("#chatColibriDetails").hidden');
 await fill('Дальше');
 const stages=await dom('const d=el("#chatColibriDetails"),sc=el("#chatScroll");d.open=false;sc.scrollTop-=85;return [el("#chatModelPick").innerText,el("#chatComposerNote").innerText,el("#chatColibriPartial").innerText.length,el("#chatColibriReasoning").innerText.length,sc.scrollTop]');
 check('localStatus',stages[0].includes('CUDA')&&!stages[1].includes('каталоге аккаунта')&&stages[2]>0,stages);
 await pause(450);await shot('during');
 await dom('el("#chatColibriDetails").open=true');
 await pause(300);
 const retained=await dom('return el("#chatScroll").scrollTop');
 check('anchor',Math.abs(stages[4]-retained)<2,[stages[4],retained]);
 console.log('VISIBILITY',JSON.stringify(await dom('return frameAudit')));
 await dom('window.flowStage="navigate-second";selectChat('+JSON.stringify(second)+')');
 await wait('empty peer','return chat.chat==='+JSON.stringify(second)+'&&!el("#chatHistory").innerText.includes("Local request")&&!el("#chatInput").value');
 await dom('window.flowStage="navigate-first";selectChat('+JSON.stringify(first)+')');
 await wait('back to stream','return chat.chat==='+JSON.stringify(first)+'&&el("#chatColibriPartial").textContent.includes("Qwen")&&el("#chatInput").value==="Дальше"');
 await dom('window.flowStage="back-confirmed"');await reload('F5 one');
 await reload('F5 two');
 await wait('restored local settings','return !!limitState?.caps?.standard&&limitState.caps.window===128000&&!el("#chatThinkQuick").hidden',65);
 check('short status',await dom('return !el("#chatTurnStatus").textContent.includes("tgt_")&&el("#chatTokensHint").textContent.includes("128")'));
 await shot('twice');
 fs.writeFileSync(path.join(out,'release'),'ok',{flag:'wx'});
 await wait('local full','return !turnPending()&&chat.viewport?.total===4&&!chat.historyRefresh');
 proof.toAPI=await select(cloud);
 check('draft',await dom('return el("#chatInput").value==="Дальше"'));
 await dom('el("#chatSend").click()');
 await wait('API again','return !chatTurn.busy&&chat.viewport?.total===6&&!turnPending()');
 await dom('el("#chatLatest").click()');await pause(340);
 proof.ids=await dom('return [...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1].message_id)');
 await shot('complete');
 const nextDraft=out.includes('LongDraft')?'Aя🌱"\\\n'.repeat(100000):"synthetic draft before changing slots";
 await fill(nextDraft);
 for(const id of [local,cloud,local,cloud]){
   await select(id);
   if(await dom('return el("#chatInput").value')!==nextDraft)throw Error('local/API switch lost draft');
 }

 proof.visibility=await dom('return frameAudit');
 console.log('VISIBILITY',JSON.stringify(proof.visibility));
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(proof,null,2),{flag:'wx'});
 console.log('RESULT',JSON.stringify(proof));
}
test().catch(async err=>{
 console.log('failed at',step,err.code||err.name,err.message);
 try{console.log('state',await dom('return [el("#chatLimitSource")?.textContent,el("#chatSend")?.disabled,el("#chatTurnStatus")?.textContent,limitState?.caps?.usage]'));await shot('failure')}catch{}
 fs.writeFileSync(path.join(out,'release'),'ok');process.exitCode=1
}).finally(async()=>{step='exit';sessionId=undefined;if(ws)call('Browser.close').catch(()=>{});await pause(1600);clearTimeout(timer);if(child.exitCode===null)child.kill()});
