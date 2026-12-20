const TURN_PENDING=['ACCEPTING','READY','ATTEMPTING'];
const TURN_STATES=[...TURN_PENDING,'SUCCEEDED','FAILED','CANCELLED','UNKNOWN'];
const CHAT_LOOKUP_WAIT='Состояние запроса временно недоступно. Ключ сохранён. Повторной отправки нет.';
const CHAT_LOOKUP_ABSENT='Запрос ещё не найден. Исходный ключ сохранён. Проверьте состояние перед повтором.';
const CHAT_LOOKUP_FAILED='Не удалось проверить состояние запроса. Автоматического повтора отправки нет.';
class TurnLookupTransportError extends Error {}
function turnFetchError(e){
  // Fetch rejection can cross realms. Do not rely on an English browser message.
  const kind=Object.prototype.toString.call(e);
  if((kind==='[object Error]'||kind==='[object DOMException]')&&e.httpStatus==null&&!e.serverRejected&&
     ['TypeError','AbortError','NetworkError','TimeoutError'].includes(e.name))
    return new TurnLookupTransportError(CHAT_LOOKUP_WAIT,{cause:e});
  return e;
}
function turnHttpError(e,status,code){
  return e.serverRejected===true&&!e.chatAccessFailed&&e.httpStatus===status&&e.code===code;
}
function temporaryTurnLookup(e){
  return e instanceof TurnLookupTransportError||turnHttpError(e,503,'turn_storage_unavailable');
}
function missingTurn(e){return turnHttpError(e,404,'turn_not_found')}
function incompleteTurn(e){return turnHttpError(e,409,'turn_acceptance_incomplete')}
// A successful by-key read can affect the draft as well as the history projection.
// Validate it before either path can consume it. The selected model may have changed.
async function readTurnByKey(base,pending,messages=chat.messages,progress=null){
  const classify=chatTurn.ordinary&&!pending.agent?turnFetchError:undefined;
  const suffix=classify&&progress?'?progress='+progress.cursor:'';
  const turn=await chatGet(base+'/by-key/'+encodeURIComponent(pending.key)+suffix,classify);
  if(chatTurn.ordinary&&!pending.agent){
    if(turn?.mode!=='ORDINARY'||turn.idempotency_key!==pending.key||!TURN_STATES.includes(turn.state)||
       typeof turn.turn_id!=='string'||!turn.turn_id.trim()||typeof turn.user_message_id!=='string'||!turn.user_message_id.trim()||
       turn.user_message_id===turn.assistant_message_id||(pending.userId&&pending.userId!==turn.user_message_id)||
       typeof turn.references?.model_ref!=='string'||turn.references.model_ref!==pending.model)throw Error('Некорректный Turn');
    if(turn.progress_from!=null){
      if(!progress||turn.turn_id!==progress.id||turn.assistant_message_id!==progress.assistant||
         turn.state!=='ATTEMPTING'||turn.cancel_requested||turn.progress_from!==progress.cursor||
         !Number.isSafeInteger(turn.progress_cursor)||turn.progress_cursor<progress.cursor||
         typeof turn.partial_answer!=='string'||(turn.progress_cursor>progress.cursor)!==Boolean(turn.partial_answer))
        throw Error('Некорректное продолжение ответа');
      // Only the verified delta crosses the rendering boundary. The text node owns the prefix.
      const body=$('chatColibriPartial');
      if(body.turn!==turn.turn_id||body.cursor!==progress.cursor)throw Error('Позиция ответа изменилась');
    }
    if(!pending.userId){
      const raw=messages.find(m=>m.message_id===turn.user_message_id);
      if(raw&&(raw.role!=='user'||(!raw.too_large_for_page&&raw.text!==pending.text)))throw Error('Противоречивый Turn');
    }
  }
  return turn;
}
// One projection of the existing pending key, never inserted into chat.messages.
function chatEcho(pending,follow=chatAtBottom($('chatScroll'))){
  if(!chatTurn.ordinary||pending?.agent)return;
  const list=$('chatHistory'),box=$('chatScroll');
  const old=chat.echo;
  const needed=typeof pending?.text==='string'&&!chat.messages.some(m=>m.message_id===pending.userId);
  if($('chatNotice').textContent===EMPTY_CHAT)$('chatNotice').hidden=needed;
  if(old?.parentNode===list){
    if(needed&&old.echoKey===pending.key&&old.rawId===pending.userId&&old.accepted===pending.accepted)return;
    if(old.remove)old.remove();
    else list.replaceChildren(...Array.from(list.children).filter(node=>node!==old));
  }
  chat.echo=null;
  if(!needed)return;
  const node=chatMessage({message_id:pending.userId||'pending-'+pending.key,role:'user',text:pending.text,outcome:'request'});
  node.echoKey=pending.key;node.rawId=pending.userId;node.accepted=pending.accepted;
  const status=element('span',pending.accepted?'Принято':'Отправляется…','tag');
  status.setAttribute('role','status');node.children[0].append(status);
  chat.echo=node;list.append(node);
  if(follow){box.scrollTop=box.scrollHeight||0;rememberClampedTail()}
}

