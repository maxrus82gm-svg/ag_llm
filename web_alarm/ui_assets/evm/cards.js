// WUA-1 EVM: connections of the shared Ultra core. Nothing is requested until the tab is opened;
// every model comes from the server read model of model_registry, never from a list in this page.
// Model cards (CLAUDE-WUA-EVM-MODEL-CARD-UI-001): one component for every model; roles, API status, hints and
// limits come from /ultra/model-cards. Drafts and diagnostic answers live per model while the page is open.
// Compact board (CLAUDE-WUA-EVM-COMPACT-LAYOUT-001) with the interaction of CLAUDE-WUA-EVM-INTERACTION-DND-001:
// a click opens a card in place inside its column; Ctrl + hover (or «⧉») shows the same full card in a side panel;
// a press that moves more than a few pixels drags the card (Pointer Events only, no native drag-and-drop).
// The manual order and favourites are saved on the server (/ultra/model-cards/view).
const evm={epoch:0,data:null,cards:null,cardsError:null,live:null,liveBusy:false,liveAction:null,liveFailure:null,view:'chat',drafts:{},outputs:{},window:null,tab:'conn',saving:false,checking:false,setError:'',
  ccards:{},cheads:{},copen:{},cquick:{},cexp:{},fk:{},expanded:new Set(),uid:0,peek:{id:null,section:null},peekTimer:0,
  pins:{},pinOrder:[],hinted:null,promote:null,winDrag:null,layoutQueue:Promise.resolve(),layoutLoaded:false,
  hover:null,ctrl:false,press:null,drag:null,scrollFrame:0,suppressUntil:0,returnTo:null,viewSaving:false,noticeTimer:0};
function queryValue(name){try{const m=String(location.search||'').match(new RegExp('(?:^|[?&])'+name+'=([^&]*)'));return m?decodeURIComponent(m[1]):null}catch(_){return null}}
const EXTERNAL_MODEL=queryValue('evm_window'),EXTERNAL_TOP=queryValue('evm_top')==='1';
let externalPip=null;
if(EXTERNAL_MODEL&&document.body?.getAttribute?.('data-stage5-offline')!=='true')document.body.classList.add('evm-external');
const evmChannel=typeof BroadcastChannel==='function'?new BroadcastChannel('web-alarm-evm-v1'):null;
if(evmChannel)evmChannel.onmessage=e=>{
  if(e?.data?.kind==='chat_model')return receiveChatSelection(e.data.scope);
  if(e?.data?.kind==='check_state')delete evm.outputs[e.data.id];
  if(e?.data?.kind==='api_profile'||e?.data?.kind==='model_state')syncApiSession(e.data);
  if(evm.view==='evm'||EXTERNAL_MODEL)loadEvm();if(chat.started)loadChatAccess().catch(()=>{})
};
const EVM_STATUS={REGISTERED:['В реестре',''],DISABLED:['Отключена в реестре','bad'],NOT_CONNECTED:['Ещё не подключено','unknown'],READ_ONLY:['Только каталог',''],READ_ONLY_UNAVAILABLE:['Каталог недоступен','unknown'],AVAILABLE:['Реестр загружен',''],REGISTRY_UNAVAILABLE:['Реестр недоступен','bad']};
function evmTag(code){const [label,cls]=EVM_STATUS[code]||[String(code??'Неизвестно'),'unknown'];const t=element('span',label,'tag'+(cls?' '+cls:''));t.setAttribute('title',String(code??''));return t}

/* UI assembly boundary */
function validEvm(data){
  const api=data?.columns?.api;
  if(!api||!Array.isArray(api.connections)||!data.columns.mcp_agents||!data.columns.local_llm||!data.selection?.chat)return false;
  return api.connections.every(c=>c&&['connection_id','model_id','display_name','provider_model_id','status','verification'].every(k=>typeof c[k]==='string')&&typeof c.selectable==='boolean'&&typeof c.selected==='boolean')
}
function evmSelectionText(s){
  if(s.state==='SAVED')return 'Выбрана: '+s.display_name+' · '+s.model_id+' → '+s.provider_model_id+(s.selected_at?' · сохранено '+s.selected_at:'');
  if(s.state==='CORRUPT')return 'Сохранённый выбор повреждён и не используется. Выберите модель заново в Чате Нейрополис.';
  if(s.state==='INVALID_REFERENCE')return 'Сохранённая модель недоступна в реестре ('+(s.connection_id||'—')+'). Выберите модель заново в Чате Нейрополис.';
  if(s.state==='REGISTRY_UNAVAILABLE')return 'Сохранённый выбор ('+(s.connection_id||'—')+') сейчас не проверить: общий реестр моделей недоступен.';
  return 'Модель для Чата Нейрополис ещё не выбрана.'
}
function validCards(d){
  return !!d&&Array.isArray(d.cards)&&Array.isArray(d.role_definitions)&&Array.isArray(d.providers)&&Array.isArray(d.profiles)&&!!d.settings&&!!d.limits&&!!d.live_check&&
    d.role_definitions.every(r=>r&&['role','label','hint'].every(k=>typeof r[k]==='string'))&&
    d.cards.every(c=>c&&['connection_id','model_id','display_name','provider_id','provider_model_id','profile_id','settings_version','description'].every(k=>typeof c[k]==='string')&&
      (c.enabled===undefined||typeof c.enabled==='boolean')&&Array.isArray(c.roles)&&!!c.api&&Boolean(apiIndicator(c.api)))
}
const API_TEXT={AGE_YELLOW:'Достигнут жёлтый порог',AGE_ORANGE:'Достигнут оранжевый порог',LOCAL_CATALOG_ONLY:'Доступен только каталог. Ответ модели не подтверждён',LOCAL_OFFLINE_UNVERIFIED:'Ответ локальной модели не подтверждён',CONFIRMED:'Ответ модели подтверждён',STALE:'Подтверждение устарело',NEVER_CONFIRMED:'Успешной проверки ещё не было',LAST_OUTCOME_UNKNOWN:'Исход последнего обращения неизвестен',SETTINGS_CHANGED:'Настройки подключения изменились — нужна новая проверка',
  MODEL_DISABLED:'Модель отключена',PROVIDER_INACTIVE:'Разрешение на API отсутствует',PROVIDER_RESTORE_REQUIRED:'Подключение будет восстановлено при отправке',
  PROVIDER_BLOCKED:'Подключение заблокировано',MODEL_UNAVAILABLE:'Модели нет в каталоге аккаунта',MODEL_NOT_APPROVED:'Модель вне допуска текущей сессии',
  LAST_CHECK_FAILED:'Последняя проверка завершилась отказом',STATE_CORRUPT:'Сведения о проверках повреждены',TIMESTAMP_INVALID:'Дата проверки некорректна',ADAPTER_MISSING:'Для провайдера нет адаптера',REGISTRY_DISABLED:'Модель отключена в реестре',EXTERNAL_NOT_VERIFIED:'Ответ внешней модели не подтверждён'};
const API_MARK={GREEN:['green','✓'],YELLOW:['yellow','△'],ORANGE:['orange','!'],RED_CLOCK:['red','◷'],
  RED_CROSS:['red','×'],GRAY:['gray','○'],UNKNOWN:['unknown','?']};
