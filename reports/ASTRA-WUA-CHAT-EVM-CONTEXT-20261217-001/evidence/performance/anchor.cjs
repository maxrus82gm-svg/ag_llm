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
 const proof={browser:wid,version:(await call('Browser.getVersion')).product,ranges:[],sizes:[],events:[]};
 await wait('first visible','return window.visibleAt>0&&chat.viewport?.total===2000&&!chat.historyRefresh',220);
 const check=(ok,name,d)=>{if(!ok)throw Error(name+' '+JSON.stringify(d));proof.events.push(name)};
 const evaluate=async fn=>dom('return ('+fn.toString()+')()');
 const metrics=async (width,scale=1)=>{
   await call('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:scale,mobile:false});
   await pause(450);
 };
 const status=async()=>evaluate(()=>{
   const box=el('#chatScroll'),found=window.getSelection();
   const r=found.rangeCount&&found.getRangeAt(0).getBoundingClientRect(),b=box.getBoundingClientRect();
   const input=el('#chatInput').getBoundingClientRect();
   return {count:el('#chatPosition').textContent,selection:found.toString().slice(0,40),
     y:r?r.top-b.top:null,visible:!!r&&r.top>=b.top-1&&r.bottom<b.bottom+1,
     input:input.top>=0&&input.bottom<=innerHeight+1,rows:el('#chatHistory').children.length,
     side:el('#chatDialogSide')?.getBoundingClientRect().width,tail:box.scrollHeight-box.scrollTop-box.clientHeight,
     latest:!el('#chatLatest').hidden,overflow:document.documentElement.scrollWidth>innerWidth+1};
 });
 const tell=async(label)=>{let fact=await status();console.log(label,JSON.stringify(fact));return fact};
 await call('Browser.grantPermissions',{origin:new URL(url).origin,permissions:['clipboardReadWrite','clipboardSanitizedWrite']},undefined).catch(()=>{});
  // The number of pixels below the viewport can grow while controls become visible.
  // Measure the first visible message itself and its offset instead.
  const snapshot=(delta)=>dom('const s=el("#chatScroll");const dy='+delta+';if(dy)s.scrollTop=s.scrollHeight-s.clientHeight-dy;'+
    'const y=s.getBoundingClientRect().top;const first=Array.from(el("#chatHistory").querySelectorAll("[aria-posinset]")).find(n=>n.getBoundingClientRect().bottom>y+1);'+
    'return {id:first.getAttribute("aria-posinset"),offset:first.getBoundingClientRect().top-y,top:s.scrollTop,height:s.clientHeight,tail:s.scrollHeight-s.clientHeight-s.scrollTop,latest:!el("#chatLatest").hidden,checking:!!chatTurn.checking}');
  for(const distance of [1,12,32,33,85]){
    const a=await snapshot(distance);
    await pause(300);
    const b=await snapshot(0);
    console.log("ANCHOR",JSON.stringify([a,b]));
    proof.ranges.push([a,b]);
    check(a.id===b.id&&Math.abs(a.offset-b.offset)<1&&b.latest,'anchor '+distance,[a,b]);
  }
 console.log('ACCEPT',JSON.stringify(proof));
 fs.writeFileSync(path.join(out,'dom.json'),JSON.stringify(proof),{flag:'wx'});
}
test().catch(err=>{console.log('failed at',step,'confirms',confirms,err?.code,err?.message,fs.existsSync(profile)&&fs.readdirSync(profile).length);process.exitCode=1}).finally(async()=>{
 console.log('Close command ms',Date.now());step='exit';sessionId=undefined;
 if(ws)call('Browser.close',{}).catch(()=>{});
 clearTimeout(timer);
 if(child.exitCode===null){const cleanup=setTimeout(()=>child.kill(),3000);child.once('exit',()=>clearTimeout(cleanup))}

});
