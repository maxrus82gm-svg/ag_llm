$('chatPersonalNew').onclick=createPersonalChat;
$('chatRegisterWorkspace').onclick=createChatWorkspace;
$('chatTestWorkspaceForm').onsubmit=e=>{e.preventDefault();return createTestWorkspace()};
$('chatTestWorkspaceCancel').onclick=()=>{if(!chat.creatingWorkspace){$('chatTestWorkspaceForm').hidden=true;$('chatRegisterWorkspace').focus()}};
$('viewBlueprint').onclick=()=>showView('blueprint');
$('chatRefresh').onclick=()=>{loadChatModel();return loadChatWorkspaces().then(()=>checkTurn())};
$('chatOlder').onclick=async()=>{
  const v=chat.viewport;
  if(v&&v.anchor?.index>0&&v.anchor.index<chat.page.offset){
    if(!v.loading)requestChatRows(v,v.anchor.index-1);
    return;
  }
  return loadChatHistory(true);
};
$('chatScroll').onscroll=()=>{
  const v=chat.viewport;
  if(!v){
    const tail=chatAtBottom($('chatScroll'));
    $('chatHistoryNav').hidden=tail&&!chat.page?.has_more;
    $('chatLatest').hidden=tail;
    return;
  }
  const box=$('chatScroll');
  if(v.paintedTop!==box.scrollTop&&(!v.resize||v.anchor?.follow&&!chatAtBottom(box))){
    if(v.match&&v.match.top!==box.scrollTop)v.match.pin=false;
    v.pendingAnchor=null;
    v.scrolling=true;
    if(!v.queued)rememberChatAnchor(v);
  }
  $('chatLatest').hidden=chatAtBottom(box);
  queueChatPaint(v);
};
$('chatLatest').onclick=()=>{
  const v=chat.viewport;
  if(v){v.pendingAnchor=null;if(v.match)v.match.pin=false;v.scrolling=false;paintChatRows(v,{follow:true})}
  else $('chatScroll').scrollTop=$('chatScroll').scrollHeight;
  $('chatScroll').focus({preventScroll:true});
};
$('chatHideSide').onclick=()=>{
  $('chatShowSide').setAttribute('aria-expanded','false');
  $('chatDialogSide').setAttribute('data-open','false');
  $('chatShowSide').focus()
};
$('chatShowSide').onclick=()=>{
  const visible=$('chatShowSide').getAttribute('aria-expanded')!=='true';
  $('chatShowSide').setAttribute('aria-expanded',String(visible));
  $('chatDialogSide').setAttribute('data-open',String(visible));
};
$('chatFindNext').onclick=findChatText;
$('chatFind').oninput=()=>{
  const v=chat.viewport;
  if(v){v.searching=null;v.match=null}
  text('chatPosition','');text('chatFindNext','Найти далее')
};
$('chatFind').onkeydown=ev=>{if(ev.key==='Enter'){ev.preventDefault();findChatText()}};
$('chatCopyPartial').onclick=async()=>{
  const node=$('chatColibriPartial'),epoch=chat.epoch;
  if(node.hidden)return;
  let status='Скопировано';
  try{await navigator.clipboard.writeText(node.textContent)}catch(_){status='Выделите текст и скопируйте вручную.'}
  if(epoch===chat.epoch&&!node.hidden)text('chatPartialCopyStatus',status);
};
$('chatNew').onclick=()=>chatTurn.compact?createCompactChat(chat.workspace):openChatName('create');
$('chatRename').onclick=()=>{
  if(!chatTurn.compact)return openChatName('rename');
  const c=chat.chats.find(x=>x.chat_id===chat.chat&&x.status==='ok');if(c)beginCompactName(chat.workspace,c.chat_id,c.title)
};
$('chatWorkspaceNameForm').onsubmit=e=>{e.preventDefault();return saveWorkspaceName()};
$('chatWorkspaceNameCancel').onclick=closeWorkspaceName;
$('chatWorkspaceNameInput').onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();closeWorkspaceName()}};
$('chatNameForm').onsubmit=e=>{e.preventDefault();return saveChatName()};
$('chatNameCancel').onclick=()=>closeChatName();
$('chatNameInput').onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();closeChatName()}};
$('chatComposer').onsubmit=e=>{e.preventDefault();return sendTurn()};

