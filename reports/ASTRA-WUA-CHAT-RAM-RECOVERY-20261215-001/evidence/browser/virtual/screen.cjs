'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http');
const {spawn}=require('node:child_process'),assert=require('node:assert/strict');
const [box,kind]=process.argv.slice(2);
assert.equal(box,process.env.CODEX_REVIEW_SANDBOX);
const profile=path.join(box,'profile'),html=fs.readFileSync(path.join(box,'index.html'));
assert(!fs.existsSync(profile));
const exe=kind==='edge'?'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe':'C:/Program Files/Google/Chrome/Application/chrome.exe';
const pause=ms=>new Promise(r=>setTimeout(r,ms));
let count=51,rev=0,shift=0,ws,sessionId,id=0,child,phase='init',calls=[],errors=[],posts=0;
const pending=new Map(),cid='chat_a',wid='ws_a',cidB='chat_b';
const chats=[{chat_id:cid,status:'ok',title:'Пример кода'},{chat_id:cidB,status:'ok',title:'Соседний диалог'}];
const item=(i,other)=>({message_id:(other?'b':'a')+i,role:i%2?'user':'assistant',outcome:i%2?'request':'completed',
  text:other?'Соседний диалог':i===524?Array.from({length:660},(_,j)=>
    'const range_'+String(j).padStart(4,'0')+' = "'+'Пример 🌱 abcdef '.repeat(11)+'";').join('\n'):
    ('Запись '+i+' · пример текста ').repeat(i%7+1)});
