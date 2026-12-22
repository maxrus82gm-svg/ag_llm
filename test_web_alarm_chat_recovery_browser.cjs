// H84/H86. Only use with the isolated browser.py loopback fixture.
// One browser launch per trial. Never retry a failed trial automatically.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [profile,url,out,wid,small,large,config,baseline]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+\/#chat$/.test(url))throw Error('loopback required');
if(!process.env.CODEX_REVIEW_SANDBOX||path.resolve(profile)!==path.resolve(process.env.CODEX_REVIEW_SANDBOX,'edge')||
   !/^edge[a-z0-9]+Bench(?:Network|Lookup)/i.test(path.basename(out))||fs.existsSync(profile))throw Error('fresh fixture required');
const lookup=path.basename(out).includes('BenchLookup');
const order=path.basename(out).match(/BenchLookup(C[12])/)?.[1];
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
const cdp={reason:lookup?'HTTP503':'ConnectionClosed',failed:0,continued:0,newDocument:false,requests:0}, loadInfo=new Map();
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
       if(lookup){
         action='Fetch.fulfillRequest';
         params.responseCode=503;
         params.responseHeaders=[{name:'Content-Type',value:'application/json'}];
         params.body=Buffer.from(JSON.stringify({error:{code:'turn_storage_unavailable',message:'Temporary lookup failure'}})).toString('base64');
       }else{
         params.errorReason=cdp.reason;action='Fetch.failRequest';
       }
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
 async function page(cid){
   const {targetId}=await call('Target.createTarget',{url:'about:blank',newWindow:true});
   sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
   await call('Page.enable');
   await call('Page.bringToFront');
   await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1040,deviceScaleFactor:1,mobile:false});
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'localStorage.setItem('+JSON.stringify(sel)+','+JSON.stringify(JSON.stringify({workspace:wid,chat:cid}))+')'});
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+monitorChatFrames.toString()+')()'});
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
 await page(large);
 const a=sessionId;
 const input=lookup?"Проверка 83 · восстановить историю":"Проверка 84 · сетевой обрыв",answer='Начало 🌱 large-cold';
 console.log("BROWSER",(await call('Browser.getVersion')).product);
 await wait('initial page','return chat.viewport?.rows.size===50&&!el("#chatOlder").hidden');
 const ids=()=>dom('return [...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1]).map(m=>m.message_id)');
 const initial=await ids(),title=await dom('return el("#chatTitle").innerText');
 const texts=await dom('return [...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1]).map(m=>m.text)');
 await wait('active document','return document.visibilityState==="visible"&&window.frameAudit?.frames>0');
 // C1 holds an older page across Enter. C2 starts that GET after the POST.
 if(order==='C1'){
   await dom('const native=window.fetch.bind(window);window.fetch=async (...args)=>{const r=await native(...args);if(new URL(args[0],location.href).searchParams.has("before"))await new Promise(resolve=>window.releaseOlder=resolve);return r};el("#chatOlder").click()');
   await wait('held before Enter','return typeof window.releaseOlder==="function"');
 }
 await dom('('+runProbe.toString()+')('+JSON.stringify(input)+','+JSON.stringify(answer)+',false)');
 await wait("post",'return probe.ms.self!=null&&!!probe.request&&probe.posts===1');
 const request=await dom('return probe.request');
 let paging;
 if(order){
   const checkEcho=async n=>{
     await wait('pending '+n,'return ('+function echo(count,text){
       const row=chat.echo, box=el('#chatScroll').getBoundingClientRect();
       const saved=JSON.parse(localStorage.getItem(turnScope())||'null');
       const visible=node=>node&&node.getBoundingClientRect().bottom>box.top&&node.getBoundingClientRect().top<box.bottom;
       const status=row?.querySelector('[role="status"]');
       return chat.viewport?.rows.size===count&&saved?.detached&&!saved.accepted&&saved.text===text&&
         row?.dataset.message==='pending-'+saved.key&&row.querySelector('.msg-text')?.textContent===text&&
         status?.textContent==='Отправляется…'&&visible(status)&&visible(row.querySelector('.msg-text'))&&
         el('#chatHistory').querySelectorAll('[data-message^="pending-"]').length===1&&
         !el('#chatInput').readOnly&&!el('#chatInput').value&&probe.posts===1;
     }.toString()+')('+n+','+JSON.stringify(input)+')',35);
   };
   await checkEcho(50);
   await dom('const sc=el("#chatScroll");sc.scrollTop-=250;const r=[...el("#chatHistory").children].find(n=>n.getBoundingClientRect().bottom>=sc.getBoundingClientRect().top);window.anchor06=[r.dataset.message,r.getBoundingClientRect().top]');
   await dom(order==='C1'?'window.releaseOlder()':'el("#chatOlder").click()');
   await wait('100 in A','return chat.viewport?.rows.size===100&&!chat.olderBusy');
   const shift=await dom('return chatNode(anchor06[0]).getBoundingClientRect().top-anchor06[1]');
   paging={order,shift,ids:await ids()};
   if(!Number.isFinite(shift)||Math.abs(shift)>2)throw Error('position A');
   await dom('const sc=el("#chatScroll");sc.scrollTop=sc.scrollHeight');
   await checkEcho(100);
   console.log('PAGING',order,'50+1 -> 100+1 shift',shift);
 }

 sessionId=undefined;
 await page(large);
 const b=sessionId;
 await wait("peer opened",'return chat.viewport?.rows.size>=50&&!el("#chatOlder").hidden');
 const beforeNavigation=await dom('return frameAudit');
 const started=await dom("return performance.timeOrigin");
 if(JSON.stringify((await ids()).slice(0,50))!==JSON.stringify(initial))throw Error("peer ids");
 netSession=b;
 oldLoader=(await call('Page.getFrameTree')).frameTree.frame.loaderId;
 await call('Network.enable');
 // This probe is installed only in window B, only at the subsequent navigation.
 function intercept(){
   const base=window.fetch.bind(window),q=window.lookup83={history:[],lookups:[],posts:0};
   // Arm interception only in the new document. An outstanding request
   // in the old one may be cancelled by F5 while CDP tries to continue it.
   const armed=new Promise(resolve=>{q.arm=resolve});
   window.fetch=async (url,options)=>{
     const path=new URL(url,location.href),verb=options?.method||"GET";
     if(verb==="POST"&&path.pathname.endsWith("/turns"))q.posts++;
     if(verb==="GET"&&path.pathname.includes('/turns/by-key/')){
       q.waiting=true;
       await armed;
       let r;
       try{r=await base(url,options)}
       catch(error){
         q.lookups.push([null,error.name]);q.failure={name:error.name,message:error.message,at:Date.now(),historyCount:q.history.length};
         throw error;
       }
       const result=await r.clone().json();
       q.lookups.push([r.status,result.error?.code||result.state]);
       return r;
     }
     const r=await base(url,options);
     if(verb==="GET"&&path.pathname.endsWith("/messages")){
       const data=await r.clone().json();
       if(path.searchParams.has('before'))q.prefix=data.messages.map(m=>m.text);
       q.history.push({status:r.status,ids:data.messages.map(m=>m.message_id),title:data.chat?.title,older:data.page?.has_more,cursor:data.page?.next_before,before:path.searchParams.get('before')});
     }
     return r;
   }
 }
 await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+intercept.toString()+')()'});
 console.log('F5 command ms',Date.now());await call('Page.reload',{ignoreCache:true});
 await wait('first lookup in new document','return performance.timeOrigin!=='+started+'&&window.lookup83?.waiting===true',35);
 if(!newLoader||newLoader===oldLoader||cdp.requests||cdp.continued)throw Error('wrong document');
 await call('Fetch.enable',{patterns:[{urlPattern:'*/turns/by-key/*',requestStage:'Request'}]});
 await dom('lookup83.arm();delete lookup83.arm');
 await wait('after F5','return performance.timeOrigin!=='+started+'&&window.lookup83?.lookups.length>=2&&el("#chatTurnCheck")&&!el("#chatTurnCheck").disabled',42);
 const navigation={from:started,to:await dom('return performance.timeOrigin')};
 await call('Fetch.disable');
 const after={};
 async function save(tag){
   const record=await dom('return ('+function snapshot(input){
     const q=window.lookup83,h=el('#chatHistory'),sc=el('#chatScroll'),f=el('#chatInput');
     const selection=JSON.parse(localStorage.getItem('webAlarm.ordinaryChatSelection'));
     const scope='webAlarm.ordinaryTurn.'+selection.workspace+'.'+selection.chat;
     const saved=JSON.parse(localStorage.getItem(scope)||'null');
     const rows=[...h.children],raw=rows.filter(n=>!n.dataset.message.startsWith('pending-'));
     const shown=n=>n.getClientRects().length>0&&!n.hidden&&getComputedStyle(n).visibility!=='hidden';
     const box=sc.getBoundingClientRect();
     return {top:sc.scrollTop,height:sc.scrollHeight,viewport:sc.clientHeight,model:el('#chatModel').textContent,oldVisible:raw.filter(n=>shown(n)&&n.querySelector('.msg-text')?.innerText).length,
       ids:[...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1]).map(m=>m.message_id),texts:[...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1]).map(m=>m.text),
       inViewport:raw.some(n=>{const r=n.getBoundingClientRect();return shown(n)&&r.top<box.bottom&&r.bottom>box.top}),
       rows:rows.length,copies:rows.filter(n=>n.querySelector('.msg-text')?.textContent===input).length,
       older:shown(el('#chatOlder'))&&!el('#chatOlder').disabled,title:el('#chatTitle').innerText,
       status:el('#chatTurnCheckResult').innerText,error:el('#chatError').innerText,
       draft:!f.value&&saved?.text===input&&saved.detached===true&&!localStorage.getItem(scope+'.draft'),locked:f.readOnly,
       pending:!!saved?.key,accepted:!!saved?.accepted,localPosts:q.posts,lookups:q.lookups.slice(),elapsed:performance.now()};
   }.toString()+')('+JSON.stringify(input)+')');
   const expected=tag==='after_older'?100:50;
   record.first50Match=JSON.stringify(record.ids.slice(-50))===JSON.stringify(initial)&&JSON.stringify(record.texts.slice(-50))===JSON.stringify(texts);
   record.realTitle=!!title&&record.title===title&&title!=='Загружаем историю…';
   record.correct=record.oldVisible>0&&record.oldVisible<=64&&record.ids.length===expected&&record.older&&record.realTitle&&record.first50Match&&record.inViewport&&record.copies===1;
   if(!record.model.includes("GigaChat"))throw Error("model");
   if(tag==='after_older'){
     const prefix=await dom("return lookup83.prefix");
     record.allTextsMatch=prefix?.length===50&&JSON.stringify(record.texts)===JSON.stringify([...prefix,...texts]);
     record.shift=await dom('return chatNode(window.readAnchor.dataset.message).getBoundingClientRect().top-window.readTop');
     if(!record.allTextsMatch||Math.abs(record.shift)>2)throw Error('earlier content or anchor');
   }
   delete record.texts;
   const {ids:omit,...summary}=record;
   console.log(tag,JSON.stringify(summary));after[tag]=record;
   if(!record.draft||record.accepted||!record.pending||record.localPosts||record.locked)throw Error('invalid pending state '+tag);
   await shot(tag);
 }
 await save('after_reload');
 const lookups=await dom('return lookup83.lookups.length');
 await dom('el("#chatTurnCheck").click()');
 await wait("status checked",'return lookup83.lookups.length>'+lookups+'&&!el("#chatTurnCheck").disabled');
 await save('after_status');
 if(after.after_status.older){
   await dom('const sc=el("#chatScroll");sc.scrollTop-=250;window.readAnchor=[...el("#chatHistory").children].find(n=>n.getBoundingClientRect().bottom>=sc.getBoundingClientRect().top);window.readTop=readAnchor.getBoundingClientRect().top;el("#chatOlder").click()');
   await wait('pagination before refresh','return lookup83.history.some(r=>r.before)&&!el("#chatOlder").disabled');
   await wait('100 original messages','return chat.viewport?.rows.size===100&&!chat.olderBusy');
   await save('after_older');
   // The reader can keep a validated prefix on refresh. Return to the tail first
   // so that the control below measures a fresh page of exactly 50 in both runs.
   await dom('const sc=el("#chatScroll");sc.scrollTop=sc.scrollHeight');
   await wait('back at tail','const sc=el("#chatScroll");return sc.scrollHeight-sc.scrollTop-sc.clientHeight<=1');
 }else console.log('after_older unavailable, no older button');
 const count=await dom('return lookup83.history.length');
 await dom('el("#chatRefresh").click()');
 await wait("manual refresh",'return lookup83.history.length>'+count+'&&chat.viewport?.rows.size>=50&&!el("#chatTurnCheck").disabled');
 await wait('50 original messages','return chat.viewport?.rows.size===50&&!chat.historyRefresh');
 await save('after_refresh');
 const peer=await dom('return lookup83');
 delete peer.prefix;
 console.log("Transport",JSON.stringify({cdp,navigation,error:peer.failure,firstHttp:peer.lookups[1]}));
 const first=lookup?peer.lookups[0].join('/')==='503/turn_storage_unavailable'&&!peer.failure:
   peer.failure?.historyCount===1&&peer.failure.name==='TypeError'&&peer.lookups[0][0]===null;
 if(!first||cdp.failed!==1||cdp.protocolError||!cdp.newDocument||navigation.from===navigation.to||
   peer.lookups[1].join('/')!=='404/turn_not_found')throw Error('fault control');
 if(paging&&JSON.stringify(paging.ids)!==JSON.stringify(after.after_older?.ids))throw Error('different original pages');
 if(peer.history[0].status!==200||JSON.stringify(peer.history[0].ids)!==JSON.stringify(initial)||!peer.history[0].older||peer.history[0].title!==title)throw Error('history control');
 if(peer.history[0].cursor!==initial[0]||peer.history.find(q=>q.before)?.before!==initial[0]||
    peer.history.find(q=>q.before)?.cursor!==after.after_older.ids[0]||!after.after_reload.status)throw Error('cursor or status');
 if(!after.after_refresh.correct)throw Error('refresh control');
 sessionId=a;
 const at=await dom('return {elapsed:performance.now()-probe.start,accepted:probe.ms.accepted,posts:probe.posts}');
 if(at.accepted||at.elapsed>=10000||at.posts!==1)throw Error("admission barrier");
 await wait('stream window A','return el("#chatColibriPartial").innerText.includes("Начало")',130);
 sessionId=b;
 await wait('stream window B','return el("#chatColibriPartial").innerText.includes("Начало")');
 await shot('stream');
 const draft=await dom('const f=el("#chatInput"),s=JSON.parse(localStorage.getItem("webAlarm.ordinaryChatSelection"));window.draftKey="webAlarm.ordinaryTurn."+s.workspace+"."+s.chat+".draft";const cleared=!f.readOnly&&!f.value&&!localStorage.getItem(draftKey);if(cleared){f.value="draft after connection";f.dispatchEvent(new Event("input",{bubbles:true}))}return {cleared,saved:localStorage.getItem(draftKey)===f.value}');
 if(!draft.cleared||!draft.saved)throw Error('draft at acceptance');
 const terminal=[];
 for(const windowId of [a,b]){
    sessionId=windowId;
    await wait('final reply','return el("#chatHistory").innerText.includes("закончено")&&!el("#chatSend").disabled&&!!el("#chatHistory").querySelectorAll(".msg-metrics").length');
    await wait('committed final history','return !!el("#chatHistory").lastElementChild?.querySelector(".msg-metrics")');
    const fact=await dom('const h=el("#chatHistory");return {copies:h.innerText.split('+JSON.stringify(input)+').length-1,answer:h.innerText.split("Начало 🌱 large-cold · закончено").length-1,draft:el("#chatInput").value,cleared:!h.innerText.includes("Отправляется"),posts:window.lookup83?.posts??window.probe.posts}');
    // A provisional DOM row with the answer can precede the messages response.
    // Wait for the committed pair in this window's model, then compare its IDs
    // and order to the actual DOM. browser.py also checks the server and RAW.
    const entered=performance.now();
    await wait('committed ordered pair in window model','return ('+function ordered(input){
      const v=chat.viewport;
      if(!v||v.total!==226||chat.historyRefresh)return false;
      const user=v.rows.get(224),reply=v.rows.get(225);
      const nodes=Array.from(el('#chatHistory').children).slice(-2);
      return user?.role==='user'&&user.text===input&&
        reply?.role==='assistant'&&reply.text==='Начало 🌱 large-cold · закончено'&&
        [user,reply].every((r,i)=>/^msg_[0-9a-f]{32}$/.test(r.message_id)&&nodes[i]?.dataset.message===r.message_id&&
          nodes[i].querySelector('.msg-text')?.textContent===r.text);
    }.toString()+')('+JSON.stringify(input)+')',100);
    fact.waitForIdsMs=Math.round(performance.now()-entered);
    fact.ids=await ids();
    if(terminal.length&&JSON.stringify(fact.ids.slice(-2))!==JSON.stringify(terminal[0].ids.slice(-2)))throw Error('window identities differ');
    fact.fresh=windowId===b?await dom('return localStorage.getItem(draftKey)==="draft after connection"'):true;
    fact.frames=await dom('return frameAudit');
    terminal.push(fact);
    console.log("WINDOW_FINAL",JSON.stringify({window:windowId===a?'A':'B',userCopies:fact.copies,
      answerCopies:fact.answer,fresh:fact.fresh,localDraftOk:fact.draft===(windowId===a?"":"draft after connection"),
      cleared:fact.cleared,posts:fact.posts,ordered:true,waitForIdsMs:fact.waitForIdsMs}));
    if(fact.copies!==1||fact.answer!==1||!fact.fresh||fact.draft!==(windowId===a?"":"draft after connection")||!fact.cleared||fact.posts!==(windowId===a?1:0))throw Error('terminal state');
 }
 await shot("final");
 const final=terminal[0].ids;
 const verdict={paging,beforeNavigation,initial,title,after,peer,at,terminal,request,navigation,cdp,draft,post_count:terminal[0].posts+terminal[1].posts,
     final,ids:final.slice(-2),visible:!!(after.after_reload.correct&&after.after_status.correct&&after.after_older?.correct)};
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(verdict,null,2)+'\n',{flag:'wx'});
 for(const frames of [beforeNavigation,...terminal.map(f=>f.frames)]){
   console.log('FRAMES',JSON.stringify(frames));
   if(!frames.observed.sidebar||!frames.observed.history||frames.losses.length)throw Error('chat visibility');
 }
 console.log('PRE-ADMISSION',JSON.stringify(at),'outcome',verdict.visible?'GREEN':'RED');
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;
 if(ws)call('Browser.close',{}).catch(()=>{});
 clearTimeout(timer);
 if(child.exitCode===null){const cleanup=setTimeout(()=>child.kill(),3000);child.once('exit',()=>clearTimeout(cleanup))}

});
