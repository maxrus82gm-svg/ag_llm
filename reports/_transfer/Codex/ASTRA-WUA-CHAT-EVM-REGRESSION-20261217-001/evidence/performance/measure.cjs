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
const timer=setTimeout(()=>{console.log('deadline',step);child.kill();process.exit(2)},550000);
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
 for(let i=0;i<n;i++){if(await dom(expression))return;await pause(38)}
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
 const cases=JSON.parse(config),facts=[];
 console.log('BROWSER',(await call('Browser.getVersion')).product);
 for(const c of cases){
  let targetId;
  if(!c.repeat){
   ({targetId}=await call('Target.createTarget',{url:'about:blank'}));
   sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
   await call('Page.enable');
   await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1040,deviceScaleFactor:1,mobile:false});
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'localStorage.setItem('+JSON.stringify(sel)+','+JSON.stringify(JSON.stringify({workspace:c.ws,chat:c.cid}))+')'});
   await call('Page.navigate',{url});
   await wait('model '+c.i,'return el("#chatSend")&&!el("#chatSend").disabled&&el("#chatModel").textContent.includes("GigaChat")',270);
   await wait('history ready','return !chat.historyRefresh&&!chatTurn.checking&&chat.page&&!!el("#chatModel").textContent');
   if(await dom('return JSON.parse(localStorage.getItem("webAlarm.ordinaryChatSelection")).chat')!==c.cid)throw Error('wrong chat');
  }
  async function asyncDom(body){
   const r=await call('Runtime.evaluate',{expression:'(async()=>{'+body+'})()',awaitPromise:true,returnByValue:true});
   if(r.exceptionDetails)throw Error('async DOM');
   return r.result.value
  }
  await call('Performance.enable');
  const metrics=async()=>Object.fromEntries((await call('Performance.getMetrics')).metrics.map(m=>[m.name,m.value]));
  const before=await metrics();
  const current=sessionId;sessionId=undefined;
  const cpu=new Map((await call('SystemInfo.getProcessInfo')).processInfo.map(p=>[p.id,p.cpuTime]));
  sessionId=current;
  const clock=await asyncDom('let best;for(let i=0;i<5;i++){const a=performance.now(),{t}=await (await fetch("/__bench85/clock")).json(),b=performance.now();if(!best||b-a<best.rtt)best={rtt:b-a,offset:t-(a+b)/2}}return best');
  function probe(c){
   const ms={},start=performance.now(),p=window.probe={ms,start,posts:0,gets:[],lengths:[],changes:[],maxCards:0,longFrames:0};
   const stamp=k=>ms[k]??=performance.now()-start;
   const orig=window.nativeFetch??=window.fetch.bind(window);
   window.fetch=async(url,opts)=>{
    const path=new URL(url,location.href).pathname, post=path.endsWith('/turns')&&opts?.method==='POST', lookup=path.includes('/by-key/');
    const a=performance.now();
    if(post){
     stamp('post');p.posts++;
     const body=JSON.parse(opts.body);
     p.model=body.model_ref;
     crypto.subtle.digest('SHA-256',new TextEncoder().encode(body.idempotency_key)).then(buf=>p.request=Array.from(new Uint8Array(buf)).map(n=>n.toString(16).padStart(2,'0')).join('').slice(0,16));
    }
    const r=await orig(url,opts),get=r.json.bind(r);
    r.json=async()=>{
      const data=await get();
      if(lookup)p.gets.push({start:a-start,duration:performance.now()-a,bytes:+r.headers.get('content-length'),status:r.status,state:data?.state,chars:data?.partial_answer?.length||0});
      if(data?.idempotency_key){
       if(data.confirmed_bytes!=null||data.answer){
          (p.acks??=[]).push([performance.now()-start,data.confirmed_bytes??new TextEncoder().encode(data.answer).length]);
       }
       if(data.state!=='ACCEPTING')stamp('accepted');
       if(post){stamp('post_receipt');p.attempt=data.attempt_id;p.usage=data.usage?.total_tokens;p.ids=[data.user_message_id,data.assistant_message_id];p.state=data.state}
       if((data.partial_answer||data.answer||'').includes(c.first))stamp('received');
      }
      if(path.endsWith('/messages')&&data?.messages?.some(m=>m.text?.includes(c.first)))stamp('history');
      return data
    };
    return r
   };
   const box=el('#chatScroll');
   function visible(node){
    const a=node.getBoundingClientRect(),b=box.getBoundingClientRect();
    return a.height>0&&a.width>0&&a.top<Math.min(innerHeight,b.bottom)&&a.bottom>Math.max(0,b.top)&&document.visibilityState==='visible'&&getComputedStyle(node).visibility==='visible';
   }
   function frame(){
    if(window.probe!==p)return;
    const t=performance.now()-start;
    if(p.last&&t-p.last>50)p.longFrames++;
    p.last=t;p.maxCards=Math.max(p.maxCards,el('#chatHistory').querySelectorAll('[data-message]').length);
    p.heap=performance.memory.usedJSHeapSize;
    const all=[...box.querySelectorAll('.msg-text')].filter(visible);
    if(all.some(n=>n.textContent===c.input))stamp('self');
    const text=all.find(n=>n.textContent.includes(c.first));
    if(text){
     stamp('first');
     if(p.lengths.at(-1)!==text.textContent.length){p.lengths.push(text.textContent.length);p.changes.push(t);(p.sizes??=[]).push(new TextEncoder().encode(text.textContent).length)}
     if(text.textContent.includes(' ФИНИШ'))stamp('full');
    }
    if(ms.history&&ms.full&&p.ids&&p.request&&el('#chatHistory').innerText.includes(c.first)&&!el('#chatSend').disabled){
     const rows=[...el('#chatHistory').querySelectorAll('[data-message]')].map(n=>n.dataset.message);
     p.pair=JSON.stringify(rows.slice(-2))===JSON.stringify(p.ids);
     if(!p.pair||chat.historyRefresh)return requestAnimationFrame(frame);
     p.copies=all.filter(n=>n.textContent.includes(c.first)).length;
     p.metric=el('#chatHistory').innerText.includes('Первый текст на экране');
     p.cleared=el('#chatInput').value==='';
     stamp('settled');p.done=true;return
    }
    requestAnimationFrame(frame);
   }
   const field=el('#chatInput');field.value=c.input;field.dispatchEvent(new Event('input'));
   stamp('action');requestAnimationFrame(frame);
   field.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}));
  }
  await dom('('+probe.toString()+')('+JSON.stringify(c)+')');
  let gateVisible=null;
  if(c.gate){
   step='barrier';
   for(let j=0;j<180;j++){
    if(await asyncDom('return (await (await nativeFetch("/__bench85/hold'+c.i+'")).json()).held'))break;
    await pause(48)
   }
   for(let j=0;j<32;j++){if(await dom('return !!probe.ms.first'))break;await pause(40)}
   gateVisible=await dom('return !!probe.ms.first&&!probe.ms.full&&!!el("#chatColibriPartial").innerText.includes('+JSON.stringify(c.first)+')');
   await shot('held');
   if(!await asyncDom('return (await (await nativeFetch("/__bench85/release'+c.i+'")).json()).ok'))throw Error('release');
  }
  await wait('settled '+c.i,'return !!probe.done',430);
  const x=await dom('return probe');
  const after=await metrics();
  x.renderer_ms=1000*(after.TaskDuration-before.TaskDuration);
  const active=sessionId;
  sessionId=undefined;
  const {processInfo}=await call('SystemInfo.getProcessInfo');
  sessionId=active;
  const pids=processInfo.map(p=>p.id).filter(n=>Number.isSafeInteger(n)&&n>0);
  if(!pids.includes(child.pid))throw Error('wrong browser owner');
  const proc=require('node:child_process').execFileSync(process.env.PROBE_PYTHON,['-I','-S','-B',path.join(__dirname,'rss.py'),...pids.map(String)],{windowsHide:true,encoding:'utf8'});
  x.browser=JSON.parse(proc);
  x.browser.cpu_ms=processInfo.map(p=>Math.max(0,1000*(p.cpuTime-(cpu.get(p.id)??0))));
  console.log('DOM',c.i,JSON.stringify(x.ms),x.state,x.usage,x.posts,x.pair,x.copies,x.model,gateVisible);
  if(!x.pair||x.copies!==1||x.posts!==1||x.model!==c.model||x.usage!==12||x.state!=='SUCCEEDED'||!x.cleared||!x.ms.self)throw Error('terminal');
  facts.push({...x,clock,gateVisible});
  if(c.i===0)await shot('final');
  if(c.repeat||cases.length===1){const {targetInfo}=await call('Target.getTargetInfo');await call('Target.closeTarget',{targetId:targetInfo.targetId},undefined);sessionId=undefined}
 }
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(facts,null,2)+'\n',{flag:'wx'});
}
test().catch(async err=>{try{console.log('driver state',await dom('return [window.probe?.ms,window.probe?.state,el("#chatTurnCheckResult")?.innerText,el("#chatError")?.innerText,el("#chatModel")?.innerText,el("#chatSend")?.title]'));await shot('driver')}catch{};console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;if(ws)call('Browser.close',{}).catch(()=>{});await pause(1300);clearTimeout(timer);if(child.exitCode===null)child.kill();
});
