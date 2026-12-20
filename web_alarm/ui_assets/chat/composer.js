function renderChatUsage(summary){
  const target=$('chatUsage');target.hidden=!modelChat()||!chat.workspace||!chat.chat||$('chatShowStats').checked===false&&!$('chatWindowFields').hidden;
  const fields=[['prompt_tokens','Вход'],['completion_tokens','Выход'],['reasoning_tokens','Рассуждения (внутри выхода)'],['total_tokens','Всего']];
  const count=n=>Number.isSafeInteger(n)&&n>=0?String(n):'UNKNOWN';
  const prefix=summary?.synthetic===false?'Токены':'TEST · синтетические токены';
  if(!summary?.available){target.textContent=prefix+': UNKNOWN';return}
  if(!summary.attempts){target.textContent=prefix+': попыток ещё нет';return}
  const last=fields.map(([k,label])=>label+': '+count(summary.last?.usage?.[k])).join(' · ');
  let total=fields.map(([k,label])=>label+': '+(summary.missing?.[k]===summary.attempts?'UNKNOWN':
    (summary.missing?.[k]?'≥ ':'')+count(summary.known?.[k]))).join(' · ');
  if(summary.cached_input){
    const cache=summary.cached_input;
    total+=' · Кэш входа: '+(cache.missing===summary.attempts?'UNKNOWN':(cache.missing?'≥ ':'')+count(cache.known));
    total+=' · Полный вход: '+(cache.full_input_missing===summary.attempts?'UNKNOWN':(cache.full_input_missing?'≥ ':'')+count(cache.full_input_known));
  }
  target.textContent=prefix+'. Последняя попытка — '+last+'. Чат: известный расход — '+total+
    (summary.complete?'.':'. Общий расход известен не полностью.');
}

