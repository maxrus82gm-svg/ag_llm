// Settings and diagnostics windows. Only one is shown at a time; closing or switching keeps the draft of every
// model and the last diagnostic answer, so opening one window never destroys the state of the other.
const EVM_TABS={conn:['evmTabConn','evmPaneConn'],model:['evmTabModel','evmPaneModel'],more:['evmTabMore','evmPaneMore']};
const PROFILE_FIELDS=[['timeout_seconds','externalApiTimeout'],['diagnostic_limit_chars','evmSetDiagLimit']];
function selectTab(name){
  evm.tab=EVM_TABS[name]?name:'conn';
  concealKey();text('externalApiSave',evm.tab==='model'?'Сохранить изменения':'Сохранить');
  for(const [key,[tab,pane]] of Object.entries(EVM_TABS)){$(tab).setAttribute('aria-selected',String(key===evm.tab));$(tab).setAttribute('tabindex',key===evm.tab?'0':'-1');$(pane).hidden=key!==evm.tab}
}
function profileValues(id){const p=evm.cards?.profiles.find(x=>x.profile_id===id)||{};return Object.fromEntries(PROFILE_FIELDS.map(([k])=>[k,p[k]==null?'':String(p[k])]))}
function initialDraft(c){
  return {base_revision:evm.cards.settings.revision,profile_id:c.profile_id,profile:profileValues(c.profile_id),
    params:c.params_billion==null?'':String(c.params_billion),description:c.description}
}
function facts(id,rows){
  const list=[];for(const [k,v] of rows){list.push(element('dt',k),element('dd',v==null||v===''?'—':v))}
  $(id).replaceChildren(...list)
}
function openWindow(kind,id,tab,from){
  const c=cardData(id);if(!c||kind==='check'&&c.local_target?.bridge_mode==='READ_ONLY'||externalApiBusy)return;
  evm.returnTo={key:from||null,id:c.connection_id};
  if(evm.peek.id&&!evm.promote)closePeek();
  if(kind==='settings')return openConstructor(id,tab||evm.tab);
  clearApiEditor();evm.window={kind,id};fillWindow();$('evmCheckTitle').focus();
}
function closeWindow(){
  if(!evm.window||externalApiBusy)return;
  if(evm.window.kind==='settings'&&editor.dirty)return changeContext(()=>{editor.dirty=false;closeWindow()});
  clearApiEditor();evm.window=null;$('evmSettingsWindow').hidden=true;$('evmCheckWindow').hidden=true;
  renderEvm();const back=evm.returnTo;evm.returnTo=null;
  if(back&&!restoreFocus(back.key))evm.copen[Object.keys(evm.copen).find(k=>k.endsWith('|'+back.id))]?.focus();
}
function fillWindow(){
  const w=evm.window;if(!w)return;
  $('evmSettingsWindow').hidden=w.kind!=='settings';$('evmCheckWindow').hidden=w.kind!=='check';
  if(w.kind==='check'){if(!cardData(w.id)){closeWindow();return}fillCheck()}
}
function settingsHints(d){
  text('evmSetDescCount',d.description.length+' / '+(evm.cards?.limits?.description??500));
  text('evmSetParamsSource',String(d.params).trim()===''?'Неизвестно — не указано':'Указано пользователем');
}
function previewOf(c){
  const dir=apiSession.directory,item=dir?.models[c.model_id],p=dir?.profiles[item?.profile_id];
  if(apiSession.waiting||!p||!apiSession.owner||p.api_profile!==apiSession.owner||
     item.profile_id!==c.profile_id||item.provider_model_id!==c.provider_model_id)return null;
  return {api_profile:apiSession.owner,revision:apiSession.revision,profile_id:item.profile_id,model_id:c.model_id,
    provider_id:c.provider_id,provider_model_id:c.provider_model_id,settings_version:c.settings_version,
    message:p.test_message??dir.default_test_message??evm.cards.test_message}
}
function playReason(c){
  if(!c)return 'Сначала сохраните модель';
  const dir=apiSession.directory,item=dir?.models[c.model_id];
  if(!previewOf(c))return 'Обновите профиль';
  if(item?.text_candidate===false)return 'Модель не поддерживает текстовый ответ';
  if(!c.enabled)return 'Модель или подключение отключено';
  if(c.provider_id==='cloudru'){
    if(dir.profiles[item.profile_id].credential_state!=='VALID')return 'Требуется ключ API';
    return dir.cloudru_diagnostics?'':'Требуется подключение STANDARD'
  }
  if(evm.liveBusy)return 'Проверяем подключение';
  if(c.api.availability==='UNAVAILABLE'||c.api.availability==='NOT_APPROVED')return 'Модель недоступна на этом аккаунте';
  if(evm.live?.provider_state==='BLOCKED')return providerStatus(evm.live);
  if(evm.live?.provider_state!=='RESTORE_REQUIRED'&&!evm.live?.real_available)return 'Провайдер не подключён';
  return evm.cards.live_check?.authorized===true?'':evm.cards.live_check?.reason||'Нет допуска к проверке'
}
function playButton(c,why){
  const button=element('button','▶','model-play');button.type='button';
  button.disabled=!!why;button.title=why||'Проверить модель';
  button.setAttribute('aria-label',button.title+' · '+(c?.display_name||''));
  button.onpointerdown=e=>e?.stopPropagation?.();
  button.onclick=e=>{e?.stopPropagation?.();if(!button.disabled)probeModel({id:c.model_id})};
  return button
}
function checkBasis(c){return JSON.stringify([c.settings_version,c.last_output])}
function fillCheck(){
  const w=evm.window,c=cardData(w.id),dir=apiSession.directory,live=evm.cards.live_check;
  if(!w.preview)w.preview=previewOf(c);
  const x=w.preview,why=playReason(c),stale=!x||JSON.stringify(x)!==JSON.stringify(previewOf(c));
  const disconnected=evm.live?.mode==='ORDINARY'&&!evm.live.real_available&&evm.live.provider_state!=='RESTORE_REQUIRED';
  const canCheck=!stale&&!why&&!w.sent;
  text('evmCheckName','Проверка API — '+c.display_name);$('evmCheckDot').replaceChildren(apiDot(c.api));
  text('evmCheckLast','Последний успешный ответ: '+(c.api.last_success_at?fmtTime(c.api.last_success_at)+(c.api.last_success_source==='chat'?' (обычный запрос)':''):'отсутствует')+' · '+apiText(c.api));
  text('checkPrevious',c.last_diagnostic_reply?'Последняя успешная проба · '+fmtTime(c.last_reply_at)+'\n'+c.last_diagnostic_reply:'');
  const p=dir?.profiles[x?.profile_id];
  text('checkScope',stale?'Настройки изменились. Откройте проверку заново.':
    [dir.api_profiles[x.api_profile]?.title,dir.providers[x.provider_id]?.display_name||x.provider_id,p.title].join('  /  ')+'\nID  '+x.provider_model_id);
  text('checkMessage',stale?'':x.message);
  text('checkSize',stale?'':'Одно сообщение · '+Array.from(x.message).length+' симв. · Без истории, инструкций и инструментов');
  // A delayed POST or a lost peer notification must not conceal a newer persisted result.
  const local=evm.outputs[c.model_id];
  if(local?.basis&&(local.basis!==checkBasis(c)||(local.kind==='reply'&&c.last_output)))delete evm.outputs[c.model_id];
  const out=evm.outputs[c.model_id]||(c.last_output?{kind:c.last_output.kind==='reply'?'reply':c.last_output.kind==='unknown'?'info':'error',text:c.last_output.text+'\n('+fmtTime(c.last_output.at)+')'}:
    {kind:'info',text:c.enabled===false?'Модель отключена в EVM. Включите её перед проверкой.':why||
      (evm.live?.provider_state==='RESTORE_REQUIRED'&&c.provider_id==='gigachat'?'Разрешение сохранено. Сессия восстановится при отправке.':
      'Ответ появится здесь после отправки.')});
  text('evmCheckOutput',out.text);$('evmCheckOutput').className='output '+out.kind;
  text('evmCheckNote',stale?'Отправка отменена. Обновите предпросмотр.':why||'Один запрос может тарифицироваться. Автоматического повтора нет.');
  $('evmCheckConnect').hidden=!disconnected||c.provider_id!=='gigachat';
  $('evmCheckConnect').disabled=evm.liveBusy||evm.checking;
  $('evmCheckSend').disabled=evm.checking||!canCheck
}
function checkOutput(r){
  if(r?.outcome==='LIVE_CHECK_NOT_AUTHORIZED')return {kind:'info',text:'Сообщение не отправлялось. '+r.message+' Статус API не изменён.'};
  if(r?.outcome==='SIMULATED')return {kind:'info',text:(r.state==='SUCCEEDED'?'Успешная проба · ':r.state?'Ошибка пробы · ':'')+'ИМИТАЦИЯ — настоящий запрос не отправлялся, статус API не изменён.\n'+(r.text||'')};
  if(r?.outcome==='CONFIRMED')return {kind:'reply',text:String(r.text||'')};
  if(r?.outcome==='FAILED')return {kind:'error',text:String(r.text||'Проверка завершилась отказом')};
  if(r?.outcome==='UNKNOWN')return {kind:'info',text:'Исход проверки неизвестен. Автоматической повторной отправки нет. '+String(r.text||'')};
  return {kind:'info',text:'Результат проверки не подтверждён; обновите состояние перед новой попыткой.'}
}
async function sendCheck(){
  const c=evm.window?.kind==='check'?cardData(evm.window.id):null;if(!c||evm.checking)return;
  const w=evm.window;
  if(w.sent)return;
  if(playReason(c)||!w.preview||JSON.stringify(w.preview)!==JSON.stringify(previewOf(c))){
    evm.outputs[c.model_id]={basis:checkBasis(c),kind:'info',text:c.enabled===false?'Модель отключена в EVM. Запрос не отправлялся.':
      'Провайдер не подключён или допуск к проверке отсутствует. Запрос не отправлялся.'};fillCheck();return
  }
  if(!window.confirm('Отправить одно тестовое сообщение модели '+c.display_name+' через '+c.provider_id+'? Запрос может тарифицироваться. Автоматического повтора нет.'))return;
  const id=c.model_id,basis=checkBasis(c);w.sent=true;evm.checking=true;evm.outputs[id]={kind:'info',text:'Проверяем…'};fillCheck();
  try{
    if(!chatEdit.token)await loadChatWriteAccess();
    if(evm.window!==w||JSON.stringify(w.preview)!==JSON.stringify(previewOf(c))||playReason(c))throw {httpStatus:409,code:'preview_changed'};
    const preview={...w.preview,request_id:crypto.randomUUID().replaceAll('-','')};
    const output=checkOutput(await api('/ultra/model-cards/'+encodeURIComponent(id)+'/check',
      {method:'POST',headers:{[CHAT_WRITE_HEADER]:chatEdit.token},body:{preview},timeoutMs:130000}));
    if(evm.window===w)evm.outputs[id]={...output,basis};else delete evm.outputs[id]
  }
  catch(e){if(evm.window!==w)delete evm.outputs[id];else evm.outputs[id]={basis,kind:'info',text:e.httpStatus&&e.httpStatus<500?
    'Проверка не выполнена: '+(e.code||e.message):'Исход проверки неизвестен. Автоматического повтора нет. '+(e.code||e.message)}}
  evm.checking=false;
  evmChannel?.postMessage({kind:'check_state',id});
  if(!evmChannel)try{localStorage.setItem(profileKey()+'.check',String(Date.now()))}catch(_){}
  await loadEvm()  // the indicator always comes from the server, never from this answer
}
$('viewEvm').onclick=()=>showView('evm');
$('viewOperator').onclick=()=>showView('operator');
$('evmRefresh').onclick=()=>loadEvm();