function setupChatComposerResize(){
  const grip=$('chatComposerGrip'), input=$('chatInput'), key='webAlarm.chatInputHeight.v1';
  let height=140, drag=null;
  const maximum=()=>Math.max(72,Math.min(420,Math.floor((window.innerHeight||900)*0.42)));
  function apply(value,save=false){
    height=Math.max(72,Math.min(maximum(),Math.round(value)));
    input.style.height=height+'px';grip.setAttribute('aria-valuenow',String(height));grip.setAttribute('aria-valuemax',String(maximum()));
    if(save)try{localStorage.setItem(key,String(height))}catch(_){}
  }
  try{const saved=localStorage.getItem(key);if(saved!==null&&Number.isFinite(Number(saved)))height=Number(saved)}catch(_){}
  apply(height);
  grip.onpointerdown=e=>{if(e.button!==0)return;e.preventDefault();drag={id:e.pointerId,y:e.clientY,height:input.getBoundingClientRect().height};grip.setPointerCapture(e.pointerId)};
  grip.onpointermove=e=>{if(drag&&drag.id===e.pointerId)apply(drag.height+drag.y-e.clientY)};
  const finish=e=>{if(drag&&drag.id===e.pointerId){drag=null;apply(height,true)}};
  grip.onpointerup=finish;grip.onpointercancel=finish;grip.onlostpointercapture=finish;
  grip.onkeydown=e=>{const delta=e.key==='ArrowUp'?16:e.key==='ArrowDown'?-16:0;if(delta||e.key==='Home'||e.key==='End'){e.preventDefault();apply(e.key==='Home'?72:e.key==='End'?maximum():height+delta,true)}};
  window.addEventListener('resize',()=>apply(height));
}

