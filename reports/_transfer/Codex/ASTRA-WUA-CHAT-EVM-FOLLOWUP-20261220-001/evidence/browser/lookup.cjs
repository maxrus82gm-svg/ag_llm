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
    if(active!==id){active=id;seen=false;prior=null;reason='selection'}
    const fact={time:Math.round(performance.now()),id,reason,top:sc.scrollTop,
      first:current?.dataset.message,offset:current?current.getBoundingClientRect().top-bounds.top:null,
      sidebar,history};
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
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+monitorChatFrames.toString()+')()'});
 await call('Page.navigate',{url});
   await wait('cloud model','return el("#chatSend")&&el("#chatModel").textContent.includes("GigaChat")',150);
   await pause(500);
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
 const input="Проверка 83 · восстановить историю",answer='Начало 🌱 large-cold';
 console.log("EDGE",(await call('Browser.getVersion')).product);
 await wait('initial page','return chat.viewport?.rows.size===50&&!el("#chatOlder").hidden');
 const ids=()=>dom('return [...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1]).map(m=>m.message_id)');
 const initial=await ids(),title=await dom('return el("#chatTitle").innerText');
 const texts=await dom('return [...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1]).map(m=>m.text)');
 console.log('POSITION',await dom('const sc=el("#chatScroll"),r=el("#chatHistory").lastElementChild;return [sc.scrollTop,sc.scrollHeight,sc.clientHeight,sc.getBoundingClientRect().top,r?.getBoundingClientRect().top,r?.getBoundingClientRect().height,chat.viewport?.anchor,chat.viewport?.rows.size,!!chat.echo,window.probe?.ms]'));await dom('('+runProbe.toString()+')('+JSON.stringify(input)+','+JSON.stringify(answer)+',false)');await pause(150);console.log('POSITION',await dom('const sc=el("#chatScroll"),r=el("#chatHistory").lastElementChild;return [sc.scrollTop,sc.scrollHeight,sc.clientHeight,sc.getBoundingClientRect().top,r?.getBoundingClientRect().top,r?.getBoundingClientRect().height,chat.viewport?.anchor,chat.viewport?.rows.size,!!chat.echo,window.probe?.ms]'));await shot('echo');
 await wait("post",'return probe.ms.self!=null&&!!probe.request&&probe.posts===1');
 const request=await dom('return probe.request');
 sessionId=undefined;
 await page(large);
 const b=sessionId;
 await wait("peer opened",'return chat.viewport?.rows.size>=50&&!el("#chatOlder").hidden');
 const started=await dom("return performance.timeOrigin");
 if(JSON.stringify((await ids()).slice(0,50))!==JSON.stringify(initial))throw Error("peer ids");
 // This probe is installed only in window B, only at the subsequent navigation.
 function intercept(){
   const base=window.fetch.bind(window),q=window.lookup83={history:[],lookups:[],injected:0,posts:0};
   window.fetch=async (url,options)=>{
     const path=new URL(url,location.href),verb=options?.method||"GET";
     if(verb==="POST"&&path.pathname.endsWith("/turns"))q.posts++;
     if(verb==="GET"&&path.pathname.includes('/turns/by-key/')){
       const synthetic=q.injected===0;
       if(synthetic)q.injected++;
       const r=synthetic?new Response(JSON.stringify({error:{code:'turn_storage_unavailable',message:'Temporary lookup failure'}}),
               {status:503,headers:{"Content-Type":"application/json"}}):await base(url,options);
       const result=await r.clone().json();
       q.lookups.push([r.status,result.error?.code||result.state]);
       return r;
     }
     const r=await base(url,options);
     if(verb==="GET"&&path.pathname.endsWith("/messages")){
       const data=await r.clone().json();
       q.history.push({status:r.status,ids:data.messages.map(m=>m.message_id),title:data.chat?.title,older:data.page?.has_more,before:path.searchParams.has('before')});
     }
     return r;
   }
 }
 await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+intercept.toString()+')()'});
 console.log('F5 command ms',Date.now());await call('Page.reload',{ignoreCache:true});
 await wait('after F5','return performance.timeOrigin!=='+started+'&&window.lookup83?.lookups.length>=2&&el("#chatTurnCheck")&&!el("#chatTurnCheck").disabled',42);
 const after={};
 async function save(tag){
   const record=await dom('return ('+function snapshot(){
     const q=window.lookup83,h=el('#chatHistory'),sc=el('#chatScroll'),f=el('#chatInput');
     const selection=JSON.parse(localStorage.getItem('webAlarm.ordinaryChatSelection'));
     const scope='webAlarm.ordinaryTurn.'+selection.workspace+'.'+selection.chat;
     const saved=JSON.parse(localStorage.getItem(scope)||'null');
     const input="Проверка 83 · восстановить историю";
     const rows=[...h.children],raw=rows.filter(n=>!n.dataset.message.startsWith('pending-'));
     const shown=n=>n.getClientRects().length>0&&!n.hidden&&getComputedStyle(n).visibility!=='hidden';
     const box=sc.getBoundingClientRect();
     return {oldVisible:raw.filter(n=>shown(n)&&n.querySelector('.msg-text')?.innerText).length,
       ids:[...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1]).map(m=>m.message_id),texts:[...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1]).map(m=>m.text),
       inViewport:raw.some(n=>{const r=n.getBoundingClientRect();return shown(n)&&r.top<box.bottom&&r.bottom>box.top}),
       rows:rows.length,copies:rows.filter(n=>n.querySelector('.msg-text')?.textContent===input).length,
       older:shown(el('#chatOlder'))&&!el('#chatOlder').disabled,title:el('#chatTitle').innerText,
       status:el('#chatTurnCheckResult').innerText,error:el('#chatError').innerText,
       draft:!f.value&&saved?.text===input&&saved.detached===true&&!localStorage.getItem(scope+'.draft'),locked:f.readOnly,
       pending:!!saved?.key,accepted:!!saved?.accepted,localPosts:q.posts,lookups:q.lookups.slice(),elapsed:performance.now()};
   }.toString()+')()');
   const expected=tag==='after_older'?100:50;
   record.first50Match=JSON.stringify(record.ids.slice(-50))===JSON.stringify(initial)&&JSON.stringify(record.texts.slice(-50))===JSON.stringify(texts);
   record.realTitle=!!title&&record.title===title&&title!=='Загружаем историю…';
   record.correct=record.oldVisible>0&&record.oldVisible<=64&&record.ids.length===expected&&record.older&&record.realTitle&&record.first50Match&&record.inViewport&&record.copies<=1;
   delete record.texts;
   const {ids:omit,...summary}=record;
   console.log(tag,JSON.stringify(summary));after[tag]=record;
   if(!record.draft||record.accepted||!record.pending||record.localPosts||record.locked)throw Error('invalid pending state '+tag);
   await shot(tag);
 }
 await save('after_reload');
 await dom('el("#chatTurnCheck").click()');
 await wait("status checked",'return lookup83.lookups.length>=3&&!el("#chatTurnCheck").disabled');
 await save('after_status');
 if(after.after_status.older){
   await dom('el("#chatOlder").click()');
   await wait('pagination before refresh','return lookup83.history.some(r=>r.before)&&!el("#chatOlder").disabled');
   await save('after_older');
   // The reader can keep a validated prefix on refresh. Return to the tail first
   // so that the control below measures a fresh page of exactly 50 in both runs.
   await dom('const sc=el("#chatScroll");sc.scrollTop=sc.scrollHeight');
   await wait('back at tail','const sc=el("#chatScroll");return sc.scrollHeight-sc.scrollTop-sc.clientHeight<=1');
 }else console.log('after_older unavailable, no older button');
 const count=await dom('return lookup83.history.length');
 await dom('el("#chatRefresh").click()');
 await wait("manual refresh",'return lookup83.history.length>'+count+'&&chat.viewport?.rows.size>=50&&!el("#chatTurnCheck").disabled');
 await pause(120);await save('after_refresh');
 const peer=await dom('return lookup83');
 if(peer.injected!==1||peer.lookups[0].join('/')!=='503/turn_storage_unavailable'||peer.lookups[1].join('/')!=='404/turn_not_found')throw Error('fault control');
 if(peer.history[0].status!==200||JSON.stringify(peer.history[0].ids)!==JSON.stringify(initial)||!peer.history[0].older||peer.history[0].title!==title)throw Error('history control');
 if(!after.after_refresh.correct)throw Error('refresh control');
 sessionId=a;
 const at=await dom('return {elapsed:performance.now()-probe.start,accepted:probe.ms.accepted,posts:probe.posts}');
 if(at.accepted||at.elapsed>=10000||at.posts!==1)throw Error("admission barrier");
 await wait('stream window A','return el("#chatColibriPartial").innerText.includes("Начало")',130);
 sessionId=b;
 await wait('stream window B','return el("#chatColibriPartial").innerText.includes("Начало")');
 await shot('stream');
 const terminal=[];
 for(const windowId of [a,b]){
    sessionId=windowId;
    await wait('final reply','return el("#chatHistory").innerText.includes("закончено")&&!el("#chatSend").disabled&&!!el("#chatHistory").querySelectorAll(".msg-metrics").length');
    await wait('committed final history','return !!el("#chatHistory").lastElementChild?.querySelector(".msg-metrics")');
    const fact=await dom('const h=el("#chatHistory");return {copies:h.innerText.split("Проверка 83 · восстановить историю").length-1,answer:h.innerText.split("Начало 🌱 large-cold · закончено").length-1,draft:el("#chatInput").value,cleared:!h.innerText.includes("Отправляется"),posts:window.lookup83?.posts??window.probe.posts}');
    await wait('confirmed pair in model','return chat.viewport?.total===226&&chat.viewport.rows.get(224)?.text==="Проверка 83 · восстановить историю"&&chat.viewport.rows.get(225)?.text==="Начало 🌱 large-cold · закончено"&&!chat.historyRefresh');
    fact.ids=await ids();fact.frames=await dom('return frameAudit');console.log('VISIBILITY',JSON.stringify(fact.frames));terminal.push(fact);
    if(fact.copies!==1||fact.answer!==1||fact.draft||!fact.cleared||fact.posts!==(windowId===a?1:0))throw Error('terminal state');
 }
 await shot("final");
 const final=terminal[0].ids;
 const verdict={initial,title,after,peer,at,terminal,request,post_count:terminal[0].posts+terminal[1].posts,
     final,ids:final.slice(-2),visible:!!(after.after_reload.correct&&after.after_status.correct&&after.after_older?.correct)};
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(verdict,null,2)+'\n',{flag:'wx'});
 console.log('PRE-ADMISSION',JSON.stringify(at),'outcome',verdict.visible?'GREEN':'RED');
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
