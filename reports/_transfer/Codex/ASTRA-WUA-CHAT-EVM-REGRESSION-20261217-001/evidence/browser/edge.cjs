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
   await call('Page.navigate',{url});
   await wait('cloud model','return el("#chatSend")&&!el("#chatSend").disabled&&el("#chatModel").textContent.includes("GigaChat")',150);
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
 console.log('EDGE', (await call('Browser.getVersion')).product);
 const input='Проверка 82 · загрузить историю',answer='Начало 🌱 large-cold';
 await wait('initial page','return chat.viewport?.rows.size===50&&!el("#chatOlder").hidden');
 const ids=()=>dom('return [...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1]).map(m=>m.message_id)');
 const initial=await ids();
 const olderFirst=out.includes("C1");
 console.log("Order",olderFirst?"C1 older then Enter":"C2 Enter then older");
 if(olderFirst){
   await dom('const native=window.fetch.bind(window);window.releaseOlder=null;window.fetch=async (url,opts)=>{const resp=await native(url,opts);if(new URL(url,location.href).searchParams.has("before"))await new Promise(r=>window.releaseOlder=r);return resp};el("#chatOlder").click()');
   await wait("older GET held","return !!window.releaseOlder");
 }
 console.log('POSITION',await dom('const sc=el("#chatScroll"),r=el("#chatHistory").lastElementChild;return [sc.scrollTop,sc.scrollHeight,sc.clientHeight,sc.getBoundingClientRect().top,r?.getBoundingClientRect().top,r?.getBoundingClientRect().height,chat.viewport?.anchor,chat.viewport?.rows.size,!!chat.echo,window.probe?.ms]'));await dom('('+runProbe.toString()+')('+JSON.stringify(input)+','+JSON.stringify(answer)+',false)');await pause(150);console.log('POSITION',await dom('const sc=el("#chatScroll"),r=el("#chatHistory").lastElementChild;return [sc.scrollTop,sc.scrollHeight,sc.clientHeight,sc.getBoundingClientRect().top,r?.getBoundingClientRect().top,r?.getBoundingClientRect().height,chat.viewport?.anchor,chat.viewport?.rows.size,!!chat.echo,window.probe?.ms]'));await shot('echo');
 await wait('first frame','return probe.ms.self!=null&&!!probe.request');
 const state=()=>dom('return ('+function snapshot(){
   const h=el('#chatHistory'),b=el('#chatScroll'),f=el('#chatInput');
   const visible=n=>{
     if(!n)return false;
     const r=n.getBoundingClientRect(),a=b.getBoundingClientRect();
     return document.visibilityState==='visible'&&r.width>0&&r.height>0&&r.bottom>Math.max(a.top,0)&&r.top<Math.min(a.bottom,innerHeight);
   };
   const rows=[...h.children], target=rows.filter(n=>n.querySelector('.msg-text')?.textContent==='Проверка 82 · загрузить историю');
   const node=target[0],tag=node?.querySelector('[role="status"]');
   const saved=JSON.parse(localStorage.getItem('webAlarm.ordinaryTurn.'+JSON.parse(localStorage.getItem('webAlarm.ordinaryChatSelection')).workspace+'.'+JSON.parse(localStorage.getItem('webAlarm.ordinaryChatSelection')).chat)||'null');
   return {mounted:rows.length,rows:chat.viewport.rows.size+target.length,copies:target.length,user:visible(node?.querySelector('.msg-text')),status:visible(tag)&&tag.textContent==='Отправляется…',
     id:node?.dataset.message?.startsWith('pending-')&&node.dataset.message==='pending-'+saved?.key, draft:!f.value&&saved?.detached===true&&saved.text==='Проверка 82 · загрузить историю',readOnly:f.readOnly,
     accepted:!!saved?.accepted||'accepted' in probe.ms,posts:probe.posts,elapsed:Math.round(performance.now()-probe.start),atEnd:Math.abs(b.scrollTop+b.clientHeight-b.scrollHeight)<=1};
 }.toString()+')()');
 const before=await state();
 console.log('BEFORE',JSON.stringify(before));
 if(before.rows!==51||!before.user||!before.status||before.copies!==1||!before.id||before.accepted||before.posts!==1)throw Error('initial echo');
 await shot('before');
 const anchor=await dom('const b=el("#chatScroll"),r=el("#chatHistory").children[2];b.scrollTop-=250;window.anchor=r.dataset.message;window.sent=el("#chatHistory").lastElementChild.innerText;return r.getBoundingClientRect().top-b.getBoundingClientRect().top');
 await dom(olderFirst?'window.releaseOlder()':'el("#chatOlder").click()');
 await wait("page before receipt",'return !el("#chatOlder").disabled&&chat.viewport?.rows.size>=100');
 await pause(120);
 const shift=await dom('return [...el("#chatHistory").children].find(n=>n.dataset.message===window.anchor).getBoundingClientRect().top-el("#chatScroll").getBoundingClientRect().top')-anchor;
 const older=(await ids()).slice(0,100);
 console.log('READING anchor shift px',shift,'same tail',JSON.stringify(older.slice(50))===JSON.stringify(initial));
 await dom('const b=el("#chatScroll");b.scrollTop=b.scrollHeight');await pause(100);
 const after=await state(),sameContent=await dom('return window.sent===el("#chatHistory").lastElementChild.innerText');
 console.log('AFTER',JSON.stringify(after));await shot('after');
 if(after.accepted||after.posts!==1||!after.atEnd||after.readOnly||!after.draft||after.elapsed>=5000)throw Error('invalid precondition');
 const visible=after.rows===101&&after.user&&after.status&&after.id&&after.copies===1;
 await wait('stream gap','return el("#chatColibriPartial").innerText.includes("Начало")&&!el("#chatColibriPartial").innerText.includes("закончено")');
 await shot('stream');
 await wait('complete page','return probe.done&&chat.viewport?.rows.size===50&&!!probe.ms.post_receipt');
 const probe=await dom('return window.probe'),final=await ids();
 console.log('TIMING',JSON.stringify(probe));
 const metrics=await dom('return [...el("#chatHistory").querySelectorAll(".msg-metrics")].slice(-2).map(n=>n.innerText)');
 console.log("METRICS",JSON.stringify(metrics));
 const check=await dom('const h=el("#chatHistory");return [h.innerText.split("Проверка 82 · загрузить историю").length-1,h.innerText.split("Начало 🌱 large-cold · закончено").length-1,h.innerText.includes("Отправляется"),h.innerText.includes("NO_PRIVATE_REASONING_82")]');
 console.log("FINAL",JSON.stringify(check));
 if(!metrics[1]?.includes("Первый текст на экране")||!metrics[1].includes(" с")||probe.ms.first>=probe.ms.full||JSON.stringify(check)!=='[1,1,false,false]')throw Error('terminal');
 await shot("final");
 const evidence={olderFirst,initial,older,final,ids:final.slice(-2),before,after,visible,steady:Math.abs(shift)<=2,shift,sameContent,request:probe.request,post_count:probe.posts,ms:probe.ms,check,metrics};
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(evidence,null,2)+'\n',{flag:'wx'});
 console.log(visible?'GREEN':'RED','actual visibility after paging');
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
