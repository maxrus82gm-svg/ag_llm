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
 function runProbe(input,content,button){
     const ms={},t=performance.now(),p=window.probe={ms,posts:0,history:0,polls:0};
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
 const cases=JSON.parse(config);
 for(const [i,c] of cases.entries()){
   if(i===0||i===2){sessionId=undefined;await page(i===0?small:large)}
   const input='Проба '+c.name;
   const content='Начало 🌱 '+c.name;
   await dom('('+runProbe.toString()+')('+JSON.stringify(input)+','+JSON.stringify(content)+','+(i%2===0)+')');
   if(c.accept){
     await pause(360);
     console.log("BARRIER",await dom('return JSON.stringify({user:!!probe.ms.self,waiting:el("#chatScroll").innerText.includes("Отправляется"),accepted:!!probe.ms.accepted})'));
     await shot('admission');
   }
   if(c.gap){
     step='first SSE '+c.name;
     const f=path.join(out,c.name+'.gap');
     for(let j=0;j<800&&!fs.existsSync(f);j++)await pause(25);
     if(!fs.existsSync(f))throw Error(step);
     await pause(1040);
     console.log('GAP',c.name,await dom('return JSON.stringify({user:!!probe.ms.self,first:!!probe.ms.first,full:!!probe.ms.full,reasoning:el("#chatScroll").innerText.includes("NO_PRIVATE")})'));
     await shot(c.name+'-gap');
   }
   try{await wait('history '+c.name,'return probe.done',150)}
   catch(error){console.log('unfinished',await dom('return JSON.stringify([probe,el("#chatTurnStatus").textContent.slice(0,90),el("#chatHistory").childElementCount,el("#chatSend").disabled])'));throw error}
   const probe=await dom('return window.probe');
   if(baseline!=="1"){
      const metrics=await dom('return [...el("#chatHistory").querySelectorAll(".msg-metrics")].slice(-2).map(n=>n.innerText)');
      console.log("DISPLAY",c.name,JSON.stringify(metrics));
      if(!metrics[0]?.includes("Запрос")||!metrics[1]?.includes("Первый текст на экране")||!metrics[1].includes(" с"))throw Error("metrics");
      if(c.gap&&probe.ms.first>=probe.ms.full)throw Error("no early content");
   }
   console.log("BROWSER",JSON.stringify({name:c.name,...probe}));
   const hist=await dom('return [...el("#chatHistory").querySelectorAll(".msg-text")].map(x=>x.textContent)');
   if(hist.filter(x=>x===input).length!==1||hist.filter(x=>x.includes(content)).length!==1||probe.posts!==1)throw Error('duplicate');
   if(i===1)await shot('complete');
   if(i===3){
     await call('Page.reload',{ignoreCache:true});
     await wait('F5','return el("#chatHistory").innerText.includes('+JSON.stringify(content+' · закончено')+')');
     await wait('F5 history ready','return !!el("#chatHistory").querySelector(".msg-metrics")');
     if(baseline!=="1"&&!await dom('return el("#chatHistory").innerText.includes("Первый текст на экране —")'))throw Error("reload metrics");
     await shot('F5');await pause(900)
   }
 }
 console.log('PASS BROWSER 4');
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