setupChatComposerResize();
$('chatAgentMode').onclick=()=>{
  if(chatTurn.busy||turnPending()||!chat.workspace||!chat.chat)return;
  localStorage.setItem(turnScope()+'.agentRead',agentReadSelected()?'CHAT':'READ');
  renderTurnComposer();
};
$('chatSend').onclick=sendTurn;
$('evmTopmost').onclick=toggleTopmost;
$('evmExternalRefresh').onclick=()=>loadEvm();
$('evmExternalClose').onclick=()=>window.close();
$('shutdownWebAlarm').onclick=async()=>{
  const busy=chatTurn.busy||chatTurn.liveBusy||evm.liveBusy;
  if(!window.confirm('Завершить Студию Нейрополис в этом окне? '+
      (busy?'Есть выполняющиеся операции: сервер дождётся их завершения в пределах тайм-аута. ':'')+
      'Настройки EVM, модели, история и бюджеты сохранятся.'))return;
  $('shutdownWebAlarm').disabled=true;
  try{
    if(!chatEdit.token)await loadChatWriteAccess();
    const result=await api('/ui/shutdown',{method:'POST',headers:{[CHAT_WRITE_HEADER]:chatEdit.token},body:{confirmation:'SHUTDOWN WEB ALARM'}});
    if(result.state!=='STOPPING')throw Error('Сервер не подтвердил остановку');
    text('shutdownResult','Студия Нейрополис завершает работу. Дождитесь остановки сервера; эту вкладку можно закрыть.');
    $('shutdownResult').hidden=false;
  }catch(error){
    text('shutdownResult',error.code==='chat_recovery_pending'?'Запись ещё идёт. Дождитесь завершения и повторите остановку.':
      error.code==='chat_recovery_unsaved'?'Часть ответа пока не сохранена. Скопируйте текст, проверьте свободное место и повторите остановку.':
      'Остановка не подтверждена: '+(error.message||'неизвестная ошибка'));
    $('shutdownResult').hidden=false;
    $('shutdownWebAlarm').disabled=false;
  }
};
$('cleanupInstances').onclick=async()=>{
  $('cleanupInstances').disabled=true;
  try{
    const list=await api('/ui/instances');
    const extra=(list.instances||[]).filter(x=>x.state==='EXTRA_CONFIRMED');
    const unverified=(list.instances||[]).filter(x=>x.state==='UNVERIFIED'||x.state==='LEGACY_UNVERIFIED').length;
    if(!extra.length){text('instanceResult','Доказанных лишних экземпляров нет. Неподтверждённых записей: '+unverified+'. Текущий сервер не затронут.');return}
    const description=extra.map(x=>x.profile+' · порт '+x.port+' · PID '+x.pid+' · '+(x.stale_ui?'старая версия':'та же версия')).join('\n');
    if(!window.confirm('Завершить только подтверждённые лишние экземпляры? Текущий чат останется открытым.\n'+description))return;
    if(!chatEdit.token)await loadChatWriteAccess();
    const result=await api('/ui/instances/cleanup',{method:'POST',headers:{[CHAT_WRITE_HEADER]:chatEdit.token},
      body:{confirmation:'CLEAN EXTRA WEB ALARM',instance_ids:extra.map(x=>x.instance_id)}});
    const states=(result.results||[]).map(x=>x.instance_id.slice(0,8)+': '+x.state).join('; ');
    text('instanceResult','Запрошена остановка лишних экземпляров: '+states+'. Текущий сервер и чат продолжают работу. Обновите диагностику после завершения.');
  }catch(error){text('instanceResult','Очистка не подтверждена: '+(error.message||'ошибка диагностики'))}
  finally{$('instanceResult').hidden=false;$('cleanupInstances').disabled=false}
};
async function checkPageInstance(){
  try{
    const current=await api('/ui/instance');
    const loaded=$('waUiVersion').getAttribute('content');
    if(loaded!==current.ui_version){
      text('instanceResult','Версия HTML/JS этой страницы отличается от сервера. Обновите страницу без кеша.');
      $('instanceResult').hidden=false;
    }
  }catch(_){/* Older server: diagnostics unavailable, no automatic action. */}
}
$('chatRecoverQuestion').onclick=()=>{
  const key=turnScope()+'.refused',previous=localStorage.getItem(key),input=$('chatInput');
  if(!previous||input.readOnly)return;
  input.value=previous+(input.value?'\n'+input.value:'');saveChatDraft(input.value);
  if(readChatDraft()===input.value)localStorage.removeItem(key);
  updateDraftMeter();input.focus()
};
let previewTimer;
$('chatInput').oninput=()=>{
  saveChatDraft($('chatInput').value);text('chatCopyStatus','');
  clearTimeout(previewTimer);
  if(limitState?.caps?.standard){
    delete limitState.caps.projection;
    delete limitState.caps.usage;
    if($('chatPreferences').open){
      text('chatContextInfo','Пересчитываем контекст…');
      previewTimer=setTimeout(requestForecast,350)
    }
  }
  updateDraftMeter()
};
let activeForecast;
function requestForecast(){
  if(!$('chatPreferences').open||!$('chatLimits').open)return;
  const scope=turnScope(),model=chatTurn.model,draft=$('chatInput').value;
  if(activeForecast&&activeForecast.scope===scope&&activeForecast.model===model&&activeForecast.draft===draft)
    return activeForecast.promise;
  const ticket={scope,model,draft};activeForecast=ticket;
  ticket.promise=refreshLimits().finally(()=>{if(activeForecast===ticket)activeForecast=null});
  return ticket.promise;
}
$('chatLimits').ontoggle=requestForecast;
$('chatPreferences').ontoggle=requestForecast;
$('chatThinkQuick').onclick=()=>{
  if(!$('chatPreferences').open)$('chatGear').click();
  ($('chatThinkingLine').hidden?$('chatEffort'):$('chatThinking')).focus();
};
$('chatGear').onclick=()=>{
  const prefs=$('chatPreferences');prefs.open=!prefs.open;
  if(prefs.open){$('chatLimits').open=true}
  $('chatGear').setAttribute('aria-expanded',String(prefs.open));
};
$('chatPrefsClose').onclick=()=>{$('chatPreferences').open=false;$('chatGear').setAttribute('aria-expanded','false');$('chatGear').focus()};
$('chatLimitRefresh').onclick=async()=>{await refreshLimits();if(turnScope())await loadChatHistory(false)};
$('chatCopyDraft').onclick=async()=>{
  const epoch=chat.epoch;
  try{await navigator.clipboard.writeText($('chatInput').value);if(epoch===chat.epoch)text('chatCopyStatus','Скопировано')}
  catch(_){if(epoch===chat.epoch)text('chatCopyStatus','Выделите текст и скопируйте вручную.')}
};
$('chatContinueNew').onclick=()=>{
  if(!chatTurn.ordinary||!turnScope()||!window.confirm('Открыть новый чат здесь? Черновик останется в текущем чате. История не переносится.'))return;
  saveChatDraft($('chatInput').value);
  return chatTurn.compact?createCompactChat(chat.workspace===chatTurn.personalWorkspaceId?null:chat.workspace):openChatName('create')
};
$('chatInput').onkeydown=e=>{
  if(e.key!=='Enter'||e.shiftKey||e.isComposing)return;
  if(chatTurn.ordinary&&picker.saving===turnScope()){e.preventDefault();return}
  if(!$('chatSend').disabled){e.preventDefault();return sendTurn()}
};
$('chatReconnect').onclick=startGigaChat;
$('chatTurnCheck').onclick=()=>checkTurn(true);
$('chatTurnCancel').onclick=cancelTurn;
$('chatTurnNew').onclick=()=>{if(chatTurn.state==='UNKNOWN'&&(!modelChat()||!chatTurn.busy)){
  if(modelChat()){chatTurn.dismissed.set(turnScope(),turnPending()?.key);chatTurn.state=null;$('chatTurnNew').hidden=true}
  localStorage.removeItem(turnScope());if(!chatTurn.ordinary)$('chatInput').value='';text('chatTurnStatus','Новый запрос. Прежний исход остаётся неизвестным.');renderTurnComposer()
}};
$('chatModelPick').onclick=()=>openPicker();
$('chatPreferencesSave').onclick=()=>saveChatPreferences();
$('chatAnswerExtended').onclick=()=>{$('chatAnswerTokens').value='20000'};
try{
  const saved=JSON.parse(localStorage.getItem('webAlarm.selection')||'{}');
  if(typeof saved.workspace==='string')view.workspace=saved.workspace;
  if(typeof saved.task==='string')view.task=saved.task;view.restoredDraft=saved.draft===true
}
catch(_){
}
setInterval(()=>{
  if(!stage5Offline&&$('autoRefresh').checked&&!document.hidden&&!view.creating)refresh();
  if(view.healthAt&&Date.now()-view.healthAt>45000){text('serverStatus','Проверка связи устарела');$('serverStatus').setAttribute('data-state','checking')}
  if(view.loadedAt&&Date.now()-view.loadedAt>45000&&view.fresh)setFresh(false,'Снимок старше 45 секунд. Обновите перед использованием NEXT SAFE ACTION.')
}
,15000);
setInterval(()=>{
  if(stage5Offline||document.hidden||evm.saving||evm.checking||evm.drag)return;
  if(EXTERNAL_MODEL||evm.view==='evm')loadEvm();
  else if(chat.started&&chatTurn.ordinary)loadChatAccess();
},8000);
showView(initialView(),true);
if(stage5Offline){
  for(const id of ['viewOperator','viewBlueprint','viewEvm','refresh'])$(id).hidden=true;
  $('autoRefresh').parentNode.hidden=true;
  $('chatRegisterWorkspace').setAttribute('title','Создать временный TEST Workspace');
  $('chatModel').setAttribute('title','Модель следующего TEST-запроса');
  $('chatModelPick').setAttribute('title','Выбрать модель следующего TEST-запроса');
  text('serverStatus','TEST · OFFLINE');$('serverStatus').setAttribute('data-state','checking');
}else refresh();
if(!stage5Offline)checkPageInstance();
