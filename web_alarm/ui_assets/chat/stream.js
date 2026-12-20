// Only the sending page knows the monotonic start. Clock samples never enter storage.
const screenTimes=new Map();
function firstTextLabel(sample){
  return 'Первый текст на экране '+(sample?.seconds==null?'—':sample.seconds.toFixed(2)+' с')
}
function measureChatText(node,label,sample){
  label.textContent=firstTextLabel(sample);
  if(!sample||sample.seconds!=null||!window.requestAnimationFrame||!node.textContent.trim())return;
  const visible=()=>{
    if(!node.isConnected||document.visibilityState!=='visible')return false;
    const rect=node.getBoundingClientRect(),box=$('chatScroll').getBoundingClientRect();
    return rect.width>0&&rect.height>0&&rect.bottom>Math.max(0,box.top)&&rect.top<Math.min(window.innerHeight,box.bottom);
  };
  window.requestAnimationFrame(()=>{
    if(!visible())return;
    setTimeout(()=>{
      if(!visible()||label.sample!==sample)return;
      sample.seconds??=(performance.now()-sample.start)/1000;
      label.textContent=firstTextLabel(sample);
    },0);
  });
}
function bindChatClock(result,scope){
  if(scope!==turnScope()||!chat.clock||chat.clock.key!==result.idempotency_key||!result.assistant_message_id)return;
  const id=result.assistant_message_id;
  if(!screenTimes.has(id)){
    if(screenTimes.size>=128)screenTimes.delete(screenTimes.keys().next().value);
    screenTimes.set(id,chat.clock);
  }
}
function showSavedChatAnswer(result,reading){
  if(result.state!=='SUCCEEDED'||!result.assistant_message_id||!result.answer||
      chat.messages.some(m=>m.message_id===result.assistant_message_id))return;
  const box=$('chatScroll'),follow=chatAtBottom(box);
  const node=chatMessage({message_id:result.assistant_message_id,role:'assistant',outcome:'completed',
    text:result.answer,metrics:{}});
  if(chat.viewport)chat.viewport.saved=node;
  $('chatHistory').append(node);
  if(reading){
    if(reading.top!=null)box.scrollTop+=node.children[1].getBoundingClientRect().top-reading.top;
    else box.scrollTop=reading.scroll;
    if(chat.viewport)rememberChatAnchor(chat.viewport);
  }else if(follow)box.scrollTop=box.scrollHeight||0;
}

