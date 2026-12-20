async function loadTestChatModel(){
  if(!chat.workspace||!chat.chat)return;
  const epoch=chat.epoch,revision=chatTurn.testModelRevision=(chatTurn.testModelRevision||0)+1;
  const current=()=>epoch===chat.epoch&&revision===chatTurn.testModelRevision;
  chatTurn.testModelBusy=true;chatTurn.testModelLoaded=false;chatTurn.model=null;notice('chatModelError','');renderTurnComposer();
  try{
    const saved=await chatGet(turnBase().replace(/\/turns$/,'/model'));
    if(!current())return;
    const selected=chatTurn.models.find(m=>m.model_id===saved.model_ref);
    if(!selected)throw Error('unavailable saved model');
    chatTurn.model=selected.model_id;chatTurn.testModelLoaded=true;
  }catch(_){if(current())notice('chatModelError','Модель TEST не восстановлена. Выберите доступную модель повторно.');}
  finally{if(current()){chatTurn.testModelBusy=false;renderTurnComposer()}}
}
async function chooseTestChatModel(model){
  if(chatTurn.testModelBusy||!chat.workspace||!chat.chat)return;
  const epoch=chat.epoch,revision=chatTurn.testModelRevision=(chatTurn.testModelRevision||0)+1;
  const current=()=>epoch===chat.epoch&&revision===chatTurn.testModelRevision;
  chatTurn.testModelBusy=true;notice('chatModelError','');renderTurnComposer();
  try{
    const saved=await chatPost(turnBase().replace(/\/turns$/,'/model'),{model_ref:model});
    if(!current())return;
    if(saved.model_ref!==model||saved.persisted!==true)throw Error('save not confirmed');
    chatTurn.model=model;chatTurn.testModelLoaded=true;closePicker(true);
  }catch(_){if(current()){chatTurn.model=null;chatTurn.testModelLoaded=false;notice('chatModelError','Выбор модели TEST не подтверждён. Откройте чат повторно или выберите модель ещё раз.');}}
  finally{if(current()){chatTurn.testModelBusy=false;renderTurnComposer()}}
}
function applyChatSelection(saved){
  chatTurn.model=typeof saved.model_ref==='string'?saved.model_ref:null;
  const unavailable=saved.persisted===true&&saved.enrolled===false;
  chatTurn.accountingHold=unavailable?turnScope():null;
  notice('chatModelError',unavailable?'Модель сохранена. Журнал учёта недоступен. Проверьте хранилище и повторите выбор.':'');
}
function publishChatSelection(scope){
  if(evmChannel)evmChannel.postMessage({kind:'chat_model',scope});
  else try{localStorage.setItem('webAlarm.chatModelChanged',JSON.stringify({scope,at:Date.now()}))}catch(_){}
}
function receiveChatSelection(scope){
  if(!chatTurn.ordinary||scope!==turnScope())return;
  if(picker.saving===scope){picker.recheck=scope;return}
  return loadChatModel(true).then(()=>{if(scope===turnScope())return refreshLimits()});
}
async function loadChatModel(refresh=false){
  if(chatTurn.testModelPreferences)return loadTestChatModel();
  if(modelChat()){
    if(chatTurn.ordinary&&chat.workspace&&chat.chat){
      const epoch=chat.epoch,revision=++ordinaryModelRevision;
      if(!refresh)chatTurn.model=null;
      renderTurnComposer();
      try{const selected=await chatGet(turnBase().replace(/\/turns$/,'/model'));
        if(epoch===chat.epoch&&revision===ordinaryModelRevision){
          applyChatSelection(selected);
          if(preferencesSnapshot?.scope===turnScope()&&preferencesSnapshot.caps?.model===chatTurn.model&&
             (limitState?.scope!==turnScope()||limitState?.model!==chatTurn.model))displayLimits(preferencesSnapshot.caps);
        }
      }catch(_){
        if(epoch===chat.epoch&&revision===ordinaryModelRevision){
          chatTurn.model=null;
          notice('chatModelError','Выбор модели не подтверждён.');
        }
      }
      if(epoch!==chat.epoch||revision!==ordinaryModelRevision)return;
    }
    renderTurnComposer();return
  }
  try{
    const s=(await api('/ultra/connections/selection?role=chat'))?.selection;
    if(!s||typeof s.state!=='string')throw Error('selection');
    text('chatModel',s.state==='SAVED'&&typeof s.display_name==='string'?'Модель: '+s.display_name:s.state==='NOT_SELECTED'?'Модель не выбрана — выберите у поля ввода':
      s.state==='CORRUPT'?'Выбор модели повреждён — выберите заново у поля ввода':s.state==='INVALID_REFERENCE'?'Выбранная модель недоступна — выберите другую у поля ввода':
      s.state==='REGISTRY_UNAVAILABLE'?'Реестр моделей недоступен':'Модель: неизвестное состояние '+s.state);
    $('chatModel').className='tag '+(s.state==='SAVED'?'active':'warn');
    text('chatModelPick',(s.state==='SAVED'&&typeof s.display_name==='string'?s.display_name:'Выбрать модель')+' ▾')
  }catch(_){text('chatModel','Модель: нет данных EVM');$('chatModel').className='tag warn';text('chatModelPick','Выбрать модель ▾')}
  finally{if(chatTurn.available)renderTurnComposer()}
}
// Model preference next to the composer (CLAUDE-WUA-EVM-COMPACT-LAYOUT-001): the same saved choice as before
// (/ultra/connections/selection, no chat token), no message, Turn or history write. The model list is read only
// when the user opens the picker, so the chat screen still reads nothing else at load.
const picker={open:false,busy:false,epoch:0};
function renderModelOption(button,model){
  const suffix=model.availability==='UNAVAILABLE'?' · недоступна':
    model.availability==='NOT_APPROVED'?' · ожидает проверки':
    model.availability==='UNVERIFIED'?' · доступ не проверен':'';
  button.textContent=chatModelLabel(model)+(model.connection_title?' · '+model.connection_title:'')+suffix;
  if(model.api)button.append(apiDot(model.api));
  button.disabled=chatTurn.ordinary&&(model.is_local||model.provider_id==='cloudru'||chatTurn.executionMode==='REAL')&&model.availability!=='AVAILABLE';
  button.setAttribute('aria-disabled',String(button.disabled));
}
function modelGroup(m){
  if(m.is_local)return 'Локальные LLM';
  const provider=m.provider_id||m.provider;
  return provider==='cloudru'?'API · Cloud.ru':provider==='gigachat'?'API · GigaChat':'API';
}
function compareModelGroups(a,b){
  return Number(!!a.is_local)-Number(!!b.is_local)||modelGroup(a).localeCompare(modelGroup(b));
}
function labelModelGroups(options,models){
  let previous=null;
  options.forEach((button,i)=>{
    const group=modelGroup(models[i]);
    if(group!==previous)button.setAttribute('data-group-start',group);
    button.setAttribute('aria-label',group+': '+button.textContent);
    previous=group;
  });
}
function renderModelOptions(focus=true){
  const models=chatTurn.models.filter(m=>apiModelVisible(m,'chat')).sort(compareModelGroups);
  const options=models.map(m=>{
    const button=element('button');
    renderModelOption(button,m);
    button.type='button';button.setAttribute('role','option');
    button.setAttribute('data-model-id',m.model_id);
    button.setAttribute('aria-selected',String(m.model_id===chatTurn.model));
    button.onclick=()=>selectChatModelOption(button,m);return button
  });
  labelModelGroups(options,models);
  $('chatModelMenu').replaceChildren(...(options.length?options:[element('p','Нет моделей для выбора.','muted')]));
  if(focus)(options.find(b=>b.getAttribute('aria-selected')==='true'&&!b.disabled)||options.find(b=>!b.disabled))?.focus();
}
async function openPicker(){
  if(picker.busy)return;
  if(picker.open){closePicker(true);return}
  const epoch=++picker.epoch;picker.open=true;notice('chatModelError','');
  $('chatModelPick').setAttribute('aria-expanded','true');$('chatModelMenu').hidden=false;
  $('chatModelMenu').replaceChildren(element('p','Загружаем модели…','muted'));
  if(modelChat()){
    if(chatTurn.colibri){
      // Display the known catalog immediately. Admission is always rechecked on the server.
      renderModelOptions();
      try{await loadChatAccess()}catch(_){}
      if(!picker.open||epoch!==picker.epoch)return;
    }
    renderModelOptions();
    return
  }
  try{
    const data=await api('/ultra/connections');
    if(!picker.open||epoch!==picker.epoch)return;
    if(!validEvm(data))throw new Error('Некорректный ответ сервера о моделях');
    const s=data.selection.chat,models=data.columns.api.connections.filter(c=>c.status!=='DISABLED'&&apiModelVisible(c,'chat')).sort(compareModelGroups);
    const items=models.map(c=>{
      const b=element('button',c.display_name+(c.selectable?'':' — недоступна'));b.type='button';b.setAttribute('role','option');
      b.setAttribute('aria-selected',String(s.state==='SAVED'&&s.connection_id===c.connection_id));b.disabled=!c.selectable;
      b.onclick=()=>chooseChatModel(c.connection_id);return b});
    labelModelGroups(items,models);
    $('chatModelMenu').replaceChildren(...(items.length?items:[element('p','В реестре нет включённых моделей.','muted')]));
    (items.find(b=>b.getAttribute('aria-selected')==='true'&&!b.disabled)||items.find(b=>!b.disabled))?.focus()
  }catch(e){if(picker.open&&epoch===picker.epoch)$('chatModelMenu').replaceChildren(element('p','Список моделей недоступен: '+e.message,'chat-model-error'))}
}
function closePicker(focus){
  picker.open=false;picker.epoch++;$('chatModelMenu').hidden=true;$('chatModelMenu').replaceChildren();
  $('chatModelPick').setAttribute('aria-expanded','false');if(focus)$('chatModelPick').focus()
}
async function chooseChatModel(id){
  if(picker.busy)return;picker.busy=true;$('chatModelPick').disabled=true;
  try{
    const r=await api('/ultra/connections/selection',{method:'POST',body:{role:'chat',connection_id:id}});
    if(r?.selection?.state!=='SAVED'||r.selection.connection_id!==id)throw new Error('Сервер не подтвердил сохранение выбора');
    closePicker(true)
  }catch(e){closePicker(true);notice('chatModelError','Модель не сохранена: '+e.message)}
  finally{picker.busy=false;$('chatModelPick').disabled=false;await loadChatModel()}
}
