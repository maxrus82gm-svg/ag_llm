// A UI profile groups independent H76 connections. It never grants Turn access.
let externalApiState=null,externalApiBusy=false,externalApiEpoch=0;
const constructorRoute='/ultra/model-cards/external-api';
const apiSession={owner:'',connection:'',session:'',directory:null,sequence:0,waiting:false};
const editor={profile:'',model:'',provider:'',protocol:'',revision:0,dirty:false,catalog:null,
  rows:new Map(),active:'',checking:false,request:0,decision:null,conflict:false};
const apiGlyphs={
  pencil:'M4 20l5-1L21 7l-4-4L5 15zM14 6l4 4',eye:'M2 12Q12 -3 22 12Q12 27 2 12ZM9 12a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
  lock:'M6 10h12q2 0 2 2v8H4v-8q0-2 2-2M7 10V7a5 5 0 0 1 10 0v3',
  shield:'M12 2l9 4v6q0 7-9 10-9-3-9-10V6z',search:'M17 17l5 5M18 10a8 8 0 1 0-16 0a8 8 0 1 0 16 0',
  cloud:'M6 19a5 5 0 0 1 0-10 7 7 0 0 1 13 2 4 4 0 0 1-1 8Z',
  link:'M10 14a5 5 0 0 0 7 0l4-4a5 5 0 0 0-7-7l-2 2M14 10a5 5 0 0 0-7 0l-4 4a5 5 0 0 0 7 7l2-2',
  play:'M6 4l13 8-13 8Z',check:'M22 11a10 10 0 1 1-6-8M7 12l4 4L21 5',
  refresh:'M21 5v6h-6M3 19v-6h6M21 11a9 9 0 0 0-16-5M3 13a9 9 0 0 0 16 5',
  copy:'M5 8h10v13H3V8h2M9 5V2h12v13h-3'
};
function apiGlyph(key){
  if(!document.createElementNS)return element('span','');
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  const path=document.createElementNS(svg.namespaceURI,'path');
  for(const [k,v] of Object.entries({width:16,height:16,viewBox:'0 0 24 24',fill:'none',stroke:'currentColor',
      'stroke-linecap':'round','stroke-linejoin':'round','stroke-width':1.7,'aria-hidden':true}))svg.setAttribute(k,v);
  path.setAttribute('d',apiGlyphs[key]);svg.append(path);return svg
}
for(const [id,key] of Object.entries({apiFixed:'lock',apiKeyEdit:'pencil',apiEye:'eye',apiShield:'shield',apiFindIcon:'search'}))$(id).replaceChildren(apiGlyph(key));
for(const [id,key] of [['templateCopy','copy'],['apiCatalogRead','refresh']])$(id).replaceChildren(apiGlyph(key),element('span',$(id).textContent));
function apiDirectory(){return externalApiState?.constructor}
function options(id,rows,selected){
  $(id).replaceChildren(...rows.map(([key,label])=>{const o=element('option',label);o.value=key;return o}));
  $(id).value=selected;
}
function apiPlural(n,forms){
  const k=n%10;return n+' '+forms[n%100>=11&&n%100<=14?2:k===1?0:k>=2&&k<=4?1:2]
}
function modelCount(n){return apiPlural(n,['модель','модели','моделей'])}
function protocolName(p){return ({'openai-chat':'OpenAI Chat Completions','gigachat-oauth':'GigaChat OAuth'})[p]||p||''}
function currentDefinition(){return apiDirectory()?.providers?.[editor.provider]}
function currentProtocol(){return currentDefinition()?.protocols?.[editor.protocol]}
function connectionRows(){
  return Object.entries(apiDirectory()?.profiles||{}).filter(([,p])=>p.api_profile===apiSession.owner)
}
function apiStatus(message,error=false,announceOnly=false){
  if(announceOnly)$('externalApiStatus').setAttribute('data-announcement','true');
  else $('externalApiStatus').removeAttribute?.('data-announcement');
  text('externalApiStatus',error?'':message);notice('evmSetError',error?message:'')
}
function apiOwnerOptions(){
  const owners=apiDirectory()?.api_profiles||{};
  options('apiOwner',[['','Профиль API: Не выбран'],...Object.entries(owners).map(([k,v])=>[k,'Профиль API: '+v.title]),
    ['+','＋ Создать профиль…']],apiSession.owner);
}
function profileKey(){return 'webAlarm.apiProfile.'+apiSession.session}
function savedProfileKey(){return 'webAlarm.lastProfile.'+(stage5Offline?'TEST':'STANDARD')}
function rememberedProfile(){
  try{
    const p=JSON.parse(localStorage.getItem(savedProfileKey())||'null');
    if(typeof p?.owner==='string'&&typeof p.connection==='string')return p;
  }catch(_){}
  return null
}
function currentSelection(){
  try{return JSON.parse(localStorage.getItem(profileKey())||'null')}catch(_){return null}
}
function readDirectory(){
  if(!apiSession.loading)apiSession.loading=api(constructorRoute).finally(()=>{apiSession.loading=null});
  return apiSession.loading
}
function validDirectory(state){
  const dir=Object.hasOwn(state||{},'constructor')&&state.constructor;
  return !!(Number.isInteger(state?.revision)&&state.generation_allowed===false&&dir?.providers&&dir.profiles&&
    dir.models&&dir.api_profiles&&Object.keys(dir.providers).length&&typeof state.profile_session==='string')
}
function acceptDirectory(state){
  if(!validDirectory(state))throw Error('profile_directory');
  if(apiSession.session!==state.profile_session){
    apiSession.owner='';apiSession.connection='';apiSession.session=state.profile_session;
  }
  else if(state.revision<apiSession.revision)return;
  apiSession.directory=state.constructor;apiSession.revision=state.revision;
}
function apiModelVisible(model,place){
  if(model.is_local||model.kind==='local'||!model.model_id||stage5Offline)return true;
  const dir=apiSession.directory,item=dir?.models[model.model_id];
  // A legacy OFFLINE capability can supply only pre-filtered model references.
  if(!dir&&place==='chat'&&chatTurn.executionMode==='OFFLINE_APPLICATION'&&!model.provider_model_id)return true;
  if(!item)return !['gigachat','cloudru'].includes(model.provider_id||model.provider);
  const link=dir.profiles[item.profile_id];
  return !apiSession.waiting&&!!apiSession.owner&&link?.api_profile===apiSession.owner&&(place==='overview'?item.overview!==false:item[place]===true);
}
function refreshApiChoices(){
  if(evm.data&&!apiSession.waiting)renderEvm();
  if(evm.window?.kind==='check'&&!apiSession.waiting){
    if(!apiSession.owner||evm.window.preview?.api_profile!==apiSession.owner)closeWindow();else fillWindow()
  }
  if(picker.open){if(modelChat())renderModelOptions(false);else closePicker(false)}
  if(chat.started&&chatTurn.ordinary)renderTurnComposer();
  window.UltraBlueprint?.refreshModels?.();
}
function publishApiSelection(){
  const next={owner:apiSession.owner,connection:apiSession.connection,revision:editor.revision,stamp:Date.now()+'-'+Math.random()};
  try{
    localStorage.setItem(profileKey(),JSON.stringify(next));
    localStorage.setItem(savedProfileKey(),JSON.stringify({owner:next.owner,connection:next.connection}));
  }catch(_){}
  evmChannel?.postMessage({kind:'api_profile',session:apiSession.session,...next});
  refreshApiChoices();
}
function invalidateCatalog(){
  editor.request++;editor.checking=false;editor.catalog=null;
  for(const [id,row] of editor.rows)if(!row.id&&!row.manual&&!row.add)editor.rows.delete(id);
}
function concealKey(){
  if(!window.CSS?.supports?.('-webkit-text-security','disc'))$('externalApiKey').type='password';
  $('externalApiKey').style.webkitTextSecurity='disc';$('apiEye').setAttribute('aria-pressed','false');
  $('apiEye').setAttribute('aria-label','Показать введённый ключ')
}
function wipeEditor(){
  externalApiEpoch++;invalidateCatalog();editor.rows.clear();editor.rejected=false;editor.isRejected=null;
  Object.assign(editor,{profile:'',model:'',provider:'',protocol:'',dirty:false,active:'',conflict:false});
  for(const id of ['externalApiName','externalApiUrl','externalApiTimeout','evmSetDiagLimit','apiTestMessage','externalApiKey','apiSearch',
    'externalApiModel','apiModelLabel','evmSetParams','evmSetDescription'])$(id).value='';
  for(const id of ['apiConnections','apiRows','apiAdded','apiMoreConnection','apiModelConnection','apiKeyState','apiAccess',
    'evmSetConnFacts','evmSetModel','apiNativeAuth','apiProtocol','externalApiTemplate'])$(id).replaceChildren();
  $('apiManage').open=false;$('apiSecurityInfo').hidden=$('apiModelFields').hidden=$('apiManual').hidden=true;
  $('externalApiKey').placeholder='';concealKey();apiStatus('');
  text('apiCount','Выберите свой профиль API');text('apiConnectionsTitle','Мои подключения');
  $('apiSecretLabel').hidden=false;$('apiNativeAuth').hidden=true;
  $('apiAddModel').hidden=false;$('apiFixed').hidden=true;
  constructorControls();
}
function clearApiEditor(){
  externalApiState=null;wipeEditor();$('externalApiPanel').hidden=true;
}
function profileActions(){
  const saved=apiDirectory()?.profiles?.[editor.profile],p=currentProtocol();
  const t=apiDirectory()?.templates?.[$('externalApiTemplate').value];
  const manage=!!(saved&&p?.auth==='dpapi'),custom=!!(t&&!t.builtin);
  $('externalApiDelete').hidden=$('externalApiToggle').hidden=!manage;
  text('externalApiToggle',saved?.enabled===false?'Включить подключение':'Отключить подключение');
  $('templateUpdate').hidden=$('templateDelete').hidden=!custom;
  $('apiManage').hidden=!(manage||custom);
}
function constructorControls(){
  const on=!!(apiSession.owner&&externalApiState&&!apiSession.waiting),p=currentProtocol();
  const lock=externalApiBusy||!on;
  $('apiTabs').hidden=$('externalApiPanel').hidden=$('externalApiSave').hidden=!on;
  const saved=apiDirectory()?.profiles?.[editor.profile],key=$('externalApiKey');
  const secret=p?.auth==='dpapi',credential=!!key.value||saved?.credential_state==='VALID';
  const address=$('externalApiUrl').value.trim(),valid=!!p&&address===currentDefinition()?.base_url;
  const changed=editor.dirty,stale=editor.conflict;
  $('apiOwner').disabled=externalApiBusy||!externalApiState;
  for(const id of ['externalApiName','externalApiTemplate','apiSearch','apiAddConnection','apiSecurity',
     'externalApiTimeout','evmSetDiagLimit','apiTestMessage','resetTestMessage','apiManualApply','externalApiModel',
     'apiModelLabel','evmSetParams','evmSetDescription','templateUpdate','templateDelete','externalApiToggle','externalApiDelete'])$(id).disabled=lock;
  $('externalApiUrl').disabled=lock;$('externalApiUrl').readOnly=!!saved;
  $('apiProtocol').disabled=lock||!!saved||Object.keys(currentDefinition()?.protocols||{}).length<2;
  $('apiFixed').hidden=!p||!$('apiProtocol').disabled;
  key.disabled=lock||!secret;$('apiKeyEdit').disabled=key.disabled;$('apiEye').disabled=key.disabled||!key.value;
  $('externalApiSave').disabled=lock||!valid||!changed||stale||editor.rejected||!$('externalApiName').value.trim()||!!(secret&&!credential);
  $('externalApiCancel').disabled=externalApiBusy;
  $('evmSetDraft').hidden=!changed;$('evmSetReset').hidden=!(changed||stale);
  $('evmSetReset').disabled=externalApiBusy;
  $('apiCheck').disabled=$('apiCatalogRead').disabled=lock||stale||!valid||editor.checking||saved?.enabled===false||!!(secret&&!credential);
  $('apiAddModel').disabled=lock||!p?.manual_model;
  $('templateCopy').disabled=lock||!valid||stale;
  $('externalApiPanel').inert=externalApiBusy;
  profileActions();
  text('externalApiSave',evm.tab==='model'?'Сохранить изменения':'Сохранить');
  if(!on)return;
  const native=p?.auth==='server';
  $('apiSecretLabel').hidden=!!native;$('apiNativeAuth').hidden=!native;
  if(native){
    const present=evm.cards?.providers?.find(v=>v.provider_id===editor.provider)?.credential?.present;
    text('apiNativeAuth','Ключ API · '+(present===true?'задан на сервере':present===false?'не задан на сервере':'серверная авторизация')+'. Ключ в браузер не передаётся.')
  }
  text('apiMessageSize',Array.from($('apiTestMessage').value).length+' / 500 символов · Только одно сообщение');
  const state=(id,value,ok)=>$(id).replaceChildren(...(ok?[apiGlyph('check')]:[]),element('span',value));
  state('apiKeyState',!secret?'':key.value?'Ключ изменён':credential?'Ключ сохранён':saved?'Ключ требует проверки':'Ключ не задан',secret&&credential&&!key.value);
  const loaded=editor.catalog?.verified;
  state('apiAccess',editor.checking?'Идёт проверка…':loaded?(editor.catalog.rows.length?'Каталог загружен':'Каталог пуст'):
    p&&!p.catalog&&editor.provider!=='gigachat'?'Провайдер не предоставляет каталог':saved?.enabled===false?'Подключение отключено':'Доступ не проверен',loaded);
  const name=$('externalApiName').value.trim();
  for(const id of ['apiModelConnection','apiMoreConnection'])text(id,'Подключение:  '+(name||'Новое подключение'));
  const cred=evm.cards?.providers?.find(v=>v.provider_id===editor.provider)?.credential;
  facts('evmSetConnFacts',[['Протокол',protocolName(editor.protocol)],['Адрес API',address],
    ['Авторизация',secret?'Ключ API':currentDefinition()?.auth_label],
    ...(native&&cred?[['Источник ключа',cred.present?'Объявлена '+cred.source+'. Значение в браузер не передаётся':'Переменная сервера не объявлена']]:[])]);
}
function savedRow(id,m){
  const card=cardData(id);
  return {id,wire:m.provider_model_id,name:m.display_name,add:true,overview:m.overview!==false,chat:m.chat,blueprints:m.blueprints,
          params:String(m.params_billion??card?.params_billion??''),description:m.description??card?.description??''}
}
function newRow(wire){
  return {id:'',wire,name:wire,add:false,overview:false,chat:false,blueprints:false,params:'',description:''}
}
function renderConnections(){
  const dir=apiDirectory(),links=connectionRows();
  const ids=new Set(links.map(([id])=>id)),models=Object.values(dir.models).filter(v=>ids.has(v.profile_id));
  const providers=new Set(links.map(([,p])=>p.provider_id)).size;
  text('apiCount',apiPlural(providers,['провайдер','провайдера','провайдеров'])+' · '+modelCount(models.length));
  text('apiConnectionsTitle','Мои подключения · '+links.length);
  $('apiConnections').replaceChildren(...links.map(([id,p])=>{
    const button=element('button','','api-connection');button.type='button';
    button.setAttribute('aria-pressed',String(id===editor.profile));
    const logo=element('span','','api-provider');logo.setAttribute('data-provider',p.provider_id);
    logo.append(apiGlyph(p.provider_id==='cloudru'?'cloud':'link'));
    const name=element('span','','api-connection-name');
    name.append(element('strong',dir.providers[p.provider_id].display_name),element('span','  ·  '+p.title+(p.enabled===false?' · отключено':'')));
    button.append(logo,name,element('span',modelCount(models.filter(m=>m.profile_id===id).length),'api-note'),element('span','›'));
    button.onclick=()=>changeContext(()=>selectConnection(id));return button
  }));
}
function providerTemplates(){
  const dir=apiDirectory(),p=dir.profiles[editor.profile];
  const allowed=id=>!p||id===p.provider_id;
  const items=[['','Без шаблона']];
  for(const [id,d] of Object.entries(dir.providers))if(allowed(id))items.push([id,d.display_name]);
  for(const [key,t] of Object.entries(dir.templates||{})){
    if(t.builtin)continue;
    const v=t.values,provider=v.provider_id||providerForAddress(v.base_url);
    if(provider&&allowed(provider))items.push([key,v.title||dir.providers[provider].display_name+' · '+v.timeout_seconds+' с · '+(v.diagnostic_limit_chars||1000)+' симв.'])
  }
  options('externalApiTemplate',items,p?.provider_id||'')
}
function providerForAddress(value){
  return Object.entries(apiDirectory()?.providers||{}).find(([,p])=>p.base_url===value)?.[0]||''
}
function useProvider(provider,protocol){
  const changed=editor.provider!==provider;
  editor.provider=provider;
  const d=currentDefinition();
  editor.protocol=protocol||d?.default_protocol||'';
  options('apiProtocol',Object.keys(d?.protocols||{}).map(k=>[k,protocolName(k)]),editor.protocol);
  if(changed){editor.rejected=false;$('externalApiKey').value='';concealKey();editor.rows.clear();editor.active='';$('apiModelFields').hidden=true}
}
function selectTemplate(){
  const id=$('externalApiTemplate').value,d=apiDirectory(),t=d.templates?.[id]?.values;
  const p=d.profiles[editor.profile];
  const provider=d.providers[id]?id:(t?.provider_id||providerForAddress(t?.base_url));
  if(!provider&&p){$('externalApiTemplate').value=p.provider_id;return}
  if(p&&provider!==p.provider_id)return;
  useProvider(provider,t?.protocol||p?.protocol);
  $('externalApiUrl').value=currentDefinition()?.base_url||'';
  if(t?.timeout_seconds)$('externalApiTimeout').value=String(t.timeout_seconds);
  if(t?.diagnostic_limit_chars)$('evmSetDiagLimit').value=String(t.diagnostic_limit_chars);
  markApiEdit(true);
}
function selectConnection(pid,model='',keep=null,share=true){
  const d=apiDirectory(),owner=apiSession.owner;
  const profile=d?.profiles?.[pid];
  if(pid&&profile?.api_profile!==owner)return;
  wipeEditor();editor.profile=pid;editor.model=model;editor.catalog=keep;
  apiSession.connection=pid;evm.window.id=model||null;
  useProvider(profile?.provider_id||'',profile?.protocol);
  const def=currentDefinition();
  $('externalApiUrl').value=def?.base_url||'';
  $('externalApiName').value=profile?.title||'';
  $('externalApiTimeout').value=String(profile?.timeout_seconds??30);
  $('evmSetDiagLimit').value=String(profile?.diagnostic_limit_chars??1000);
  $('apiTestMessage').value=profile?.test_message??defaultTestMessage();
  editor.baseline=formFields();
  $('externalApiKey').placeholder=profile?.credential_state==='VALID'?'• • • • • • • • • • • •':'';
  for(const [id,m] of Object.entries(d.models))if(m.profile_id===pid)editor.rows.set(m.provider_model_id,savedRow(id,m));
  mergeCatalog(keep?.rows||[]);
  providerTemplates();renderConnections();renderApiRows();constructorControls();
  if(model&&d.models[model]?.profile_id===pid)expandApiRow(d.models[model].provider_model_id);
  if(share&&pid)publishApiSelection()
}
function mergeCatalog(wires){
  for(const wire of wires)if(!editor.rows.has(wire))editor.rows.set(wire,newRow(wire))
}
function expandApiRow(wire){
  const r=editor.rows.get(wire);
  if(!r)return;
  editor.active=wire;editor.model=r.id;
  $('apiModelFields').hidden=false;text('evmSetModel',wire);
  $('apiModelLabel').value=r.name;$('evmSetParams').value=r.params;$('evmSetDescription').value=r.description;
  settingsHints(r);$('evmSetDescription').focus()
}
function rowFieldChanged(){
  const r=editor.rows.get(editor.active);if(!r)return;
  r.name=$('apiModelLabel').value;r.params=$('evmSetParams').value;r.description=$('evmSetDescription').value;
  r.metadata=r.changed=r.add=true;
  settingsHints(r);markApiEdit();
}
function renderApiRows(){
  const q=$('apiSearch').value.toLocaleLowerCase().trim();
  const order=new Set([...(editor.catalog?.rows||[]),...editor.rows.keys()]);
  const rows=Array.from(order,id=>editor.rows.get(id)).filter(Boolean);
  const matched=rows.filter(r=>!q||(r.name+' '+r.wire).toLocaleLowerCase().includes(q));
  const cell=(label='')=>{const el=element('span');el.setAttribute('role','cell');if(label)el.setAttribute('data-label',label);return el};
  const list=matched.map(r=>{
    const row=element('div','','api-gridrow');row.setAttribute('role','row');
    const name=cell(),status=cell('В Нейрополисе'),inChat=cell('Показывать в списке чата'),inBlueprints=cell('В блюпринты'),overview=cell('В обзор'),test=cell('Генерация');
    function flag(field,label){
      const el=element('input');el.type='checkbox';el.checked=r[field];el.disabled=field==='add'&&!!r.id;
      el.setAttribute('aria-label',label+' · '+(r.name||r.wire));
      el.onchange=()=>{
        if(el.disabled||externalApiBusy||editor.rows.get(r.wire)!==r)return;
        r[field]=el.checked;
        if(field==='add'&&!r.add){r.overview=r.chat=r.blueprints=false}
        if(field!=='add'&&r[field])r.add=true;
        r.changed=true;markApiEdit();
        $('apiRows').children[matched.indexOf(r)]?.children[field==='add'?0:field==='chat'?2:field==='blueprints'?3:4]?.children[0]?.focus()
      };return el
    }
    const label=element('button',r.name||r.wire,'api-title');label.type='button';label.title=r.wire;
    label.onclick=()=>expandApiRow(r.wire);
    name.append(flag('add','Добавить'),label);
    status.textContent=r.id?'Добавлена':r.add?'К добавлению':'В каталоге';
    inChat.append(flag('chat','Показывать в списке чата'));inBlueprints.append(flag('blueprints','В блюпринты'));
    const c=r.id?cardData(r.id):null;
    const confirmed=!editor.dirty&&!$('externalApiKey').value&&isVerified(c?.api);
    const why=!r.id||editor.dirty?'Сначала сохраните изменения':playReason(c);
    const success=confirmed?'✓ Проверена':'Не проверена';
    test.append(element('span',why&&success!=='Не проверена'?success+' · '+why:why||success,confirmed?'api-ok':''),playButton(c,why));
    overview.append(flag('overview','В обзор'));
    row.append(name,status,inChat,inBlueprints,overview,test);return row
  });
  $('apiRows').replaceChildren(...(list.length?list:[element('div',q?'Совпадений нет':currentProtocol()?.manual_model?
    'Проверьте подключение или введите ID вручную.':'В подключении пока нет моделей.','api-note')]));
  text('apiAdded','Добавлено: '+rows.filter(r=>r.id).length+' из '+rows.length);
}
function addManualModel(){
  const wire=$('externalApiModel').value.trim(),key=$('externalApiKey').value;
  if(!currentProtocol()?.manual_model||!/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$/.test(wire)||key&&wire.includes(key)){
    apiStatus('Проверьте ID модели. Используйте идентификатор из справочника провайдера.',true);return
  }
  const r=editor.rows.get(wire)||newRow(wire);
  r.manual=true;editor.rows.set(wire,r);
  if(!r.add){r.add=r.changed=true;markApiEdit()}
  $('externalApiModel').value=$('apiSearch').value='';$('apiManual').hidden=true;
  renderApiRows();expandApiRow(wire)
}
function defaultTestMessage(){return apiDirectory()?.default_test_message??evm.cards?.test_message??''}
function formFields(){
  return JSON.stringify([editor.provider,editor.protocol,...['externalApiName','externalApiUrl','externalApiTimeout','evmSetDiagLimit','apiTestMessage'].map(k=>$(k).value)])
}
function markApiEdit(reset=false){
  if(!externalApiState||externalApiBusy||!apiSession.owner)return;
  if(reset){invalidateCatalog();renderApiRows()}
  for(const row of editor.rows.values()){
    const prior=row.id?savedRow(row.id,apiDirectory().models[row.id]):null;
    row.changed=prior?['name','description','params','overview','chat','blueprints'].some(k=>row[k]!==prior[k]):row.add
  }
  editor.dirty=!!$('externalApiKey').value||formFields()!==editor.baseline||[...editor.rows.values()].some(r=>r.changed);
  apiStatus(editor.rejected?'Провайдер отклонил ключ. Измените его или очистите поле.':'',editor.rejected);constructorControls();
  if(!reset&&!$('evmPaneModel').hidden)renderApiRows();
}
function checkedLimits(){
  const values={};
  for(const [field,id] of PROFILE_FIELDS){
    const value=Number($(id).value);
    const [low,high]=apiDirectory().limits[field];
    if(!Number.isInteger(value)||value<low||value>high){$(id).setAttribute('aria-invalid','true');throw Error(field)}
    $(id).removeAttribute?.('aria-invalid');
    values[field]=value
  }
  return values
}
function apiConnection(){
  return {provider_id:editor.provider,protocol:editor.protocol,base_url:$('externalApiUrl').value.trim(),...checkedLimits()}
}
function changedRows(){
  const rows=[];
  for(const r of editor.rows.values()){
    if(!r.add||!r.changed)continue;
    const item={provider_model_id:r.wire,chat:r.chat,blueprints:r.blueprints};
    if(!r.id||r.overview!==(apiDirectory().models[r.id].overview!==false))item.overview=r.overview;
    if(r.metadata){
      const n=r.params.trim()?Number(r.params.trim().replace(',','.')):null;
      if(n!==null&&(!Number.isFinite(n)||n<=0||n>100000))throw Error('params');
      if(r.name.trim())item.display_name=r.name.trim();
      item.description=r.description;item.params_billion=n
    }
    rows.push(item)
  }
  return rows
}

