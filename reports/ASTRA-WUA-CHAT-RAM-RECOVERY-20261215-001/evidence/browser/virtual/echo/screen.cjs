'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http');
const {spawn}=require('node:child_process'),assert=require('node:assert/strict');
const [box,kind]=process.argv.slice(2);
assert.equal(box,process.env.CODEX_REVIEW_SANDBOX);
const profile=path.join(box,'profile'),html=fs.readFileSync(path.join(box,'index.html'));
assert(!fs.existsSync(profile));
const exe=kind==='edge'?'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe':'C:/Program Files/Google/Chrome/Application/chrome.exe';
const pause=ms=>new Promise(r=>setTimeout(r,ms));
let count=224,rev=0,shift=0,ws,sessionId,id=0,child,phase='init',calls=[],errors=[],posts=0;
const pending=new Map(),cid='chat_a',wid='ws_a',cidB='chat_b';
const chats=[{chat_id:cid,status:'ok',title:'Пример кода'},{chat_id:cidB,status:'ok',title:'Соседний диалог'}];
const item=(i,other)=>({message_id:(other?'b':'a')+i,role:i===223?'assistant':'user',outcome:i%2?'request':'completed',
  text:i===223?'Seed '.repeat(115)+'end':other?'Соседний диалог':i===524?Array.from({length:660},(_,j)=>
    'const range_'+String(j).padStart(4,'0')+' = "'+'Пример 🌱 abcdef '.repeat(11)+'";').join('\n'):
    i===222?'Seed question '.repeat(37)+'end':'Архив 123 '+'текст '.repeat(84)});
const server=http.createServer(async(req,res)=>{await pause(45);
  const u=new URL(req.url,'http://127.0.0.1'),p=u.pathname,q=u.searchParams;
  function reply(value,status=200){res.writeHead(status,{'content-type':'application/json','cache-control':'no-store'});res.end(JSON.stringify(value))}
  if(req.method!=='GET'){posts++;return reply({},403)}
  if(p==='/'){res.writeHead(200,{'content-type':'text/html;charset=utf-8','cache-control':'no-store'});return res.end(html)}
  if(p==='/status')return reply({service:'web_alarm_server',mode:'server',api_version:1});
  if(p==='/workspaces')return reply({workspaces:[]});
  if(p==='/ui/tasks')return reply({active:[],completed:[],errors:[]});
  if(p==='/ui/capabilities')return reply({folder_picker:{available:false,reason:'disabled'}});
  if(p==='/ui/ultra-chat/capability')return reply({ultra_chat:{available:true,header:'X-WebAlarm-Ultra-Chat-Token',token:'T'.repeat(43)},
    turn_test:{mode:'ORDINARY',available:true,chat_preferences:true,execution_mode:'OFFLINE_APPLICATION',models:[{model_id:'gigachat_2_pro',display_name:'GigaChat Pro'}]}});
  if(p==='/ui/ultra-chat/write-capability')return reply({ultra_chat_write:{available:true,header:'X-WebAlarm-Ultra-Chat-Write-Token',token:'W'.repeat(43)}});
  if(p==='/ultra/chat/workspaces')return reply({state:'ok',workspaces:[{wa_workspace_id:wid,display_name:'Стенд',history:'ok'}]});
  if(p.endsWith('/chats'))return reply({state:'ok',wa_workspace_id:wid,chats});
  if(p.endsWith('/settings'))return reply({settings:{compression_threshold_tokens:250000,answer_tokens:10000}});if(p.endsWith('/model'))return reply({model_ref:'gigachat_2_pro',persisted:true});
  if(p.endsWith('/latest'))return reply({turn:{mode:'ORDINARY',state:'SUCCEEDED',execution_mode:'CLOUDRU_REAL',turn_id:'t_first',user_message_id:'a222',assistant_message_id:'a223',idempotency_key:'seed',references:{model_ref:'gigachat_2_pro'}}});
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

  phase='pending';
  await viewport(1450,1);
  const x=await dom(`
    const trace=window.trace=[];
    for(const key of ['paintChatRows','startChatViewport','rememberChatAnchor','queueChatPaint','renderChatHistory']){
       const prev=window[key];
       window[key]=(...args)=>{const a=box.scrollTop,b=box.scrollHeight,d=box.clientHeight;
         const out=prev(...args);
         if(key==='renderChatHistory')$('chatUsage').style.paddingBottom='150px';
         const v=chat.viewport;
         trace.push([key,a,b,d,box.scrollTop,box.scrollHeight,box.clientHeight,v?.anchor?.index,v?.anchor?.follow,v?.scrolling,v?.resize]);return out};
    }
    await selectChat("chat_a");
    await new Promise(resolve=>setTimeout(resolve,560));
    const native=window.fetch.bind(window);
    const rows=[];
    window.fetch=(url,options)=>url.endsWith('/turns')&&options.method==='POST'?new Promise(()=>{}):native(url,options);
    const snapshot=label=>rows.push({label,top:box.scrollTop,he:box.scrollHeight,ch:box.clientHeight,gap:box.scrollHeight-box.scrollTop-box.clientHeight,bottom:box.getBoundingClientRect().bottom,end:list.lastElementChild?.children[1].getBoundingClientRect().top,follow:chat.viewport?.anchor?.follow,echo:!!chat.echo,disabled:$("chatSend").disabled});
    const oldEcho=chatEcho;
    chatEcho=(...args)=>{snapshot('beforeEcho');oldEcho(...args);snapshot('afterEcho')};
    snapshot('initial');
    const field=$("chatInput");
    field.value='Проверка 84 · сетевой обрыв';field.dispatchEvent(new Event('input'));
    snapshot('input');
    field.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}));
    snapshot('keydown');
    await new Promise(requestAnimationFrame); snapshot('frame1');
    await new Promise(requestAnimationFrame); snapshot('frame2');
    await new Promise(resolve=>setTimeout(resolve,300)); snapshot('final');
    return [trace,rows];
  `);
  console.log('probe',JSON.stringify(x));
  await screenshot('probe');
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
