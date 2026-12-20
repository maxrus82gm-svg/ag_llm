const CHAT_REASON={missing_history:'В папке нет истории Ultra',missing_path:'Папка недоступна',not_directory:'Путь не является папкой',invalid_metadata:'Данные Ultra повреждены',unsupported_version:'Данные Ultra более новой версии',unsafe_storage_link:'Внутри хранилища Ultra ссылка вместо папки или файла — чтение запрещено',unreadable:'Данные не читаются',unsupported_registration_id:'Эта регистрация не поддерживается Чатом Нейрополис',registry_unavailable:'Реестр Workspace недоступен',too_many_workspaces:'Слишком много Workspace',chats_listing_too_large:'Слишком много диалогов для просмотра',history_too_large:'История слишком большая для просмотра',foreign_identity:'Диалог принадлежит другому Workspace',chat_damaged:'Диалог повреждён',ultra_core_unavailable:'Общее ядро Ultra недоступно'};
const CHAT_RATE_LIMIT='Сообщение сохранено. Провайдер ограничил запрос (HTTP 429). Ответ модели не получен.';
const HTTP_REFUSALS={provider_http_429:CHAT_RATE_LIMIT+' Проверьте квоту и повторите позже.',
  provider_http_503:'Провайдер получил запрос, сервис временно недоступен (HTTP 503). Повторите позже.'};
