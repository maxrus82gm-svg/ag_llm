async function startGigaChat(){
  if(!chatTurn.ordinary||chatTurn.liveBusy||stage5Offline||!turnScope()||$('chatReconnect').hidden)return;
  if(!window.confirm($('chatReconnectReason').textContent+' '+GIGACHAT_CONNECT_PROMPT))return;
  chatTurn.liveBusy=true;renderTurnComposer();
  try{
    await chatPost('/ultra/chat/live/start',{confirmation:'GIGACHAT 6'});
    await loadChatAccess();await loadChatModel();
    notice('chatNotice','GigaChat подключён. Выбери модель и отправь короткое сообщение.');
  }catch(e){notice('chatNotice','Подключение не выполнено: '+(e.message||e.code||'проверь существующие настройки доступа'));}
  finally{chatTurn.liveBusy=false;renderTurnComposer()}
}
async function stopGigaChat(){
  if(!chatTurn.ordinary||chatTurn.liveBusy)return;
  chatTurn.liveBusy=true;renderTurnComposer();
  try{
    await chatPost('/ultra/chat/live/stop',{});
    await loadChatAccess();
    notice('chatNotice','GigaChat отключён. История сохранена.');
  }catch(e){notice('chatNotice','Отключение не подтверждено: '+(e.code||'проверь состояние запроса'));}
  finally{chatTurn.liveBusy=false;renderTurnComposer()}
}
const LOCAL_CHAT_REASON={
  local_permission_required:'Нет действующего разрешения на один запрос. Запросите подтверждение владельца.',
  local_owner_confirmation_denied:'Владелец не подтвердил разрешение.',
  local_owner_confirmation_unavailable:'Подтверждение владельца доступно в штатном STANDARD.',
  local_owner_confirmation_busy:'Уже открыто окно подтверждения владельца.',
  local_provider_unavailable:'Client недоступен.',
  transport_error:'Связь с Client недоступна.',
  discovery_unavailable:'Не удалось прочитать данные подключения Client.',
  manager_unavailable:'Manager выбранной модели недоступен.',
  target_not_ready:'Выбранная модель остановлена или ещё не готова.',
  slot_busy:'Выбранный слот занят.',
  local_capacity_unverified:'Свободная ёмкость и очередь выбранной модели не подтверждены.',
  stale_instance:'Экземпляр выбранной модели изменился.',
  stale_target:'Выбранная цель изменилась.',
  unknown_target:'Выбранная цель отсутствует в каталоге Client.',
  chat_permission_required:'У Client нет разрешения chat для выбранной модели.',
  forbidden:'У Client недостаточно полномочий.',
  local_request_unresolved:'Исход предыдущего запроса не подтверждён. Проверьте его состояние.',
  local_binding_changed:'Подключение или область разрешения изменились. Проверьте выбранную модель.',
  identity_mismatch:'Идентичность Client или выбранной цели не подтверждена.',
  local_scope_changed:'Не удалось подтвердить Workspace, историю или аудит.',
  turn_storage_unavailable:'Не удалось проверить сохранённые запросы.',
  model_disabled:'Модель выключена в EVM.',
  ordinary_model_disabled:'Модель выключена в EVM.',
  unsupported_capability:'Client не поддерживает системные инструкции этого контекста.'
};
function providerRefusal(code){
  if(code==='admission_denied')return 'Модели не отправлено. Проверьте права, бюджет и подключение в EVM.';
  if(code==='response_limit_exceeded')return 'Провайдер ответил, превышен размер ответа. Уменьшите максимум ответа.';
  if(/^provider_http_(401|403)$/.test(code))return 'Провайдер отказал в доступе. Проверьте разрешение в EVM.';
  if(code==='provider_http_413')return 'Провайдер отклонил размер запроса. Сократите вопрос или откройте новый чат.';
  if(/^provider_http_/.test(code))return 'Провайдер отклонил запрос. Проверьте модель и профиль в EVM.';
  if(/^cloudru_|^invalid_|^response_model/.test(code))return 'Ответ модели не прошёл проверку. Проверьте профиль и формат в EVM.';
}
function refusalHint(e){
  const hint=LIMIT_REASONS[e.code];
  if(!hint)return '';
  const n=e.details?.reason;
  const detail=typeof n==='string'&&/^\d{1,12}(?:\/\d{1,12})?$/.test(n)?' ('+n+')':'';
  return 'Модели не отправлено. '+hint+detail
}
async function sendTurn(){
  if(chatTurn.ordinary&&turnScope()&&(picker.saving===turnScope()||chatTurn.accountingHold===turnScope()))return;
  if(chatTurn.testModelPreferences&&(chatTurn.testModelBusy||(!chatTurn.testModelLoaded&&!turnPending()?.model)))return;
  if($('chatSend').disabled||!chatTurn.available||chatTurn.busy||!chat.workspace||!chat.chat||!($('chatInput').value.trim()||chatTurn.ordinary&&turnPending()?.text)||(modelChat()&&!chatTurn.model&&!(chatTurn.testModelPreferences&&turnPending()?.model)))return;
  if(chatTurn.ordinary&&chatTurn.executionMode==='REAL'&&
      (chatTurn.models.find(m=>m.model_id===chatTurn.model)?.availability!=='AVAILABLE'||
       (turnPending()?.model&&turnPending().model!==chatTurn.model)))return;
  const epoch=chat.epoch,scope=turnScope(),base=turnBase(),value=$('chatInput').value,ordinary=chatTurn.ordinary;
  if(chatTurn.models.find(m=>m.model_id===chatTurn.model)?.is_local&&
     chatTurn.models.find(m=>m.model_id===chatTurn.model)?.availability!=='AVAILABLE'&&!turnPending())return;
  const start=globalThis.performance?.now();
  const agentRequest=turnPending()?.agent===true||(!turnPending()&&agentReadSelected());
  if(ordinary&&!agentRequest&&!turnPending()){
    const problem=updateDraftMeter()?.problem;
    if(problem==='limit_question'||problem==='request_too_large'){
      saveChatDraft(value);
      text('chatTurnStatus',refusalHint({code:problem}));return
    }
    $('chatDraftActions').refused=false;text('chatCopyStatus','');
  }
  const localRequest=chatTurn.colibri&&String(turnPending()?.model||chatTurn.model||'').startsWith('tgt_');
  if(localRequest)renderColibriProgress(null);
  // Snapshot the reader's intent before the busy controls and detached
  // draft can resize the scrollport. A manual offset must remain manual.
  const followOnSubmit=ordinary&&!agentRequest&&chatAtBottom($('chatScroll'));
  chatTurn.sending.add(scope);
  chatTurn.busy=true;renderTurnComposer();text('chatTurnStatus',localRequest?'Принимаем запрос к локальной модели…':ordinary?'Принимаем запрос…':'Принимаем TEST-запрос…');
  let pending;
  try{
    pending=JSON.parse(localStorage.getItem(scope)||'null');
    if(!pending){
      pending=modelChat()?{key:crypto.randomUUID(),text:value,model:chatTurn.model,...(agentRequest?{agent:true}:{})}:{key:crypto.randomUUID()};
      if(ordinary&&!agentRequest){
        pending.detached=true;
        // Move only our draft. The immutable request and its retry key survive F5.
        if(localStorage.getItem(scope+'.draft')===value)localStorage.removeItem(scope+'.draft');
      }
      try{localStorage.setItem(scope,JSON.stringify(pending))}
      catch(storageError){saveChatDraft(value);throw storageError}
      if(ordinary&&!agentRequest){
        $('chatInput').value='';
        clearColibriProgressTimer();renderColibriProgress(null);
        chat.clock=Number.isFinite(start)?{start,key:pending.key}:null;
        chatEcho(pending,followOnSubmit);
      }
      if(modelChat()){chatTurn.state=null;$('chatTurnNew').hidden=true;renderTurnComposer()}
    }
    else{
      try{
        const previous=await readTurnByKey(base,pending);
        if(['SUCCEEDED','FAILED','CANCELLED','ATTEMPTING'].includes(previous.state)||((ordinary||localRequest)&&previous.state==='UNKNOWN')){
          acceptChatDraft(previous,scope);
          if(epoch===chat.epoch){showTurn(previous);await loadChatHistory(false)}return
        }
      }catch(e){
        const retryable=ordinary&&!agentRequest?missingTurn(e)||incompleteTurn(e):
          e.code==='turn_not_found'||e.code==='turn_acceptance_incomplete';
        if(!retryable)throw e;
      }
    }
    const request=modelChat()?{idempotency_key:pending.key,text:pending.text??value,model_ref:pending.model}:
      {idempotency_key:pending.key,text:value,model_ref:'local-test:v1',context_ref:'empty:v1',config_ref:'test-only:v1'};
    if(agentRequest)request.agent_mode='READ';
    if((ordinary||localRequest||agentRequest)&&epoch===chat.epoch)pollColibriProgress(base,scope,pending.key);
    const result=await chatPost(base,request,ordinary?null:undefined);
    acceptChatDraft(result,scope);
    if(epoch===chat.epoch&&(!ordinary||turnPending()?.key===pending.key)){showTurn(result);await loadChatHistory(false)}
    if(chatTurn.ordinary){
      if(evmChannel)evmChannel.postMessage({kind:'model_state'});
      else try{localStorage.setItem('webAlarm.chatProof',String(Date.now()))}catch(_){}
      if(evm.view==='evm')loadEvm();
      await loadChatAccess().catch(()=>{});
    }
  }catch(e){
    const providerHold=chatTurn.ordinary&&['ordinary_real_hold','ordinary_model_disabled','ordinary_workspace_not_enrolled','live_storage_unavailable','ordinary_model_selection_changed'].includes(e.code);
    const rejection=ordinary&&e.serverRejected&&Object.hasOwn(LIMIT_REASONS,e.code)&&refusalHint(e);
    const invalid=modelChat()&&(rejection||['invalid_turn_request','invalid_offline_request','request_too_large'].includes(e.code));
    // A local admission rejection happens before creation of a Turn. Do not
    // discard a saved key for ambiguous post-dispatch errors.
    const preflight=localRequest&&Object.hasOwn(LOCAL_CHAT_REASON,e.code);
    const agentDenied=['agent_permission_required','agent_capability_unavailable'].includes(e.code);
    const denied=ordinary&&(e.chatWriteUnavailable||['cloudru_hold','cloudru_turn_changed','ordinary_model_not_allowed','ultra_chat_write_token_invalid','ultra_chat_forbidden'].includes(e.code));
    const saved=pending&&JSON.parse(localStorage.getItem(scope)||'null');
    if((invalid||preflight||providerHold||agentDenied||denied)&&saved&&saved.key===pending.key&&!saved.accepted){
      if(saved.detached){
        const draft=localStorage.getItem(scope+'.draft');
        if(!draft)localStorage.setItem(scope+'.draft',saved.text);
        else if(draft!==saved.text)localStorage.setItem(scope+'.refused',saved.text);
      }
      localStorage.removeItem(scope);
      if(ordinary&&scope===turnScope()){
        clearColibriProgressTimer();chatEcho(null);
        const draft=readChatDraft();
        if(!$('chatInput').value||$('chatInput').value===pending.text)$('chatInput').value=draft||pending.text;
        if(!draft)saveChatDraft($('chatInput').value);
        $('chatDraftActions').refused=true;
        if(providerHold)text('chatCopyStatus','Модели не отправлено. Проверьте подключение и разрешения.');
      }
    }
    if(epoch===chat.epoch&&e.code==='ordinary_model_selection_changed')await loadChatModel(true);
    if(epoch===chat.epoch&&e.code==='ordinary_real_hold'&&e.details?.reason==='consent_policy_changed')
      await loadChatAccess().catch(()=>{});
    if(epoch===chat.epoch)text('chatTurnStatus',rejection||(
      denied?'Отправка отклонена. Модели не отправлено. Проверьте подключение и доступ к модели.':
      agentDenied?'Агент: нет разрешения на READ или подтверждённой поддержки Tool Calling. Запрос не выполнен.':
      preflight?LOCAL_CHAT_REASON[e.code]:
      providerHold?(PROVIDER_REASONS[e.details?.reason]||LOCAL_CHAT_REASON[e.code]||'Проверьте выбранную модель и доступ в EVM.'):
      invalid?(ordinary?'Модели не отправлено. Исправьте текст или выбор модели.':'TEST · исправьте текст или выбор модели.'):
      e.code==='idempotency_conflict'?'Конфликт ключа: верните исходный текст. Перезаписи нет.':
      (e.httpStatus===503?'Студия временно недоступна (HTTP 503). ':e.httpStatus===403?'Не удалось подтвердить права. ':!e.httpStatus?'Сбой связи со Студией. ':'')+
      'Ответ не подтверждён. Ключ сохранён. Проверьте состояние запроса перед повтором.'))
  }
  finally{
    chatTurn.sending.delete(scope);
    chatTurn.busy=chatTurn.sending.has(turnScope());
    if(scope===turnScope()&&epoch!==chat.epoch)await checkTurn();
    renderTurnComposer();
  }
}
async function cancelTurn(){
  const pending=turnPending();if(!pending)return;const epoch=chat.epoch,base=turnBase();
  try{const current=await readTurnByKey(base,pending);const result=await chatPost(base+'/'+current.turn_id+'/cancel',{});if(epoch===chat.epoch){showTurn(result);await loadChatHistory(false)}}
  catch(_){if(epoch===chat.epoch)text('chatTurnStatus','Отмена не подтверждена. Проверьте состояние запроса.')}
}
