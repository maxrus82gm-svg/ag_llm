// Windows CI only. Two synthetic chats, no model submission by the page.
const {spawn}=require('node:child_process'),fs=require('node:fs'),path=require('node:path');
const [wid,url,phase,selection,rows]=process.argv.slice(2);
const box=process.env.CODEX_REVIEW_SANDBOX;
if(!box||!['chrome','edge'].includes(wid)||!['unsaved','confirmed'].includes(phase))throw Error('fixture');
const profile=path.join(box,phase);
if(fs.existsSync(profile))throw Error('fresh profile required');
if(!/^http:\/\/127\.0\.0\.1:\d+\/#chat$/.test(url))throw Error('loopback required');
const child=spawn(wid==='chrome'?'C:/Program Files/Google/Chrome/Application/chrome.exe':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',[
 '--headless=new','--disable-gpu','--disable-background-networking','--disable-sync',
 '--disable-component-update','--disable-extensions','--no-first-run','--no-default-browser-check',
 '--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
 '--window-size=1600,1300','--user-data-dir='+profile,'--remote-debugging-address=127.0.0.1','--remote-debugging-port=0','about:blank'
],{windowsHide:true,stdio:['ignore','ignore','pipe']});
let ws,id=0,sessionId,step='start',posts=0;
const pending=new Map(),requests=new Set(),failures=[];
// DevTools also reports the inline icons as status 200, with a null origin.
const css=fs.readFileSync('web_alarm/ui_assets/styles/chat.css','utf8');
const embedded=new Set([...css.matchAll(/url\("(data:image\/svg\+xml,[^"]+)"\)/g)].map(m=>decodeURIComponent(m[1])));
let ok=0,icons=0,svg=0;
const pause=t=>new Promise(r=>setTimeout(r,t));
const timer=setTimeout(()=>{console.log('deadline',step);child.kill();process.exit(2)},90000);
function call(method,params={},session=sessionId){
 return new Promise((ok,fail)=>{
   const n=++id;
   pending.set(n,{ok,fail});
   ws.send(JSON.stringify({id:n,method,params,sessionId:session}))
 })
}
function onmessage({data}){
  const payload=JSON.parse(data);
  const p=payload.params;
  if(payload.method==='Network.requestWillBeSent'){
    if(p.request.method==='POST'&&new URL(p.request.url).pathname.endsWith('/turns'))posts++;
    requests.add(p.requestId);
    console.log('CLIENT',p.timestamp,p.requestId,p.request.method);
  }
  if(payload.method==='Network.responseReceived'){
    const {origin,pathname,protocol}=new URL(p.response.url);
    const inline=protocol==='data:'&&embedded.has(decodeURIComponent(p.response.url));
    const local=origin===new URL(url).origin;
    const icon=local&&pathname==='/favicon.ico';
    const code=p.response.status;
    console.log('CLIENT',p.timestamp,p.requestId,inline?'inline-svg':icon?'favicon.ico':'page',code);
    if(!requests.delete(p.requestId))failures.push('unmatched');
    if(inline&&code===200)svg++;
    else if(!local)failures.push(['origin',protocol,p.type]);
    else if(code===200)ok++;
    else if(icon&&code===404)icons++;
    else failures.push([code,p.type,pathname.split('/').at(-1).replace(/[a-f0-9]{16,}/gi,'ID')]);
  }
  if(payload.method==='Network.loadingFailed')failures.push([p.requestId,p.errorText]);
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
async function test(){
 const f=path.join(profile,'DevToolsActivePort');
 for(let i=0;i<220&&!fs.existsSync(f);i++)await pause(100);
 const [port,addr]=fs.readFileSync(f,'utf8').trim().split(/\r?\n/);
 if(!/^\d+$/.test(port)||!addr.startsWith('/devtools/browser/'))throw Error('port');
 ws=new WebSocket('ws://127.0.0.1:'+port+addr);
 ws.onmessage=onmessage;
 await new Promise((ok,fail)=>{ws.onopen=ok;ws.onerror=fail});
  const [main,other]=JSON.parse(rows);
  const label=phase==='unsaved'?'Часть ответа пока не сохранена.':'Прерванный ответ · черновик';
  console.log('BROWSER',wid,(await call('Browser.getVersion')).product,phase);
  await call('Browser.grantPermissions',{origin:new URL(url).origin,permissions:['clipboardReadWrite','clipboardSanitizedWrite']});
  async function open(first){
    const {targetId}=await call('Target.createTarget',{url:'about:blank'});
    sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
    await call('Page.enable');
    await call('Network.enable');
    await call('Page.bringToFront');
    if(first)await call('Page.addScriptToEvaluateOnNewDocument',{source:
      'if(!localStorage.getItem("webAlarm.ordinaryChatSelection"))localStorage.setItem("webAlarm.ordinaryChatSelection",'+JSON.stringify(selection)+')'});
    await call('Page.navigate',{url});
    return targetId;
  }
  async function copy(tag,[cid,mid,expected]){
    const selector=JSON.stringify('#chatHistory [data-message="'+mid+'"]');
    await wait(tag,'if(!el("#chatScroll")||typeof chat==="undefined"||chat.chat!=='+JSON.stringify(cid)+'||chat.historyRefresh||chatTurn.checking)return false;el("#chatScroll").scrollTop=0;return !!el('+selector+')');
    const visible=await dom('const row=el('+selector+');row.scrollIntoView();return [...row.querySelectorAll(".warn")].some(n=>n.getClientRects().length&&n.textContent==='+JSON.stringify(label)+')');
    if(!visible)throw Error('warning state');
    await dom('const row=el('+selector+');[...row.querySelectorAll("button")].find(b=>b.textContent==="Копировать черновик ответа").click()');
    await wait(tag+' copy','return el('+selector+')?.innerText.includes("Черновик скопирован")');
    const read=await call('Runtime.evaluate',{expression:'navigator.clipboard.readText()',awaitPromise:true,returnByValue:true});
    if(read.exceptionDetails||read.result.value.replace(/\r\n/g,'\n')!==expected)throw Error('clipboard');
    console.log('COPY',phase,tag,mid,Buffer.byteLength(expected));
  }
  const tab=await open(true);
  await copy('open',main);
  const old=await dom('return performance.timeOrigin');
  await call('Page.reload',{ignoreCache:true});
  await wait('reload','return performance.timeOrigin!=='+old);
  await copy('F5',main);
  await dom('selectChat('+JSON.stringify(other[0])+')');
  await copy('other',other);
  await dom('selectChat('+JSON.stringify(main[0])+')');
  await copy('back',main);
  sessionId=undefined;
  if(!(await call('Target.closeTarget',{targetId:tab})).success)throw Error('close');
  await open(false);
  await copy('reopen',main);
  for(let i=0;requests.size&&i<30;i++)await pause(100);
  console.log('HTTP',phase,'200',ok,'inline-svg',svg,'favicon.ico 404',icons,'pending',requests.size,'errors',JSON.stringify(failures));
  if(!ok||requests.size||failures.length||posts)throw Error('unexpected page traffic');
  console.log('VIEW',phase,'POST',posts);
}
test().catch(err=>{console.error('failed at',step,err);process.exitCode=1}).finally(async()=>{
  step='exit';sessionId=undefined;
 if(ws)call('Browser.close',{}).catch(()=>{});
 clearTimeout(timer);
 if(child.exitCode===null){const cleanup=setTimeout(()=>child.kill(),3000);child.once('exit',()=>clearTimeout(cleanup))}

});