const CHAT_OUTCOME={failed:['Ошибка выполнения (старая запись), не ответ модели','bad'],no_answer:['Ответ не сохранён','warn'],interrupted:['Прервано · исход неизвестен','unknown'],unknown:['Исход неизвестен','unknown'],pending:['Ожидает выполнения','warn'],running:['Выполняется','active'],cancelled:['Отменено до выполнения','warn'],request_failed:['Выполнение завершилось ошибкой','bad']};
function chatReason(code){return CHAT_REASON[code]||'Недоступно ('+String(code)+')'}
function chatTime(value){return typeof value==='string'?value.replace('T',' ').slice(0,19):''}
function chatCount(map){return Object.values(map||{}).reduce((sum,n)=>sum+(Number(n)||0),0)}
let accessRevision=0;
async function loadChatAccess(){
  const revision=++accessRevision;
  const access=await api('/ui/ultra-chat/capability').catch(error=>{
    if(revision!==accessRevision)return null;
    // A failed capability renewal is not a response from the protected resource.
    if(error?.serverRejected)error.chatAccessFailed=true;
    chatTurn.accessUnconfirmed=true;renderTurnComposer();throw error
  }),c=access?.ultra_chat;
  if(revision!==accessRevision)return;
  chatTurn.accessUnconfirmed=c?.available!==true;
  chatTurn.ordinary=access?.turn_test?.mode==='ORDINARY';
  chatTurn.compact=access?.turn_test?.compact_sidebar===true;
  chatTurn.colibri=access?.turn_test?.colibri_offline===true;
  chatTurn.colibriStandard=access?.turn_test?.colibri_standard===true;
  chatTurn.colibri=chatTurn.colibri||chatTurn.colibriStandard;
  chatTurn.executionMode=access?.turn_test?.execution_mode;
  chatTurn.provider=access?.turn_test;
  $('studioChatSettings').hidden=stage5Offline||access?.turn_test?.chat_storage_settings!==true;
  chatTurn.personalWorkspaceId=typeof access?.turn_test?.personal_workspace_id==='string'?access.turn_test.personal_workspace_id:null;
  chatTurn.liveWorkspaceId=typeof access?.turn_test?.live_workspace_id==='string'?access.turn_test.live_workspace_id:null;
  chatTurn.testModelPreferences=stage5Offline&&access?.turn_test?.mode==='TEST_OFFLINE'&&access.turn_test.chat_model_preferences===true;
  chatTurn.available=access?.turn_test?.available===true&&access.turn_test.mode===(chatTurn.ordinary?'ORDINARY':stage5Offline?'TEST_OFFLINE':'TEST');
  chatTurn.preferencesEnabled=modelChat()&&access?.turn_test?.chat_preferences===true;
  if(modelChat()){
    chatTurn.models=Array.isArray(access.turn_test.models)?access.turn_test.models:[];
    if(!chatTurn.models.some(m=>m.model_id===chatTurn.model)&&
       !(chatTurn.ordinary&&chat.chat&&chatTurn.model))
      chatTurn.model=chatTurn.models[0]?.model_id??null;
    if(chatTurn.testModelPreferences){chatTurn.model=null;chatTurn.testModelLoaded=false;}
  }
  if(picker.open&&chatTurn.ordinary)renderModelOptions(false);
  renderTurnComposer();
  if(!c||typeof c.available!=='boolean'||c.header!==CHAT_TOKEN_HEADER)throw Error('Некорректный ответ сервера о доступе к истории');
  chat.token=c.available&&typeof c.token==='string'&&c.token.length>=32?c.token:null;
  if(!chat.token)throw Object.assign(Error(c.reason==='disabled'?'Чтение истории Чата Нейрополис выключено при запуске сервера.':
    c.reason==='non_loopback_bind'?'Чтение истории Чата Нейрополис недоступно: сервер запущен не на локальном адресе.':'Чтение истории Чата Нейрополис недоступно в этом режиме сервера.'),{chatUnavailable:true});
}
async function chatGet(path,mapFetchError){
  if(!chat.token)await loadChatAccess();
  const read=()=>{
    // Fetch can also reject with TypeError for an invalid header, even after renewal.
    if(mapFetchError&&/[\0\r\n]|[^\x00-\xff]/.test(chat.token))throw Object.assign(Error(),{chatTokenRejected:true});
    return api(path,{headers:{[CHAT_TOKEN_HEADER]:chat.token}},mapFetchError);
  };
  try{return await read()}
  catch(e){
    if(e.code!=='ultra_chat_token_invalid')throw e;
    chat.token=null;await loadChatAccess();// the server was restarted: one new capability, one repeat
    try{return await read()}
    catch(again){if(again.code==='ultra_chat_token_invalid'){chat.token=null;throw Object.assign(Error(),{chatTokenRejected:true})}throw again}
  }
}
function chatFailure(e){
  if(e.chatUnavailable){text('chatAccess',e.message);notice('chatError','');chat.workspaces=[];chat.chats=[];renderChatWorkspaces();renderChatList();text('chatWorkspaceState','');text('chatListState','');return}
  notice('chatError',e.chatTokenRejected?'Доступ к истории недействителен — обновите страницу.':
    e.httpStatus===403?'Сервер не разрешил чтение истории. Проверьте доступ и нажмите «Обновить».':
    'Не удалось загрузить данные Чата Нейрополис. Проверьте, запущена ли Студия Нейрополис, и нажмите «Обновить».')
}