function apiFailure(error,stage){
  if(error?.code==='model_cards_state_error')return 'Не удалось прочитать хранилище настроек. Сохранённые данные требуют проверки.';
  if(error?.code==='check_refused')return 'Каталог недоступен. Проверьте сохранённый профиль и его авторизацию.';
  if(error?.httpStatus===409||error?.code==='settings_revision_conflict')return 'Настройки изменены в другом окне. Отмените изменения или откройте настройки заново.';
  if(error?.httpStatus===403)return 'Доступ к настройкам отклонён. Обновите страницу для получения разрешения.';
  if(error?.httpStatus>=500)return 'Сервер не смог прочитать хранилище настроек. Сохранённые данные требуют проверки.';
  if(error?.httpStatus)return 'Настройки недоступны · HTTP '+error.httpStatus;
  if(stage==='schema')return 'Версия формата настроек несовместима с этой страницей. Обновите Studio и страницу.';
  if(stage==='render')return 'Настройки получены. Не удалось отобразить поля конструктора.';
  return 'Связь со Studio прервана. Откройте настройки повторно.';
}
function askChanges(){
  const dialog=$('apiDecision');
  return new Promise(resolve=>{
    editor.decision=choice=>{editor.decision=null;dialog.close?.();resolve(choice)};
    dialog.oncancel=e=>{e.preventDefault();editor.decision?.('stay')};
    dialog.showModal?.();$('apiStay').focus()
  })
}
async function changeContext(action){
  if(externalApiBusy||editor.decision)return false;
  if(editor.dirty){
    const choice=await askChanges();
    if(choice==='stay'||(choice==='save'&&!await saveConstructor()))return false;
  }
  await action();return true
}
function showSession(state,owner,connection,id,share){
  externalApiState=state;acceptDirectory(state);apiSession.waiting=false;apiSession.owner=owner;
  editor.revision=state.revision;
  apiOwnerOptions();
  if(!owner){apiSession.connection='';wipeEditor()}
  else{
    const rows=connectionRows();
    const chosen=rows.some(([k])=>k===connection)?connection:rows[0]?.[0]||'';
    selectConnection(chosen,id,null,false)
  }
  if(share)publishApiSelection();else refreshApiChoices();
}
async function chooseApiProfile(owner,connection='',share=true,id=''){
  const opened=evm.window?.kind==='settings';
  if(opened)wipeEditor();
  const version=++apiSession.sequence;
  apiSession.waiting=true;apiSession.owner='';apiSession.connection='';
  if(opened){$('apiOwner').value=owner;constructorControls();text('apiCount','Загрузка профиля…')}
  refreshApiChoices();
  try{
    const state=owner?await chatPost(constructorRoute,{select_api_profile:owner}):await api(constructorRoute);
    if(version!==apiSession.sequence)return;
    if(!validDirectory(state)||owner&&!Object.hasOwn(state.constructor.api_profiles,owner))throw Error();
    acceptDirectory(state);apiSession.waiting=false;
    if(evm.window?.kind==='settings')showSession(state,owner,connection,id,share);
    else{
      apiSession.owner=owner;apiSession.connection=connection;
      if(share)publishApiSelection();else refreshApiChoices();
    }
  }catch(error){
    if(version!==apiSession.sequence)return;
    apiSession.waiting=false;
    if(evm.window?.kind==='settings'){
      $('apiOwner').value='';wipeEditor();apiStatus('Профиль недоступен. Повторите выбор.',true)
    }
    refreshApiChoices()
  }
}
async function syncApiSession(event){
  if(stage5Offline)return;
  if(event?.kind==='api_profile'&&apiSession.session&&event.session!==apiSession.session)return;
  const active=evm.window?.kind==='settings';
  if(externalApiBusy||editor.decision||editor.following){
    if(event?.kind==='api_profile'||!editor.deferredSync)editor.deferredSync=event;
    return
  }
  if(event?.kind==='api_profile'&&event.stamp){
    const latest=currentSelection();
    if(latest?.stamp&&latest.stamp!==event.stamp)return;
  }
  if(active&&editor.dirty&&event?.kind!=='api_profile'){
    editor.conflict=true;invalidateCatalog();constructorControls();apiStatus('Настройки изменены в другом окне. Обновите форму перед сохранением.',true);return
  }
  const next=event?.kind==='api_profile'?event:currentSelection();
  if(active&&next&&event?.kind==='api_profile'){
    if(next.owner===apiSession.owner&&next.connection===apiSession.connection&&editor.dirty){
      if(next.revision>editor.revision){
        editor.conflict=true;invalidateCatalog();constructorControls();apiStatus('Настройки изменены в другом окне. Обновите форму перед сохранением.',true)
      }
      return
    }
    editor.following=true;
    try{
      const switched=await changeContext(()=>{
        const target=editor.deferredSync?.kind==='api_profile'?editor.deferredSync:next;
        editor.deferredSync=null;
        return chooseApiProfile(target.owner,target.connection,false)
      });
      if(!switched)editor.deferredSync=null; // stay local without reverting a peer
    }finally{editor.following=false;flushSync()}
    return
  }
  const seq=++apiSession.sequence;
  try{
    const state=await readDirectory();
    if(seq!==apiSession.sequence||!validDirectory(state))return;
    acceptDirectory(state);
    const saved=event?.kind==='api_profile'?event:currentSelection()||rememberedProfile();
    const owner=saved?.owner??apiSession.owner,connection=saved?.connection??apiSession.connection;
    if(owner&&Object.hasOwn(state.constructor.api_profiles,owner)){
      await chooseApiProfile(owner,connection,false)
    }else{
      if(active&&evm.window?.kind==='settings')showSession(state,'','',null,false);
      else{apiSession.owner='';apiSession.connection='';refreshApiChoices()}
      if(owner)notice('chatModelError','Сохранённый профиль API недоступен. Выберите профиль в EVM.');
    }
  }catch(_){/* other providers remain usable if this directory is unavailable */}
}
function notifyApiWrite(revision){
  refreshApiChoices();
  // A data write is not a profile selection. Peers keep their current intent.
  evmChannel?.postMessage({kind:'model_state',revision});
  if(!evmChannel)try{localStorage.setItem(profileKey()+'.revision',String(revision))}catch(_){}
}
function apiChanged(){
  acceptDirectory(externalApiState);notifyApiWrite(editor.revision);
  loadEvm().catch(()=>{});if(chat.started)loadChatAccess().catch(()=>{})
}
function unlockApi(){
  externalApiBusy=false;constructorControls();flushSync()
}
function flushSync(){
  if(editor.following||externalApiBusy||editor.decision)return;
  const deferred=editor.deferredSync;editor.deferredSync=null;if(deferred)syncApiSession(deferred)
}
async function changeOwner(source='apiOwner'){
  const id=$(source).value;$(source).value=apiSession.owner;
  if(id===apiSession.owner)return;
  let title='';
  if(id==='+'){title=window.prompt('Название нового профиля API')?.trim();if(!title)return}
  return changeContext(async()=>{
    if(id!=='+')return chooseApiProfile(id);
    externalApiBusy=true;constructorControls();
    try{
      const data=await chatPost(constructorRoute,{base_revision:apiSession.revision,new_api_profile:title});
      if(!data.saved_api_profile)throw Error();
      await chooseApiProfile(data.saved_api_profile)
    }catch(error){apiStatus('Не удалось создать профиль. Проверьте имя и обновите список.',true)}
    finally{unlockApi()}
  })
}
async function openConstructor(id=null,tab='conn',check=false,pid=null){
  if(externalApiBusy||stage5Offline)return;
  if(editor.dirty)return changeContext(()=>{editor.dirty=false;return openConstructor(id,tab,check,pid)});
  clearApiEditor();const epoch=externalApiEpoch,seq=++apiSession.sequence;
  evm.window={kind:'settings',id};evm.setError='';fillWindow();
  $('evmBuiltInSettings').hidden=false;$('externalApiPanel').hidden=false;
  selectTab(tab);apiStatus('Читаем настройки…');
  let stage='read';
  try{
    const state=await api(constructorRoute);
    if(epoch!==externalApiEpoch||seq!==apiSession.sequence)return;
    stage='schema';if(!validDirectory(state))throw Error();
    stage='render';acceptDirectory(state);
    const dir=state.constructor,selection=currentSelection()||rememberedProfile(),model=dir.models[id];
    if(!Object.values(dir.providers).every(p=>p.protocols&&p.protocols[p.default_protocol]))throw Error();
    const selected=selection?.owner??apiSession.owner;
    const owner=Object.hasOwn(dir.api_profiles,selected)?selected:'';
    const target=model&&dir.profiles[model.profile_id]?.api_profile===owner?model:null;
    const connection=pid??(target?.profile_id||selection?.connection||apiSession.connection);
    if(owner)await chooseApiProfile(owner,connection,false,target?id:'');
    else showSession(state,'','',null,false);
    if(evm.window?.kind!=='settings')return;
    if(owner&&pid==='')selectConnection('');
    if(!target||tab!=='model')$('evmSetTitle').focus();
    if(check&&target&&editor.profile===target.profile_id)await checkConstructor()
  }catch(error){if(epoch===externalApiEpoch){
    externalApiState=null;wipeEditor();apiStatus(apiFailure(error,stage),true)
  }}
}
async function saveConstructor(action='save'){
  if(!externalApiState||externalApiBusy||!apiSession.owner)return false;
  const p=apiDirectory().profiles[editor.profile],secret=$('externalApiKey');
  let data;
  if(action==='delete'||action==='toggle'){
    if(!p||editor.dirty){apiStatus('Сначала сохраните или отмените правки.',true);return false}
    if(action==='delete'&&!window.confirm('Удалить подключение «'+p.title+'», его привязки и защищённый ключ? История диалогов сохранится.'))return false;
    data=action==='delete'?{api_profile:apiSession.owner,delete_profile:editor.profile}:{api_profile:apiSession.owner,edit:{profile_id:editor.profile,provider_id:editor.provider,protocol:editor.protocol,profile_enabled:!p.enabled}}
  }else{
    if(editor.rejected||editor.isRejected?.(secret.value)){
      apiStatus('Провайдер отклонил ключ. Измените его или очистите поле.',true);return false;
    }
    if($('externalApiSave').disabled){apiStatus('Проверьте название, адрес, доступность ключа и версию настроек.',true);return false}
    try{
      const connection={...apiConnection(),profile_id:editor.profile||null,title:$('externalApiName').value.trim()};
      const message=$('apiTestMessage').value;
      if(!message.trim()||Array.from(message).length>500||/[\x00-\x09\x0b-\x1f\x7f]/.test(message))throw Error('message');
      if(message!==(p?.test_message??defaultTestMessage()))connection.test_message=message;
      if(secret.value)connection.api_key=secret.value;
      data={api_profile:apiSession.owner,connection,selections:changedRows()}
    }catch(error){
      const [id,label]=({params:['evmSetParams','Количество параметров — положительное число до 100 000.'],
        message:['apiTestMessage','Проверочное сообщение должно содержать от 1 до 500 печатных символов.'],
        timeout_seconds:['externalApiTimeout','Тайм-аут — целое число от 5 до 120 секунд.'],
        diagnostic_limit_chars:['evmSetDiagLimit','Лимит диагностики — целое число от 200 до 4 000 символов.']})[error.message]||['externalApiName','Проверьте поля подключения.'];
      selectTab(id==='evmSetParams'?'model':id==='externalApiName'?'conn':'more');
      apiStatus(label,true);$(id).focus();return false
    }
  }
  const keep=action==='save'?editor.catalog:null,model=editor.model;
  secret.value='';
  externalApiBusy=true;editor.request++;editor.checking=false;concealKey();constructorControls();
  try{
    const state=await chatPost(constructorRoute,{base_revision:editor.revision,...data});
    if(!validDirectory(state)||state.revision!==editor.revision+1)throw Error();
    externalApiState=state;editor.revision=state.revision;
    selectConnection(action==='delete'?'':state.saved_profile_id||editor.profile,'',keep,false);
    apiStatus(state.old_credential_cleanup===false?'Сохранено. Старый защищённый файл требует очистки.':'Настройки сохранены.');
    if(action==='save'&&model)evmSay('Настройки сохранены: '+(state.constructor.models[model]?.display_name||nameOf(model)));
    apiChanged();return true
  }catch(error){
    if(error.code==='settings_revision_conflict'||error.httpStatus===409&&error.code!=='model_cards_state_error'){
      editor.conflict=true;invalidateCatalog()
    }
    if(data.connection?.api_key){invalidateCatalog();secret.value=data.connection.api_key;concealKey()}
    apiStatus(apiFailure(error,'write'),true);return false
  }finally{unlockApi()}
}
async function saveApiTemplate(action){
  if(!externalApiState||externalApiBusy||!apiSession.owner)return;
  const id=$('externalApiTemplate').value;
  if(action==='delete'&&!window.confirm('Удалить этот шаблон? Подключения сохранятся.'))return;
  let body;
  try{
    if(action==='delete')body={template:{delete:id}};
    else body={provider_template:apiConnection(),...(action==='update'?{template_id:id}:{})};
  }catch(_){apiStatus('Проверьте диапазоны на вкладке «Дополнительно».',true);return}
  externalApiBusy=true;constructorControls();
  try{
    const state=await chatPost(constructorRoute,{base_revision:editor.revision,...body});
    if(!validDirectory(state))throw Error();
    editor.revision=state.revision;externalApiState=state;acceptDirectory(state);
    providerTemplates();$('externalApiTemplate').value=state.saved_template||editor.provider;
    apiStatus(action==='delete'?'Шаблон удалён.':'Шаблон сохранён без имени подключения, моделей и ключа.');
    evmChannel?.postMessage({kind:'model_state'})
  }catch(error){apiStatus(apiFailure(error,'write'),true)}
  finally{unlockApi()}
}
async function checkConstructor(){
  if(!externalApiState||$('apiCheck').disabled)return;
  const p=currentProtocol();
  const manual=p.manual_model?' Введите ID модели вручную.':' Используйте зарегистрированные модели.';
  if(!p.catalog&&editor.provider!=='gigachat'){apiStatus('Провайдер не предоставляет каталог.'+manual);return}
  const draft={provider_id:editor.provider,profile_id:editor.profile||null,base_url:$('externalApiUrl').value.trim(),
    protocol:editor.protocol,timeout_seconds:Number($('externalApiTimeout').value)};
  if(!Number.isInteger(draft.timeout_seconds)||draft.timeout_seconds<5||draft.timeout_seconds>120){
    apiStatus('Проверьте тайм-аут на вкладке «Дополнительно».',true);return
  }
  const secret=$('externalApiKey').value;if(secret)draft.api_key=secret;
  const {revision,profile}=editor,owner=apiSession.owner,epoch=externalApiEpoch,seq=++editor.request;
  const current=()=>epoch===externalApiEpoch&&seq===editor.request&&owner===apiSession.owner&&profile===editor.profile&&revision===editor.revision;
  editor.checking=true;editor.catalog=null;apiStatus('');constructorControls();
  try{
    const result=await chatPost(constructorRoute,{base_revision:revision,api_profile:owner,catalog_draft:draft},(draft.timeout_seconds+5)*1000);
    if(!current())return;
    const messages={CATALOG_DENIED:'Провайдер отклонил ключ. Проверьте ввод.',
      CATALOG_TIMEOUT:'Время ожидания истекло. Проверьте соединение и повторите попытку.',
      CATALOG_UNSUPPORTED:'Провайдер не предоставляет каталог.'+manual,
      CATALOG_UNAVAILABLE:'Не удалось получить каталог. Проверьте подключение и повторите попытку.'+manual};
    if(Object.hasOwn(messages,result.outcome)){
      if(secret&&result.outcome==='CATALOG_DENIED'){
        editor.rejected=true;editor.isRejected=value=>value===secret
      }
      apiStatus(messages[result.outcome],true);return
    }
    if(!['CATALOG_READ','CATALOG_EMPTY'].includes(result.outcome)||!Array.isArray(result.models)||result.generation_confirmed!==false)throw Error();
    const wires=[...new Set(result.models)];
    for(const [id,r] of editor.rows)if(!r.id&&!r.manual&&!r.add)editor.rows.delete(id);
    mergeCatalog(wires);editor.rejected=false;editor.isRejected=null;editor.catalog={verified:true,rows:wires};
    renderApiRows();if(wires.length)selectTab('model');
    apiStatus(result.session_catalog?'Авторизация действительна. Каталог текущей сессии.':!wires.length?'Каталог пуст.'+manual:editor.dirty?
      'Каталог доступен. Изменения не сохранены.':'Каталог загружен. Генерация не проверялась.',false,!!wires.length&&!editor.dirty)
  }catch(error){if(current())apiStatus(apiFailure(error,'check'),true)}
  finally{if(seq===editor.request){editor.checking=false;constructorControls()}}
}
async function probeModel(r){
  if(!r.id||editor.dirty){apiStatus('Сначала сохраните модель и изменения подключения.');return}
  if(!cardData(r.id)){apiStatus('Обновите список моделей перед проверкой.',true);return}
  openWindow('check',r.id)
}

