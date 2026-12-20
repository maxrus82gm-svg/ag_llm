// H84/H86. Only use with the isolated browser.py loopback fixture.
// One browser launch per trial. Never retry a failed trial automatically.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [profile,url,out,wid,small,large,config,baseline]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+\/#chat$/.test(url))throw Error('loopback required');
if(!process.env.CODEX_REVIEW_SANDBOX||path.resolve(profile)!==path.resolve(process.env.CODEX_REVIEW_SANDBOX,'edge')||
   !/^edge[a-z0-9]+BenchNetwork/i.test(path.basename(out))||fs.existsSync(profile))throw Error('fresh fixture required');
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
let ws, netSession;
const cdp={reason:'ConnectionClosed',failed:0,continued:0,newDocument:false,requests:0}, loadInfo=new Map();
let oldLoader, newLoader;
function onmessage({data}){
 const payload=JSON.parse(data);
 if(netSession&&payload.sessionId===netSession){
   const p=payload.params;
   if(payload.method==='Network.requestWillBeSent'){
     if(p.type==='Document'&&p.loaderId!==oldLoader)newLoader=p.loaderId;
     if(p.request.url.includes('/turns/by-key/'))loadInfo.set(p.requestId,p.loaderId);
   }
   if(payload.method==='Fetch.requestPaused'){
     const target=new URL(p.request.url),params={requestId:p.requestId};
     const eligible=p.request.method==='GET'&&target.origin===new URL(url).origin&&target.hostname==='127.0.0.1'&&
       !!newLoader&&newLoader!==oldLoader&&loadInfo.get(p.networkId)===newLoader;
     let action='Fetch.continueRequest';
     if(eligible)cdp.requests++;
     if(eligible&&!cdp.failed){
       cdp.failed++;cdp.newDocument=true;cdp.method=p.request.method;cdp.at=Date.now();
       params.errorReason=cdp.reason;action='Fetch.failRequest';
       console.log('CDP fail',JSON.stringify(cdp));
     }else cdp.continued++;
     call(action,params,netSession).catch(()=>{cdp.protocolError={action,eligible,time:Date.now()}});
   }
 }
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
 if(name==='post'){
   const fact=await dom('const sc=el("#chatScroll"),r=chat.echo?.getBoundingClientRect();return {visibility:document.visibilityState,focus:document.hasFocus(),posts:probe.posts,request:!!probe.request,ms:probe.ms,frames:frameAudit.frames,id:chat.chat,scroll:sc.scrollTop,tail:sc.scrollHeight-sc.clientHeight-sc.scrollTop,echo:r&&[r.top,r.bottom],losses:frameAudit.losses}');
   console.log('POST_TIMEOUT',JSON.stringify(fact));
 }
 throw Error(name)
}
async function shot(name){
 const image=await call('Page.captureScreenshot',{format:'png'});
 fs.writeFileSync(path.join(out,name+'.png'),Buffer.from(image.data,'base64'),{flag:'wx'})
}
// Monitor the selected sidebar row and the message surface independently.
// A navigation gets a new observer. Do not copy any message or draft text.
function monitorChatFrames(){
  const state=window.frameAudit={frames:0,losses:[],observed:{sidebar:0,history:0,stream:0},changes:[]};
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
    // The active reply is rendered beside the saved list. Record both;
    // never suppress the original list/row loss assertion.
    const stream=['chatColibriPartial','chatColibriReasoning'].some(id=>{
      const n=document.getElementById(id);
      if(!n?.textContent)return false;
      const r=n.getBoundingClientRect();
      return r.width>0&&r.height>0&&r.bottom>bounds.top&&r.top<bounds.bottom;
    });
    if(stream)state.observed.stream++;
    if(active!==id){active=id;seen=false;prior=null;reason='selection'}
    const fact={time:Math.round(performance.now()),id,reason,top:sc.scrollTop,
      first:current?.dataset.message,offset:current?current.getBoundingClientRect().top-bounds.top:null,
      sidebar,history,stream,epoch:chat.epoch,mounted:rows.length};
    if(prior!==sidebar+'/'+history+'/'+stream){
      state.changes.push(fact);
      prior=sidebar+'/'+history+'/'+stream;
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

async function test(){
 const f=path.join(profile,'DevToolsActivePort');
 for(let i=0;i<220&&!fs.existsSync(f);i++)await pause(100);
 const [port,addr]=fs.readFileSync(f,'utf8').trim().split(/\r?\n/);
 if(!/^\d+$/.test(port)||!addr.startsWith('/devtools/browser/'))throw Error('port');
 ws=new WebSocket('ws://127.0.0.1:'+port+addr);
 ws.onmessage=onmessage;
 await new Promise((ok,fail)=>{ws.onopen=ok;ws.onerror=fail});
 const sel = 'webAlarm.ordinaryChatSelection';
 function installProbe(){
   const out=window.moves=[];
   const sc=()=>document.getElementById('chatScroll');
   function note(reason){
     const box=sc(),v=chat.viewport;
     if(!v||!box)return;
     const r=chat.echo?.getBoundingClientRect();
     const g=[box.scrollTop,box.scrollHeight-box.scrollTop-box.clientHeight,box.clientHeight,v.paintedTop,v.anchor?.follow,v.scrolling,v.resize,Math.round(r?.top||0),Math.round(box.getBoundingClientRect().bottom)];
     if(out.length&&out.at(-1).slice(2).join()===g.join())return;
     out.push([Math.round(performance.now()),reason,...g]);
   }
   for(const name of ['chatEcho','renderTurnComposer','paintChatRows','showTurn','renderColibriProgress','rememberChatAnchor','sendTurn']){
     const real=window[name];
     window[name]=function(...args){
       note(name+' in');
       const r=real.apply(this,args);note(name+' out');return r;
     };
   }
   window.addEventListener('scroll',()=>note('scroll'),true);
   const request=window.fetch.bind(window);
   window.fetch=(url,options)=>{
     if(options?.method==='POST'&&String(url).endsWith('/turns'))return new Promise(()=>{});
     return request(url,options)
   };
 }
 async function page(cid){
   const {targetId}=await call('Target.createTarget',{url:'about:blank',newWindow:true});
   sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
   await call('Page.enable');
   await call('Page.bringToFront');
   await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1040,deviceScaleFactor:1,mobile:false});
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'localStorage.setItem('+JSON.stringify(sel)+','+JSON.stringify(JSON.stringify({workspace:wid,chat:cid}))+')'});
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+monitorChatFrames.toString()+')()'});
   await call('Page.addScriptToEvaluateOnNewDocument',{source:"document.addEventListener('DOMContentLoaded',"+installProbe.toString()+")"});
   await call('Page.navigate',{url});
   await wait('cloud model','return el("#chatSend")&&el("#chatModel").textContent.includes("GigaChat")',150);
   await wait('history loaded','return chat.viewport?.rows.size===50&&!chat.historyRefresh&&!chatTurn.checking');
 }
 function runProbe(input,content,button){
     const ms={},t=performance.now(),p=window.probe={ms,start:t,posts:0,history:0,polls:0};
     const at=tag=>{ms[tag]??=+(performance.now()-t).toFixed(2)};
     const native=window.origFetch??=window.fetch.bind(window);
     window.fetch=async (url,opts)=>{
       const path=new URL(url,location.href).pathname;
       const submit=path.endsWith('/turns')&&opts?.method==='POST';
       if(submit){
         at('http');p.posts++;
         crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.parse(opts.body).idempotency_key)).then(buf=>p.request=Array.from(new Uint8Array(buf)).slice(0,8).map(x=>x.toString(16).padStart(2,'0')).join(''));
       }
       if(path.includes('/by-key/'))p.polls++;
       if(path.endsWith('/messages'))p.history++;
       const r=await native(url,opts),get=r.json.bind(r);
       r.json=async()=>{
         const data=await get();
         if(data?.idempotency_key){
            if(data.state!=='ACCEPTING')at('accepted');
            if(submit)at('post_receipt');
            if((data.partial_answer||data.answer||'').includes(content))at('received');
         }
         if(path.endsWith('/messages')&&data?.messages?.some(m=>m.text?.includes(content)))at('history_response');
         return data
       };
       return r
     };
     const box=el('#chatScroll');
     const onscreen=node=>{
       const a=node.getBoundingClientRect(),b=box.getBoundingClientRect();
       return a.height>0&&a.width>0&&a.top<Math.min(innerHeight,b.bottom)&&a.bottom>Math.max(0,b.top)&&document.visibilityState==='visible'
     };
     const visible=(id,fn)=>{
       if(id in ms||!fn())return;
       at(id+'_frame');
       setTimeout(()=>{if(fn())at(id)},0)
     };
     const all=()=>[...box.querySelectorAll('.msg-text')].filter(onscreen);
     function frame(){
       if(window.probe!==p)return;
       visible('self',()=>all().some(n=>n.textContent===input));
       visible('first',()=>all().some(n=>n.textContent.includes(content)));
       visible('full',()=>all().some(n=>n.textContent.includes(content+' · закончено')));
       if(ms.history_response&&ms.full&&p.request&&el('#chatHistory').innerText.includes(content)&&!el('#chatSend').disabled){
         at('settled');p.done=true;return
       }
       requestAnimationFrame(frame)
     }
     const field=el('#chatInput');field.value=input;field.dispatchEvent(new Event('input'));
     at('action');requestAnimationFrame(frame);
     if(button)el('#chatSend').click();
     else field.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}));
 }
 const input="Проверка 84 · сетевой обрыв",answer='Начало 🌱 large-cold';
 let failures=0;
 for(let k=0;k<24;k++){
   await page(large);
   await wait('initial page','return chat.viewport?.rows.size===50&&!el("#chatOlder").hidden');
   await wait('active document','return document.visibilityState==="visible"&&window.frameAudit?.frames>0');
   await pause([0,5,20,45,75,120][k%6]);
   await dom('('+runProbe.toString()+')('+JSON.stringify(input)+','+JSON.stringify(answer)+',false)');
   await pause(500);
   const snap=await dom('return {first:probe.ms.self,posts:probe.posts,trace:window.moves}');
   if(!snap.first||snap.posts!==1)failures++;
   console.log("TRACE",JSON.stringify(snap));
   await dom("localStorage.clear()");
   await call('Page.close');
   sessionId=undefined;
 }
 console.log('TRIALS',24,'FAILED',failures);
 if(failures)throw Error('offscreen');
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;
 if(ws)call('Browser.close',{}).catch(()=>{});
 clearTimeout(timer);
 if(child.exitCode===null){const cleanup=setTimeout(()=>child.kill(),3000);child.once('exit',()=>clearTimeout(cleanup))}

});