/* UI assembly boundary */
function clearChatHistory(title){
  measuredDraft=null;
  limitRevision++;limitState=null;$('chatDraftActions').refused=false;
  text('chatCopyStatus','');text('chatLimitSource','');$('chatLimitRows').replaceChildren();
  chat.historyRevision++;
  clearChatViewport();
  $('chatShowSide').setAttribute('aria-expanded','false');$('chatDialogSide').setAttribute('data-open','false');
  $('chatGear').hidden=true;$('chatPreferences').open=false;
  chat.openingHistory=true;chat.historyRefresh=null;
  chat.clock=null;chat.echo=null;chat.liveUser=null;
  chatTurn.busy=chatTurn.sending.has(turnScope());
  clearColibriProgressTimer();renderColibriProgress(null);
  chatTurn.checkRevision++;chatTurn.checking=0;chatTurn.checkCount=0;text('chatTurnCheckResult','');
  if(chatTurn.testModelPreferences){closePicker(false);chatTurn.testModelRevision=(chatTurn.testModelRevision||0)+1;chatTurn.testModelBusy=false;chatTurn.testModelLoaded=false;chatTurn.model=null;}
  if(modelChat()){
    chatTurn.state=null;chatTurn.cancellationPending=false;
    $('chatTurnNew').hidden=true;
    const pending=turnPending();
    $('chatInput').value=chatTurn.ordinary&&(pending?.accepted||pending?.detached)?readChatDraft():pending?.text??readChatDraft();
  }
  text('chatTitle',title);chatNotices([]);$('chatHistory').replaceChildren();$('chatOlder').hidden=true;text('chatTurnStatus','');renderChatUsage(null);
  limitRevision++;preferencesSnapshot=null;limitState=null;explainWindow(null);
  chatPreferencesRevision++;chatPreferencesLoadedFor=null;$('chatPreferences').hidden=true;preferencesBusy(true);text('chatPreferencesStatus','');renderTurnComposer()
}
const EMPTY_CHAT='В этом диалоге нет сообщений.';
function chatMessage(m){
  // A reopened history can only infer interruption from the durable log.
  // The live owner can confirm this exact user RAW is still running.
  if(m.role==='user'&&m.outcome==='interrupted'&&m.message_id===chat.liveUser)m={...m,outcome:'running'};
  const li=element('li',null,'msg'),failed=m.outcome==='failed',meta=element('div',null,'msg-meta');
  li.setAttribute('data-role',m.role);li.setAttribute('data-outcome',m.outcome);li.setAttribute('data-message',m.message_id);
  meta.append(element('strong',m.role==='user'?'Вы':m.role==='assistant'?(failed?'Ошибка выполнения':'Ultra'):m.role==='system'?'Система':'Инструмент'));
  if(m.created_at)meta.append(element('span',chatTime(m.created_at)));
  if(m.model&&!failed)meta.append(element('span',m.model,'tag'));
  const limited=m.role==='user'&&Object.hasOwn(HTTP_REFUSALS,m.diagnostic_code);
  const outcome=CHAT_OUTCOME[m.outcome];if(outcome&&!limited)meta.append(element('span',outcome[0],'tag '+outcome[1]));
  li.append(meta,m.too_large_for_page?element('p','Сообщение слишком большое для одной страницы ('+m.size_bytes+' байт) и не показано.','muted'):element('div',m.text,'msg-text'));
  if(limited)li.append(element('p',HTTP_REFUSALS[m.diagnostic_code],'warn'));
  if(!m.too_large_for_page&&typeof m.text==='string'){
    const footer=element('div',null,'msg-footer'), status=element('span','');
    status.setAttribute('role','status');
    const button=element('button','Копировать','msg-copy');button.type='button';button.title='Копировать сообщение';button.setAttribute('aria-label','Копировать сообщение');
    button.onclick=async()=>{try{await navigator.clipboard.writeText(m.text);status.textContent='Скопировано'}catch(_){status.textContent='Не удалось скопировать. Выделите текст вручную.'}};
    footer.append(button,status);li.append(footer);
    if(m.role==='user'&&/^turn_[a-f0-9]{64}$/.test(m.draft_turn_id)){
      const warn=element('span',m.recovery_status==='unsaved'?'Часть ответа пока не сохранена.':'Прерванный ответ · черновик','warn');
      const draft=element('button','Копировать черновик ответа');
      draft.type='button';
      draft.onclick=async()=>{
        const epoch=chat.epoch;
        try{
          const current=await chatGet(turnBase()+'/'+m.draft_turn_id);
          if(epoch!==chat.epoch)return;
          if(current.turn_id!==m.draft_turn_id||current.user_message_id!==m.message_id||
             !['UNKNOWN','FAILED'].includes(current.state)||typeof current.draft_answer!=='string'||!current.draft_answer)
            throw Error('draft unavailable');
          await navigator.clipboard.writeText(current.draft_answer);
          status.textContent='Черновик скопирован';
          if(current.recovery_status==='confirmed')warn.textContent='Прерванный ответ · черновик';
        }catch(_){status.textContent='Не удалось скопировать черновик. Проверьте состояние запроса.'}
      };
      li.append(warn,draft);
    }
  }
  if(m.role==='assistant'&&m.metrics){
    const u=m.metrics.usage||{}, count=k=>Number.isSafeInteger(u[k])&&u[k]>=0?String(u[k]):'—';
    const parts=[];
    if(['prompt_tokens','completion_tokens','total_tokens','reasoning_tokens','precached_prompt_tokens'].some(k=>Number.isSafeInteger(u[k])&&u[k]>=0)){
      parts.push('Токены: вход '+count('prompt_tokens')+' / выход '+count('completion_tokens')+' / всего '+count('total_tokens'));
      if(Number.isSafeInteger(u.reasoning_tokens)&&u.reasoning_tokens>=0)parts.push('рассуждения (внутри выхода) '+count('reasoning_tokens'));
      const cache=Number.isSafeInteger(u.cached_prompt_tokens)?'cached_prompt_tokens':'precached_prompt_tokens';
      if(Number.isSafeInteger(u[cache])&&u[cache]>=0)parts.push('кэш '+count(cache));
    }
    if(Number.isFinite(m.metrics.elapsed_seconds)&&m.metrics.elapsed_seconds>=0)parts.unshift('Запрос '+m.metrics.elapsed_seconds.toFixed(2)+' с');
    if(Number.isFinite(m.metrics.ttft_ms)&&m.metrics.ttft_ms>=0)parts.push('Первый токен '+(m.metrics.ttft_ms/1000).toFixed(2)+' с');
    if(Number.isFinite(m.metrics.decode_tokens_per_second)&&m.metrics.decode_tokens_per_second>=0)parts.push(m.metrics.decode_tokens_per_second.toFixed(1)+' ток/с');
    else if(m.metrics.slot)parts.push('Скорость генерации не передана');
    const target=[m.metrics.model,[m.metrics.manager,m.metrics.slot].filter(Boolean).join(' / '),m.metrics.engine].filter(Boolean).join(' · ');
    if(target)parts.unshift(target);
    if(m.metrics.provenance)parts.unshift(m.metrics.provenance);
    else if(m.metrics.synthetic)parts.unshift('TEST');
    if(parts.length)li.append(element('div',parts.join(' · '),'msg-metrics'));
    if(chatTurn.ordinary&&(screenTimes.has(m.message_id)||m.metrics.provenance==='REAL')){
      const label=element('div',null,'msg-metrics');
      label.sample=screenTimes.get(m.message_id);li.append(label);
      measureChatText(li.children[1],label,label.sample);
    }
  }
  return li
}
function validChatWorkspaces(d){return Boolean(d&&['ok','unavailable','too_large'].includes(d.state)&&Array.isArray(d.workspaces)&&d.workspaces.every(w=>w&&typeof w.wa_workspace_id==='string'&&typeof w.display_name==='string'&&typeof w.history==='string'))}
function validChatList(d){return Boolean(d&&['ok','unavailable','too_large'].includes(d.state)&&Array.isArray(d.chats)&&d.chats.every(c=>c&&typeof c.chat_id==='string'&&typeof c.status==='string'&&(c.status!=='ok'||typeof c.title==='string')))}
function validChatHistory(d){
  return Boolean(d&&['complete','partial','empty','too_large','unavailable'].includes(d.history_state)&&Array.isArray(d.messages)&&d.page&&typeof d.page.has_more==='boolean'&&
    d.messages.every(m=>m&&typeof m.message_id==='string'&&['user','assistant','system','tool'].includes(m.role)&&typeof m.outcome==='string'&&(typeof m.text==='string'||m.too_large_for_page===true)))
}

