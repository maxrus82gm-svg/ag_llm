// H84/H86. Only use with the isolated browser.py loopback fixture.
// One browser launch per trial. Never retry a failed trial automatically.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [profile,url,out,wid,small,large,config,baseline]=process.argv.slice(2);
if(!/^http:\/\/127\.0\.0\.1:\d+\/#chat$/.test(url))throw Error('loopback required');
if(!process.env.CODEX_REVIEW_SANDBOX||path.resolve(profile)!==path.resolve(process.env.CODEX_REVIEW_SANDBOX,'edge')||
   !['edge','chrome'].includes(wid)||fs.existsSync(profile))throw Error('fresh fixture required');
const child=spawn(wid==='chrome'?'C:/Program Files/Google/Chrome/Application/chrome.exe':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',[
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
   await call('Emulation.setDeviceMetricsOverride',{width:1450,height:1400,deviceScaleFactor:1,mobile:false});

   const inject=function(){
     function watched(){
       const sc=document.querySelector('#chatScroll'),last=document.querySelector('#chatHistory [aria-posinset="2000"]');
       if(sc&&last&&sc.clientHeight>0&&last.getBoundingClientRect().top<sc.getBoundingClientRect().bottom&&
          last.getBoundingClientRect().bottom>sc.getBoundingClientRect().top&&last.innerText.includes('a2000 ')){
         window.visibleAt=performance.now();return
       }
       requestAnimationFrame(watched);
     }
     requestAnimationFrame(watched);
   };
   await call('Page.addScriptToEvaluateOnNewDocument',{source:'localStorage.setItem('+JSON.stringify(sel)+','+JSON.stringify(small)+');('+inject.toString()+')()'});
   await call('Page.navigate',{url});
 }
 await page();
 console.log('BROWSER',(await call('Browser.getVersion')).product);
 let prior,proof={};
 for(const tag of ['cold','reload']){
   if(tag==='reload')await call('Page.reload',{ignoreCache:true});
   const fresh=prior?'performance.timeOrigin!=='+prior+'&&':'';
   await wait('first visible '+tag,'return '+fresh+'window.visibleAt>0&&chat.viewport?.total===2000&&!chat.historyRefresh&&!chatTurn.checking',240);
   const item=await dom('return {origin:performance.timeOrigin,ms:window.visibleAt,dom:el("#chatHistory").childElementCount,count:chat.viewport.rows.size,tail:chat.viewport.rows.get(1999)?.text?.startsWith("a2000 ")}');
   const samples=await dom('return performance.getEntriesByType("resource").map(t=>[new URL(t.name).pathname.split("/").pop(),Math.round(t.startTime),Math.round(t.duration),t.transferSize])');
   console.log('NAV',tag,JSON.stringify(await dom('const n=performance.getEntriesByType("navigation")[0];return Object.fromEntries(["fetchStart","domainLookupStart","connectStart","requestStart","responseStart","responseEnd","domInteractive","domComplete"].map(x=>[x,Math.round(n[x])]))')));
   console.log('RESOURCES',tag,JSON.stringify(samples));
   console.log(tag,JSON.stringify(item));prior=item.origin;proof[tag]=item;
   if(!item.tail||item.dom>64||item.count!==50)throw Error('wrong tail');
 }
 await dom('const sc=el("#chatScroll");window.began=performance.now();sc.scrollTop=sc.scrollHeight*.62;window.seek=chatRowAt(chat.viewport,sc.scrollTop);const frame=()=>{if(el("#chatHistory [aria-posinset="+JSON.stringify(String(seek+1))+"]"))window.jumped=performance.now()-began;else requestAnimationFrame(frame)};requestAnimationFrame(frame)');
 await wait('thumb','return window.jumped>0');
 proof.jump=await dom('return {ms:window.jumped,index:window.seek,dom:el("#chatHistory").childElementCount,requests:performance.getEntriesByType("resource").filter(q=>new URL(q.name).searchParams.has("offset")).length}');
 if(proof.jump.requests!==1||proof.jump.dom>64)throw Error('range');
 console.log('OPEN',JSON.stringify(proof));
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(proof),{flag:'wx'});
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;
 if(ws)call('Browser.close',{}).catch(()=>{});
 clearTimeout(timer);
 if(child.exitCode===null){const cleanup=setTimeout(()=>child.kill(),3000);child.once('exit',()=>clearTimeout(cleanup))}

});