async function toggleApiModel(c,enabled){
  if(evm.saving)return;evm.saving=true;
  try{
    const state=await api(constructorRoute),p=state.constructor.profiles[c.profile_id];
    await chatPost(constructorRoute,{base_revision:state.revision,api_profile:p.api_profile,edit:{model_id:c.model_id,profile_id:c.profile_id,
      provider_id:c.provider_id,protocol:p.protocol,enabled}});
    evmChannel?.postMessage({kind:'model_state'});await loadEvm();if(chat.started)await loadChatAccess();
  }catch(error){notice('evmError',apiFailure(error,'write'))}finally{evm.saving=false}
}
$('externalApiOpen').onclick=()=>openConstructor(null,'conn',false,'');
$('apiDirectory').onclick=()=>openConstructor();
$('apiOwner').onchange=()=>changeOwner();
$('treeOwner').onchange=()=>changeOwner('treeOwner');
$('apiDecisionSave').onclick=()=>editor.decision?.('save');
$('apiDiscard').onclick=()=>editor.decision?.('discard');
$('apiStay').onclick=()=>editor.decision?.('stay');
$('externalApiTemplate').onchange=selectTemplate;
$('apiProtocol').onchange=()=>{editor.protocol=$('apiProtocol').value;$('externalApiKey').value='';concealKey();markApiEdit(true)};
$('externalApiUrl').oninput=()=>{
  const provider=providerForAddress($('externalApiUrl').value.trim());
  if(!editor.profile&&editor.provider!==provider){
    useProvider(provider);$('externalApiTemplate').value=''
  }
  markApiEdit(true)
};
$('externalApiKey').oninput=()=>{editor.rejected=!!editor.isRejected?.($('externalApiKey').value);concealKey();markApiEdit(true)};
$('apiKeyEdit').onclick=()=>{$('externalApiKey').focus();$('externalApiKey').select?.()};
$('apiEye').onclick=()=>{
  if(!$('externalApiKey').value||$('apiEye').disabled)return;
  if($('apiEye').getAttribute('aria-pressed')==='true'){concealKey();return}
  $('externalApiKey').type='text';$('externalApiKey').style.webkitTextSecurity='none';$('apiEye').setAttribute('aria-pressed','true');
  $('apiEye').setAttribute('aria-label','Скрыть введённый ключ')
};
for(const id of ['externalApiName','evmSetDiagLimit','apiTestMessage'])$(id).oninput=()=>markApiEdit();
$('externalApiTimeout').oninput=()=>markApiEdit(true);
for(const [field,id] of PROFILE_FIELDS){
  const input=$(id);
  function validateField(){
    const range=apiDirectory()?.limits?.[field];if(!range)return;
    const value=Number(input.value),ok=Number.isInteger(value)&&value>=range[0]&&value<=range[1];
    input.setAttribute('aria-invalid',String(!ok));
    const message=id==='externalApiTimeout'?'Тайм-аут, секунд':'Лимит диагностики, символов';
    if(!ok){editor.invalidField=id;apiStatus(message+' — целое число от '+range[0]+' до '+range[1]+'.',true)}
    else if(editor.invalidField===id){editor.invalidField=null;markApiEdit()}
    return ok;
  }
  input.onblur=validateField;
  input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();validateField()}};
}
$('resetTestMessage').onclick=()=>{$('apiTestMessage').value=defaultTestMessage();markApiEdit()};
for(const id of ['apiModelLabel','evmSetParams','evmSetDescription'])$(id).oninput=rowFieldChanged;
$('apiSearch').oninput=renderApiRows;
$('apiAddConnection').onclick=()=>changeContext(()=>selectConnection(''));
$('apiAddModel').onclick=()=>{$('apiManual').hidden=false;$('externalApiModel').focus()};
$('apiManualApply').onclick=addManualModel;
$('externalApiModel').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();addManualModel()}};
$('apiCollapseModel').onclick=()=>{$('apiModelFields').hidden=true;editor.active=''};
$('apiSecurity').onclick=()=>{$('apiSecurityInfo').hidden=!$('apiSecurityInfo').hidden;$('apiSecurity').setAttribute('aria-expanded',String(!$('apiSecurityInfo').hidden))};
$('templateCopy').onclick=()=>saveApiTemplate('copy');$('templateUpdate').onclick=()=>saveApiTemplate('update');$('templateDelete').onclick=()=>saveApiTemplate('delete');
$('apiCheck').onclick=$('apiCatalogRead').onclick=checkConstructor;
$('externalApiSave').onclick=()=>saveConstructor();$('externalApiDelete').onclick=()=>saveConstructor('delete');
$('externalApiToggle').onclick=()=>saveConstructor('toggle');$('externalApiCancel').onclick=()=>closeWindow();
$('evmSetReset').onclick=()=>{if(externalApiBusy)return;editor.dirty=false;return openConstructor(editor.model||null,evm.tab)};
window.addEventListener?.('storage',e=>{
  if(e.key==='webAlarm.chatModelChanged'&&e.newValue){
    try{receiveChatSelection(JSON.parse(e.newValue).scope)}catch(_){}
  }

  if(e.key==='webAlarm.chatProof'){
    if(chat.started)loadChatAccess().catch(()=>{});
    if(evm.view==='evm')loadEvm();
  }
  syncChatPending(e);
  if(!evmChannel&&apiSession.session&&e.key===profileKey()+'.check'){evm.outputs={};if(evm.view==='evm')loadEvm()}
  if(!evmChannel&&apiSession.session&&e.key===profileKey()+'.revision'){syncApiSession({kind:'model_state'});if(evm.view==='evm')loadEvm()}
  if(!evmChannel&&apiSession.session&&e.key===profileKey())syncApiSession({kind:'api_profile',session:apiSession.session,...currentSelection()})
});