/* UI assembly boundary */
function renderChatHistory(data,older=false,pending=null){
  text('chatTitle',data.chat?.title||chat.chats.find(c=>c.chat_id===chat.chat)?.title||'Диалог');
  if(chatTurn.compact&&typeof data.chat?.title==='string'){
    const item=chat.chats.find(c=>c.chat_id===chat.chat);
    const activity=!older&&data.messages?.length?data.messages.at(-1).created_at:item?.last_activity_at;
    if(item&&(item.title!==data.chat.title||item.last_activity_at!==activity)){
      item.title=data.chat.title;item.last_activity_at=activity;renderCompactWorkspaces()
    }
  }
  const notes=[];
  if(data.history_state==='unavailable')notes.push(['error','История недоступна: '+chatReason(data.reason)+'.']);
  else if(data.history_state==='too_large')notes.push(['error',chatReason('history_too_large')+'. История не показана и не обрезана.']);
  else if(data.history_state==='partial')notes.push(['warning','Показана не вся история: не показано записей — '+chatCount(data.excluded)+' (повреждены, принадлежат другому диалогу или недоступны).']);
  else if(data.history_state==='empty')notes.push(['info',EMPTY_CHAT]);
  if(data.outcome_source==='run_index_unavailable')notes.push(['info','Журнал запусков недоступен: исход старых ответов определён только по их тексту.']);
  chatNotices(notes);
  const box=$('chatScroll'),top=box.scrollTop||0,before=box.scrollHeight||0,follow=chat.openingHistory||chatAtBottom(box);
  const list=$('chatHistory');
  if(rangePage(data)){
    startChatViewport(data,older,pending,follow);
    chat.openingHistory=false;
    return;
  }
  if(chat.viewport)clearChatViewport();
  $('chatHistoryNav').hidden=!chat.page?.has_more;
  if(older&&chatTurn.ordinary){
    // A cursor page precedes the current slice. Keep its tail (including the live echo) intact.
    list.prepend(...data.messages.map(chatMessage));
    if(pending?.userId)chatEcho(pending);
  }else{
    list.replaceChildren(...chat.messages.map(chatMessage));
    if(chatTurn.ordinary)chatEcho(pending);
  }
  $('chatOlder').hidden=!chat.page?.has_more;
  box.scrollTop=older?top+(box.scrollHeight||0)-before:follow?box.scrollHeight||0:top;
  chat.openingHistory=false;
}

