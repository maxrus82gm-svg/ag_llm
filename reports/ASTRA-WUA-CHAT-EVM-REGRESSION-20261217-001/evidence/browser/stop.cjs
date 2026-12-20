// H84/H86. Only use with the isolated browser.py loopback fixture.
// One browser launch per trial. Never retry a failed trial automatically.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [profile,url,out,wid,small,large,config,baseline]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+\/#chat$/.test(url))throw Error('loopback required');
if(!process.env.CODEX_REVIEW_SANDBOX||path.resolve(profile)!==path.resolve(process.env.CODEX_REVIEW_SANDBOX,'edge')||
   !/^edge[a-z0-9]+BenchStop/i.test(path.basename(out))||fs.existsSync(profile))throw Error('fresh fixture required');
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
       const current=el('#chatColibriPartial'), boxRect=box.getBoundingClientRect();
       const state=[Math.round(box.scrollTop),box.scrollHeight,box.clientHeight,!current.hidden,Math.round(current.getBoundingClientRect().top-boxRect.top),
         !!ms.self,!!ms.first,el('#chatTurnCancel').disabled,chatTurn.state,chat.viewport?.anchor?.follow];
       if(!p.track||JSON.stringify(p.track.at(-1)?.state)!==JSON.stringify(state)){
         (p.track??=[]).push({ms:Math.round(performance.now()-t),state});
       }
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

 await page(large);
 console.log('BROWSER',(await call('Browser.getVersion')).product);
 const input='Stop 🌱', answer='Начало 🌱 large-cold';
 await dom('('+runProbe.toString()+')('+JSON.stringify(input)+','+JSON.stringify(answer)+',false)');
 await wait('first public content','return probe.ms.self&&probe.ms.first&&!el("#chatTurnCancel").disabled');
 console.log('TRACE',await dom('return JSON.stringify({ms:probe.ms,track:probe.track,posts:probe.posts})'));
 await wait('confirmed prefix','return el("#chatRecovery").innerText.includes("Подтверждена")');
 await dom('window.stopAt=performance.now();el("#chatTurnCancel").click()');
 await wait('stop receipt','return chatTurn.state==="UNKNOWN"');
 const receipt=await dom('return performance.now()-stopAt');
 await wait('owner return','return probe.ms.post_receipt&&!chatTurn.busy');
 const owner=await dom('return performance.now()-stopAt');
 await wait('draft','return el("#chatColibriPartialLabel").innerText.includes("черновик")');
 const fresh='новый ввод 🌱';
 await dom('const f=el("#chatInput");f.value='+JSON.stringify(fresh)+';f.dispatchEvent(new Event("input",{bubbles:true}))');
 const posts=await dom('return probe.posts');
 const origin=await dom('return performance.timeOrigin');
 console.log('F5 command ms',Date.now());
 await call('Page.reload',{ignoreCache:true});
 await wait('restored','return performance.timeOrigin!=='+origin+'&&el("#chatColibriPartialLabel")?.innerText.includes("черновик")&&chatTurn.state==="UNKNOWN"&&!chat.historyRefresh');
 const result=await dom('return {text:el("#chatColibriPartial").innerText,draft:el("#chatInput").value,rows:chat.viewport.total,answer:el("#chatHistory").innerText.includes("закончено"),resends:performance.getEntriesByType("resource").filter(e=>new URL(e.name).pathname.endsWith("/turns")).length}');
 if(posts!==1||result.resends!==0||result.draft!==fresh||result.text!==answer||result.rows!==225||result.answer)throw Error('damaged restart '+JSON.stringify(result));
 await shot('recovered');
 await dom('Object.defineProperty(navigator,"clipboard",{value:{writeText:async t=>{window.copied=t}},configurable:true});el("#chatCopyPartial").click()');
 await wait('copy whole draft','return window.copied==='+JSON.stringify(answer));
 const checks=[];
 for(const fault of ['denied','wrong','broken','history']){
   const bad=await call('Runtime.evaluate',{expression:'('+ (async function faultCheck(fault){
     const key=turnScope(),saved=localStorage.getItem(key),state=JSON.parse(saved);
     const original=window.fetch,history=document.getElementById('chatHistory');
     let lookups=0;
     localStorage.setItem(key,JSON.stringify({key:state.key,model:state.model,text:state.text}));
     const input=document.getElementById('chatInput').value;
     window.fetch=async(path,opts)=>{
       if(path.includes('/messages')&&fault==='history')throw new TypeError('no history');
       if(!path.includes('/by-key/'))return original(path,opts);
       lookups++;
       if(fault==='denied')return new Response(JSON.stringify({error:{code:'access_denied'}}),{status:403});
       if(fault==='broken')return new Response('{}',{status:200});
       const actual=await (await original(path,opts)).json();
       return new Response(JSON.stringify({...actual,idempotency_key:'other-key'}),{status:200});
     };
     try{
       document.getElementById('chatError').textContent='';
       await loadChatHistory(false);
       return {lookups,refusal:!!document.getElementById('chatError').textContent,
         accepted:!!turnPending()?.accepted,kept:input===document.getElementById('chatInput').value,
         stillSame:state.key===turnPending()?.key,foreign:history.innerText.includes('other-key')};
     }finally{window.fetch=original;localStorage.setItem(key,saved)}
   }).toString()+')('+JSON.stringify(fault)+')',awaitPromise:true,returnByValue:true});
   const item=bad.result.value;
   console.log('CONTROL',fault,JSON.stringify(item));
   if(!item||!item.refusal||item.accepted||!item.kept||!item.stillSame||item.foreign||item.lookups!==(fault==='history'?0:1))throw Error('missing refusal '+fault);
   checks.push({fault,...item});
 }
 console.log('STOP',JSON.stringify({receipt,owner,posts,result,checks}));
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify({receipt,owner,posts,result,checks},null,2)+'\n',{flag:'wx'});
}
test().catch(async err=>{
 try{console.log('TRACE',await dom('return JSON.stringify({ms:probe.ms,track:probe.track,posts:probe.posts})'));await shot("failure")}catch(_){}
 console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;
 if(ws)call('Browser.close',{}).catch(()=>{});
 clearTimeout(timer);
 if(child.exitCode===null){const cleanup=setTimeout(()=>child.kill(),3000);child.once('exit',()=>clearTimeout(cleanup))}

});
