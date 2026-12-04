// Actual Edge layout against the restarted, disposable STANDARD REAL chat store.
'use strict';
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const fs = require('node:fs/promises');
const net = require('node:net');
const path = require('node:path');
const {setTimeout: delay} = require('node:timers/promises');

async function availablePort() {
  const listener=net.createServer();
  await new Promise(resolve=>listener.listen(0,'127.0.0.1',resolve));
  const {port}=listener.address();
  await new Promise(resolve=>listener.close(resolve));
  return port;
}

async function waitFor(probe) {
  for(let i=0;i<80;i++){
    try {const value=await probe();if(value)return value;} catch(_) {}
    await delay(250);
  }
  throw Error('Timed out waiting for isolated browser or server');
}

async function main(){
  const repo=path.resolve(__dirname,'../../..');
  const arena=path.join(repo,'runtime','CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001');
  const label=process.argv[2]||'';
  assert.match(label,/^REAL [a-f0-9]{32}$/);
  const root=path.join(arena,label);
  const appdata=path.join(root,'appdata');
  assert((await fs.stat(path.join(appdata,'WebAlarmWorkspace'))).isDirectory());
  const [port,debug]=await Promise.all([availablePort(),availablePort()]);
  const origin='http://127.0.0.1:'+port,cdpOrigin='http://127.0.0.1:'+debug;
  const py=spawn(path.join(repo,'.venv','Scripts','python.exe'),
    ['-B','-X','utf8','-m','web_alarm.launcher','--standard','--no-browser'],
    {cwd:repo,windowsHide:true,stdio:'ignore',env:{...process.env,LOCALAPPDATA:appdata,APPDATA:appdata,TMP:root,TEMP:root,WEB_ALARM_PORT:String(port)}});
  let browser, socket, write;
  try{
    const request=(suffix,options)=>fetch(origin+suffix,{...options,signal:AbortSignal.timeout(6000),
      headers:{Origin:origin,...options?.headers}});
    await waitFor(async()=>{
      const instance=await (await request('/ui/instance')).json();
      return instance.profile==='standard'&&path.resolve(instance.storage)===path.join(appdata,'WebAlarmWorkspace');
    });
    write=(await (await request('/ui/ultra-chat/write-capability')).json()).ultra_chat_write;
    const {ultra_chat:read}=await (await request('/ui/ultra-chat/capability')).json();
    const sidebar=await (await request('/ultra/chat/sidebar',{headers:{[read.header]:read.token}})).json();
    const w=sidebar.workspaces.find(w=>w.chats.some(c=>c.title==='REAL CUDA'));
    assert(w);
    const complete=w.chats.find(c=>c.title==='REAL CUDA'), uncertain=w.chats.find(c=>c.title==='REAL второй чат');
    assert(complete&&uncertain);
    const program=path.join(process.env['ProgramFiles(x86)'],'Microsoft','Edge','Application','msedge.exe');
    browser=spawn(program,['--headless=new','--disable-gpu','--disable-background-networking','--disable-sync',
      '--disable-component-update','--no-first-run','--no-default-browser-check','--window-size=1280,920',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--no-proxy-server',
      '--remote-debugging-port='+debug,'--user-data-dir='+path.join(root,'edge-readback'),origin],
      {windowsHide:true,stdio:'ignore'});
    const target=await waitFor(async()=>{
      const pages=await (await fetch(cdpOrigin+'/json/list',{signal:AbortSignal.timeout(800)})).json();
      return pages.find(t=>t.type==='page'&&t.url.startsWith(origin));
    });
    socket=new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{
      socket.addEventListener('open',resolve,{once:true});
      socket.addEventListener('error',reject,{once:true});
    });
    let id=0;
    const rpc=(method,params={})=>new Promise((resolve,reject)=>{
      const ticket=++id;
      const timer=setTimeout(()=>{socket.removeEventListener('message',receive);reject(Error('CDP response timeout'));},4000);
      function receive({data}){
        const reply=JSON.parse(data);
        if(reply.id!==ticket)return;
        clearTimeout(timer);
        socket.removeEventListener('message',receive);
        if(reply.error)reject(Error(reply.error.message));else resolve(reply.result);
      }
      socket.addEventListener('message',receive);
      socket.send(JSON.stringify({id:ticket,method,params}));
    });
    const evaluate=async expression=>{
      const {result,exceptionDetails}=await rpc('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
      if(exceptionDetails)throw Error('Browser script failed');
      return result.value;
    };
    const select=async cid=>{
      await waitFor(()=>evaluate('typeof selectChat==="function" && chat.started'));
      await evaluate(`(async()=>{await selectChatWorkspace(${JSON.stringify(w.wa_workspace_id)});await selectChat(${JSON.stringify(cid)});return true})()`);
    };
    await select(complete.chat_id);
    await waitFor(()=>evaluate('document.querySelector("#chatHistory .msg-metrics")?.textContent.includes("REAL")'));
    const sizes=await evaluate(`(()=>{const box=document.querySelector("#chatScroll");
      const original=box.scrollTop;box.scrollTop=10;
      return {scrollHeight:box.scrollHeight,height:box.clientHeight,firstOpenAtEnd:original>100,scrollTop:box.scrollTop,
        mode:document.querySelector("#chatHistory .msg-metrics").textContent.includes("CUDA")}})()`);
    assert(sizes.scrollHeight>sizes.height&&sizes.firstOpenAtEnd&&sizes.scrollTop===10&&sizes.mode);
    await evaluate('loadChatHistory(false)');
    assert.equal(await evaluate('document.querySelector("#chatScroll").scrollTop'),10);
    console.log('REAL_CUDA_HISTORY_SCROLL_DESKTOP',JSON.stringify(sizes),'reader_position_preserved');
    await rpc('Emulation.setDeviceMetricsOverride',{width:480,height:780,deviceScaleFactor:1,mobile:false});
    const narrow=await waitFor(()=>evaluate(`(()=>{const box=document.querySelector("#chatScroll");
      return innerWidth===480&&box.scrollHeight>box.clientHeight&&getComputedStyle(box).overflowY==="auto"})()`));
    assert(narrow);
    console.log('REAL_CUDA_HISTORY_SCROLL_NARROW PASS');
    await select(uncertain.chat_id);
    const partial=await waitFor(()=>evaluate(`(()=>{const panel=document.querySelector("#chatColibriProgress");
      const status=document.querySelector("#chatTurnStatus").textContent;
      return !panel.hidden&&status.includes("Остановка не подтверждена")&&
        {chars:document.querySelector("#chatColibriPartial").textContent.length,
         assistants:document.querySelectorAll('#chatHistory [data-role="assistant"]').length}})()`));
    assert(partial.chars>0&&partial.assistants===0);
    console.log('REAL_CANCEL_UNKNOWN_PARTIAL_AFTER_PROCESS_RESTART',JSON.stringify(partial));
    await rpc('Page.reload',{ignoreCache:true});
    await waitFor(()=>evaluate('document.querySelector("#chatColibriPartial")?.textContent.length>0'));
    console.log('REAL_CANCEL_UNKNOWN_PARTIAL_AFTER_PAGE_RELOAD PASS');
  }finally{
    socket?.close();
    if(browser?.exitCode===null)browser.kill();
    if(write){
      await fetch(origin+'/ui/shutdown',{method:'POST',signal:AbortSignal.timeout(5000),headers:{
        Origin:origin,'Content-Type':'application/json',[write.header]:write.token},
        body:JSON.stringify({confirmation:'SHUTDOWN WEB ALARM'})}).catch(()=>{});
    }
    if(py.exitCode===null){
      await Promise.race([new Promise(resolve=>py.once('exit',resolve)),delay(7000)]);
      if(py.exitCode===null)py.kill();
    }
  }
}

main().catch(error=>{console.error(error);process.exitCode=1;});