/* UI assembly boundary */
function agentReadSelected(){try{return localStorage.getItem(turnScope()+'.agentRead')==='READ'}catch(_){return false}}
function renderAgentMode(){
  if(chatTurn.agentToolScope!==turnScope())renderAgentTools(null);
  const on=agentReadSelected(),pending=turnPending();
  $('chatAgentMode').hidden=!chatTurn.ordinary;
  const supported=chatTurn.provider?.agent_read?.available&&chatTurn.provider?.agent_read?.models?.includes(chatTurn.model);
  $('chatAgentMode').textContent=on?'Агент · READ':supported?'Инструменты проверены':chatTurn.model?'Только чат':'Не проверено';
  $('chatAgentMode').hidden=!chatTurn.ordinary||!supported&&!on;
  text('chatToolLabel',supported?'':chatTurn.model?'Только чат':'Не проверено');
  $('chatAgentMode').setAttribute('aria-pressed',String(on));
  $('chatAgentMode').disabled=chatTurn.busy||!!pending||!chat.workspace||!chat.chat;
  $('chatAgentMode').title=chatTurn.provider?.agent_read?.available?
    'Агент читает только разрешённые файлы Workspace':'Tool Calling пока недоступен для этой модели';
}
function renderAgentTools(result){
  chatTurn.agentToolScope=turnScope();
  const tools=Array.isArray(result?.tools)?result.tools:[];
  $('chatAgentTools').hidden=result?.execution_mode!=='AGENT_READ_OFFLINE';
  $('chatAgentTools').textContent=tools.map(t=>t.name+' · '+t.status+
    (t.result==null?'':'\n'+JSON.stringify(t.result))).join('\n');
}
function renderTurnComposer(){
  renderAgentMode();
  updateDraftMeter();
  if(chatTurn.compact&&chat.workspace&&chat.chat){
    for(const row of document.querySelectorAll('.dialog-connection')){
      if(row.getAttribute('data-dialog')===chat.workspace+'#'+chat.chat)
        row.textContent=chatCardInfo(chat.workspace,{chat_id:chat.chat});
    }
  }
  const liveVisible=chatTurn.ordinary&&!stage5Offline;
  const reason=chatTurn.provider?.provider_reason;
  const renew=liveVisible&&!!turnScope()&&chatTurn.model?.startsWith('gigachat_')&&
    chatTurn.provider?.provider_state==='BLOCKED'&&['consent_policy_changed','consent_credentials_changed','consent_revoked_or_replaced'].includes(reason);
  $('chatPermission').hidden=$('chatReconnect').hidden=!renew;
  $('chatReconnect').disabled=chatTurn.liveBusy;
  text('chatReconnectReason',renew?'GigaChat · '+providerReason(reason)+'. Проверим доступ к каталогу без отправки сообщения.':'');
  const enabled=chatTurn.available&&!!chat.workspace&&!!chat.chat;
  const pending=turnPending();
  $('chatInput').disabled=chatTurn.ordinary?!(chat.workspace&&chat.chat):!enabled||chatTurn.busy;$('chatSend').disabled=!enabled||chatTurn.busy;
  $('chatTurnControls').hidden=!(enabled||chatTurn.ordinary&&chat.workspace&&chat.chat);
  $('chatTurnCheck').disabled=$('chatTurnControls').hidden||!!chatTurn.checking;
  $('chatTurnCancel').disabled=!enabled||!pending||chatTurn.cancellationPending||(modelChat()&&!!chatTurn.state&&!['READY','ATTEMPTING'].includes(chatTurn.state));
  $('chatModelPick').disabled=modelChat()?!chatTurn.models.length:chatTurn.available;
  if(chatTurn.testModelPreferences)$('chatModelPick').disabled=chatTurn.testModelBusy||!chat.workspace||!chat.chat||!chatTurn.models.length;
  if(modelChat()){
    const selected=chatTurn.models.find(m=>m.model_id===chatTurn.model);
    const pendingSelected=typeof pending?.model==='string'?chatTurn.models.find(m=>m.model_id===pending.model):null;
    $('chatInput').readOnly=typeof pending?.text==='string'&&(!chatTurn.ordinary||!pending.accepted&&!pending.detached);
    $('chatSend').disabled=!enabled||chatTurn.busy||!selected;
    $('chatInput').placeholder='Сообщение TEST-имитатору';
    $('chatTurnNew').disabled=chatTurn.busy;
    text('chatComposerNote',pending?'TEST · повтор использует сохранённый ключ и модель исходного запроса.':'TEST · локальный имитатор. Enter — отправить, Shift+Enter — новая строка.');
    text('chatModel',selected?'TEST · '+chatModelLabel(selected):'TEST · выберите модель');
    text('chatModelPick',chatModelLabel(selected)+' ▾');
    text('chatSidebarNote','TEST · история хранится общим ядром Ultra.');
    if(chatTurn.ordinary){
      $('chatSend').disabled||=!!pending?.accepted&&!['READY','ACCEPTING'].includes(chatTurn.state);
      const proof=selected?.api;
      const verified=isVerified(proof);
      text('chatModel',selected?'Модель: '+chatModelLabel(selected)+(verified?' · Проверена':''):'Выберите модель');
      $('chatModel').title=proof?apiText(proof):'Модель, выбранная в EVM';
      $('chatInput').placeholder=chatTurn.executionMode==='OFFLINE_APPLICATION'?'Сообщение TEST-имитатору':'Напишите сообщение';
      text('chatComposerNote',chatTurn.executionMode==='OFFLINE_APPLICATION'?'TEST · проверка штатного чата без обращения к GigaChat.':providerStatus(chatTurn.provider));
      text('chatSidebarNote','История хранится общим ядром Ultra.');
      if(!chatTurn.models.length){
        text('chatModel','Нет моделей для выбора');
        text('chatComposerNote','Включите модель в EVM. История сохранена.');
      }
      if(chatTurn.model&&!selected){
        $('chatSend').disabled=true;
        text('chatModel','Модель отключена в EVM: '+chatTurn.model);
        text('chatComposerNote','Выбранная модель отключена или больше не поддерживается. История сохранена; включите модель в EVM либо выберите другую.');
      }
      if(chatTurn.executionMode==='REAL'&&selected){
        $('chatInput').placeholder='Сообщение GigaChat';
        text('chatComposerNote','GigaChat · ограниченный серверный допуск. Enter — отправить, Shift+Enter — новая строка.');
      }
      if(selected?.is_local){
        $('chatInput').placeholder='Сообщение локальной модели';
        text('chatComposerNote',chatTurn.colibriStandard?
          'Клиент Нейрополис · запрос отправляется выбранной локальной модели.':
          'Клиент Нейрополис · изолированный OFFLINE Bridge. История хранится общим ядром.');
      }
      if(selected?.provider_id==='cloudru'){
        $('chatInput').placeholder='Сообщение для '+selected.display_name;
        text('chatComposerNote',selected.availability==='AVAILABLE'?
          'Cloud.ru · отправка через настроенное подключение. История сохраняется в этом чате.':
          'Cloud.ru · отправка недоступна до подтверждения каталога и допуска.');
        $('chatSend').disabled=selected.availability!=='AVAILABLE'||$('chatSend').disabled;
      }
      if(selected?.availability==='UNAVAILABLE'){
        $('chatSend').disabled=true;
        text('chatComposerNote',selected.is_local?
          (pending?.model===selected.model_id&&chatTurn.busy?'Ответ в процессе. Занятость слота относится к следующему запросу.':
           selected.local_status==='BUSY'?'Выбранный слот занят.':
           selected.local_status==='NOT_READY'?'Выбранная модель остановлена или ещё не готова.':
           'Client или состояние выбранной локальной модели не подтверждены.'):
          'Эта модель недоступна в подтверждённом каталоге аккаунта. Выберите другую модель.');
      }
      if(chatTurn.executionMode==='REAL'&&!(pendingSelected||selected)?.is_local){
        const effective=pendingSelected||selected;
        if(effective?.availability!=='AVAILABLE'){
          $('chatSend').disabled=true;
          text('chatComposerNote',effective?.availability==='NOT_APPROVED'?
            'Эта модель есть в каталоге, но пока не разрешена для текущего сеанса.':
            effective?.availability==='UNAVAILABLE'?
            'Эта модель недоступна в подтверждённом каталоге аккаунта. Выберите другую модель.':
            chatTurn.model&&!effective?'Выбранная модель отключена в EVM. История сохранена; выберите другую модель.':
            'Выбранная модель не подтверждена для этого LIVE-сеанса.');
        }
        // The same connected provider may serve any registered and audited
        // Workspace. Server-side scope and per-Workspace Turn/ledger checks
        // remain authoritative; never treat the personal root as a UI allowlist.
      }
      if(selected&&!selected.is_local&&selected.availability==='AVAILABLE'){
        const dir=apiSession.directory,item=dir?.models?.[selected.model_id];
        const link=dir?.profiles?.[item?.profile_id],provider=dir?.providers?.[link?.provider_id];
        if(!chatTurn.available||chatTurn.accessUnconfirmed){
          text('chatComposerNote','Доступ к модели не подтверждён. Проверьте подключение в EVM.');
        }else if(apiSession.waiting||item&&(!link||!apiSession.owner||link.api_profile!==apiSession.owner)){
          text('chatComposerNote','Выбор сохранён в чате. Проверьте текущий профиль API.');
        }else if(item?.chat===false){
          const same=!$('chatSend').disabled&&link.provider_id===selected.provider_id&&link.enabled===true&&item.enabled!==false&&
            (!link.credential_state||['VALID','SERVER_MANAGED'].includes(link.credential_state));
          text('chatComposerNote',same&&provider?.display_name?
            selected.display_name+' скрыта из списка. Сообщения по-прежнему уходят через '+provider.display_name+'.':
            'Модель скрыта из списка. Проверьте доступ и подключение в EVM.');
        }
      }
      if(pending?.model&&!pending.agent&&pending.model!==chatTurn.model){
        $('chatSend').disabled=true;
        text('chatComposerNote','Есть незавершённый запрос к другой модели. Нажмите «Проверить состояние запроса». Черновик сохранён.');
      }
    }
  }
  else if(chatTurn.available){text('chatComposerNote','TEST · локальный имитатор. Выбранная модель не вызывается. Enter — отправить, Shift+Enter — новая строка.');$('chatInput').placeholder='Сообщение TEST-имитатору';text('chatModel','TEST · локальный имитатор');text('chatModelPick','TEST · без LLM');text('chatSidebarNote','TEST: ответы создаёт локальный имитатор. История хранится общим ядром Ultra.')}
  else{text('chatComposerNote','Отправка сообщений появится на следующем этапе. Сейчас Чат Нейрополис читает сохранённую историю, создаёт и переименовывает диалоги.')}
  if(chatTurn.ordinary&&(picker.saving===turnScope()||chatTurn.accountingHold===turnScope()))$('chatSend').disabled=true;
  $('chatSend').textContent=turnPending()?'Повторить / восстановить':'Отправить';
  $('chatSend').setAttribute('data-recover',String(Boolean(turnPending())));$('chatSend').title=turnPending()?'Повторить / восстановить':'Отправить (Enter)';
  if(chatTurn.testModelPreferences){
    const blocked=chatTurn.testModelBusy||(!chatTurn.testModelLoaded&&!pending?.model);
    $('chatInput').disabled=$('chatInput').disabled||blocked;
    $('chatSend').disabled=!enabled||chatTurn.busy||blocked||!(pending?.model||chatTurn.model);
  }
  rememberClampedTail();
}
function rememberClampedTail(){
  // A larger viewport can clamp scrollTop before the next scroll event.
  // Remember only a verified end position. Never snap a reader back down.
  const v=chat.viewport;
  if(!v?.anchor?.follow||v.pendingAnchor||v.scrolling)return;
  const box=$('chatScroll');
  if(box.scrollTop!==v.paintedTop&&box.scrollHeight-box.clientHeight-box.scrollTop<0.7)
    v.paintedTop=box.scrollTop;
}
