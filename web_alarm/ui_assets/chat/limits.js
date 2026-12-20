let chatPreferencesRevision=0,chatPreferencesLoadedFor=null,ordinaryModelRevision=0;
function preferencesBase(){return turnBase().replace(/\/turns$/,'/settings')}
const LIMIT_REASONS={
  limit_question:'Вопрос слишком длинный. Сократите текст или разделите на части.',
  limit_assistant:'Предыдущий ответ слишком длинный для контекста. Скопируйте нужный фрагмент и откройте новый чат.',
  limit_previous_question:'Предыдущий вопрос слишком длинный для контекста. Начните новый чат.',
  limit_system:'Системный текст превышает лимит. Проверьте контекст проекта в Workspace.',
  limit_messages:'Слишком много сообщений вместе с системным текстом и новым вопросом. Продолжите в новом чате.',
  limit_request:'Превышен размер пакета подключения. Уменьшите число предыдущих сообщений или выберите другое подключение.',
  limit_window:'Контекст и резерв превышают выбранное окно или доступный предел модели (токены). Уменьшите резерв, выберите последние пары или модель с большим окном.',
  limit_raw:'Текст с экранированием превышает размер одной записи RAW. Разделите его на части.',
  context_limit:'Размер истории превышает подтверждённый предел Client. Настройте число предыдущих сообщений.',
  unsupported_capability:'Подключение не поддерживает запрошенную роль или настройку.',
  limit_context_files:'Слишком много файлов для контекста. Историю можно читать. Продолжите в новом чате.',
  limit_context_total:'Объём файлов контекста превышает лимит. Продолжите в новом чате.',
  limit_context_file:'Файл сообщения слишком велик для контекста. Продолжите в новом чате.',
  limit_metadata:'Метаданные чата превышают лимит. Проверьте настройки чата или начните новый чат.',
  request_too_large:'Превышен размер HTTP POST вместе с полями и экранированием JSON. Сократите вопрос.',
  offline_history_invalid:'Историю чата не удалось проверить. Проверьте файлы или начните новый чат.',
  test_chat_busy:'В этом чате уже выполняется запрос. Дождитесь его завершения.',
  recovery_buffer_full:'Часть ответа пока не сохранена. Проверьте свободное место и дождитесь записи черновиков.'
};
let limitState=null,limitRevision=0,preferencesSnapshot=null;
function utf8Size(value){
  if(typeof TextEncoder==='function')return new TextEncoder().encode(value).length;
  let bytes=0;
  for(const char of value){const n=char.codePointAt(0);bytes+=n<128?1:n<2048?2:n<65536?3:4}
  return bytes
}
// Keep measurements of the current draft. Progress, resize and model
// updates can redraw the composer repeatedly while its text is unchanged.
let measuredDraft=null;
function draftTextSize(value){
  if(measuredDraft?.text===value)return measuredDraft;
  let characters=value.length;
  const pairs=/[\uD800-\uDBFF][\uDC00-\uDFFF]/g;
  while(pairs.test(value))characters--;
  measuredDraft={text:value,characters,bytes:utf8Size(value),escapedBytes:null};
  return measuredDraft;
}
function draftMeasure(value,limits){
  const size=draftTextSize(value),used=size.bytes,max=limits?.question_bytes;
  if(!limits||used>max)return {used,problem:used>max?'limit_question':null};
  // Reuse the exact JSON size of the draft without its two enclosing quotes.
  // Build only the envelope again so a model change still updates its size.
  const textBytes=size.escapedBytes??=(utf8Size(JSON.stringify(value))-2);
  const empty=JSON.stringify({idempotency_key:'0'.repeat(36),text:'',model_ref:chatTurn.model});
  const http=utf8Size(empty)+textBytes;
  const u=limits.usage,r=limits.request;
  const request=u?.envelope==null?null:u.envelope+textBytes;
  let problem=null;
  if(http>limits.http_bytes)problem='request_too_large';
  else if(u?.issue)problem=u.issue;
  else if(r&&u){
    if(u.messages>r.max_messages)problem='limit_messages';
    else if(u.assistant>r.max_message_bytes)problem='limit_assistant';
    else if(u.user>r.max_message_bytes)problem='limit_previous_question';
    else if(request>r.max_request_bytes)problem='limit_request';
    else if(limits.projection?.remaining<0)problem='limit_window';
  }
  return {used,http,request,problem}
}
function showLimitRows(caps,draft){
  const h=caps.history,c=caps.context,u=caps.usage,r=caps.request;
  const rows=[];
  function add(name,n,unit,used){
    if(n==null)return;
    const row=element('p');
    let value=n+' '+unit;
    if(used!=null){
      value+=' · занято '+used+(used>n?' · превышение '+(used-n):' · осталось '+(n-used));
      if(used>n)row.className='warn';
    }
    row.append(element('strong',name),element('span',value));rows.push(row)
  }
  const bytes=(name,n,used)=>add(name,n,'байт',used);
  bytes('Вопрос · UTF-8',caps.question_bytes,draft.used);
  bytes('POST Студии · JSON',caps.http_bytes,draft.http);
  bytes('Системный текст · Workspace',caps.system_bytes,u?.system);
  if(r){
    bytes('Самый длинный ответ в контексте',r.max_message_bytes,u?.assistant);
    bytes('Самый длинный прошлый вопрос',r.max_message_bytes,u?.user);
    if(!caps.standard)add('Контекст с новым вопросом',r.max_messages,'сообщений',u?.messages);
    bytes(caps.source==='Cloud.ru'?'JSON Cloud.ru со stream_options':'JSON модели',r.max_request_bytes,u?.wire??draft.request);
    const p=caps.projection;
    add('Рабочее окно · прогноз с ответом',p?.window??caps.window,'токенов',p?p.input+p.reserve:null);
    add('Резерв ответа · фактический',r.max_output_tokens,'токенов');
    add('Максимум ответа · сессия',caps.session_answer,'токенов');
    add('Максимум ответа · профиль модели',caps.model_answer,'токенов');
    add('Максимум ответа · провайдер',caps.provider_answer,'токенов');
    bytes('Ответ · сохранение и разбор',r.max_response_bytes);
    add('Ожидание ответа · транспорт',r.timeout_seconds,'с');
    add('Вызовы сессии',caps.inference?.maximum,'вызовов',caps.inference?.used);
    add('Резерв сессии',caps.liability?.maximum,'единиц',caps.liability?.used);
  }
  if(caps.local){
    bytes('Client · запрос',caps.local.body);bytes('Client · поток',caps.local.stream);
    bytes('Client · событие',caps.local.event);bytes('Client · ответ RAW',caps.local.raw);
  }
  if(c){
    add('Контекст · чтение RAW',c.max_message_files,'файлов',u?.files);
    bytes('Контекст · все RAW',c.max_history_bytes,u?.bytes);bytes('Контекст · один RAW',c.max_message_bytes);
  }
  if(h){
    add('Просмотр · чтение RAW',h.max_message_files,'файлов',u?.files);
    bytes('Просмотр · все RAW',h.max_history_bytes,u?.bytes);bytes('Просмотр · один RAW',h.max_message_bytes);
    add('Просмотр · страница',caps.page_size,'сообщений');bytes('Просмотр · страница JSON',caps.page_bytes);
    add('Рабочие пространства',caps.workspaces,'папок');add('Чаты в Workspace',h.max_chats,'чатов');
    add('Каталог чатов',h.max_chat_entries,'записей');add('Название чата',caps.title_chars,'символов');
    bytes('Карточка Workspace',h.max_workspace_metadata_bytes);bytes('Карточка чата при записи',h.max_chat_metadata_bytes,caps.metadata_bytes);
    bytes('Журнал RUN',caps.audit_bytes);bytes('Индекс RUN',caps.run_index_bytes);add('Индекс RUN',caps.index_generations,'версий');
  }
  if(caps.recovery){
    add('Запись фрагментов · интервал',caps.recovery.interval_ms,'мс');
    bytes('Досрочная запись',caps.recovery.batch_bytes);bytes('Буфер записи',caps.recovery.queue_bytes);
  }
  $('chatLimitRows').replaceChildren(...rows);
}
function updateDraftMeter(){
  const meter=$('chatByteCount'),actions=$('chatDraftActions');
  meter.hidden=!chatTurn.ordinary||!turnScope()||agentReadSelected();
  $('chatInput').setAttribute('aria-describedby',meter.hidden?'chatComposerNote':'chatComposerNote chatByteCount');
  if(meter.hidden){measuredDraft=null;actions.hidden=true;return}
  const caps=limitState?.scope===turnScope()&&limitState.model===chatTurn.model?limitState.caps:null;
  const value=$('chatInput').value,draft=draftMeasure(value,caps);
  const warning=LIMIT_REASONS[draft.problem];
  meter.setAttribute('data-warning',String(!!warning));
  meter.textContent=caps?.standard||!caps?draftTextSize(value).characters+' симв.'+(warning?' · '+warning:''):draft.used+(caps?' / '+caps.question_bytes:'')+' байт UTF-8'+
    (caps?' · осталось '+Math.max(0,caps.question_bytes-draft.used):'')+(warning?' · '+warning:'');
  const recover=$('chatRecoverQuestion');
  try{recover.hidden=!localStorage.getItem(turnScope()+'.refused')}catch(_){recover.hidden=true}
  actions.hidden=!warning&&!actions.refused&&recover.hidden;
  $('chatCopyDraft').disabled=!value;
  if(caps&&$('chatLimits').open)showLimitRows(caps,draft);
  return draft
}
function explainWindow(caps){
  const info=$('chatContextInfo'),sel=$('chatWindowTokens').value;
  const show=n=>Number.isSafeInteger(n)?n.toLocaleString('ru-RU'):'нет данных';
  const p=caps?.projection;
  $('chatWindowFields').hidden=!caps?.standard;
  $('chatThinkingLine').hidden=caps?.capabilities?.thinking!=='supported';
  $('chatEffortLine').hidden=caps?.capabilities?.reasoning_effort!=='supported';
  const size=p?.window||(caps?.window&&Number(sel)?Math.min(caps.window,Number(sel)):Number(sel)||caps?.window);
  text('chatTokensHint',caps?.standard?'Потоковый ответ · '+(size?show(size)+' ток.':'окно неизвестно'):'');
  const quick=$('chatThinkQuick');
  quick.hidden=$('chatThinkingLine').hidden&&$('chatEffortLine').hidden;
  quick.textContent='Размышление · '+({auto:'авто',on:'вкл.',off:'выкл.'}[$('chatThinking').value]||'авто');
  if(!caps?.standard){info.textContent='';return}
  const out=['Окно чата — '+(p?.selected_window?show(p.selected_window):sel||'по модели')+' · '+caps.source+(caps.window?' — '+show(caps.window)+' ток.':' — окно неизвестно')];
  if(p){
    out.push('Оценка входа ≈ '+show(p.input)+' ток. · резерв '+show(p.reserve)+' · свободно '+show(p.remaining));
    out.push('Система '+show(p.system)+' · история '+show(p.history)+' · вопрос '+show(p.question)+' · разметка '+show(p.overhead)+' · инструменты '+p.tools);
    out.push('Предыдущих сообщений '+p.included+' из '+p.available+'. Вне контекста по числу '+p.excluded_by_count+', по окну '+p.excluded_by_window+', без подтверждения '+p.unconfirmed+'. История сохранена.');
    if(p.issue)out.push(LIMIT_REASONS[p.issue]||'Проверьте ограничения подключения.');
    if(p.wire_bytes!=null)caps.usage.wire=p.wire_bytes;
  }
  if(caps.confirmed_window)out.push('По данным подключения — '+show(caps.confirmed_window)+' ток.');
  else out.push('Провайдер не сообщил ёмкость.'+(caps.profile_estimate?' Ориентир профиля ≈ '+show(caps.profile_estimate)+' ток.':'')+' Действует выбранное окно чата.');
  if(p&&p.reserve!==Number($('chatAnswerTokens').value))
    out.push('Резерв ограничен условиями подключения. Проверьте предел в подробностях.');
  if(caps.source==='Client'&&caps.capabilities?.max_output_tokens!=='supported')out.push('Резерв учтён в прогнозе. Длину ответа задаёт Client.');
  info.textContent=out.join('\n');
}
function displayLimits(caps){
  if(!chatTurn.ordinary)return;
  $('chatLimitRows').replaceChildren();
  limitState=null;
  if(caps&&(!caps.model||caps.model===chatTurn.model)){
    limitState={scope:turnScope(),model:chatTurn.model,caps};
    const model=chatTurn.models.find(m=>m.model_id===chatTurn.model);
    const source=caps.source==='STANDARD'?'STANDARD до подключения сессии':caps.source==='UNKNOWN'?'профиль недоступен':caps.source;
    const issue=caps.usage?.issue;
    text('chatLimitSource',(model?.display_name||'Модель')+' · '+source+
      '. Служебные пределы Студии и транспорта. Неизвестные квоты провайдера не учитываются.'+
      (issue?' '+(LIMIT_REASONS[issue]||'Расход контекста недоступен.'):''));
  }else text('chatLimitSource','Пределы не подтверждены. Обновите данные для выбранной модели.');
  explainWindow(limitState?.caps);
  updateDraftMeter();
}
async function refreshLimits(){
  if(!chatTurn.ordinary||!turnScope()||!chatTurn.preferencesEnabled)return;
  const revision=++limitRevision,epoch=chat.epoch,model=chatTurn.model;
  const current=()=>epoch===chat.epoch&&revision===limitRevision&&model===chatTurn.model;
  try{
    const measure=$('chatLimits').open&&$('chatPreferences').open;
    if(measure)text('chatLimitSource','Проверяем расход…');
    const preview=measure&&limitState?.caps?.standard;
    const value=$('chatInput').value;
    const result=preview?await chatPost(preferencesBase()+'?preview=1',{text:value}):await chatGet(preferencesBase()+(measure?'?limits=1':''));
    if(preview&&value!==$('chatInput').value)return;
    if(current()){
      displayLimits(result.limits);
      if(chatPreferencesLoadedFor===turnScope()&&result.limits?.model===model){
        const saved=result.settings;
        const edited=String(saved.answer_tokens)!==$('chatAnswerTokens').value||
          String(saved.compression_threshold_tokens)!==$('chatContextTokens').value;
        text('chatPreferencesStatus',edited?'Показаны лимиты для сохранённых настроек. Изменения ещё не сохранены.':settingsStatus(result,false));
      }
    }
  }catch(_){if(current())displayLimits(null)}
}
function settingsStatus(result,saved){
  if(result.limits?.standard){
    const ceiling=result.limits.request?.max_output_tokens||result.limits.reserve;
    return (saved?'Настройки сохранены. ':'Настройки чата. ')+(ceiling?'Резерв для ответа — '+ceiling+' токенов.':'Предел ответа не подтверждён.');
  }
  return (saved?'Предпочтения сохранены. ':'Предпочтения загружены. ')+
    (result.applied_to_provider?'Действующий резерв ответа — '+result.effective_answer_tokens+' токенов.':
      'К провайдеру не применены.');
}
function preferencesBusy(value){for(const id of ['chatContextTokens','chatAnswerTokens','chatAnswerExtended','chatPreferencesSave'])$(id).disabled=value}
async function loadChatPreferences(){
  $('chatPreferences').hidden=!chatTurn.preferencesEnabled||!chat.workspace||!chat.chat;
  $('chatGear').hidden=$('chatPreferences').hidden;
  if($('chatPreferences').hidden)return;
  const epoch=chat.epoch,revision=++chatPreferencesRevision;preferencesBusy(true);
  try{
    const result=await chatGet(preferencesBase());
    if(epoch!==chat.epoch||revision!==chatPreferencesRevision)return;
    $('chatContextTokens').value=String(result.settings.compression_threshold_tokens);
    $('chatAnswerTokens').value=String(result.settings.answer_tokens);
    const s=result.settings;
    $('chatWindowTokens').value=s.context_tokens==null?'':String(s.context_tokens);
    $('chatHistoryLimit').value=s.history_messages==null?'':String(s.history_messages);
    $('chatHistoryPolicy').value=s.context_policy||'all';
    $('chatShowStats').checked=s.show_statistics!==false;
    $('chatThinking').value=s.thinking||'auto';$('chatEffort').value=s.reasoning_effort||'auto';
    $('chatUsage').hidden=!$('chatShowStats').checked;
    chatPreferencesLoadedFor=turnScope();
    preferencesSnapshot={scope:turnScope(),caps:result.limits};
    text('chatPreferencesStatus',settingsStatus(result,false));
    displayLimits(result.limits);
    if($('chatLimits').open&&$('chatPreferences').open)refreshLimits();
  }catch(_){if(epoch===chat.epoch&&revision===chatPreferencesRevision)text('chatPreferencesStatus','Настройки не загружены. Сохранение недоступно.');return}
  finally{if(epoch===chat.epoch&&revision===chatPreferencesRevision)preferencesBusy(true)}
  if(epoch===chat.epoch&&revision===chatPreferencesRevision)preferencesBusy(false);
}
async function saveChatPreferences(){
  if(!chatTurn.preferencesEnabled||!chat.workspace||!chat.chat||$('chatPreferencesSave').disabled)return;
  const values=[$('chatContextTokens').value,$('chatAnswerTokens').value];
  if(values.some(s=>!/^\d+$/.test(s)||!Number.isSafeInteger(Number(s))||Number(s)<=0)){
    text('chatPreferencesStatus','Введите положительные целые числа.');return
  }
  const epoch=chat.epoch,revision=++chatPreferencesRevision;preferencesBusy(true);
  try{
    const body={compression_threshold_tokens:Number(values[0]),answer_tokens:Number(values[1])};
    if(!$('chatWindowFields').hidden&&limitState?.caps?.standard){
      for(const [field,id,min] of [['context_tokens','chatWindowTokens',1],['history_messages','chatHistoryLimit',0]]){
        const value=$(id).value;
        if($(id).validity?.badInput||value!==''&&(!Number.isSafeInteger(+value)||+value<min)){
          text('chatPreferencesStatus','Введите целое число от '+min+' или оставьте поле пустым.');$(id).focus();return
        }
        body[field]=value===''?null:Number(value);
      }
      Object.assign(body,{context_policy:$('chatHistoryPolicy').value,show_statistics:$('chatShowStats').checked,
        thinking:$('chatThinking').value,reasoning_effort:$('chatThinking').value==='off'?'auto':$('chatEffort').value});
    }
    const result=await chatPost(preferencesBase(),body);
    if(epoch===chat.epoch&&revision===chatPreferencesRevision){
      $('chatUsage').hidden=result.settings?.show_statistics===false;
      text('chatPreferencesStatus',settingsStatus(result,true));
      limitRevision++;displayLimits(result.limits);
      if($('chatLimits').open&&$('chatPreferences').open)refreshLimits();
    }
  }catch(e){if(epoch===chat.epoch&&revision===chatPreferencesRevision)text('chatPreferencesStatus',e.code==='limit_metadata'?
    'Изменения не сохранены. '+LIMIT_REASONS.limit_metadata:'Сохранение не подтверждено. Проверьте настройки повторным открытием.');}
  finally{if(epoch===chat.epoch&&revision===chatPreferencesRevision)preferencesBusy(false)}
}