$('evmPeek').onmouseenter=()=>clearTimeout(evm.peekTimer);
$('evmPeek').onmouseleave=()=>peekLeave();
$('evmPeek').onpointerdown=ev=>previewPress(ev);  // a press inside the preview pins it where it stands
$('evmView').onscroll=()=>{if(evm.peek.id)positionPeek()};
for(const [key,[tab]] of Object.entries(EVM_TABS)){
  $(tab).onclick=()=>selectTab(key);
  $(tab).onkeydown=e=>{
    const tabs=Object.keys(EVM_TABS),index=tabs.indexOf(key);
    const next={ArrowLeft:(index+2)%3,ArrowRight:(index+1)%3,Home:0,End:2}[e.key];
    if(next===undefined)return;e.preventDefault();selectTab(tabs[next]);$(EVM_TABS[evm.tab][0]).focus()
  }
}

$('evmCheckClose').onclick=()=>closeWindow();
$('evmCheckConnect').onclick=()=>evmLiveControl(true);
$('evmCheckSend').onclick=()=>sendCheck();
for(const id of Object.values(THRESHOLD_FIELDS))$(id).oninput=()=>{
  indicationDraftRevision??=evm.cards?.settings?.revision??null;
  text('evmIndicationStatus','');
};
$('evmIndicationForm').onsubmit=e=>{e.preventDefault();return saveIndication()};
$('evmIndicationReset').onclick=()=>saveIndication(true);
$('evmLiveStart').onclick=()=>evmLiveControl(true);
$('evmLiveStop').onclick=()=>evmLiveControl(false);
$('evmClientConnect').onclick=()=>clientAction('connect');
$('evmClientRefresh').onclick=()=>clientAction('refresh');
$('evmClientDisconnect').onclick=()=>clientAction('disconnect');
$('evmClientDelete').onclick=()=>clientAction('delete');
$('evmClientBrowse').onclick=browseClientProfile;
$('evmCheckWindow').onclick=e=>{if(e?.target===$('evmCheckWindow'))closeWindow()};