const server=http.createServer((req,res)=>{
  const u=new URL(req.url,'http://127.0.0.1'),p=u.pathname,q=u.searchParams;
  function reply(value,status=200){res.writeHead(status,{'content-type':'application/json','cache-control':'no-store'});res.end(JSON.stringify(value))}
  if(req.method!=='GET'){posts++;return reply({},403)}
  if(p==='/'){res.writeHead(200,{'content-type':'text/html;charset=utf-8','cache-control':'no-store'});return res.end(html)}
  if(p==='/status')return reply({service:'web_alarm_server',mode:'server',api_version:1});
  if(p==='/workspaces')return reply({workspaces:[]});
  if(p==='/ui/tasks')return reply({active:[],completed:[],errors:[]});
  if(p==='/ui/capabilities')return reply({folder_picker:{available:false,reason:'disabled'}});
  if(p==='/ui/ultra-chat/capability')return reply({ultra_chat:{available:true,header:'X-WebAlarm-Ultra-Chat-Token',token:'T'.repeat(43)},
    turn_test:{mode:'ORDINARY',available:true,execution_mode:'OFFLINE_APPLICATION',models:[{model_id:'gigachat_2_pro',display_name:'GigaChat Pro'}]}});
  if(p==='/ui/ultra-chat/write-capability')return reply({ultra_chat_write:{available:true,header:'X-WebAlarm-Ultra-Chat-Write-Token',token:'W'.repeat(43)}});
  if(p==='/ultra/chat/workspaces')return reply({state:'ok',workspaces:[{wa_workspace_id:wid,display_name:'Стенд',history:'ok'}]});
  if(p.endsWith('/chats'))return reply({state:'ok',wa_workspace_id:wid,chats});
  if(p.endsWith('/model'))return reply({model_ref:'gigachat_2_pro',persisted:true});
  if(p.endsWith('/latest'))return reply({turn:null});
  if(p.endsWith('/messages')){
    if(req.headers['x-webalarm-ultra-chat-token']!=='T'.repeat(43))return reply({},403);
    const other=p.includes('/chat_b/'),total=other?1:count;
    const before=q.has('before')?Number(q.get('before').slice(1))+shift:total,limit=Number(q.get('limit'));
    const offset=q.has('offset')?Number(q.get('offset')):Math.max(0,before-limit);
    const n=Math.max(0,Math.min(before-offset,limit)),rows=Array.from({length:n},(_,i)=>item(offset+i-(other?0:shift),other));
    calls.push({offset,n,direct:q.has('offset'),before:q.has('before')});
    return reply({wa_workspace_id:wid,chat_id:other?cidB:cid,chat:chats[other?1:0],
      history_state:total>2000?'too_large':total?'complete':'empty',excluded:{},excluded_ids:[],messages:total>2000?[]:rows,
      total_messages:total,page:{limit:50,offset,version:'v'+rev,has_more:total<=2000&&offset>0,next_before:offset?rows[0]?.message_id:null}});
  }
  reply({error:{code:'not_found'}},404)
});
function call(method,params={}){
  return new Promise((ok,fail)=>{
    pending.set(++id,{ok,fail});ws.send(JSON.stringify({id,method,params,sessionId}))
  });
}
async function dom(code){
  const r=await call('Runtime.evaluate',{expression:'(async()=>{const box=$("chatScroll"),list=$("chatHistory"),node=id=>chatNode("a"+id);'+code+'})()',
    awaitPromise:true,returnByValue:true});
  if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||'DOM');
  return r.result.value
}
async function stable(ms=175){await pause(ms)}
async function wait(code){
  for(let i=0;i<100;i++){if(await dom(code))return;await pause(50)}
  throw Error('wait '+code)
}
async function screenshot(label){
  const image=await call('Page.captureScreenshot',{format:'png'});
  fs.writeFileSync(path.join(box,label+'.png'),Buffer.from(image.data,'base64'));
}
async function viewport(width,scale=1){
  await call('Emulation.setDeviceMetricsOverride',{width,height:1050,deviceScaleFactor:scale,mobile:false});
  await stable(260);
}
async function run(){
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const url='http://127.0.0.1:'+server.address().port+'/#chat';
  child=spawn(exe,['--headless=new','--disable-gpu','--disable-background-networking','--disable-sync',
   '--disable-component-update','--disable-extensions','--no-first-run','--no-default-browser-check',
   '--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
   '--window-size=1600,1300','--user-data-dir='+profile,'--remote-debugging-address=127.0.0.1','--remote-debugging-port=0','about:blank'
  ],{windowsHide:true,stdio:['ignore','ignore','pipe']});
  child.stderr.pipe(process.stderr);
  const file=path.join(profile,'DevToolsActivePort');
  for(let i=0;i<180&&!fs.existsSync(file);i++)await pause(100);
  const [port,addr]=fs.readFileSync(file,'utf8').trim().split(/\r?\n/);
  assert(/^\d+$/.test(port)&&addr.startsWith('/devtools/browser/'));
  ws=new WebSocket('ws://127.0.0.1:'+port+addr);
  ws.onmessage=({data})=>{
    const p=JSON.parse(data),task=pending.get(p.id);
    if(p.method==='Runtime.exceptionThrown')errors.push(p.params.exceptionDetails.text);
    if(task){pending.delete(p.id);p.error?task.fail(Error(p.error.message)):task.ok(p.result)}
  };
  await new Promise((ok,fail)=>{ws.onopen=ok;ws.onerror=fail});
  console.log('BROWSER',kind,(await call('Browser.getVersion')).product);
  const {targetId}=await call('Target.createTarget',{url:'about:blank'});
  sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
  await call('Page.enable');await call('Runtime.enable');
  await viewport(1510);
  await call('Page.addScriptToEvaluateOnNewDocument',{source:'window.issues=[];window.addEventListener("error",e=>issues.push(e.message));'});
  await call('Page.navigate',{url});
  await wait('return !!chat.viewport');
  await dom('window.stats={max:0,frames:0,long:0,worst:0};let last;requestAnimationFrame(function tick(t){stats.frames++;if(last&&t-last>50){stats.long++;stats.worst=Math.max(stats.worst,t-last)}last=t;stats.max=Math.max(stats.max,list.children.length);requestAnimationFrame(tick)});');
  for(const size of [0,1,49,50,51,100,256,257,1000,2001,2000]){
    phase='boundary '+size;count=size;rev++;
    await dom('await selectChat("chat_a")');await stable();
    const seen=await dom('return {rendered:list.children.length,total:chat.viewport?.total,loaded:chat.viewport?.rows.size,last:list.lastElementChild?.dataset.message,bottom:box.scrollHeight-box.scrollTop-box.clientHeight,notice:$("chatNotice").textContent,errors:issues.splice(0)}');
    console.log(phase,JSON.stringify(seen));
    assert.deepEqual(seen.errors,[]);
    if(size===0||size>2000){assert.equal(seen.rendered,0);assert(seen.notice);continue}
    assert.equal(seen.last,'a'+(size-1));assert.equal(seen.loaded,Math.min(size,50));
    assert(seen.rendered>0&&seen.rendered<=24);assert(Math.abs(seen.bottom)<=1);
  }
  phase='before';calls=[];
  await dom('box.scrollTop-=220');await stable();
  const header=await dom('return chat.viewport.anchor');
  await dom('await $("chatOlder").onclick()');await stable();
  const before=await dom('return {size:chat.viewport.rows.size,first:chat.viewport.anchor.index,offset:chat.viewport.anchor.offset,visible:!$("chatLatest").hidden}');
  console.log(phase,JSON.stringify({before,calls}));
  assert(calls.some(r=>r.before));assert.equal(before.size,100);assert(before.visible);
  assert.equal(before.first,header.index);assert(Math.abs(before.offset-header.offset)<=2);
  phase='far';calls=[];
  await dom('window.created=0;const obs=new MutationObserver(records=>{for(const r of records)created+=r.addedNodes.length});obs.observe(list,{childList:true});box.scrollTop=box.scrollHeight*0.62');
  await stable(460);
  const far=await dom('return {created,dom:list.children.length,anchor:chat.viewport.anchor}');
  console.log(phase,JSON.stringify({far,calls}));
  assert(far.anchor.index>1150&&far.anchor.index<1350);assert(far.created<=40);
  assert(calls.length<=3&&calls.every(r=>r.direct));
  phase='stream anchor';
  const position=()=>dom('const a=chat.viewport.anchor;return {id:a.id,top:chatNode(a.id)?.getBoundingClientRect().top-box.getBoundingClientRect().top,follow:a.follow}');
  const start=await position();
  for(let i=1;i<=5;i++){
    await dom('renderColibriProgress({state:"ATTEMPTING",execution_mode:"CLOUDRU_OFFLINE",partial_answer:"строка🙂\\n".repeat('+(i*32)+'),recovery_status:"unsaved"})');
    await stable(30);
  }
  const end=await position(),drift=end.top-start.top;
  console.log(phase,JSON.stringify({start,end,drift}));
  assert.equal(end.id,start.id);assert(Math.abs(drift)<=2);
  await dom('renderColibriProgress(null)');await stable();
  phase='switch';
  await dom('await selectChat("chat_b")');await stable();
  assert.equal(await dom('return list.lastElementChild.dataset.message'),'b0');
  await dom('await selectChat("chat_a")');await stable(380);
  const back=await position();console.log(phase,JSON.stringify({start,back}));
  assert.equal(back.id,start.id);assert(Math.abs(back.top-start.top)<=2);
  phase='import';calls=[];shift=4;rev++;
  await dom('await loadChatHistory(false)');await stable(400);
  const shifted=await position();console.log(phase,JSON.stringify({start,shifted,calls}));
  assert.equal(shifted.id,start.id);assert(Math.abs(shifted.top-start.top)<=2);
  shift=0;rev++;
  await dom('await loadChatHistory(false)');await stable(400);
  phase='search';
  await dom('$("chatFind").value="const range_0280";await findChatText()');
  await stable(360);
  const inspect=()=>dom('const n=node(524);return {anchor:chat.viewport.anchor,selection:String(window.getSelection()),top:n&&chatTextPoint(n,n.children[1].textContent.indexOf("const range_0280")).getBoundingClientRect().top-box.getBoundingClientRect().top,height:box.clientHeight}');
  const found=await inspect();console.log(phase,JSON.stringify(found));assert.equal(found.selection,'const range_0280');assert(found.top>0&&found.top<found.height);
  phase='resize';
  await viewport(1010);
  const narrow=await inspect();console.log(phase,JSON.stringify(narrow));assert(narrow.top>=0&&narrow.top<narrow.height);
  assert(await dom('return $("chatSend").getBoundingClientRect().bottom<=innerHeight'));
  await screenshot('narrow');
  await viewport(1270,1.25);
  const zoom=await inspect();console.log('scale',JSON.stringify(zoom));assert(zoom.top>=0&&zoom.top<zoom.height);
  phase='copy';
  const copy=await dom('let copied;Object.defineProperty(navigator,"clipboard",{value:{writeText:async t=>copied=t}});await node(524).querySelector(".msg-copy").onclick();return {size:copied.length,equal:copied===node(524).querySelector(".msg-text").textContent}');
  console.log(phase,JSON.stringify(copy));assert(copy.equal&&copy.size===item(524,false).text.length);
  phase='keyboard';
  await dom('box.focus();window.y0=box.scrollTop');
  for(const type of ['keyDown','keyUp'])await call('Input.dispatchKeyEvent',{type,key:'PageDown',code:'PageDown',windowsVirtualKeyCode:34});
  await stable(400);
  const moved=await dom('return box.scrollTop-y0');
  console.log(phase,moved);assert(moved>0);
  phase='latest';
  await dom('$("chatLatest").click()');await stable(350);
  const result=await dom('return {bottom:box.scrollHeight-box.scrollTop-box.clientHeight,last:list.lastElementChild.dataset.message,errors:issues,stats}');
  console.log(phase,JSON.stringify(result));assert.equal(result.last,'a1999');assert(Math.abs(result.bottom)<=1);
  assert.equal(posts,0);assert.equal(result.errors.length,0);assert.equal(errors.length,0);
  await screenshot('tail');
  phase='live-to-raw';
  const transfer=await dom(`
    const text='Длинная строка 🌱 с кодом'.repeat(9)+'\\n';
    const live={state:'ATTEMPTING',execution_mode:'CLOUDRU_OFFLINE',mode:'ORDINARY',
      turn_id:'turn_017',assistant_message_id:'live_answer',partial_answer:text.repeat(65),
      progress_cursor:1,recovery_status:'pending'};
    renderColibriProgress(live);
    await new Promise(requestAnimationFrame);
    const partial=$('chatColibriPartial');
    const body=partial.firstChild;
    box.scrollTop-=1800;
    await new Promise(requestAnimationFrame);
    const top=()=>partial.getBoundingClientRect().top;
    const before=top();
    renderColibriProgress({...live,partial_answer:'финиш',progress_from:1,progress_cursor:2,recovery_status:'confirmed',confirmed_bytes:4});
    const after=top(),sameNode=body===partial.firstChild;
    const terminal={...live,state:'SUCCEEDED',answer:partial.textContent};
    const reading=chatStreamReading(terminal);
    renderColibriProgress(terminal);
    showSavedChatAnswer(terminal,reading);
    const saved=chatNode('live_answer');
    return {delta:after-before,terminal:saved.children[1].getBoundingClientRect().top-before,
      sameNode,match:saved.children[1].textContent===text.repeat(65)+'финиш'};
  `);
  console.log(phase,JSON.stringify(transfer));assert(transfer.sameNode&&transfer.match);
  assert(Math.abs(transfer.delta)<=2&&Math.abs(transfer.terminal)<=2);
  assert.equal(posts,0);assert.equal(errors.length,0);
  console.log('HEAP',JSON.stringify(await call('Runtime.getHeapUsage')));
  console.log('PASS',kind);
}
run().catch(async e=>{
  console.log('FAIL',phase,e.message,JSON.stringify(errors));
  try{
    console.log(await dom('return {errors:issues,anchor:chat.viewport?.anchor,scroll:box.scrollTop,height:box.scrollHeight,room:box.clientHeight,error:$("chatError").textContent}'));
    await screenshot('fail');
  }catch{}
  process.exitCode=1;
}).finally(async()=>{
  sessionId=undefined;if(ws)call('Browser.close').catch(()=>{});
  await pause(900);if(child&&child.exitCode===null)child.kill();
  server.closeAllConnections();server.close();
});