/* UI assembly boundary */
// A click during a tail refresh must use its *new* cursor. It cannot supersede
// the receipt's snapshot, or append a page based on the old boundary.
async function loadChatHistory(older){
  if(!chatTurn.ordinary)return readChatHistory(older);
  if(older){
    const epoch=chat.epoch;
    while(chat.historyRefresh){
      await chat.historyRefresh;
      if(epoch!==chat.epoch)return;
    }
    return readChatHistory(true);
  }
  const refresh=chat.historyRefresh=readChatHistory(false);
  try{await refresh}finally{if(chat.historyRefresh===refresh)chat.historyRefresh=null}
}
function chatReadingPrefix(data){
  // Keep the loaded prefix only across a complete, contiguous, append-only overlap.
  if(!chatTurn.ordinary||chat.openingHistory||chatAtBottom($('chatScroll'))||
     data.history_state!=='complete'||!data.page.has_more||!data.messages.length)return 0;
  const start=chat.messages.findIndex(m=>m.message_id===data.messages[0].message_id);
  if(start<=0||!Number.isSafeInteger(data.total_messages)||start+data.messages.length>data.total_messages)return 0;
  return chat.messages.slice(start).every((m,i)=>m.message_id===data.messages[i]?.message_id)?start:0;
}
// The user RAW may be in a fresh snapshot before the POST receipt. History carries
// no request keys. Resolve ambiguous IDs through the existing read-only Turn route.
async function chatEchoIdentity(pending,messages){
  try{return {turn:await readTurnByKey(turnBase(),pending,messages)}}
  catch(e){
    if(missingTurn(e)||incompleteTurn(e))return {};
    if(temporaryTurnLookup(e))return {unavailable:true};
    throw e;
  }
}
async function readChatHistory(older){
  if(!chat.workspace||!chat.chat||(older&&(chat.olderBusy||!chat.page?.next_before)))return;
  const epoch=chat.epoch,request=++chat.historyRevision;
  let path='/ultra/chat/workspaces/'+encodeURIComponent(chat.workspace)+'/chats/'+encodeURIComponent(chat.chat)+'/messages?limit='+CHAT_PAGE;
  if(!older){chat.olderBusy=false;$('chatOlder').disabled=false}
  if(older){path+='&before='+encodeURIComponent(chat.page.next_before);chat.olderBusy=true;$('chatOlder').disabled=true}
  try{
    const current=()=>epoch===chat.epoch&&request===chat.historyRevision;
    const data=await chatGet(path).catch(e=>{
      if(current()&&e.code!=='cursor_not_found')invalidateChatRanges(e);
      throw e;
    });
    if(!current())return;
    if(!validChatHistory(data))throw Error('Некорректный ответ сервера об истории диалога');
    let pending=chatTurn.ordinary?turnPending():null;
    if((rangePage(data)||pending&&!pending.agent)&&(data.wa_workspace_id!==chat.workspace||data.chat_id!==chat.chat||
       (data.chat&&data.chat.chat_id!==chat.chat)||new Set(data.messages.map(m=>m.message_id)).size!==data.messages.length))
      throw Error('Некорректная страница истории');
    if(!older&&pending?.key&&!pending.agent&&!pending.userId){
      const known=chat.echo?.echoKey===pending.key?new Set(chat.messages.map(m=>m.message_id)):null;
      const candidates=data.messages.filter(m=>m.role==='user'&&!known?.has(m.message_id));
      if(candidates.length){
        const key=pending.key,revision=chatTurn.revision;
        const {turn,unavailable}=await chatEchoIdentity(pending,data.messages);
        if(!current())return;
        pending=turnPending();
        if(pending?.key!==key)return;
        if(!pending.userId&&(unavailable||revision!==chatTurn.revision)){
          if(revision===chatTurn.revision&&!chatTurn.checking)text('chatTurnCheckResult',CHAT_LOOKUP_WAIT);
          // Keep the entire page. A possible collision defers only the extra bubble.
          // Text can never identify a RAW, acknowledge receipt or consume the draft.
          if(candidates.some(m=>m.too_large_for_page||m.text===pending.text))pending=null;
        }else if(turn&&!pending.userId){
          // Display only. The normal receipt/status path still owns acceptance and the draft.
          pending={...pending,userId:turn.user_message_id};
          if(turn.state==='ATTEMPTING'&&!turn.cancel_requested)chat.liveUser=turn.user_message_id;
        }
      }
    }
    notice('chatError','');
    if(older&&chat.viewport&&(!rangePage(data)||data.page.version!==chat.viewport.version||data.total_messages!==chat.viewport.total))
      return loadChatHistory(false);
    const keep=older||rangePage(data)?0:chatReadingPrefix(data);
    if(older){
      if(!chat.viewport)chat.messages=[...data.messages,...chat.messages];
    }else chat.messages=keep?[...chat.messages.slice(0,keep),...data.messages]:data.messages;
    if(!keep)chat.page=data.page;
    renderChatHistory(data,older,pending);renderChatUsage(data.usage_summary);if(!older&&chatPreferencesLoadedFor!==turnScope())await loadChatPreferences()
  }catch(e){if(epoch===chat.epoch&&request===chat.historyRevision)chatFailure(e)}
  finally{if(older&&epoch===chat.epoch&&request===chat.historyRevision){chat.olderBusy=false;$('chatOlder').disabled=false}}
}
function startChat(){if(chat.started)return;chat.started=true;return loadChatWorkspaces().then(()=>{if(!chatTurn.ordinary&&!chatTurn.testModelPreferences)return loadChatModel()})}