function apiIndicator(a){
  if(Object.hasOwn(API_MARK,a.indicator))return a.indicator;
  return {green:'GREEN',yellow:'YELLOW',orange:'ORANGE',red:'RED_CROSS',gray:'GRAY',unknown:'UNKNOWN'}[a.color]
}
function isVerified(api){
  return api?.verified===true||api?.verified==null&&['CONFIRMED','AGE_YELLOW','AGE_ORANGE'].includes(api?.reason);
}
function apiText(a){
  const base=API_TEXT[a.reason]||String(a.reason||'Статус неизвестен');
  const label=isVerified(a)?base+' · Проверена':base;
  return label+(a.last_success_at?' · '+a.last_success_at:'')+(a.age_days==null?'':' · '+a.age_days+' дн. назад')
}
function apiDot(a){
  const indicator=apiIndicator(a)||'UNKNOWN',[color,mark]=API_MARK[indicator];
  const d=element('span',mark,'api-dot '+color);
  d.setAttribute('role','img');d.setAttribute('aria-label','Статус API: '+apiText(a));d.setAttribute('title',apiText(a));
  d.setAttribute('data-api',color+':'+a.reason);d.setAttribute('data-indicator',indicator);
  return d
}
const ROLE_MARK={assigned:['✓','yes','назначена'],assigned_off:['✓','off','назначена, но роль выключена'],assigned_pending:['✓','off','назначена, но роль пока не работает'],not_assigned:['×','no','не назначена'],not_in_runtime:['–','na','такой роли в runtime пока нет'],unknown:['?','unknown','источник назначений недоступен']};
function branchOf(id){
  const c=entryOf(id);
  return apiSession.directory?.models[c?.base.model_id]?.profile_id||c?.card?.profile_id||'';
}
function renderProviders(ids){
  const dir=apiSession.directory,list=$('evmApiList'),owner=apiSession.owner;
  options('treeOwner',[['','Не выбран'],...Object.entries(dir?.api_profiles||{}).map(([id,p])=>[id,p.title]),['+','＋ Создать профиль…']],owner);
  $('treeOwner').disabled=!dir||externalApiBusy;
  $('externalApiOpen').disabled=!owner||apiSession.waiting;
  if(!owner||apiSession.waiting){
    list.replaceChildren(element('p',apiSession.waiting?'Загрузка…':'Выберите свой профиль API','tree-empty'));return
  }
  const groups=new Map(Object.entries(dir?.profiles||{}).filter(([,p])=>p.api_profile===owner).map(([pid])=>[pid,[]]));
  const outside=[];
  for(const id of ids)(groups.get(branchOf(id))||outside).push(id);
  const branches=[];
  for(const [pid,models] of groups){
    const p=dir.profiles[pid],name=dir.providers[p.provider_id]?.display_name||p.provider_id;
    const branch=element('section',null,'api-branch'),head=element('div',null,'branch-head');
    branch.setAttribute('data-profile',pid);
    const toggle=element('button',null,'branch-toggle'),settings=element('button','⚙ Настройки','branch-settings');
    toggle.type=settings.type='button';
    const title=element('span',name,'branch-name');title.append(element('small','  '+models.length));
    const state=!p.enabled?'Отключено':p.provider_id==='gigachat'?providerStatus(evm.live||{}):
      p.credential_state==='VALID'?'Ключ сохранён':'Проверьте ключ';
    toggle.append(title,element('span',[p.title!==name?p.title:'',state].filter(Boolean).join(' · '),'csub'));
    settings.setAttribute('aria-label','Настройки · '+p.title);
    settings.onclick=()=>openConstructor(null,'conn',false,pid);
    head.append(toggle,settings);
    const nested=element('div',null,'branch-items evm-list'),key='webAlarm.evm.branch.'+owner+'.'+pid;
    let expanded=false;
    try{expanded=localStorage.getItem(key)==='1'}catch(_){}
    function show(){
      toggle.setAttribute('aria-expanded',String(expanded));nested.hidden=!expanded;
    }
    toggle.onclick=()=>{expanded=!expanded;show();try{localStorage.setItem(key,expanded?'1':'0')}catch(_){}};
    show();
    nested.append(...models.map(id=>compactCard(id,'api')).filter(Boolean));
    if(!models.length)nested.append(element('p','Выберите модели для обзора в настройках.','tree-empty'));
    branch.append(head,nested);branches.push(branch);
  }
  list.replaceChildren(...branches,...outside.map(id=>compactCard(id,'api')).filter(Boolean));
}
function roleSource(c){
  const states=new Map(c.roles.map(r=>[r.role,r.state]));
  if(states.has('chat')&&chatTurn.ordinary&&chat.chat){
    states.set('chat',chatTurn.model?(chatTurn.model===c.model_id?'assigned':'not_assigned'):'unknown')
  }
  return states
}
function personalSwitch(c,field,label,role=''){
  const item=apiSession.directory.models[c.model_id],el=element('input',null,'api-personal');
  el.type='checkbox';el.checked=role?item.ratings?.includes(role)===true:item[field]===true;
  el.setAttribute('aria-label',label+' · '+c.display_name);el.title=label;
  el.onchange=async()=>{
    const checked=el.checked;el.disabled=true;
    const patch=role?{ratings:checked?[...(item.ratings||[]),role]:(item.ratings||[]).filter(r=>r!==role)}:{[field]:checked};
    if(!await savePreference(c,item,patch))el.checked=!checked;
    el.disabled=false
  };
  return el
}
async function savePreference(c,item,patch){
  const dir=apiSession.directory,p=dir?.profiles[item.profile_id];
  if(evm.saving||externalApiBusy||!p||dir.models[c.model_id]!==item||p.api_profile!==apiSession.owner)return false;
  evm.saving=true;
  const {provider_id,protocol,title,timeout_seconds,diagnostic_limit_chars}=p;
  try{
    const state=await chatPost(constructorRoute,{base_revision:apiSession.revision,api_profile:p.api_profile,
      connection:{profile_id:item.profile_id,provider_id,protocol,title,timeout_seconds,diagnostic_limit_chars,base_url:dir.providers[provider_id].base_url},
      selections:[{provider_model_id:item.provider_model_id,chat:item.chat,blueprints:item.blueprints,overview:item.overview!==false,...patch}]});
    if(!validDirectory(state))throw Error();
    acceptDirectory(state);notifyApiWrite(state.revision);await loadEvm();return true
  }catch(error){notice('evmError',apiFailure(error,'write'));return false}
  finally{evm.saving=false}
}
function quickVisibility(c){
  const box=element('div',null,'api-quick');
  for(const [k,text] of [['chat','Показывать в списке чата'],['blueprints','В блюпринты']]){
    const label=element('label');label.append(personalSwitch(c,k,text),element('span',text));box.append(label)
  }
  return box
}
function roleItem(def,state,c){
  const [mark,cls,label]=ROLE_MARK[state]||ROLE_MARK.unknown;
  const item=element('span',null,'role');item.setAttribute('data-role',def.role);item.setAttribute('data-state',ROLE_MARK[state]?state:'unknown');
  const m=element('span',mark,'mark '+cls);m.setAttribute('aria-hidden','true');
  const name=element('span',def.label,'name');name.setAttribute('tabindex','0');
  name.setAttribute('data-hint',def.hint+' Сейчас: '+label+'.');name.setAttribute('aria-label',def.label+' — '+label+'. '+def.hint);
  item.append(m);
  if(c)item.append(personalSwitch(c,'ratings','Хорошо справляется · '+def.label,def.role));
  item.append(name);return item
}
function paramsText(v){return typeof v==='number'?String(v).replace('.',',')+' млрд':'Нет данных'}
function fmtTime(iso){const d=new Date(iso);return isNaN(d.getTime())?String(iso):d.toLocaleString('ru-RU')}
function activityLabel(iso, empty){
  const date=iso?new Date(iso):null;
  if(!date||isNaN(date.getTime()))return empty;
  const day=d=>Date.UTC(d.getFullYear(),d.getMonth(),d.getDate());
  const days=Math.max(0,(day(new Date())-day(date))/86400000);
  return days===0?'Сегодня':days===1?'Вчера':days+' дн. назад'
}
function activityStamp(iso, empty){
  const stamp=element('small',activityLabel(iso,empty),'activity-stamp');
  if(iso)stamp.title=fmtTime(iso);
  return stamp
}
function cardData(id){return evm.cards?.cards.find(c=>c.model_id===id)||null}
const SECTIONS=[['favorites','evmFavList','evmFavEmpty'],['api','evmApiList',null,'api'],['mcp','evmMcpList','evmMcpEmpty','mcp_agents'],['local','evmLocalList','evmLocalEmpty','local_llm']];
const KIND_LABEL={api:'API',mcp:'MCP / агент',local:'Локальная'};
const SECTION_LABEL={favorites:'Избранное',api:'API',mcp:'MCP / Агенты',local:'Локальные LLM'};
function mark(el,cls,on){if(!el)return;const set=new Set(String(el.className||'').split(' ').filter(Boolean));if(on)set.add(cls);else set.delete(cls);el.className=[...set].join(' ')}
function editButton(label,c,cls){const b=element('button',label,cls);b.type='button';b.setAttribute('aria-label',label.replace(/^\W+\s*/,'')+': '+c.display_name);return b}
// Every focusable control of a card instance has a stable key, so a redraw (after a move, a star or a window) gives
// the keyboard back to the same control. Instances: 'x:<section>|<id>' (the card in its column) and 'peek'.
function fk(el,inst,name){const key=inst+':'+name;el.setAttribute('data-fk',key);evm.fk[key]=el;return el}
// The full card: the same component for every model, shown in place under its compact card or in the side panel.
function modelCard(c,data,section,inst){
  const card=element('article',null,'mcard');card.setAttribute('data-connection',c.connection_id);card.setAttribute('data-model',c.model_id);card.setAttribute('aria-label','Модель '+c.display_name);
  const head=element('div',null,'mcard-head');
  const params=element('span',paramsText(c.params_billion),'params');params.setAttribute('title',c.params_billion==null?'Провайдер не сообщил число параметров':c.params_source==='catalog'?'По каталогу провайдера':'Количество параметров, указано пользователем');
  const provider=data.providers.find(p=>p.provider_id===c.provider_id);
  const source=c.is_local&&c.local_target?
    'Менеджер Нейрополис · '+c.local_target.manager_name+' / '+c.local_target.slot_id:
    provider?provider.display_name:c.provider_id;
  head.append(element('h4',c.display_name,'mcard-name'),apiDot(c.api),activityStamp(c.api.last_success_at,'Не проверена'),params,element('span',source,'mcard-side'));
  const permitted=c.enabled!==false;
  const catalogOnly=c.local_target?.bridge_mode==='READ_ONLY';
  const providerState=c.provider_id==='gigachat'?(evm.liveBusy?(evm.liveAction==='start'?'Подключение выполняется':'Отключение выполняется'):
    evm.liveFailure?(evm.liveFailure==='disconnect'?'Ошибка отключения':'Ошибка подключения'):evm.live?.real_available?'GigaChat подключён':evm.live?.mode==='ORDINARY'?providerStatus(evm.live):'Состояние неизвестно'):
    c.provider_id==='cloudru'?(apiSession.directory?.profiles[c.profile_id]?.title||'Cloud.ru'):
    c.provider_id==='colibri'?(c.local_target?.status==='READY'?'Менеджер Нейрополис · READY (OFFLINE)':
      'Менеджер Нейрополис · '+(c.local_target?.status||'недоступен')):'Подключение этого провайдера не подтверждено';
  const stateLine=element('p',catalogOnly?
    (c.local_target.catalog_state==='AVAILABLE'?'Каталог подключён. Генерация пока недоступна.':
      'Связь с каталогом недоступна. Генерация пока недоступна.')+' Статус модели — '+c.local_target.status+'.':
    'Модель: '+(permitted?'включена':'отключена')+' · Провайдер: '+providerState+' · Работоспособность: '+apiText(c.api),'mcard-note');
  const sub=element('div',null,'mcard-sub');sub.append(element('strong','Назначенные роли'),element('span','Наведите на название для описания','mcard-note'));
  const states=roleSource(c);
  const personal=!c.is_local&&apiSession.directory?.models[c.model_id];
  if(personal)sub.append(element('span','✓ Назначена   × Не назначена   – Недоступна   ? Нет данных   ☑ Моя оценка «Хорошо справляется»','rating-hint'));
  const roles=element('div',null,'roles');roles.append(...data.role_definitions.map(def=>roleItem(def,states.get(def.role),personal?c:null)));
  // The description is edited in «Настройки → Модель»; the command and a click on the box lead there directly.
  const edit=fk(editButton('✎ Изменить описание',c,'link'),inst,'edit');edit.onclick=()=>openWindow('settings',c.model_id,'model',inst+':edit');
  const label=element('div',null,'mcard-sub');label.append(element('span','Сильные стороны модели','mcard-label'),edit);
  const strengths=fk(element('div',c.description||'Описание пока не заполнено. Нажмите «Изменить описание».','strengths editable'+(c.description?'':' placeholder')),inst,'desc');
  strengths.setAttribute('tabindex','0');strengths.setAttribute('aria-label','Сильные стороны модели '+c.display_name+'. Нажмите, чтобы изменить');strengths.setAttribute('title','Нажмите, чтобы изменить описание');
  strengths.onclick=()=>openWindow('settings',c.model_id,'model',inst+':desc');
  const settings=fk(editButton('⚙ Настройки',c),inst,'settings');settings.onclick=()=>openWindow('settings',c.model_id,null,inst+':settings');
  const check=fk(editButton('▤ Проверить чат',c,'primary'),inst,'check');check.setAttribute('aria-label','Проверка API модели '+c.display_name);check.onclick=()=>openWindow('check',c.model_id,null,inst+':check');
  const enabled=permitted;
  const toggle=fk(editButton(enabled?'Отключить':'Включить',c),inst,'toggle');
  toggle.setAttribute('aria-pressed',String(enabled));toggle.onclick=()=>toggleModel(c.model_id,!enabled);
  const external=fk(editButton('↗ Внешнее окно',c),inst,'external');external.onclick=()=>openExternal(c.connection_id);
  const actions=element('div',null,'mcard-actions');
  if(c.is_local&&c.provider_id==='colibri'){
    // Local profiles and diagnostics are owned outside these cards.
    edit.disabled=true;strengths.onclick=null;strengths.removeAttribute('tabindex');
    if(!catalogOnly)actions.append(toggle);
    actions.append(external);
  }else{
    if(c.provider_id==='cloudru'){
      check.textContent='▶ Проверить модель';check.disabled=!!playReason(c);check.title=playReason(c);
      if(check.disabled)stateLine.append(element('span',' · '+check.title));
      toggle.onclick=()=>toggleApiModel(c,!enabled);
      if(c.profile_enabled===false){toggle.disabled=true;toggle.title='Включите профиль в настройках подключения.'}
    }
    actions.append(settings,check,toggle,external);
  }
  card.append(head,stateLine);
  if(personal)card.append(quickVisibility(c));
  card.append(sub,roles,label,strengths,actions);
  if(evm.drafts[c.model_id])card.append(element('p','Есть несохранённые изменения настроек.','mcard-note'));
  return card
}
function entryCard(e,section,inst){  // an entry without card data (MCP, local, or card data unavailable): nothing is invented
  const card=element('article',null,'mcard');card.setAttribute('data-connection',e.base.connection_id);
  const head=element('div',null,'mcard-head');head.append(element('h4',e.base.display_name||e.base.connection_id,'mcard-name'),element('span',KIND_LABEL[e.kind]||e.kind,'mcard-side'));
  card.append(head,element('p',e.kind==='api'?'Подробности карточки недоступны: '+(evm.cardsError||'нет данных сервера'):'Подробности появятся, когда источник этого подключения будет подключён к EVM.','mcard-note'));
  const external=fk(element('button','↗ Внешнее окно'),inst,'external');external.type='button';external.onclick=()=>openExternal(e.base.connection_id);
  const actions=element('div',null,'mcard-actions');actions.append(external);card.append(actions);
  return card
}
function fullCard(e,section,inst){return e.card&&evm.cards?modelCard(e.card,evm.cards,section,inst):entryCard(e,section,inst)}
function rolesSourceText(cards){
  if(!cards)return 'Назначения ролей не загружены.';
  const r=cards.roles_source,tk={SAVED:'настройки прежней Ultra (Tkinter)',DEFAULTS:'значения прежней Ultra по умолчанию: её файл настроек не найден',
    UNREADABLE:'файл настроек прежней Ultra не читается, поэтому её роли показаны как «?»',NOT_CONNECTED:'этот запуск не подключён к настройкам прежней Ultra, поэтому её роли показаны как «?»'}[r.state]||String(r.state);
  return 'Источник ролей: «Чат» — выбор в Чате Нейрополис; остальные — '+tk+'.'+(r.fallbacks?.length?' Сохранённая модель '+r.fallbacks.length+' роли(ей) отсутствует в реестре, Ultra использует свою модель по умолчанию.':'')
}
function summaryText(cards){
  if(!cards)return 'нет данных';
  const n=Object.fromEntries(Object.keys(API_MARK).map(k=>[k,0]));
  for(const c of cards.cards)if(apiModelVisible(c,'overview'))n[apiIndicator(c.api)||'UNKNOWN']++;
  return Object.entries(API_MARK).map(([k,[,mark]])=>mark+' '+n[k]).join(' · ')
}
// One source per entry for every column: the catalog entry plus its card data, if the server has it.
function entryOf(id){
  const cols=evm.data?.columns||{};
  const base=[...(cols.api?.connections||[]),...(cols.mcp_agents?.connections||[]),...(cols.local_llm?.connections||[])].find(c=>c?.connection_id===id);
  if(base&&id.startsWith('api:')&&!apiModelVisible(base,'overview'))return null;
  return base?{base,card:evm.cards?.cards.find(c=>c.connection_id===id)||null,kind:String(id).split(':')[0]}:null
}
function favorites(){return evm.cards?.view?.sections?.favorites||[]}
function sectionIds(section,all=false){
  if(section==='favorites')return favorites().filter(id=>entryOf(id));
  const column={api:'api',mcp:'mcp_agents',local:'local_llm'}[section];
  const natural=(evm.data?.columns?.[column]?.connections||[]).map(c=>c.connection_id);
  const saved=(evm.cards?.view?.sections?.[section]||[]).filter(id=>natural.includes(id));  // the server order, checked against the catalog
  return saved.concat(natural.filter(id=>!saved.includes(id))).filter(id=>all||section!=='api'||entryOf(id))
}
function nameOf(id){
  const e=entryOf(id);
  if(e?.card?.is_local&&e.card.local_target){
    const t=e.card.local_target;
    return e.card.display_name+' · '+t.manager_name+' / '+t.slot_id;
  }
  return e?.card?.display_name||e?.base.display_name||id
}
function rectOf(el){return el&&typeof el.getBoundingClientRect==='function'?el.getBoundingClientRect():null}
function compactCard(id,section){
  const e=entryOf(id);if(!e)return null;
  const name=nameOf(id),fav=favorites().includes(id),key=section+'|'+id,inst='x:'+key,expanded=evm.expanded.has(key);
  // Controls side by side, never one inside another: «open» (shows the full card in place), «⧉» and the star.
  const el=element('article',null,'ccard'+(expanded?' expanded':''));
  el.setAttribute('data-connection',id);el.setAttribute('data-section',section);
  const head=element('div',null,'chead');
  const grip=element('span','⠿','grip');grip.setAttribute('aria-hidden','true');grip.setAttribute('title','Потяните мышью, чтобы переставить');
  const open=fk(element('button',null,'copen'),inst,'open');open.type='button';open.setAttribute('aria-expanded',String(expanded));
  open.setAttribute('aria-label',name+' — '+(KIND_LABEL[e.kind]||e.kind)+'. Раскрыть карточку; Alt+↑/↓ — переставить');
  const title=element('div',null,'ctitle');title.append(element('span',name,'cname'));
  if(e.card)title.append(apiDot(e.card.api),activityStamp(e.card.api.last_success_at,'Не проверена'));
  if(typeof e.card?.params_billion==='number')title.append(element('span',paramsText(e.card.params_billion),'params'));
  const provider=e.card?(evm.cards.providers.find(p=>p.provider_id===e.card.provider_id)?.display_name||e.card.provider_id):(e.base.provider||'');
  const body=element('div',null,'cbody');body.append(title,element('span',[KIND_LABEL[e.kind]||e.kind,provider].filter(Boolean).join(' · '),'csub'));
  if(e.kind==='api'&&e.card){
    const roles=roleSource(e.card);
    const assigned=evm.cards.role_definitions.filter(r=>roles.get(r.role)==='assigned').map(r=>r.label);
    if(assigned.length){
      const icons=element('span','✓ '+assigned.join(' · '),'csub assigned-summary');
      icons.title='Назначенные роли · '+assigned.join(', ');body.append(icons)
    }
  }
  const quick=fk(element('button','⧉','cquick'),inst,'quick');quick.type='button';quick.setAttribute('aria-haspopup','dialog');
  quick.setAttribute('aria-expanded',String(!!pinned(id)));quick.setAttribute('aria-label',(pinned(id)?'Показать окно модели: ':'Закрепить в отдельном окне: ')+name);
  quick.setAttribute('title','Отдельное окно (то же — Ctrl + клик); Ctrl + наведение — быстрый просмотр');
  quick.onclick=ev=>{ev?.stopPropagation?.();pinModel(id,section,'quick',ev?.detail===0)};
  const external=fk(element('button','↗','cquick'),inst,'external');external.type='button';
  external.setAttribute('aria-label','Открыть внешнее окно: '+name);external.onclick=ev=>{ev?.stopPropagation?.();openExternal(id)};
  const star=fk(element('button',fav?'★':'☆','star'),inst,'star');star.type='button';star.setAttribute('aria-pressed',String(fav));
  star.setAttribute('aria-label',(fav?'Убрать из избранного: ':'Добавить в избранное: ')+name);star.disabled=!evm.cards?.view;
  star.onclick=ev=>{ev?.stopPropagation?.();toggleFavorite(id)};  // the star never opens the card
  for(const b of [quick,external,star])b.onpointerdown=ev=>{  // a press on them never starts a drag, and never ends as a click of the card
    ev?.stopPropagation?.();evm.suppressUntil=Infinity};  // (released elsewhere on the row, the browser clicks the row)
  open.append(body);head.append(grip,open,quick,external);
  if(e.kind==='api'&&e.card){
    mark(head,'with-play',true);
    head.append(playButton(e.card,playReason(e.card)))
  }
  head.append(star);
  const part=element('div',null,'cexp');part.id='evmx'+(++evm.uid);part.setAttribute('role','region');part.setAttribute('aria-label','Карточка: '+name);
  open.setAttribute('aria-controls',part.id);
  el.append(head,part);
  head.onclick=ev=>headClick(ev,id,section);  // a mouse click, or Enter / Space on «open»
  head.onpointerdown=ev=>pressStart(ev,id,section);
  head.ondragstart=ev=>ev?.preventDefault?.();  // no native drag-and-drop: the pointer handlers are the only ones
  open.onkeydown=ev=>cardKey(ev,id,section);
  el.onmouseenter=ev=>hoverCard(ev,id,section);el.onmouseleave=()=>leaveCard();
  evm.ccards[key]=el;evm.cheads[key]=head;evm.copen[key]=open;evm.cquick[key]=quick;evm.cexp[key]=part;
  fillExpanded(key);
  return el
}
function fillExpanded(key){  // the full card in place under its compact card: the cards below move down, nothing covers them
  const part=evm.cexp[key],el=evm.ccards[key];if(!part)return;
  const id=el.getAttribute('data-connection'),section=el.getAttribute('data-section'),e=entryOf(id),on=evm.expanded.has(key)&&!!e;
  for(const name of ['edit','desc','settings','check','toggle','external'])delete evm.fk['x:'+key+':'+name];
  part.replaceChildren(...(on?[fullCard(e,section,'x:'+key)]:[]));part.hidden=!on;
  mark(el,'expanded',on);evm.copen[key].setAttribute('aria-expanded',String(on))
}
function toggleExpanded(id,section){  // several cards may stay open; opening one never closes another
  const key=section+'|'+id;if(!evm.ccards[key])return;
  if(evm.expanded.has(key))evm.expanded.delete(key);else evm.expanded.add(key);
  fillExpanded(key);
  if(!evm.expanded.has(key))evm.cheads[key]?.scrollIntoView?.({block:'nearest'});  // a closed card stays in view
  if(evm.peek.id)positionPeek()
}
function headClick(ev,id,section){
  if(ev?.detail!==0&&Date.now()<evm.suppressUntil){evm.suppressUntil=0;return}  // the release that ends a drag is not a click
  if(ev?.ctrlKey){pinModel(id,section,'open',false);return}  // Ctrl + click pins the model in its own window
  toggleExpanded(id,section)
}
const PROVIDER_REASONS={
  credentials_or_scope_invalid:'проверьте ключ API и профиль PERS',consent_credentials_changed:'ключ API изменён, требуется новое согласие',
  consent_policy_changed:'условия допуска изменились, требуется новое согласие',consent_storage_unavailable:'запись согласия недоступна',
  provider_session_state_unverifiable:'запись runtime-сессии требует проверки',account_owner_live:'аккаунт используется другим процессом',
  account_owner_unresolved_legacy_active:'запись старого владельца требует проверки',provider_control_request_failed:'сетевой запрос не выполнен',
  oauth_http_rejected:'OAuth отклонён',catalog_http_rejected:'каталог отклонён',
  personal_storage_unavailable:'личное хранилище требует проверки',user_permission_required:'нужно разрешение в EVM'
};
function providerReason(reason){return PROVIDER_REASONS[reason]||reason||''}
function providerStatus(live){
  const reason=providerReason(live?.provider_reason);
  if(live?.real_available)return 'GigaChat подключён';
  if(live?.provider_state==='RESTORE_REQUIRED')return 'Разрешение сохранено. Сессия восстановится при отправке'+(reason?' · '+reason:'');
  if(live?.provider_state==='BLOCKED')return 'GigaChat недоступен · '+reason;
  return 'GigaChat отключён · история доступна'
}
const THRESHOLD_FIELDS={yellow:'evmThresholdYellow',orange:'evmThresholdOrange',red:'evmThresholdRed'};
let indicationDraftRevision=null,indicationBusy=false;
function renderIndication(){
  const settings=evm.cards?.indication, revision=evm.cards?.settings?.revision;
  const enabled=!indicationBusy&&!!settings&&Number.isSafeInteger(revision)&&evm.cards.settings.state!=='CORRUPT';
  for(const [key,id] of Object.entries(THRESHOLD_FIELDS)){
    $(id).disabled=!enabled;
    if(indicationDraftRevision===null)$(id).value=settings?.thresholds?.[key]??'';
  }
  $('evmIndicationSave').disabled=!enabled;$('evmIndicationReset').disabled=!enabled;
}
async function saveIndication(reset=false){
  if($('evmIndicationSave').disabled)return;
  const revision=evm.cards.settings.revision;
  const body={base_revision:reset?revision:indicationDraftRevision??revision};
  if(reset)body.reset=true;
  else{
    const days=Object.values(THRESHOLD_FIELDS).map(id=>Number($(id).value));
    if(days.some(day=>!Number.isSafeInteger(day))||!(0<days[0]&&days[0]<days[1]&&days[1]<days[2])){
      text('evmIndicationStatus','Введите целые дни по возрастанию: жёлтый, оранжевый, красный.');return
    }
    body.thresholds=Object.fromEntries(Object.keys(THRESHOLD_FIELDS).map((key,i)=>[key,days[i]]));
  }
  indicationBusy=true;renderIndication();
  try{
    const r=await chatPost('/ultra/model-cards/indication',body);
    if(r?.indication?.revision!==body.base_revision+1)throw Error('Сохранение не подтверждено');
    indicationDraftRevision=null;
    await loadEvm();
    evmChannel?.postMessage({kind:'model_state'});
    if(chat.started)await loadChatAccess().catch(()=>{});
    text('evmIndicationStatus',reset?'Восстановлены пороги 20, 27 и 30 дней.':'Пороги сохранены.');
  }catch(e){
    if(e.code==='settings_revision_conflict'){
      indicationDraftRevision=null;await loadEvm();
      text('evmIndicationStatus','Настройки изменились в другом окне. Показаны сохранённые значения.');
    }else text('evmIndicationStatus','Сохранение порогов не подтверждено. '+e.message);
  }finally{indicationBusy=false;renderIndication()}
}
let clientBinding=null,clientBindingKey=null,clientBusy=false;
const CLIENT_ERRORS={refresh_required:'Привязка сохранена. Обновите каталог.',identity_mismatch:'Изменилась идентичность Bridge. Подключите Клиент заново явно.',binding_corrupt:'Файл привязки повреждён. Требуется ручная диагностика.',binding_changed:'Привязка изменена другим экземпляром. Перезапустите Студию.',binding_unavailable:'Хранилище привязки недоступно.',unsafe_profile:'Нужен защищённый абсолютный локальный профиль.',unsafe_discovery:'Защита discovery не подтверждена.',discovery_unavailable:'Файлы профиля недоступны.',transport_error:'Клиент недоступен.',unauthorized:'Bridge отклонил реквизиты.',forbidden:'Bridge не разрешил чтение каталога.'};
function renderClientBinding(){
  const c=clientBinding,available=c?.available===true&&!stage5Offline;
  $('evmClientBinding').hidden=!available;
  if(!available)return;
  const b=c.binding,key=JSON.stringify(b||null);
  if(key!==clientBindingKey){
    $('evmClientProfile').value=b?.profile||'';$('evmClientId').value=b?.bridge_id||'';clientBindingKey=key;
  }
  text('evmClientState',clientBusy?'Выполняется операция…':c.state==='AVAILABLE'?'Каталог подключён'+(c.last_success_at?' · '+c.last_success_at:''):
    c.state==='DISCONNECTED'?'Отключено по вашему запросу. Профиль сохранён.':
    c.reason?(CLIENT_ERRORS[c.reason]||'Каталог недоступен ('+c.reason+')'):'Клиент не подключён');
  $('evmClientConnect').disabled=clientBusy||c.state==='ERROR';
  $('evmClientRefresh').disabled=clientBusy||!b||b.auto_connect===false||c.state==='ERROR';
  $('evmClientDisconnect').disabled=clientBusy||!b||b.auto_connect===false||c.state==='ERROR';
  $('evmClientDelete').disabled=clientBusy||!b||c.state==='ERROR';
  $('evmClientBrowse').disabled=clientBusy||c.state==='ERROR';
  $('evmClientProfile').disabled=clientBusy;$('evmClientId').disabled=clientBusy;
}
async function clientAction(action){
  if(clientBusy||!clientBinding?.available||clientBinding.state==='ERROR')return;
  const body=action==='connect'?{profile:$('evmClientProfile').value.trim(),bridge_id:$('evmClientId').value.trim()}:
    action==='disconnect'?{confirmation:'DISCONNECT COLIBRI'}:action==='delete'?{confirmation:'DELETE COLIBRI'}:{};
  if(action==='connect'&&(!body.profile||!/^[0-9a-f]{32}$/.test(body.bridge_id))){
    text('evmClientError','Укажите абсолютный путь и подтверждённый Bridge ID.');return;
  }
  if(action==='connect'&&!window.confirm('Подключить этот профиль Client в режиме только чтения каталога?'))return;
  if(action==='disconnect'&&!window.confirm('Отключить Client? Профиль сохранится, автоматическое подключение остановится.'))return;
  if(action==='delete'&&!window.confirm('Удалить настройки подключения Client? История и модели не удаляются.'))return;
  if(action!=='connect'&&!clientBinding.binding)return;
  clientBusy=true;text('evmClientError','');renderClientBinding();
  let error='';
  try{
    if(!chatEdit.token)await loadChatWriteAccess();
    const c=await api('/ui/colibri/'+action,{method:'POST',headers:{[CHAT_WRITE_HEADER]:chatEdit.token},body,timeoutMs:35000});
    if(c?.available!==true)throw Error('Не подтверждено состояние Client');
    clientBinding=c;clientBindingKey=null;
  }catch(e){error=CLIENT_ERRORS[e.code]||e.message||'Состояние не подтверждено. Обновите EVM перед повтором.'}
  finally{clientBusy=false;await loadEvm();text('evmClientError',error);renderClientBinding();evmChannel?.postMessage({kind:'model_state'});}
}
async function browseClientProfile(){
  if(clientBusy||!clientBinding?.available||clientBinding.state==='ERROR')return;
  clientBusy=true;renderClientBinding();text('evmClientError','');
  try{
    const cap=(await api('/ui/capabilities'))?.folder_picker;
    if(!cap?.available||typeof cap.token!=='string')throw Error('Обзор недоступен. Введите путь вручную.');
    const result=await api('/ui/pick-workspace-folder',{method:'POST',headers:{'X-WebAlarm-Folder-Token':cap.token},body:{},timeoutMs:125000});
    if(result.status==='SELECTED'&&typeof result.workspace_root==='string')$('evmClientProfile').value=result.workspace_root;
    else if(result.status!=='CANCELLED')throw Error('Папка не подтверждена.');
  }catch(e){text('evmClientError',e.message)}
  finally{clientBusy=false;renderClientBinding()}
}
function renderEvm(){
  const data=evm.data;if(!data)return;
  const cols=data.columns,s=data.selection.chat,cards=evm.cards;
  const live=evm.live,ready=live?.mode==='ORDINARY'&&live.execution_mode!=='PROTOCOL_TEST'&&!stage5Offline;
  text('evmLiveState',!ready?'Управление доступно только в локальном STANDARD':evm.liveBusy?
    (evm.liveAction==='start'?'Подключение выполняется':'Отключение выполняется'):evm.liveFailure?
    (evm.liveFailure==='disconnect'?'Ошибка отключения':'Ошибка подключения')+' · проверьте состояние перед повтором':live.real_available?
    'GigaChat подключён · реальные отправки разрешены':providerStatus(live));
  renderIndication();
  $('evmLiveStart').disabled=!ready||live.real_available||live.provider_state==='RESTORE_REQUIRED'||evm.liveBusy;
  $('evmLiveStop').disabled=!ready||!(live.real_available||['RESTORE_REQUIRED','BLOCKED'].includes(live.provider_state))||evm.liveBusy;
  $('evmApiState').replaceChildren(evmTag(cols.api.state));
  $('evmMcpState').replaceChildren(evmTag(cols.mcp_agents.state));
  renderClientBinding();
  const local=cols.local_llm;
  const catalogOnly=local.mode==='READ_ONLY', catalogAvailable=local.state==='AVAILABLE';
  $('evmLocalState').replaceChildren(evmTag(catalogOnly?
    (catalogAvailable?'READ_ONLY':'READ_ONLY_UNAVAILABLE'):local.state));
  const diagnostics={unsafe_profile:'Нужен абсолютный локальный профиль Клиента.',
    unsafe_discovery:'Не подтверждена защита файлов профиля.',
    discovery_unavailable:'Файлы профиля недоступны.',
    identity_mismatch:'Не совпадает идентификатор Bridge или его запуска.',
    unsafe_origin:'Адрес Bridge не является допустимым loopback.',
    unauthorized:'Bridge отклонил реквизиты.',forbidden:'Bridge не предоставил доступ к каталогу.',
    protocol_error:'Получен некорректный ответ Bridge.'};
  notice('evmLocalCatalogStatus',!catalogOnly?'':catalogAvailable?
    'Каталог подключён. Генерация пока недоступна':
    'Каталог недоступен. '+(diagnostics[local.reason]||'Проверьте подключение Клиента.'));
  text('evmLocalEmpty',catalogOnly?
    (catalogAvailable?'Каталог пока не содержит моделей.':'Сохранённых моделей для этого подключения пока нет.'):
    'Локальных моделей пока нет: их источник не подключён. Здесь ничего не запускается.');
  text('evmSelection',evmSelectionText(s));text('evmSummary',summaryText(cards));text('evmRolesSource',rolesSourceText(cards));
  if(cols.api.state!=='AVAILABLE')notice('evmError','Общий реестр моделей недоступен: '+(cols.api.reason||cols.api.state));
  const focusKey=document.activeElement?.getAttribute?.('data-fk')||null;  // the keyboard comes back to the same control
  evm.ccards={};evm.cheads={};evm.copen={};evm.cquick={};evm.cexp={};evm.fk={};
  for(const [section,list,empty] of SECTIONS){
    const ids=sectionIds(section);
    if(section==='api')renderProviders(ids);
    else $(list).replaceChildren(...ids.map(id=>compactCard(id,section)).filter(Boolean));
    if(empty)$(empty).hidden=ids.length>0;
  }
  for(const key of [...evm.expanded])if(!apiSession.waiting&&!evm.ccards[key])evm.expanded.delete(key);
  if(evm.drag)mark(evm.ccards[evm.drag.section+'|'+evm.drag.id],'dragging',true);
  text('evmFavState',String(sectionIds('favorites').length));
  const count=sectionIds('api').length+(cols.local_llm?.connections?.length||0);
  text('evmState',count?'Моделей в реестре: '+count:'Реестр пуст');
  if(!apiSession.waiting&&evm.peek.id){if(entryOf(evm.peek.id)&&evm.ccards[evm.peek.section+'|'+evm.peek.id])fillPeek();else closePeek()}
  for(const id of evm.pinOrder)fillPin(id);  // the same windows, same places: only their content is new
  if(EXTERNAL_MODEL)renderExternalCard();
  restoreFocus(focusKey)
}
function renderExternalCard(){
  const e=entryOf(EXTERNAL_MODEL),box=$('evmExternalCard');
  $('evmExternal').hidden=false;
  text('evmExternalTitle',e?nameOf(EXTERNAL_MODEL):'Карточка недоступна');
  text('evmExternalMove',EXTERNAL_TOP?'PiP-окно переносится за системный заголовок, если это разрешает браузер и Windows.':
    'Перенос на другой монитор: перетаскивайте окно за системный заголовок браузера, а не за карточку. В Windows также работает Win + Shift + ←/→.');
  box.replaceChildren(...(e?[fullCard(e,homeSection(EXTERNAL_MODEL),'external:'+EXTERNAL_MODEL)]:[element('p','Подключение отсутствует в реестре.','muted')]));
  box.hidden=!!externalPip;
  text('evmTopmost',EXTERNAL_TOP||externalPip?'Поверх всех окон: ВКЛ — выключить':'Поверх всех окон: ВЫКЛ — включить');
  $('evmTopmost').disabled=!EXTERNAL_TOP&&!(typeof documentPictureInPicture!=='undefined'&&documentPictureInPicture.requestWindow);
}
async function toggleTopmost(){
  if(!EXTERNAL_MODEL)return;
  if(EXTERNAL_TOP){window.parent.close();return}
  if(externalPip){externalPip.close();externalPip=null;renderExternalCard();return}
  if(typeof documentPictureInPicture==='undefined'||!documentPictureInPicture.requestWindow){
    notice('evmError','Этот Chromium не поддерживает окно поверх всех окон. Обычное внешнее окно остаётся доступным.');return
  }
  try{
    const pip=await documentPictureInPicture.requestWindow({width:540,height:700});
    const frame=pip.document.createElement('iframe');frame.className='evm-top-frame';
    frame.setAttribute('title','EVM: '+nameOf(EXTERNAL_MODEL));
    frame.src=String(location.pathname||'/')+'?evm_window='+encodeURIComponent(EXTERNAL_MODEL)+'&evm_top=1#evm';
    pip.document.body.style.cssText='margin:0;width:100vw;height:100vh;overflow:hidden;background:#16212d';
    pip.document.body.append(frame);
    externalPip=pip;pip.addEventListener('pagehide',()=>{externalPip=null;renderExternalCard()},{once:true});
    renderExternalCard();
  }catch(e){notice('evmError','Режим поверх всех окон недоступен: '+(e?.name||'ошибка браузера'))}
}
function openExternal(id){
  const e=entryOf(id);if(!e||stage5Offline)return;
  const url=String(location.pathname||'/')+'?evm_window='+encodeURIComponent(id)+'#evm';
  const child=window.open(url,'wua_evm_'+id.replace(/[^a-zA-Z0-9_]/g,'_'),'popup=yes,width=540,height=740,resizable=yes,scrollbars=yes');
  if(!child){notice('evmError','Браузер заблокировал внешнее окно. Разрешите всплывающие окна для Студии Нейрополис и повторите действие.');return}
  child.focus?.();
}
async function toggleModel(id,enabled){
  if(!evm.cards||evm.saving)return;
  const revision=evm.cards.settings.revision;evm.saving=true;
  try{
    const r=await chatPost('/ultra/model-cards/'+encodeURIComponent(id)+'/enabled',{base_revision:revision,enabled});
    if(r?.card?.model_id!==id||r.card.enabled!==enabled)throw Error('Сервер не подтвердил состояние');
    evmChannel?.postMessage({kind:'model_state'});
    await loadEvm();
    if(chat.started){await loadChatAccess();renderTurnComposer()}
    evmSay((enabled?'Включена: ':'Отключена: ')+nameOf(id));
  }catch(e){await loadEvm();notice('evmError','Состояние модели не изменено или не подтверждено: '+(e.message||e))}
  finally{evm.saving=false}
}
function restoreFocus(key){
  if(!key)return null;
  const cut=key.lastIndexOf(':'),inst=key.slice(0,cut),name=key.slice(cut+1),other={up:'down',down:'up'}[name];
  // at an end of the list the other move command takes the keyboard; else the card's own «open» (or the window itself)
  const el=[key,other&&inst+':'+other,inst+':open'].map(k=>k&&evm.fk[k]).find(b=>b&&!b.disabled)||
    (inst==='peek'&&evm.peek.id?$('evmPeek'):inst.startsWith('pin:')?pinned(inst.slice(4))?.el:null);
  el?.focus?.();
  return el||null
}
// Temporary preview (#evmPeek). Plain hover shows nothing. Ctrl + hover shows the full card beside its column and
// switches at once from card to card; releasing Ctrl, «×» or Escape closes it. It is always above the pinned windows.
// A press inside it turns it into a pinned window where it stands; a press on its title pins it and moves it at once.
const PEEK_CLOSE_MS=180,PEEK_W=560,PEEK_MIN=320;
const COLUMNS={favorites:'evmFavCol',api:'evmApiCol',mcp:'evmMcpCol',local:'evmLocalCol'};
function peekIs(id,section){return evm.peek.id===id&&evm.peek.section===section}
function hoverCard(ev,id,section){
  evm.hover={id,section};clearTimeout(evm.peekTimer);
  if(typeof ev?.ctrlKey==='boolean')evm.ctrl=ev.ctrlKey;
  ctrlPeek()
}
function leaveCard(){evm.hover=null;evm.hinted=null;peekLeave()}
function ctrlPeek(){
  const h=evm.hover;
  if(!evm.ctrl||!h||evm.view!=='evm'||evm.press||evm.drag||evm.winDrag||evm.window||evm.promote)return;
  if(pinned(h.id)){  // no second copy of a pinned model: its window is shown instead, once per hover
    if(evm.peek.id)closePeek();
    if(evm.hinted!==h.id){evm.hinted=h.id;activatePin(h.id,{flash:true})}
    return
  }
  if(peekIs(h.id,h.section))return;
  openPeek(h.id,h.section)  // already open: only the content changes, the panel does not blink
}
function peekLeave(){
  clearTimeout(evm.peekTimer);
  if(evm.peek.id&&!evm.promote)evm.peekTimer=setTimeout(()=>{if(!evm.promote&&!evm.hover)closePeek()},PEEK_CLOSE_MS)
}
function cardKey(ev,id,section){
  if(ev.altKey&&(ev.key==='ArrowUp'||ev.key==='ArrowDown')){ev.preventDefault?.();moveCard(section,id,ev.key==='ArrowUp'?-1:1)}
}
function openPeek(id,section){
  if(!entryOf(id)||evm.drag)return;
  clearTimeout(evm.peekTimer);
  evm.peek={id,section};
  const box=$('evmPeek');box.hidden=false;  // visible first: the position needs the real height
  fillPeek();
  box.className='evm-peek open'
}
function fillPeek(){
  const {id,section}=evm.peek,e=entryOf(id),box=$('evmPeek');
  for(const k of Object.keys(evm.fk))if(k.startsWith('peek:'))delete evm.fk[k];
  const bar=element('div',null,'peek-bar'),close=fk(element('button','×','peek-close'),'peek','close');
  close.type='button';close.setAttribute('aria-label','Закрыть быстрый просмотр');close.onclick=()=>closePeek({focus:true});
  close.onpointerdown=ev=>ev?.stopPropagation?.();  // «×» closes, it never pins
  bar.onpointerdown=ev=>previewBarPress(ev);
  bar.append(element('span','Быстрый просмотр · '+SECTION_LABEL[section],'peek-title'),element('span','Нажмите на окно — закрепить','peek-hint'),close);
  box.replaceChildren(bar,fullCard(e,section,'peek'));
  box.setAttribute('aria-label','Быстрый просмотр: '+nameOf(id)+' · '+SECTION_LABEL[section]);
  positionPeek()
}
function closePeek(opts={}){
  clearTimeout(evm.peekTimer);
  const {id,section}=evm.peek;if(!id)return;
  const box=$('evmPeek'),active=document.activeElement;
  const inside=active===box||String(active?.getAttribute?.('data-fk')||'').startsWith('peek:');
  evm.peek={id:null,section:null};
  for(const k of Object.keys(evm.fk))if(k.startsWith('peek:'))delete evm.fk[k];
  box.hidden=true;box.className='evm-peek';box.replaceChildren();
  if(opts.focus&&inside)evm.copen[section+'|'+id]?.focus()
}
function topLimit(){  // never under the sticky page header
  const head=rectOf(typeof document.querySelector==='function'?document.querySelector('header.top'):null);
  return Math.max(12,Math.round((head?head.bottom:0)+8))
}
function sidePlace(r,section,want,heightAt){  // beside the column of a card, never over it; a sheet above or below on a narrow screen
  const col=rectOf($(COLUMNS[section]))||r,vw=window.innerWidth,vh=window.innerHeight,M=12,G=10,minTop=topLimit();
  const room={right:vw-col.right-G-M,left:col.left-G-M};
  const sides=section==='favorites'||section==='api'?['right','left']:['left','right'];  // left columns open to the right
  let side=sides.find(s=>room[s]>=want),width=want;
  if(!side){const best=room.right>=room.left?'right':'left';if(room[best]>=PEEK_MIN){side=best;width=Math.floor(room[best])}}
  if(side){
    const maxH=Math.max(160,vh-minTop-M),h=heightAt(width,maxH);
    return {side,width,maxH,left:side==='right'?col.right+G:col.left-G-width,top:Math.max(minTop,Math.min(r.top,vh-h-M))}
  }
  const below=vh-M-(r.bottom+G),above=r.top-G-minTop;side=below>=above?'below':'above';  // the card itself stays visible
  width=vw-2*M;const maxH=Math.max(160,Math.round(side==='below'?below:above)),h=Math.min(heightAt(width,maxH),maxH);
  return {side,width,maxH,left:M,top:side==='below'?Math.max(minTop,Math.min(r.bottom+G,vh-M-h)):Math.max(minTop,r.top-G-h)}
}
function positionPeek(){
  const box=$('evmPeek'),r=rectOf(evm.cheads[evm.peek.section+'|'+evm.peek.id]);
  if(!r||typeof window==='undefined'||!window.innerWidth)return;
  const s=sidePlace(r,evm.peek.section,Math.min(PEEK_W,window.innerWidth-24),(w,maxH)=>{box.style.width=w+'px';box.style.maxHeight=maxH+'px';return box.offsetHeight||0});
  box.style.width=s.width+'px';box.style.maxHeight=s.maxH+'px';
  box.setAttribute('data-place',s.side);box.style.left=Math.round(s.left)+'px';box.style.top=Math.round(s.top)+'px'
}
function peekAt(){const b=$('evmPeek');return {x:Math.round(parseFloat(b.style.left)||0),y:Math.round(parseFloat(b.style.top)||0)}}
function previewPress(ev){  // the preview becomes a pinned window where it stands, after this press (its click still works)
  if(!evm.peek.id||evm.promote||ev?.button>0)return;
  evm.promote={id:evm.peek.id,section:evm.peek.section,pointerId:ev?.pointerId}
}
function previewBarPress(ev){  // a press on its title: pinned at once and moved by the same pointer
  ev?.stopPropagation?.();
  if(!evm.peek.id||ev?.button>0)return;
  const {id,section}=evm.peek,at=peekAt();
  closePeek();evm.promote=null;
  if(openPin(id,{section,from:section+'|'+id,save:true,...at}))pinPress(ev,id)
}
function previewRelease(ev){
  const q=evm.promote;if(!q||(ev&&q.pointerId!=null&&ev.pointerId!==q.pointerId))return;
  setTimeout(promotePreview,0)  // after the click of a button pressed inside the preview
}
function promotePreview(){
  const q=evm.promote;evm.promote=null;
  if(!q||!peekIs(q.id,q.section))return;
  const at=peekAt(),back=evm.returnTo,active=document.activeElement?.getAttribute?.('data-fk');
  closePeek();
  if(!openPin(q.id,{section:q.section,from:q.section+'|'+q.id,save:true,...at}))return;
  if(back?.key?.startsWith('peek:'))back.key='pin:'+q.id+back.key.slice(4);  // a window it opened returns to the pinned copy
  if(active?.startsWith('peek:'))restoreFocus('pin:'+q.id+active.slice(4))
}
// Pinned windows (CLAUDE-WUA-EVM-PINNED-MULTIWINDOW-001): any number of independent windows, one per entry (its stable
// connection_id), in their own layer under the preview and over the board. Each is dragged by its title, raised by a
// press and closed only by its own «×» — never by Ctrl, Escape, a click outside, another model, a drag or another view.
// The page keeps each window where the user put it; the server keeps the layout per window (/ultra/model-cards/layout).
const PIN_W=460,PIN_STEP=28,PIN_MOVE_PX=3;
function homeSection(id){const kind=String(id).split(':')[0];return COLUMNS[kind]&&kind!=='favorites'?kind:'api'}
function pinned(id){const p=evm.pins[id];return p&&!p.missing?p:null}
function pinModel(id,section,from,focus){  // Ctrl + click and «⧉»: pin the model, or bring its existing window forward
  if(evm.drag||evm.winDrag)return;
  if(evm.pins[id]){activatePin(id,{flash:true,focus});return}
  const at=evm.peek.id===id?peekAt():null;
  if(evm.peek.id===id)closePeek();
  openPin(id,{section,from:section+'|'+id,focus,save:true,...(at||{})})
}
function openPin(id,opts={}){
  if(!entryOf(id))return null;
  if(evm.pins[id]){activatePin(id,{flash:true,focus:opts.focus});return evm.pins[id]}
  const el=element('div',null,'evm-pin');el.setAttribute('role','dialog');el.setAttribute('aria-modal','false');el.setAttribute('tabindex','-1');
  el.setAttribute('data-connection',id);
  const bar=element('div',null,'pin-bar');bar.setAttribute('tabindex','0');
  const title=element('span','','pin-title'),close=element('button','×','pin-close');close.type='button';
  bar.append(title,close);
  const body=element('div',null,'pin-body');
  el.append(bar,body);
  const p={id,el,bar,title,close,body,x:0,y:0,missing:false,from:opts.from||null};
  evm.pins[id]=p;evm.pinOrder.push(id);
  bar.onpointerdown=ev=>pinPress(ev,id);bar.onkeydown=ev=>pinKey(ev,id);
  close.onpointerdown=ev=>ev?.stopPropagation?.();  // «×» never moves the window
  close.onclick=ev=>{ev?.stopPropagation?.();closePin(id,{focus:true})};
  el.onpointerdown=()=>activatePin(id);  // a press anywhere raises it over the other windows
  $('evmPins').append(el);
  fillPin(id);
  const at=opts.x!=null?{x:opts.x,y:opts.y}:pinPlace(id,opts.section||homeSection(id));
  p.x=Math.round(at.x);p.y=Math.round(at.y);placePin(p);
  activatePin(id,{focus:opts.focus});
  if(opts.save)saveWindow(id);
  syncQuick();
  return p
}
function fillPin(id){  // the window keeps its element and its place; only the content follows the board
  const p=evm.pins[id];if(!p)return;
  const e=entryOf(id);p.missing=!e;p.el.hidden=!e;
  for(const k of Object.keys(evm.fk))if(k.startsWith('pin:'+id+':'))delete evm.fk[k];
  if(!e){p.body.replaceChildren();return}  // an entry that left the catalog: no broken window, it comes back with it
  const name=nameOf(id);
  p.title.textContent=name+' · '+(KIND_LABEL[e.kind]||e.kind);
  p.el.setAttribute('aria-label','Окно модели: '+name);
  p.bar.setAttribute('aria-label','Окно «'+name+'»: перетащите за заголовок или двигайте стрелками');
  fk(p.close,'pin:'+id,'close');p.close.setAttribute('aria-label','Закрыть окно: '+name);
  const scrolled=p.body.scrollTop||0;  // reading the content where the user left it
  p.body.replaceChildren(fullCard(e,homeSection(id),'pin:'+id));
  if(scrolled)p.body.scrollTop=scrolled
}
function pinPlace(id,section){  // beside the column of its card, like the preview; shifted when another window stands there
  const r=rectOf(evm.cheads[section+'|'+id]);
  let at={x:24,y:topLimit()+16};
  if(r&&typeof window!=='undefined'&&window.innerWidth){const s=sidePlace(r,section,Math.min(PIN_W,window.innerWidth-24),()=>0);at={x:s.left,y:s.top}}
  for(let i=0;i<24&&Object.values(evm.pins).some(q=>q.id!==id&&Math.abs(q.x-at.x)<8&&Math.abs(q.y-at.y)<8);i++)at={x:at.x+PIN_STEP,y:at.y+PIN_STEP};
  return at
}
function placePin(p){  // shown inside the window: the title and «×» always reachable; the kept position is not changed
  let left=p.x,top=p.y;
  if(typeof window!=='undefined'&&window.innerWidth){
    const vw=window.innerWidth,vh=window.innerHeight,w=Math.min(PIN_W,vw-24),minTop=topLimit();
    left=Math.min(Math.max(p.x,0),Math.max(0,vw-w));top=Math.min(Math.max(p.y,minTop),Math.max(minTop,vh-48));
    p.el.style.width=w+'px';p.el.style.maxHeight=Math.max(120,vh-top-12)+'px'
  }
  p.el.style.left=Math.round(left)+'px';p.el.style.top=Math.round(top)+'px';
  return {left,top}
}
function activatePin(id,opts={}){
  const p=evm.pins[id];if(!p)return;
  evm.pinOrder=evm.pinOrder.filter(x=>x!==id).concat(id);
  evm.pinOrder.forEach((x,i)=>{const q=evm.pins[x];q.el.style.zIndex=String(i+1);mark(q.el,'active',x===id)});
  if(opts.flash){mark(p.el,'flash',true);clearTimeout(p.flashTimer);p.flashTimer=setTimeout(()=>mark(p.el,'flash',false),700)}
  if(opts.focus)p.el.focus()
}
function closePin(id,opts={}){
  const p=evm.pins[id];if(!p)return;
  const active=document.activeElement,inside=active===p.el||String(active?.getAttribute?.('data-fk')||'').startsWith('pin:'+id+':');
  if(evm.winDrag?.id===id)evm.winDrag=null;
  p.el.remove?.();delete evm.pins[id];evm.pinOrder=evm.pinOrder.filter(x=>x!==id);
  for(const k of Object.keys(evm.fk))if(k.startsWith('pin:'+id+':'))delete evm.fk[k];
  if(evm.hinted===id)evm.hinted=null;
  saveWindow(id,true);syncQuick();
  if(opts.focus&&inside){const home=homeSection(id)+'|'+id;(evm.cquick[p.from]||evm.cquick[home]||evm.copen[home])?.focus()}
}
function syncQuick(){  // «⧉» tells whether the model has its window
  for(const [key,q] of Object.entries(evm.cquick)){
    const id=key.slice(key.indexOf('|')+1),on=!!pinned(id);
    q.setAttribute('aria-expanded',String(on));q.setAttribute('aria-label',(on?'Показать окно модели: ':'Закрепить в отдельном окне: ')+nameOf(id))
  }
}
function pinPress(ev,id){  // the title moves the window; the card buttons inside it never do
  if(ev?.button>0)return;
  const p=evm.pins[id];if(!p)return;
  activatePin(id);
  const at=placePin(p);
  evm.winDrag={id,pointerId:ev?.pointerId,dx:(ev?.clientX||0)-at.left,dy:(ev?.clientY||0)-at.top,x0:p.x,y0:p.y,sx:ev?.clientX||0,sy:ev?.clientY||0,moved:false};
  try{p.bar.setPointerCapture?.(ev.pointerId)}catch(_){}
  ev?.preventDefault?.()  // no text selection while the window moves
}
function pinMove(ev){
  const d=evm.winDrag;if(!d||ev?.pointerId!==d.pointerId)return;
  if(!d.moved&&Math.hypot(ev.clientX-d.sx,ev.clientY-d.sy)<PIN_MOVE_PX)return;  // a click on the title only raises it
  const p=evm.pins[d.id];if(!p)return;
  d.moved=true;mark(p.el,'moving',true);ev.preventDefault?.();
  p.x=Math.round(ev.clientX-d.dx);p.y=Math.round(ev.clientY-d.dy);
  const at=placePin(p);p.x=Math.round(at.left);p.y=Math.round(at.top)  // it stays exactly where it is seen
}
function pinEnd(ev){
  const d=evm.winDrag;if(!d||(ev&&ev.pointerId!==d.pointerId))return;
  evm.winDrag=null;const p=evm.pins[d.id];if(!p)return;
  mark(p.el,'moving',false);
  if(d.moved)saveWindow(d.id)  // saved once, on release, never on every pixel
}
function pinCancel(ev){  // Escape, a lost pointer or window: the window goes back where the move began
  const d=evm.winDrag;if(!d||(ev&&ev.pointerId!=null&&ev.pointerId!==d.pointerId))return;
  evm.winDrag=null;const p=evm.pins[d.id];if(!p)return;
  mark(p.el,'moving',false);p.x=d.x0;p.y=d.y0;placePin(p)
}
function pinKey(ev,id){  // arrows move the focused title (Shift: farther); saved shortly after the last step
  const step=ev.shiftKey?64:16,d={ArrowLeft:[-step,0],ArrowRight:[step,0],ArrowUp:[0,-step],ArrowDown:[0,step]}[ev.key];
  const p=evm.pins[id];if(!d||!p)return;
  ev.preventDefault?.();
  p.x+=d[0];p.y+=d[1];
  const at=placePin(p);p.x=Math.round(at.left);p.y=Math.round(at.top);
  clearTimeout(p.saveTimer);p.saveTimer=setTimeout(()=>saveWindow(id),400)
}
function saveWindow(id,closed){  // one window per request, queued in order; the server merges pages window by window
  const p=evm.pins[id];
  if(!evm.cards?.view||(!closed&&(!p||p.missing)))return evm.layoutQueue;
  const place=closed?null:{x:Math.round(p.x),y:Math.round(p.y)};
  evm.layoutQueue=evm.layoutQueue.then(async()=>{
    try{
      const r=await api('/ultra/model-cards/layout',{method:'POST',body:{connection_id:id,window:place}});
      if(r?.view?.layout&&evm.cards?.view)evm.cards.view={...evm.cards.view,layout:r.view.layout}
    }catch(e){notice('evmError','Расположение окна не сохранено: '+e.message+'. Окно осталось на месте, но после перезагрузки страницы может вернуться на прежнее.')}
  });
  return evm.layoutQueue
}
function restorePins(){  // once per page load: the saved windows come back where they were left, in their stacking order
  const layout=evm.cards?.view?.layout;
  if(evm.layoutLoaded||!layout)return;
  evm.layoutLoaded=true;
  if(layout.state==='CORRUPT')notice('evmError','Сохранённое расположение окон повреждено и не используется. Следующее закрепление начнёт его заново; файл сохранён для разбора.');
  for(const w of layout.windows||[])if(entryOf(w.connection_id)&&!evm.pins[w.connection_id])openPin(w.connection_id,{x:w.x,y:w.y})
}
function placeAllPins(){for(const p of Object.values(evm.pins))placePin(p)}
// Keyboard Alt+arrows remains available for ordering; visible cards use drag and drop.
function moveCard(section,id,delta){
  const ids=sectionIds(section).filter(v=>section!=='api'||branchOf(v)===branchOf(id)),i=ids.indexOf(id),j=i+delta;
  if(i<0||j<0||j>=ids.length)return;
  [ids[i],ids[j]]=[ids[j],ids[i]];
  saveOrder(section,ids)
}
// Order by mouse. A press on a compact card becomes a drag only after the pointer moves DRAG_PX (a tremor of the hand
// is still a click); the release after a drag never opens the card. A card moves inside its own column or is dropped
// into «Избранное» as a reference (its own column keeps it). Escape, a lost pointer or a release elsewhere cancel.
const DRAG_PX=6,DRAG_TOUCH_PX=10,EDGE_PX=48,LISTS={favorites:'evmFavList',api:'evmApiList',mcp:'evmMcpList',local:'evmLocalList'};
function pressStart(ev,id,section){
  evm.suppressUntil=0;
  if(ev?.button!==0||!evm.cards?.view||evm.window||evm.viewSaving)return;  // the main button only; nothing to order without the board
  evm.press={id,section,x:ev.clientX,y:ev.clientY,pointerId:ev.pointerId,type:ev.pointerType||'mouse',cancelled:false}
}
function pressMove(ev){
  const p=evm.press;if(!p||ev?.pointerId!==p.pointerId)return;
  if(!evm.drag){
    if(typeof ev.buttons==='number'&&!(ev.buttons&1)){evm.press=null;return}  // released where this page could not see it
    if(p.cancelled)return;
    if(Math.hypot(ev.clientX-p.x,ev.clientY-p.y)<(p.type==='mouse'?DRAG_PX:DRAG_TOUCH_PX))return;
    startDrag()
  }
  ev.preventDefault?.();
  dragTo(ev.clientX,ev.clientY)
}
function startDrag(){
  const p=evm.press,key=p.section+'|'+p.id,head=evm.cheads[key],r=rectOf(head);
  clearTimeout(evm.peekTimer);
  if(evm.peek.id)closePeek();  // it stays closed until the drop (ctrlPeek and pinModel wait for the drag)
  const hint=element('span','','ghint');
  evm.drag={id:p.id,section:p.section,target:null,index:null,x:p.x,y:p.y,hint};
  try{head?.setPointerCapture?.(p.pointerId)}catch(_){}  // the drag keeps its pointer even outside the window
  try{window.getSelection?.()?.removeAllRanges?.()}catch(_){}
  mark(evm.ccards[key],'dragging',true);mark($('evmView'),'dragging',true);
  const g=$('evmGhost');g.replaceChildren(element('span',nameOf(p.id),'gname'),hint);
  if(r&&r.width)g.style.width=Math.min(260,Math.round(r.width))+'px';
  g.hidden=false
}
function dragTo(x,y){
  const d=evm.drag;if(!d)return;
  d.x=x;d.y=y;
  // the label follows the pointer at its lower right (or the other side near an edge): it never hides the place pointed at
  const g=$('evmGhost'),gw=g.offsetWidth||0,gh=g.offsetHeight||0,vw=window.innerWidth||0,vh=window.innerHeight||0;
  let gx=x+14,gy=y+16;
  if(vw&&gx+gw>vw-4)gx=Math.max(4,x-14-gw);
  if(vh&&gy+gh>vh-4)gy=Math.max(4,y-16-gh);
  g.style.left=Math.round(gx)+'px';g.style.top=Math.round(gy)+'px';
  const t=dropTarget(x,y);d.target=t?t.section:null;d.index=t?t.index:null;
  showDrop(t);
  autoScroll()
}
function dropTarget(x,y){  // the column under the pointer, if this card may go there, and the place between its cards
  const d=evm.drag;
  for(const section of d.section==='favorites'?['favorites']:[d.section,'favorites']){
    const c=rectOf($(COLUMNS[section]));
    if(!c||x<c.left||x>c.right||y<c.top||y>c.bottom)continue;
    const ids=sectionIds(section).filter(i=>i!==d.id&&(section!=='api'||branchOf(i)===branchOf(d.id)));
    let index=ids.length;
    for(let i=0;i<ids.length;i++){const r=rectOf(evm.ccards[section+'|'+ids[i]]);if(r&&y<r.top+r.height/2){index=i;break}}
    return {section,index,ids}
  }
  return null
}
function showDrop(t){
  const d=evm.drag,line=$('evmDropLine');
  for(const [section,id] of Object.entries(COLUMNS))mark($(id),'drop-target',!!t&&t.section===section);
  mark($('evmView'),'drop-none',!t);
  const adding=!!t&&t.section==='favorites'&&d.section!=='favorites';
  d.hint.textContent=!t?'Сюда нельзя':adding?(favorites().includes(d.id)?'★ Уже в избранном — новое место':'★ Добавить в избранное'):'Переставить сюда';
  if(!t){line.hidden=true;return}
  const list=rectOf($(LISTS[t.section])),rects=t.ids.map(i=>rectOf(evm.ccards[t.section+'|'+i]));
  const y=!t.ids.length?(list?list.top:0):t.index<t.ids.length?(rects[t.index]?.top??0)-5:(rects[t.ids.length-1]?.bottom??0)+2;
  line.hidden=false;line.style.top=Math.round(y)+'px';
  if(list){line.style.left=Math.round(list.left)+'px';line.style.width=Math.round(list.width)+'px'}
}
function autoScroll(){  // near the top or bottom edge the board (or the page on a narrow screen) scrolls by itself
  if(evm.scrollFrame||typeof requestAnimationFrame!=='function')return;
  evm.scrollFrame=requestAnimationFrame(()=>{
    evm.scrollFrame=0;const d=evm.drag;if(!d)return;
    const sc=$('evmView'),own=sc.scrollHeight>sc.clientHeight+1;
    const head=rectOf(typeof document.querySelector==='function'?document.querySelector('header.top'):null);
    const box=own?rectOf(sc):{top:head?head.bottom:0,bottom:window.innerHeight};if(!box)return;
    const v=d.y<box.top+EDGE_PX?-Math.ceil((box.top+EDGE_PX-d.y)/4):d.y>box.bottom-EDGE_PX?Math.ceil((d.y-box.bottom+EDGE_PX)/4):0;
    if(!v)return;
    const before=own?sc.scrollTop:window.scrollY;
    if(own)sc.scrollTop+=Math.max(-24,Math.min(24,v));else window.scrollBy(0,Math.max(-24,Math.min(24,v)));
    if((own?sc.scrollTop:window.scrollY)!==before)dragTo(d.x,d.y)  // the cards moved under the pointer: find the place again
  })
}
function pressEnd(ev){
  const p=evm.press;if(!p||(ev&&ev.pointerId!==p.pointerId))return;
  if(evm.drag&&typeof ev?.clientX==='number')dragTo(ev.clientX,ev.clientY);  // the place where the button was released
  evm.press=null;
  if(!evm.drag){if(p.cancelled)evm.suppressUntil=Date.now()+400;return}
  const d=evm.drag;endDrag();evm.suppressUntil=Date.now()+400;  // the click that follows this release is not a click
  if(d.target)dropAt(d)
}
function pressCancel(ev){
  const p=evm.press;if(!p||(ev&&ev.pointerId!==p.pointerId))return;
  evm.press=null;
  if(evm.drag){endDrag();evm.suppressUntil=Date.now()+400}
}
function cancelDrag(){  // Escape or a lost window: the card goes back, nothing is saved
  if(!evm.drag)return;
  endDrag();evm.suppressUntil=Date.now()+400;
  if(evm.press)evm.press.cancelled=true  // the button is still down: no new drag and no click until it is released
}
function endDrag(){
  evm.drag=null;
  if(evm.scrollFrame&&typeof cancelAnimationFrame==='function')cancelAnimationFrame(evm.scrollFrame);
  evm.scrollFrame=0;
  for(const el of Object.values(evm.ccards))mark(el,'dragging',false);
  for(const id of Object.values(COLUMNS))mark($(id),'drop-target',false);
  mark($('evmView'),'dragging',false);mark($('evmView'),'drop-none',false);
  $('evmGhost').hidden=true;$('evmGhost').replaceChildren();$('evmDropLine').hidden=true;
  if(evm.peek.id)positionPeek()
}
function dropAt(d){
  const before=sectionIds(d.target).filter(i=>d.target!=='api'||branchOf(i)===branchOf(d.id)),order=before.filter(i=>i!==d.id),adding=d.target==='favorites'&&d.section!=='favorites';
  order.splice(Math.min(d.index,order.length),0,d.id);
  if(order.join(' ')===before.join(' ')){if(adding)evmSay('Уже в избранном: '+nameOf(d.id));return}  // the same place: nothing to save
  if(d.target==='favorites'){
    let next=0;
    const merged=favorites().map(id=>entryOf(id)?order[next++]:id).concat(order.slice(next));
    order.splice(0,order.length,...merged)
  }
  saveOrder(d.target,order,adding?(before.includes(d.id)?'Уже было в избранном — место изменено: ':'Добавлено в избранное: ')+nameOf(d.id):null)
}
// EVM messages are toasts over the bottom of the window (.evm-toasts), outside the flow: showing one never moves the
// board under the pointer. A success message goes away by itself; an error stays until the next action.
const EVM_SAY_MS=6000;
function evmSay(message){clearTimeout(evm.noticeTimer);notice('evmNotice',message);if(message)evm.noticeTimer=setTimeout(()=>notice('evmNotice',''),EVM_SAY_MS)}
function toggleFavorite(id){
  const on=favorites().includes(id);
  saveOrder('favorites',on?favorites().filter(x=>x!==id):favorites().concat(id),(on?'Убрано из избранного: ':'Добавлено в избранное: ')+nameOf(id))
}
async function saveOrder(section,order,done){
  if(!evm.cards?.view||evm.viewSaving)return;
  evm.viewSaving=true;notice('evmError','');notice('evmNotice','');
  if(section==='api'){
    let i=0;
    const moved=new Set(order);
    order=sectionIds(section,true).map(id=>moved.has(id)?order[i++]:id)
  }
  const before=evm.cards.view;
  evm.cards.view={...before,sections:{...before.sections,[section]:order}};renderEvm();  // shown at once; the server decides
  try{
    const r=await api('/ultra/model-cards/view',{method:'POST',body:{base_revision:before.revision,section,order}});
    if(!r?.view?.sections)throw new Error('Сервер не подтвердил порядок');
    evm.viewSaving=false;evm.cards.view=r.view;renderEvm();
    if(done)evmSay(done)
  }catch(e){
    evm.viewSaving=false;evm.cards.view=before;
    await loadEvm();
    notice('evmError',(e.code==='settings_revision_conflict'?'Порядок или список уже изменились в другом окне. Показано сохранённое состояние — повторите действие. ':'Порядок не сохранён. ')+e.message)
  }
}
async function loadEvm(){
  const epoch=++evm.epoch;$('evmRefresh').disabled=true;notice('evmError','');text('evmState','Загружаем реестр…');
  const client=await api('/ui/colibri').catch(()=>null);
  if(epoch!==evm.epoch)return;
  clientBinding=client?.available===true?client:null;
  const [catalog,cards,capability,profiles]=await Promise.allSettled([api('/ultra/connections'),api('/ultra/model-cards'),api('/ui/ultra-chat/capability'),stage5Offline?null:readDirectory()]);
  if(epoch!==evm.epoch)return;
  try{
    if(catalog.status==='rejected')throw catalog.reason;
    if(!validEvm(catalog.value))throw new Error('Некорректный ответ сервера о подключениях');
    if(validDirectory(profiles.value))acceptDirectory(profiles.value);
    evm.data=catalog.value;
    evm.live=capability.status==='fulfilled'?capability.value?.turn_test||null:null;
    if(cards.status==='fulfilled'&&validCards(cards.value)){evm.cards=cards.value;evm.cardsError=null}
    else{evm.cards=null;evm.cardsError=cards.status==='rejected'?cards.reason.message:'некорректный ответ сервера о карточках'}
    renderEvm();
    const damaged=[evm.cards?.settings.state==='CORRUPT'?'настройки карточек':null,evm.cards?.checks?.state==='CORRUPT'?'сведения о проверках API':null].filter(Boolean);
    if(evm.cardsError)notice('evmError','Карточки моделей недоступны: '+evm.cardsError);
    if(!EXTERNAL_MODEL)restorePins();
    if(damaged.length)notice('evmError','Повреждены '+damaged.join(' и ')+'. Файл сохранён для разбора; следующее сохранение начнёт запись заново, статусы до новой проверки — ×.');
    if(evm.window)fillWindow();
    if(evm.window?.kind==='settings'&&apiSession.owner&&!editor.dirty)renderApiRows()
  }catch(e){
    notice('evmError','Не удалось получить подключения: '+e.message);text('evmState','Список не обновлён')
  }finally{$('evmRefresh').disabled=false}
}
const GIGACHAT_CONNECT_PROMPT='Разрешить GigaChat использовать настроенный API? Разрешение сохраняется между запусками до отключения в EVM или изменения условий допуска. Подключение проверяет доступный каталог. Будут учитываться объявленное окно модели и выбранная история чата. Генерация может тарифицироваться и запускается только по вашему действию.';
async function evmLiveControl(start){
  const live=evm.live;
  if(stage5Offline||evm.liveBusy||chatTurn.liveBusy||live?.mode!=='ORDINARY'||live.execution_mode==='PROTOCOL_TEST'||
      (start?live.real_available:!(live.real_available||['RESTORE_REQUIRED','BLOCKED'].includes(live.provider_state))))return;
  if(start&&!window.confirm(GIGACHAT_CONNECT_PROMPT))return;
  evm.liveBusy=true;evm.liveAction=start?'start':'stop';evm.liveFailure=null;chatTurn.liveBusy=true;renderEvm();renderTurnComposer();
  let committed=false,error='';
  try{
    if(start&&!live.personal_workspace_id){
      const personal=await chatPost('/ultra/chat/personal',{});
      if(typeof personal?.wa_workspace_id!=='string')throw Error('Личная история не подтверждена');
    }
    const result=await chatPost(start?'/ultra/chat/live/start':'/ultra/chat/live/stop',
      start?{confirmation:'GIGACHAT 6'}:{});
    if(result?.state!==(start?'ACTIVE':'INACTIVE'))throw Error('Состояние подключения не подтверждено');
    committed=true;
  }catch(e){error=e.message||e.code||'проверьте состояние подключения'}
  finally{
    evm.liveBusy=false;evm.liveAction=null;evm.liveFailure=committed?null:(start?'connect':'disconnect');chatTurn.liveBusy=false;
    await loadEvm();
    if(chat.started){try{await loadChatAccess();await loadChatWorkspaces()}catch(_){/* EVM readback stays authoritative */}}
    renderEvm();renderTurnComposer();
  }
  if(committed)evmSay(start?'GigaChat подключён. В Чате Нейрополис доступны включённые модели.':'GigaChat отключён. История сохранена.');
  else notice('evmError',error+'. '+providerStatus(evm.live)+'. Проверьте состояние перед повтором.');
  evmChannel?.postMessage({kind:'model_state'});
}