/* UI assembly boundary */
function acceptChatDraft(result,scope){
  if(result?.mode!=='ORDINARY'||result.state==='ACCEPTING')return;
  const pending=JSON.parse(localStorage.getItem(scope)||'null');
  if(!pending||pending.key!==result.idempotency_key)return;
  bindChatClock(result,scope);
  if(pending.accepted)return;
  localStorage.setItem(scope,JSON.stringify({...pending,accepted:true,userId:result.user_message_id}));
  const draftKey=scope+'.draft';
  if(!pending.detached){
    if(localStorage.getItem(draftKey)===pending.text)localStorage.removeItem(draftKey);
    if(scope===turnScope()&&$('chatInput').value===pending.text)$('chatInput').value='';
  }
}

/* UI assembly boundary */
async function checkTurn(manual=false){
  renderTurnComposer();let pending=turnPending();if((!chatTurn.available&&!chatTurn.ordinary)||!turnScope()||(!pending&&!modelChat()))return;
  const epoch=chat.epoch,revision=chatTurn.revision,ticket=++chatTurn.checkRevision;
  const count=manual?++chatTurn.checkCount:0;
  chatTurn.checking=ticket;
  if(manual)text('chatTurnCheckResult','Проверяем состояние запроса…');
  renderTurnComposer();
  const current=()=>epoch===chat.epoch&&ticket===chatTurn.checkRevision;
  const checked=()=>{if(manual&&current())text('chatTurnCheckResult','Проверка №'+count+' завершена. '+(revision===chatTurn.revision?'':'Показано актуальное состояние запроса.'))};
  try{
    const found=pending?{turn:await readTurnByKey(turnBase(),pending)}:await chatGet(turnBase()+'/latest');
    if(!current())return;
    if(revision!==chatTurn.revision){checked();return}
    if(chatTurn.ordinary&&turnPending()?.key!==pending?.key)return;
    if(!found.turn){if(manual)text('chatTurnCheckResult','В этом чате ещё нет отправленных запросов.');return}
    const result=found.turn;
    if(modelChat()&&!pending&&!['SUCCEEDED','FAILED','CANCELLED'].includes(result.state)){
      if(chatTurn.dismissed.get(turnScope())===result.idempotency_key){checked();return}
      pending={key:result.idempotency_key,model:result.references.model_ref,text:found.text};
      localStorage.setItem(turnScope(),JSON.stringify(pending));
    }
    if(modelChat()&&!chatTurn.ordinary&&typeof pending?.text==='string')$('chatInput').value=pending.text;
    showTurn(result);await loadChatHistory(false);checked()
  }
  catch(e){if(current()){
    if(revision!==chatTurn.revision){checked();return}
    if(chatTurn.ordinary&&pending?.key!==turnPending()?.key)return;
    const temporary=chatTurn.ordinary&&pending&&!pending.agent&&temporaryTurnLookup(e);
    if(chatTurn.ordinary&&pending&&(missingTurn(e)||temporary)){
      // Only a verified absence can restore a separate echo over an ambiguous page.
      if(!temporary)chatEcho(turnPending());
      pollColibriProgress(turnBase(),turnScope(),pending.key);
    }
    const absent=chatTurn.ordinary?missingTurn(e):e.httpStatus===404;
    text('chatTurnCheckResult',temporary?CHAT_LOOKUP_WAIT:absent?CHAT_LOOKUP_ABSENT:CHAT_LOOKUP_FAILED)
  }}
  finally{if(current()){chatTurn.checking=0;renderTurnComposer()}}
}
function syncChatPending(event){
  if(!chatTurn.ordinary||!turnScope()||event.key!==turnScope()||event.newValue!==localStorage.getItem(event.key))return;
  if(event.newValue){
    const pending=turnPending();
    if(pending?.accepted&&!pending.detached&&$('chatInput').value===pending.text)$('chatInput').value='';
    checkTurn();
  }else if(!turnPending()){
    chat.liveUser=null;clearColibriProgressTimer();renderColibriProgress(null);
    // Peer completion clears the shared key before the committed page arrives.
    // Keep an acknowledged question until that page replaces it in one paint.
    if(!chat.echo?.accepted)chatEcho(null);
    // The peer may have consumed the draft and removed the key between storage events.
    if($('chatInput').readOnly)$('chatInput').value=readChatDraft();
    text('chatTurnCheckResult','');text('chatTurnStatus','');renderTurnComposer();loadChatHistory(false);
  }
}