/* UI assembly boundary */
let colibriProgressTicket=0,colibriProgressTimer=null;
function chatAtBottom(box){
  // Loading preferences, usage and status can shrink the viewport after
  // scrolling to the tail. A delayed scroll event for our own position
  // must not be interpreted as the reader leaving the tail.
  const v=chat.viewport;
  return (box.scrollHeight||0)-(box.scrollTop||0)-(box.clientHeight||0)<0.7||
    Boolean(v?.anchor?.follow&&v.paintedTop===box.scrollTop);
}
function clearColibriProgressTimer(){
  colibriProgressTicket++;
  if(colibriProgressTimer!==null)clearTimeout(colibriProgressTimer);
  colibriProgressTimer=null;
}
function renderColibriProgress(result){
  const panel=$('chatColibriProgress');if(!panel)return;
  const box=$('chatScroll'),follow=chatAtBottom(box);
  const reasoning=isColibriTurn(result)&&typeof result.reasoning==='string'?result.reasoning:'';
  const pending=turnPending();
  const direct=['REAL','PROTOCOL_TEST'].includes(result?.execution_mode)&&result.mode==='ORDINARY'&&
    pending?.key===result.idempotency_key&&!pending?.agent&&pending?.model?.startsWith('gigachat_')&&
    pending.model===result.references?.model_ref&&!!result.user_message_id&&!!result.assistant_message_id;
  const external=direct||['CLOUDRU_REAL','CLOUDRU_OFFLINE'].includes(result?.execution_mode);
  const active=external?result.state==='ATTEMPTING'&&!result.cancel_requested:isColibriTurn(result)&&result.state!=='SUCCEEDED';
  const draft=chatTurn.ordinary&&result?.mode==='ORDINARY'&&['UNKNOWN','FAILED'].includes(result.state)&&
    typeof result.draft_answer==='string'&&!!result.draft_answer&&result.user_message_id&&result.assistant_message_id&&
    (!pending||(!pending.agent&&pending.key===result.idempotency_key&&pending.model===result.references?.model_ref&&
      (!pending.userId||pending.userId===result.user_message_id)));
  const answer=draft?result.draft_answer:active&&typeof result.partial_answer==='string'?result.partial_answer:'';
  const body=$('chatColibriPartial'),label=$('chatFirstVisible');
  const delta=external&&active&&result.progress_from!=null&&result.turn_id===body.turn&&body.cursor===result.progress_from;
  if(delta){
    if(answer){
      if(body.firstChild?.appendData)body.firstChild.appendData(answer);
      else body.append(answer);
    }
  }else if(body.textContent!==answer)text('chatColibriPartial',answer);
  body.turn=active?result.turn_id:null;
  body.cursor=active?result.progress_cursor:null;
  const visible=delta||!!answer;
  panel.hidden=!reasoning&&!visible;
  $('chatColibriDetails').hidden=!reasoning;
  text('chatColibriReasoning',reasoning);
  text('chatColibriPartialLabel',draft?'Прерванный ответ · черновик':'Незавершённый ответ (не сохранён как итоговый)');
  const recovery=(draft||active)&&visible?result.recovery_status:null;
  notice('chatRecovery',recovery==='unsaved'?'Часть ответа пока не сохранена. Скопируйте текст.':
    recovery==='pending'?'Сохраняем ответ в фоне…':recovery==='confirmed'&&Number.isSafeInteger(result.confirmed_bytes)?
      'Подтверждена запись черновика · '+result.confirmed_bytes+' Б':'');
  $('chatPartialFooter').hidden=!visible;
  if(!delta||answer)text('chatPartialCopyStatus','');
  label.hidden=!visible||!chatTurn.ordinary||!!draft;
  label.sample=screenTimes.get(result?.assistant_message_id);
  if(!label.hidden)measureChatText(body,label,label.sample);
  body.hidden=!visible;$('chatColibriPartialLabel').hidden=!visible;
  if(follow&&!panel.hidden){box.scrollTop=box.scrollHeight||0;rememberClampedTail()}
}
function chatStreamReading(result){
  const body=$('chatColibriPartial'),box=$('chatScroll');
  if(result.state!=='SUCCEEDED'||body.hidden||body.turn!==result.turn_id||
     !body.getBoundingClientRect||chatAtBottom(box))return null;
  const rect=body.getBoundingClientRect(),frame=box.getBoundingClientRect();
  return rect.top<=frame.top&&rect.bottom>frame.top?{top:rect.top}:{scroll:box.scrollTop};
}
function pollColibriProgress(base,scope,key){
  clearColibriProgressTimer();
  const ticket=colibriProgressTicket,epoch=chat.epoch;
  const model=turnPending()?.model;
  const cloud=chatTurn.ordinary&&model?.startsWith('cloudru_');
  const external=cloud||(chatTurn.ordinary&&!turnPending()?.agent&&model?.startsWith('gigachat_'));
  let misses=0,waiting=0,progress=null;
  const current=()=>ticket===colibriProgressTicket&&epoch===chat.epoch&&scope===turnScope()&&turnPending()?.key===key;
  const next=async()=>{
    if(!current())return;
    let advanced=false;
    try{
      const pending=turnPending();
      if(pending?.key!==key)return;
      const result=await readTurnByKey(base,pending,chat.messages,progress);
      if(!current())return;
      const updating=external&&progress&&result.progress_from===progress.cursor&&pending.accepted&&
        chatTurn.state==='ATTEMPTING'&&chat.liveUser===result.user_message_id&&
        result.state==='ATTEMPTING'&&!result.cancel_requested;
      if(external&&result.state==='ATTEMPTING'&&!result.cancel_requested&&
         typeof result.partial_answer==='string'&&Number.isSafeInteger(result.progress_cursor)&&result.progress_cursor>0){
        advanced=!!result.partial_answer&&result.progress_cursor>(progress?.cursor??0);
        progress={id:result.turn_id,assistant:result.assistant_message_id,cursor:result.progress_cursor};
      }else progress=null;
      if((chatTurn.ordinary||isColibriTurn(result)||result.execution_mode==='AGENT_READ_OFFLINE')&&result.idempotency_key===key){
        if(updating)renderColibriProgress(result);
        else showTurn(result,true);
        if(!TURN_PENDING.includes(result.state)){await loadChatHistory(false);return}
        if(result.state!=='ATTEMPTING'&&!chatTurn.sending.has(scope)&&++waiting>=8)return;
      }
      misses=0;
    }catch(error){
      // A missing key after reload is not authority to submit a second request.
      if(!(error instanceof TurnLookupTransportError)&&!error.serverRejected)progress=null;
      if(++misses>=8&&!chatTurn.sending.has(scope))return;
    }
    // Poll promptly until first content. Once text is flowing, ask for
    // new fragments only. A failed read retains the last verified cursor.
    // A verified, advancing cursor may already have more content queued.
    // Yield to the renderer, keep one GET in flight, and pace idle/error polls.
    if(current())colibriProgressTimer=setTimeout(next,external&&!misses?(advanced?0:65):
      external&&chatTurn.sending.has(scope)&&misses<=2?150:750);
  };
  colibriProgressTimer=setTimeout(next,cloud?160:400);
}
function showTurn(result,polling=false){
  if(!result||result.mode!==(chatTurn.ordinary?'ORDINARY':modelChat()?'TEST_OFFLINE':'TEST')||typeof result.turn_id!=='string'||!TURN_STATES.includes(result.state))throw Error('Некорректный Turn');
  const pending=turnPending();
  if(chatTurn.ordinary&&pending&&pending.key!==result.idempotency_key)return;
  rememberClampedTail();
  if(chatTurn.ordinary&&pending&&[CHAT_LOOKUP_WAIT,CHAT_LOOKUP_ABSENT,CHAT_LOOKUP_FAILED].includes($('chatTurnCheckResult').textContent))
    text('chatTurnCheckResult','');
  chatTurn.revision++;
  chatTurn.state=result.state;
  chatTurn.cancellationPending=!!result.cancel_requested&&result.state==='ATTEMPTING';
  acceptChatDraft(result,turnScope());
  const priorLive=chat.liveUser;
  chat.liveUser=chatTurn.ordinary&&result.state==='ATTEMPTING'&&!result.cancel_requested?result.user_message_id:null;
  if(chatTurn.ordinary&&pending){
    // A status poll can follow a snapshot whose run index still inferred an interruption.
    if(chat.liveUser&&chat.liveUser!==priorLive){
      const row=chat.messages.find(m=>m.role==='user'&&m.message_id===chat.liveUser&&m.outcome==='interrupted');
      if(row)chatNode(row.message_id)?.replaceWith(chatMessage(row));
    }
    // ACCEPTING may already identify a RAW without authorising draft removal.
    const current=turnPending();
    if(current?.key===pending.key)chatEcho({...current,userId:current.userId||result.user_message_id});
  }
  const reading=chatStreamReading(result);
  renderColibriProgress(result);
  if(chatTurn.ordinary&&pending&&!pending.agent)showSavedChatAnswer(result,reading);
  renderAgentTools(result);
  if(!TURN_PENDING.includes(result.state))clearColibriProgressTimer();
  else if(!polling&&(result.state==='ATTEMPTING'||chatTurn.ordinary&&TURN_PENDING.includes(result.state))&&(chatTurn.ordinary||isColibriTurn(result)||result.execution_mode==='AGENT_READ_OFFLINE')&&turnPending()?.key)
    pollColibriProgress(turnBase(),turnScope(),turnPending().key);
  const labels={ACCEPTING:'Приём не завершён. Для продолжения нужен исходный текст.',READY:'Принято. Ожидает явного продолжения.',ATTEMPTING:'Выполняется: TEST-имитатор обрабатывает запрос…',SUCCEEDED:'TEST: ответ сохранён.',FAILED:'TEST: выполнение завершилось ошибкой.',CANCELLED:'Отменено до выполнения.',UNKNOWN:'Исход неизвестен. Повтор ключа проверит сохранённые факты; повторного исполнения нет.'};
  if(result.execution_mode==='COLIBRI_OFFLINE')Object.assign(labels,{ATTEMPTING:'Локальная модель обрабатывает запрос…',SUCCEEDED:'Ответ локальной модели сохранён (OFFLINE).',FAILED:'Запрос к локальной модели завершился ошибкой.'});
  if(result.execution_mode==='COLIBRI_STANDARD')Object.assign(labels,{ATTEMPTING:'Локальная модель обрабатывает запрос…',SUCCEEDED:'Ответ локальной модели сохранён.',FAILED:'Запрос к локальной модели завершился ошибкой.'});
  if(result.execution_mode==='CLOUDRU_REAL')Object.assign(labels,{ATTEMPTING:'Cloud.ru обрабатывает запрос…',SUCCEEDED:'Ответ Cloud.ru сохранён.',FAILED:'Запрос Cloud.ru завершился ошибкой.'});
  if(result.execution_mode==='REAL')Object.assign(labels,{ATTEMPTING:'GigaChat обрабатывает запрос…',SUCCEEDED:'Ответ GigaChat сохранён.',FAILED:'Запрос GigaChat завершился ошибкой.'});
  if(result.execution_mode==='AGENT_READ_OFFLINE')Object.assign(labels,{ATTEMPTING:'Агент выполняет задачу…',SUCCEEDED:'Агент: ответ сохранён.',FAILED:'Агент: выполнение запрещено или завершилось ошибкой.',CANCELLED:'Агент: отменено.'});
  if(chatTurn.cancellationPending)labels.ATTEMPTING='Отмена запрошена. Ожидаем подтверждения остановки.';
  if(isColibriTurn(result)&&result.remote_state==='CANCELLED')labels.CANCELLED='Локальная модель подтвердила отмену.';
  if(isColibriTurn(result)&&result.state==='UNKNOWN'&&result.cancel_requested)
    labels.UNKNOWN='Остановка не подтверждена. Исход неизвестен, повторного исполнения нет.';
  const sourceModel=chatTurn.models?.find(m=>m.model_id===result.references?.model_ref);
  const detail=!modelChat()?'':chatTurn.ordinary?(sourceModel?.display_name?' · '+sourceModel.display_name:''):
    ' · '+result.references.model_ref+(result.usage?.total_tokens==null?'':' · usage '+result.usage.total_tokens);
  const cloudErrors={cloudru_model_mismatch:'Cloud.ru вернул неподтверждённый идентификатор модели. Ответ отклонён.',
    provider_http_429:'Cloud.ru вернул HTTP 429. Проверьте лимиты и доступность модели. Автоматического повтора нет.',
    provider_http_401:'Cloud.ru отклонил ключ. Проверьте подключение.',
    provider_http_403:'Cloud.ru отказал в доступе. Проверьте права ключа.'};
  const reasons=isColibriTurn(result)?LOCAL_CHAT_REASON:result.execution_mode==='CLOUDRU_REAL'?cloudErrors:null;
  const diagnostic=result.state==='FAILED'?(
    chatTurn.ordinary&&result.user_message_id&&HTTP_REFUSALS[result.diagnostic_code]||
      reasons?.[result.diagnostic_code]||chatTurn.ordinary&&result.user_message_id&&providerRefusal(result.diagnostic_code)):
    result.state==='UNKNOWN'&&result.diagnostic_code==='transport_failed_after_start'?
      'Связь с моделью прервана. Исход неизвестен. Проверьте состояние запроса перед повтором.':null;
  text('chatTurnStatus',(diagnostic||labels[result.state])+detail+(typeof result.diagnostic_code==='string'?' · '+result.diagnostic_code:'')+
    (result.evm_status_sync==='UNAVAILABLE'?' · Статус EVM не обновлён; проверьте подключение.':''));
  $('chatTurnNew').hidden=result.state!=='UNKNOWN';
  $('chatTurnCancel').disabled=!['READY','ATTEMPTING'].includes(result.state);
  if(['SUCCEEDED','FAILED','CANCELLED'].includes(result.state)){
    const hadPending=!!turnPending();
    localStorage.removeItem(turnScope());
    if(hadPending&&chatTurn.ordinary){
      limitRevision++;
      if(limitState)delete limitState.caps.usage;
      if($('chatLimits').open&&$('chatPreferences').open)refreshLimits();
    }
    if(!chatTurn.ordinary&&(modelChat()?hadPending:result.state==='SUCCEEDED'))$('chatInput').value='';
  }
  renderTurnComposer();
}
