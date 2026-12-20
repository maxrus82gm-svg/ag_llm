async function selectChatModelOption(button,m){
  if(button.disabled||picker.busy)return;
  if(chatTurn.testModelPreferences)return chooseTestChatModel(m.model_id);
  const scope=turnScope(),epoch=chat.epoch,revision=chatTurn.ordinary?++ordinaryModelRevision:0;
  picker.busy=true;
  let saved;
  try{
    if(chatTurn.ordinary){
      picker.saving=scope;
      $('chatSend').disabled=true;
      $('chatModelPick').setAttribute('aria-busy','true');
      notice('chatModelSaving','Сохраняем выбор модели…');
      saved=await chatPost(turnBase().replace(/\/turns$/,'/model'),{model_ref:m.model_id});
      if(saved?.model_ref!==m.model_id||saved?.persisted!==true)
        throw Error('model_not_confirmed');
      publishChatSelection(scope);
    }
    if(epoch===chat.epoch&&scope===turnScope()&&(!chatTurn.ordinary||revision===ordinaryModelRevision)){
      if(chatTurn.ordinary)applyChatSelection(saved);
      else chatTurn.model=m.model_id;
      closePicker(true);
      if(chatTurn.ordinary){displayLimits(null);refreshLimits()}
    }
  }catch(e){if(epoch===chat.epoch&&revision===ordinaryModelRevision)
    notice('chatModelError',e?.code==='limit_metadata'?'Выбор модели не сохранён. '+LIMIT_REASONS.limit_metadata:
      e?.code==='ordinary_workspace_not_enrolled'?
      'Журнал учёта Workspace недоступен или требует восстановления. Выбор модели не сохранён.':
      e?.code==='provider_workspace_scope'?
      'Workspace не зарегистрирован для этого подключения GigaChat. Выбор модели не сохранён.':
      'Выбор модели не сохранён. Повторите выбор.');}
  finally{
    picker.busy=false;
    picker.saving=null;
    if(picker.recheck===scope){picker.recheck=null;receiveChatSelection(scope)}
    $('chatModelPick').removeAttribute('aria-busy');
    notice('chatModelSaving','');
    renderTurnComposer();
  }
}
