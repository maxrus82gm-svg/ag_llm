function chatPick(label,detail,current,onclick){
  const b=element('button',null,'chat-pick');b.type='button';b.setAttribute('aria-current',String(current));
  b.append(element('strong',label));if(detail)b.append(element('small',detail,'muted'));b.onclick=onclick;return b
}
function chatIcon(label,title,onClick,enabled=true){
  const b=element('button',label,'chat-icon-button');b.type='button';b.setAttribute('aria-label',title);b.title=title;
  b.disabled=!enabled;b.onclick=e=>{e?.stopPropagation?.();return onClick()};return b
}
function renderChatWorkspaces(){
  if(chatTurn.compact)return renderCompactWorkspaces();
  const selected=chat.workspace;
  const personal=chat.workspaces.find(w=>w.wa_workspace_id===chatTurn.personalWorkspaceId&&w.history==='ok');
  $('chatPersonalNew').hidden=!chatTurn.ordinary;
  $('chatPersonalNew').disabled=chatEdit.busy;
  // Park the shared controls in the connected, hidden dock BEFORE replacing the tree. Collapsing the
  // selected group otherwise detaches them: getElementById returns null and append prints "null".
  const nested=['chatWorkspaceNameForm','chatListState','chatList','chatNameForm'].map($);
  $('chatListDock').append(...nested);
  const groups=chat.workspaces.map(w=>{
    const active=w.wa_workspace_id===selected,open=active&&chat.expanded===selected;
    const group=element('div',null,'chat-workspace-group');group.dataset.active=String(active);
    const row=element('div',null,'chat-workspace-row');
    const choose=chatPick(w.wa_workspace_id===chatTurn.personalWorkspaceId?'Личные чаты':w.display_name,
      w.wa_workspace_id===chatTurn.personalWorkspaceId?'Без проекта · локальная история':w.history==='ok'?'История Ultra найдена':chatReason(w.history),active,()=>selectChatWorkspace(w.wa_workspace_id));
    choose.setAttribute('aria-expanded',String(open));row.append(choose);
    row.append(chatIcon('✎','Переименовать Workspace «'+w.display_name+'»',()=>openWorkspaceName(w.wa_workspace_id),!chat.renamingWorkspace?.busy&&!chatEdit.busy));
    row.append(chatIcon('+','Новый диалог в Workspace «'+w.display_name+'»',()=>{if(!active){selectChatWorkspace(w.wa_workspace_id).then(()=>{if(chat.workspace===w.wa_workspace_id)openChatName('create')})}else{chat.expanded=selected;renderChatWorkspaces();openChatName('create')}},['ok','missing_history'].includes(w.history)&&!chatEdit.busy));
    group.append(row);
    if(open){
      const panel=element('div',null,'chat-nested-panel');
      panel.append(...nested);
      group.append(panel)
    }
    return {group,personal:w.wa_workspace_id===chatTurn.personalWorkspaceId}
  });
  $('chatPersonalList').replaceChildren(...groups.filter(g=>g.personal).map(g=>g.group));
  $('chatWorkspaceList').replaceChildren(...groups.filter(g=>!g.personal).map(g=>g.group));
  syncChatActions()
}
function compactIcon(label,title,action,enabled=true,kind=''){
  const b=chatIcon(label,title,action,enabled);
  if(kind)b.className+=' compact-'+kind+(kind==='plus'?'':' compact-icon');
  return b
}
// Sidebar visibility is a browser preference, not chat selection or server state.
const compactSectionKey='webAlarm.chatSidebarSections.v1';
const compactSections=(()=>{try{const v=JSON.parse(localStorage.getItem(compactSectionKey)||'{}');return {personal:v?.personal!==false,workspace:v?.workspace!==false,collapsed:Array.isArray(v?.collapsed)?v.collapsed.filter(x=>typeof x==='string'&&x.length<=128).slice(0,500):[]}}catch(_){return {personal:true,workspace:true,collapsed:[]}}})();
function persistCompactSections(){try{localStorage.setItem(compactSectionKey,JSON.stringify(compactSections))}catch(_){}}
function paintCompactToggle(b,open,label){
  b.hidden=false;b.replaceChildren(element('span',null,'compact-disclosure-glyph'));
  b.children[0].setAttribute('aria-hidden','true');
  b.setAttribute('aria-expanded',String(open));b.setAttribute('aria-label',(open?'Свернуть ':'Развернуть ')+label);
  b.title=(open?'Свернуть ':'Развернуть ')+label
}
function compactCardOpen(ws){return !compactSections.collapsed.includes(ws)}
function setCompactCard(ws,open){
  if(open)compactSections.collapsed=compactSections.collapsed.filter(x=>x!==ws);
  else if(compactCardOpen(ws))compactSections.collapsed=[...compactSections.collapsed,ws].slice(-500);
  persistCompactSections()
}
function compactCardToggle(ws,label,list){
  const b=element('button',null,'compact-card-toggle');b.type='button';
  list.id='compactWorkspaceChats-'+ws;b.setAttribute('aria-controls',list.id);
  function sync(){const open=compactCardOpen(ws);list.hidden=!open;paintCompactToggle(b,open,'чаты Workspace «'+label+'»')}
  b.onclick=()=>{setCompactCard(ws,!compactCardOpen(ws));sync()};
  sync();return b
}
let compactNameEdit=null;
function syncCompactSections(){
  for(const [section,id,list,label] of [['personal','chatPersonalToggle','chatPersonalList','личные чаты'],['workspace','chatWorkspaceToggle','chatWorkspaceList','Workspace']]){
    const open=compactSections[section],b=$(id);
    paintCompactToggle(b,open,label);$(list).hidden=!open;
    b.onclick=()=>setCompactSection(section,!compactSections[section])
  }
  $('chatWorkspaceState').hidden=!compactSections.workspace
}
function setCompactSection(section,open){
  compactSections[section]=open;
  persistCompactSections();
  syncCompactSections()
}
function beginCompactName(ws,cid,title){
  if(chatEdit.busy||chat.creatingWorkspace)return;
  compactNameEdit={ws,cid,expected:title,draft:title};
  notice('chatError','');renderCompactWorkspaces();
  const input=$('compactInlineName');
  if(input){input.focus();input.select?.()}
}
function compactNameControl(button,ws,cid){
  const e=compactNameEdit;
  if(!e||e.ws!==ws||e.cid!==cid)return button;
  const input=element('input',null,'compact-inline-name');input.id='compactInlineName';input.type='text';
  input.value=e.draft;input.maxLength=cid?200:120;input.disabled=chatEdit.busy;
  input.setAttribute('aria-label',cid?'Название чата':'Название Workspace');
  input.setAttribute('autocomplete','off');
  input.title='Enter — сохранить, Escape — отменить';
  input.oninput=()=>{if(compactNameEdit===e)e.draft=input.value};
  input.onclick=z=>z?.stopPropagation?.();
  input.onkeydown=z=>{
    if(z.isComposing||z.keyCode===229)return;
    if(z.key==='Escape'){
      z.preventDefault();z.stopPropagation?.();
      if(!chatEdit.busy&&compactNameEdit===e){compactNameEdit=null;notice('chatError','');renderCompactWorkspaces()}
    }else if(z.key==='Enter'){
      z.preventDefault();z.stopPropagation?.();e.draft=input.value;return saveCompactName(e)
    }
  };
  return input
}
async function saveCompactName(e){
  if(chatEdit.busy||chat.creatingWorkspace||compactNameEdit!==e)return;
  const title=String(e.draft||'').trim(),limit=e.cid?200:120;
  if(!title||title.length>limit||/[\r\n]/.test(title)){
    notice('chatError','Введите название до '+limit+' символов.');return
  }
  chatEdit.busy=true;notice('chatError','');renderCompactWorkspaces();
  let error='';
  try{
    const base='/ultra/chat/workspaces/'+encodeURIComponent(e.ws);
    const r=await chatPost(base+(e.cid?'/chats/'+encodeURIComponent(e.cid):'')+'/title',{title,expected_title:e.expected});
    if(r?.wa_workspace_id!==e.ws||(e.cid?(r.chat?.chat_id!==e.cid||r.chat?.title!==title):r.display_name!==title))throw Error('rename_unconfirmed');
    chat.titleRevision++;
    const w=chat.workspaces.find(x=>x.wa_workspace_id===e.ws);
    if(e.cid){
      for(const list of [w?.chats,chat.workspace===e.ws?chat.chats:null]){
        const c=list?.find(x=>x.chat_id===e.cid);if(c)c.title=title
      }
      if(chat.workspace===e.ws&&chat.chat===e.cid){chat.historyRevision++;text('chatTitle',title)}
    }else{
      if(w)w.display_name=title;
      if(chat.workspace===e.ws)text('chatWorkspaceName',title)
    }
    compactNameEdit=null;
  }catch(x){
    if(['title_changed','workspace_title_changed','chat_not_found'].includes(x.code)){
      // A stale name is never silently overwritten. Re-read, then require another Enter.
      await loadChatWorkspaces();
      const w=chat.workspaces.find(x=>x.wa_workspace_id===e.ws);
      const fresh=e.cid?(chat.workspace===e.ws?chat.chats:w?.chats)?.find(c=>c.chat_id===e.cid)?.title:w?.display_name;
      if(typeof fresh==='string'){e.expected=fresh;error='Название изменилось в другом окне. Текущее: '+fresh+'. Проверьте ввод и нажмите Enter ещё раз.'}
      else{compactNameEdit=null;error='Запись недоступна. Обновите список.'}
    }else error='Не удалось подтвердить сохранение. Проверьте список перед повтором.';
  }finally{
    chatEdit.busy=false;renderCompactWorkspaces();if(error)notice('chatError',error);
    if(compactNameEdit===e)$('compactInlineName')?.focus()
  }
}
const chatCardOpen=new Set();
function chatCardInfo(ws,c){
  const current=ws===chat.workspace&&c.chat_id===chat.chat;
  const mid=current?chatTurn.model:c.model_ref;
  const model=chatTurn.models.find(m=>m.model_id===mid);
  const items=[model?.display_name||mid||'Модель не выбрана'];
  if(model?.is_local){
    items.push([model.manager_name,model.slot_id,model.execution_mode].filter(Boolean).join(' · '));
    if(model.instance_id)items.push('Экземпляр '+model.instance_id);
    if(Number.isFinite(model.decode_tokens_per_second))items.push(model.decode_tokens_per_second+' ток/с');
  }
  if(current&&turnPending())items.push('Запрос · '+(chatTurn.state||'отправляется'));
  else if(model)items.push(model.local_status==='BUSY'?'Слот занят':model.availability==='AVAILABLE'?'Доступна':'Доступность не подтверждена');
  return items.filter(Boolean).join('\n');
}
async function changeChatLink(ws,c,target,enable){
  try{
    const reply=await chatPost('/ultra/chat/sidebar/link',{workspace_id:ws,chat_id:c.chat_id,project_id:target,attach:enable});
    if(reply?.chat_id!==c.chat_id||reply?.wa_workspace_id!==ws||reply?.project_id!==target||reply.attached!==enable)
      throw Error('unconfirmed');
    const ids=new Set(c.linked_workspaces||[]);if(enable)ids.add(target);else ids.delete(target);
    c.linked_workspaces=[...ids];
    const w=chat.workspaces.find(w=>w.wa_workspace_id===ws);
    for(const rows of [w?.chats,ws===chat.workspace?chat.chats:null]){
      const row=rows?.find(r=>r.chat_id===c.chat_id);if(row)row.linked_workspaces=c.linked_workspaces;
    }
    renderCompactWorkspaces();
  }catch(_){notice('chatError','Привязка проекта не подтверждена. Проверьте проект и доступ.')}
}
function compactDialogRow(w,c){
  const ws=w.wa_workspace_id,ok=c.status==='ok',row=element('div',null,'chat-dialog-row compact-dialog');
  row.setAttribute('data-chat-id',c.chat_id);
  const label=ok?c.title:'Диалог недоступен';
  const b=chatPick(label,'',chat.workspace===ws&&chat.chat===c.chat_id,async()=>{
    if(chat.workspace!==ws)await selectChatWorkspace(ws);
    if(chat.workspace===ws&&chat.chat!==c.chat_id)await selectChat(c.chat_id)
  });
  b.title=label;b.disabled=!ok;b.setAttribute('data-status',c.status);b.setAttribute('aria-label',label);
  if(ok&&Object.hasOwn(c,'last_activity_at'))b.append(activityStamp(c.last_activity_at,'Нет сообщений'));
  row.append(compactNameControl(b,ws,c.chat_id),compactIcon('✎','Переименовать чат «'+label+'»',()=>beginCompactName(ws,c.chat_id,label),ok&&!chatEdit.busy,'edit'),compactIcon('×','Убрать чат «'+label+'» в архив',()=>archiveCompact(ws,c.chat_id),ok&&!chatEdit.busy,'trash'));
  if(ok){
    const key=ws+'#'+c.chat_id,personal=w.personal||ws===chatTurn.personalWorkspaceId;
    const toggle=compactIcon('⌄','Сведения о диалоге «'+label+'»',()=>{
      if(chatCardOpen.has(key))chatCardOpen.delete(key);else chatCardOpen.add(key);
      renderCompactWorkspaces()
    });
    toggle.setAttribute('aria-expanded',String(chatCardOpen.has(key)));
    row.append(toggle);
    if(personal){
      row.append(compactIcon('Папка','Связать проекты с чатом «'+label+'»',()=>{
        chatCardOpen.add(key);chat.folderKey=chat.folderKey===key?null:key;renderCompactWorkspaces()
      },!chatEdit.busy,'folder-icon'));
    }
    if(chatCardOpen.has(key)){
      const detail=element('div',null,'dialog-info');
      const info=element('span',chatCardInfo(ws,c),'dialog-connection');
      info.setAttribute('data-dialog',key);detail.append(info);
      if(personal){
        const projects=chat.workspaces.filter(x=>!x.personal&&x.wa_workspace_id!==ws);
        for(const p of projects){
          const id=p.wa_workspace_id,attached=(c.linked_workspaces||[]).includes(id);
          if(attached||chat.folderKey===key){
            const name=p.folder||p.display_name;
            const line=element('div',name,'dialog-path');
            if(chat.folderKey===key)line.append(compactIcon(attached?'−':'+',(attached?'Отвязать ':'Связать ')+name,
              ()=>changeChatLink(ws,c,id,!attached)));
            detail.append(line)
          }
        }
        if(chat.folderKey===key)detail.append(element('small',projects.length?'Ссылки на проекты не дают доступа к файлам.':'Сначала добавьте Workspace.'));
      }
      row.append(detail)
    }
  }
  return row
}
function renderCompactWorkspaces(){
  const previousInput=$('compactInlineName'),restoreFocus=previousInput&&document.activeElement===previousInput;
  const caret=restoreFocus?[previousInput.selectionStart,previousInput.selectionEnd]:null;
  const nested=['chatWorkspaceNameForm','chatListState','chatList','chatNameForm'].map($);
  $('chatListDock').append(...nested);
  const [workspaceForm,listState,chatList,nameForm]=nested;
  workspaceForm.hidden=true;nameForm.hidden=true;
  const personal=$('chatPersonalList');personal.className='chat-picks compact-personal-list';
  const plus=$('chatPersonalNew');plus.hidden=false;plus.disabled=chatEdit.busy||chat.creatingWorkspace;
  plus.textContent='+ Новый чат';plus.title='Новый личный чат';plus.setAttribute('aria-label','Новый личный чат');
  if(plus.parentNode)plus.parentNode.className='chat-personal-heading compact-heading';
  const wsPlus=$('chatRegisterWorkspace');wsPlus.title='Создать пустой Workspace';wsPlus.textContent='+';
  wsPlus.setAttribute('aria-label','Создать Workspace');wsPlus.disabled=chatEdit.busy||chat.creatingWorkspace;
  if(wsPlus.parentNode)wsPlus.parentNode.className='chat-workspace-heading compact-heading';
  syncCompactSections();
  text('chatSidebarNote','');
  const groups=[],personalRows=[];
  for(const w of chat.workspaces){
    const ws=w.wa_workspace_id,active=chat.workspace===ws;
    const chats=active?chat.chats:(w.chats||[]);
    if(w.personal||ws===chatTurn.personalWorkspaceId){
      if(active){chatList.replaceChildren(...chats.map(c=>compactDialogRow(w,c)));personalRows.push(chatList,nameForm)}
      else personalRows.push(...chats.map(c=>compactDialogRow(w,c)));
      continue
    }
    const g=element('div',null,'chat-workspace-group compact-workspace');g.dataset.active=String(active);g.dataset.workspaceId=ws;
    const head=element('div',null,'chat-workspace-row');
    const b=chatPick(w.display_name,'',active,()=>{if(!active)return selectChatWorkspace(ws)});b.title=w.display_name;
    head.append(compactNameControl(b,ws,null),compactIcon('✎','Переименовать Workspace',()=>beginCompactName(ws,null,w.display_name),!chatEdit.busy,'edit'),
      compactIcon('×','Убрать Workspace в архив',()=>archiveCompact(ws),!chatEdit.busy,'trash'),
      compactIcon('+','Новый чат в Workspace',()=>createCompactChat(ws),!chatEdit.busy&&['ok','missing_history'].includes(w.history),'plus'));
    g.append(head);
    const folder=element('div',null,'compact-folder'),path=element('small',w.folder||'Папка не выбрана');
    path.title=w.folder||'Папка не выбрана';
    folder.append(compactIcon('📁','Выбрать папку Workspace',()=>attachCompactFolder(ws),!chatEdit.busy,'folder-icon'),path);g.append(folder);
    if(active)g.append(workspaceForm);
    const list=element('div',null,'compact-content');
    if(active){chatList.replaceChildren(...chats.map(c=>compactDialogRow(w,c)));list.append(chatList,nameForm)}
    else list.append(...chats.map(c=>compactDialogRow(w,c)));
    // Keep even hidden nested rows mounted: collapse is purely presentation.
    g.append(list,compactCardToggle(ws,w.display_name,list));
    groups.push(g)
  }
  personal.replaceChildren(...personalRows);
  $('chatWorkspaceList').replaceChildren(...groups);
  const currentInput=$('compactInlineName');
  if(currentInput&&restoreFocus&&!currentInput.disabled){
    currentInput.focus();if(caret?.[0]!=null)currentInput.setSelectionRange?.(...caret)
  }
  syncChatActions()
}
async function createCompactChat(ws=null){
  if(chatEdit.busy||chat.creatingWorkspace)return;
  compactNameEdit=null;setCompactSection(ws?'workspace':'personal',true);
  if(ws)setCompactCard(ws,true);
  const id=newChatId();
  chatEdit.busy=true;renderCompactWorkspaces();
  try{
    const body=ws?{workspace_id:ws,chat_id:id}:{chat_id:id};
    const result=await chatPost('/ultra/chat/sidebar/'+(ws?'chat':'personal'),body);
    if(result?.chat?.chat_id!==id||typeof result.wa_workspace_id!=='string')throw Error('unconfirmed');
    chat.workspace=result.wa_workspace_id;chat.expanded=chat.workspace;chat.chat=id;
    chat.epoch++;chat.chats=[];chat.messages=[];chat.page=null;clearChatHistory('Новый чат');
    await loadChatAccess();await loadChatWorkspaces();
    if(chat.workspace===result.wa_workspace_id&&chat.chat===id)await selectChat(id);
  }catch(_){notice('chatError','Не удалось подтвердить создание чата. Обновите список перед повтором.')}
  finally{chatEdit.busy=false;renderCompactWorkspaces()}
}
async function createCompactWorkspace(){
  if(chat.creatingWorkspace||chatEdit.busy)return;
  compactNameEdit=null;setCompactSection('workspace',true);
  chat.creatingWorkspace=true;$('chatRegisterWorkspace').disabled=true;
  try{
    const ws='ws_'+newChatId().slice(5);
    const result=await chatPost('/ultra/chat/sidebar/workspace',{workspace_id:ws});
    if(result?.wa_workspace_id!==ws)throw Error('unconfirmed');
    chat.epoch++;chat.workspace=ws;chat.expanded=ws;chat.chat=null;chat.chats=[];chat.messages=[];chat.page=null;
    clearChatHistory('Создайте чат');await loadChatWorkspaces();
  }catch(_){notice('chatError','Не удалось подтвердить создание Workspace. Обновите список перед повтором.')}
  finally{chat.creatingWorkspace=false;$('chatRegisterWorkspace').disabled=false;renderCompactWorkspaces()}
}
async function archiveCompact(ws,cid=null){
  if(chatEdit.busy||chatTurn.busy||chat.creatingWorkspace)return;
  if(!window.confirm(cid?'Убрать чат из списка? История сохранится.':'Убрать Workspace из списка? Папка и история сохранятся.'))return;
  chatEdit.busy=true;
  try{
    const body={workspace_id:ws};if(cid)body.chat_id=cid;
    const result=await chatPost('/ultra/chat/sidebar/archive',body);
    if(result?.archived!==true)throw Error('unconfirmed');
    if(!cid)setCompactCard(ws,true);
    if(compactNameEdit?.ws===ws&&(!cid||compactNameEdit.cid===cid))compactNameEdit=null;
    if(chat.workspace===ws&&(!cid||chat.chat===cid)){
      if(!cid)chat.workspace=null;
      chat.chat=null;chat.chats=[];chat.messages=[];chat.page=null;chat.epoch++;clearChatHistory('Выберите диалог');
    }
    await loadChatWorkspaces()
  }catch(_){notice('chatError','Не удалось подтвердить удаление из списка. Историю не удаляем.')}
  finally{chatEdit.busy=false;renderCompactWorkspaces()}
}
async function attachCompactFolder(ws){
  if(chat.creatingWorkspace||chatEdit.busy)return;
  chat.creatingWorkspace=true;
  try{
    let folder=null;
    if(!stage5Offline){
      const capability=(await api('/ui/capabilities'))?.folder_picker;
      if(!capability?.available||typeof capability.token!=='string')throw Error('picker unavailable');
      const picked=await api('/ui/pick-workspace-folder',{method:'POST',body:{},headers:{'X-WebAlarm-Folder-Token':capability.token},timeoutMs:125000});
      if(picked?.status==='CANCELLED')return;
      if(picked?.status!=='SELECTED'||typeof picked.workspace_root!=='string')throw Error('picker invalid');
      folder=picked.workspace_root;
    }
    const result=await chatPost('/ultra/chat/sidebar/folder',{workspace_id:ws,folder});
    if(typeof result?.folder!=='string')throw Error('unconfirmed');
    await loadChatWorkspaces();
  }catch(_){notice('chatError','Не удалось привязать папку. История остаётся на прежнем месте.')}
  finally{chat.creatingWorkspace=false;renderCompactWorkspaces()}
}
const STUDIO_CHAT_STORAGE='/ultra/chat/sidebar/storage';
let studioChatStorageBusy=false;
async function loadStudioChatStorage(){
  const {folder}=await chatGet(STUDIO_CHAT_STORAGE);
  if(typeof folder!=='string')throw Error('storage path unavailable');
  text('studioChatStoragePath',folder);
}
async function pickStudioChatStorage(){
  if(studioChatStorageBusy||$('studioChatSettings').hidden)return;
  studioChatStorageBusy=true;$('studioChatStoragePick').disabled=true;
  text('studioChatStorageStatus','');
  try{
    const cap=(await api('/ui/capabilities'))?.folder_picker;
    if(!cap?.available||typeof cap.token!=='string')throw Error('picker unavailable');
    const picked=await api('/ui/pick-workspace-folder',{method:'POST',body:{},
      headers:{'X-WebAlarm-Folder-Token':cap.token},timeoutMs:125000});
    if(picked?.status==='CANCELLED')return;
    if(picked?.status!=='SELECTED'||typeof picked.workspace_root!=='string')throw Error('folder unavailable');
    const saved=await chatPost(STUDIO_CHAT_STORAGE,{folder:picked.workspace_root});
    if(typeof saved?.folder!=='string')throw Error('save unconfirmed');
    text('studioChatStoragePath',saved.folder);
    text('studioChatStorageStatus','Папка для новых личных чатов и новых Workspace сохранена.');
    $('studioChatSettings').open=false;
    await loadChatAccess();
    await loadChatWorkspaces();
  }catch(_){text('studioChatStorageStatus','Не удалось подтвердить папку. Проверьте доступ и текущий путь.')}
  finally{studioChatStorageBusy=false;$('studioChatStoragePick').disabled=false}
}
$('studioChatSettings').ontoggle=()=>{
  if($('studioChatSettings').open&&!studioChatStorageBusy)
    return loadStudioChatStorage().catch(()=>text('studioChatStorageStatus','Путь хранения недоступен.'));
};
$('studioChatStoragePick').onclick=pickStudioChatStorage;
function generalTab(files){
  $('generalChats').hidden=files;
  $('generalFiles').hidden=!files;
  $('generalChatsTab').setAttribute('aria-selected',String(!files));
  $('generalFilesTab').setAttribute('aria-selected',String(files));
  const usable=chatTurn.ordinary&&!!turnScope()&&!$('chatGear').hidden;
  $('openGeneralChat').disabled=!usable;
  text('generalChatHint',usable?$('chatTitle').textContent:'Сначала выберите диалог.');
  $('generalStorage').disabled=$('studioChatSettings').hidden;
  if(files)text('generalFolder',$('generalStorage').disabled?'Выбор папки недоступен.':
    $('studioChatStoragePath').textContent||'Папка хранения новых чатов');
}
$('studioSettings').ontoggle=()=>{if($('studioSettings').open)generalTab(false)};
$('generalChatsTab').onclick=()=>generalTab(false);
$('generalFilesTab').onclick=()=>generalTab(true);
$('openGeneralChat').onclick=()=>{
  $('studioSettings').open=false;
  showView('chat');
  if(!$('chatPreferences').open)$('chatGear').click();
};
$('generalStorage').onclick=()=>{
  $('studioSettings').open=false;
  $('studioChatSettings').open=true;
};
document.addEventListener?.('pointerdown',e=>{
  const general=$('studioSettings');
  if(general.open&&!general.contains(e.target))general.open=false;
  const panel=$('studioChatSettings');
  if(panel.open&&!panel.contains(e.target))panel.open=false;
});
$('evmSettingsWindow').onclick=e=>{
  if(e.target===$('evmSettingsWindow')){e.preventDefault?.();e.stopPropagation?.()}
};
function openWorkspaceName(id){
  if(chat.renamingWorkspace?.busy||chatEdit.busy)return;
  closeWorkspaceName();
  if(chat.workspace!==id){selectChatWorkspace(id).then(()=>{if(chat.workspace===id)openWorkspaceName(id)});return}
  const w=chat.workspaces.find(x=>x.wa_workspace_id===id);if(!w)return;
  closeChatName();
  chat.expanded=id;renderChatWorkspaces();
  chat.renamingWorkspace={id,expected:w.display_name};
  $('chatWorkspaceNameInput').value=w.display_name;notice('chatWorkspaceNameError','');
  $('chatWorkspaceNameForm').hidden=false;$('chatWorkspaceNameInput').focus()
}
function closeWorkspaceName(){
  if(chat.renamingWorkspace?.busy)return;
  chat.renamingWorkspace=false;$('chatWorkspaceNameForm').hidden=true;notice('chatWorkspaceNameError','')
}
async function saveWorkspaceName(){
  const edit=chat.renamingWorkspace;if(!edit||edit.busy)return;
  const title=String($('chatWorkspaceNameInput').value||'').trim();
  if(!title||title.length>120||/[\r\n]/.test(title)){notice('chatWorkspaceNameError','Введите название до 120 символов.');return}
  edit.busy=true;$('chatWorkspaceNameSave').disabled=true;
  try{
    const r=await chatPost('/ultra/chat/workspaces/'+encodeURIComponent(edit.id)+'/title',{title,expected_title:edit.expected});
    if(r?.wa_workspace_id!==edit.id||r?.display_name!==title)throw Error('rename_unconfirmed');
    edit.busy=false;closeWorkspaceName();await loadChatWorkspaces();
  }catch(e){
    if(e.code==='workspace_title_changed'){
      const refreshed=await loadChatWorkspaces();
      const fresh=chat.workspaces.find(w=>w.wa_workspace_id===edit.id);
      if(refreshed&&fresh)edit.expected=fresh.display_name;
      notice('chatWorkspaceNameError',refreshed&&fresh?
        'Название изменилось в другом окне. Список обновлён; проверьте название и нажмите «Сохранить» ещё раз.':
        'Название изменилось в другом окне, но перечитать его не удалось. Нажмите «Обновить» и откройте форму заново.');
    }else{
      notice('chatWorkspaceNameError','Не удалось подтвердить изменение названия. Обновите список перед повтором.');
    }
  }finally{edit.busy=false;$('chatWorkspaceNameSave').disabled=false}
}
function renderChatList(){
  if(chatTurn.compact)return renderCompactWorkspaces();
  const workspace=chat.workspace;
  $('chatList').replaceChildren(...chat.chats.map(c=>{
    const ok=c.status==='ok',row=element('div',null,'chat-dialog-row');
    row.setAttribute('data-chat-id',c.chat_id);
    const b=chatPick(ok?c.title:c.status==='unsafe_storage_link'?'Ссылка вместо диалога — не читается':'Диалог повреждён',
      ok?(c.created_at?'Создан '+chatTime(c.created_at):''):'ID '+c.chat_id,c.chat_id===chat.chat,()=>selectChat(c.chat_id));
    b.setAttribute('data-status',c.status);if(!ok)b.disabled=true;
    row.append(b,chatIcon('✎','Переименовать диалог «'+(ok?c.title:c.chat_id)+'»',async()=>{
      if(chat.chat!==c.chat_id)await selectChat(c.chat_id);
      if(chat.workspace===workspace&&chat.chat===c.chat_id)openChatName('rename')
    },ok&&!chatEdit.busy));
    return row
  }));
  syncChatActions()
}
function chatNotices(list){
  $('chatNotice').className='notice'+(list[0]?.[0]==='error'?' error':list[0]?.[0]==='info'?' info':'');
  notice('chatNotice',list.map(item=>item[1]).join('\n'))
}

/* UI assembly boundary */
let workspaceRead=0,dialogRead=0;
async function loadChatWorkspaces(){
  const ticket=++workspaceRead;
  const listGeneration=++dialogRead;
  const epoch=chat.epoch,titleRevision=chat.titleRevision;text('chatWorkspaceState','Загружаем Workspace…');notice('chatError','');
  try{
    if(!chat.token)await loadChatAccess();
    const data=await chatGet(chatTurn.compact?'/ultra/chat/sidebar':'/ultra/chat/workspaces');
    if(ticket!==workspaceRead||listGeneration!==dialogRead||epoch!==chat.epoch||titleRevision!==chat.titleRevision)return;
    if(chatTurn.compact)chatTurn.personalWorkspaceId=data.personal_workspace_id??null;
    if(!validChatWorkspaces(data))throw Error('Некорректный ответ сервера о Workspace');
    text('chatAccess',chatTurn.ordinary?(chatTurn.available?'Обычный чат · проверьте доступность выбранной модели':'История доступна · модели для отправки недоступны'):
      chatTurn.available?'TEST · локальный имитатор · без LLM':'Данные проверяет сервер · сообщения не отправляются');chat.workspaces=data.workspaces;
    text('chatWorkspaceState',data.state!=='ok'?chatReason(data.reason):data.workspaces.some(w=>!chatTurn.compact||!w.personal)?'':chatTurn.compact?'Нет Workspace':'Нет зарегистрированных Workspace. Нажмите «+ Создать Workspace».');
    if(chat.workspace&&!chat.workspaces.some(w=>w.wa_workspace_id===chat.workspace)){chat.workspace=null;chat.expanded=null;chat.chat=null;chat.chats=[];renderChatList();clearChatHistory('Выберите диалог')}
    const selected=chat.workspaces.find(w=>w.wa_workspace_id===chat.workspace);
    text('chatWorkspaceName',selected?selected.display_name:'Чат Нейрополис');
    if(chatTurn.compact&&selected)chat.chats=selected.chats||[];
    renderChatWorkspaces();
    if(chat.workspace){await loadChatList(selected);return true}
    const saved=modelChat()?testChatSelection():null;
    const savedWorkspace=chat.workspaces.find(w=>w.history==='ok'&&w.wa_workspace_id===saved?.workspace);
    const savedChat=chatTurn.compact&&savedWorkspace?.chats?.some(c=>c.status==='ok'&&c.chat_id===saved.chat);
    const first=(savedChat?savedWorkspace:null)||(chatTurn.executionMode==='REAL'?
      chat.workspaces.find(w=>w.history==='ok'&&w.wa_workspace_id===chatTurn.liveWorkspaceId):null)||
      savedWorkspace||
      chat.workspaces.find(w=>w.history==='ok'&&w.wa_workspace_id===chatTurn.personalWorkspaceId)||
      chat.workspaces.find(w=>w.history==='ok');
    if(first)await selectChatWorkspace(first.wa_workspace_id,first);
    return true
  }catch(e){if(ticket===workspaceRead&&epoch===chat.epoch){text('chatWorkspaceState','Список Workspace не загружен');chatFailure(e)}return false}
}
function selectChatWorkspace(id,fresh=null){
  if(chat.renamingWorkspace?.busy)return Promise.resolve();
  closeWorkspaceName();
  if(chat.workspace===id){if(!chatTurn.compact)chat.expanded=chat.expanded===id?null:id;renderChatWorkspaces();return Promise.resolve()}
  closeChatName();
  $('chatNameForm').hidden=true;// a pending save of the old Workspace must not expose its editor in the new one
  chat.epoch++;chat.workspace=id;chat.expanded=id;chat.chat=null;chat.chats=[];chat.messages=[];chat.page=null;chat.olderBusy=false;
  const w=chat.workspaces.find(item=>item.wa_workspace_id===id);if(chatTurn.compact)chat.chats=w?.chats||[];text('chatWorkspaceName',w?w.display_name:'Чат Нейрополис');
  renderChatWorkspaces();renderChatList();clearChatHistory('Выберите диалог');
  // Only the sidebar knows the verified project links for a personal chat.
  // A later click must refresh them, never reuse a prior workspace snapshot.
  if(!fresh&&chatTurn.ordinary&&chatTurn.compact&&(w?.personal||id===chatTurn.personalWorkspaceId))return loadChatWorkspaces();
  return loadChatList(fresh)
}
async function loadChatList(fresh=null){
  const ticket=++dialogRead;
  if(!chat.workspace)return;
  const epoch=chat.epoch,titleRevision=chat.titleRevision;text('chatListState','Загружаем диалоги…');
  try{
    // Consume this response once, in the same epoch. The message page still
    // requires an independent read with the current capability and file ACLs.
    const snapshot=chatTurn.ordinary&&chatTurn.compact&&fresh?.wa_workspace_id===chat.workspace&&
      fresh.chat_state==='ok'&&{state:fresh.chat_state,chats:fresh.chats};
    const data=validChatList(snapshot)?snapshot:await chatGet('/ultra/chat/workspaces/'+encodeURIComponent(chat.workspace)+'/chats');
    if(ticket!==dialogRead||epoch!==chat.epoch||titleRevision!==chat.titleRevision)return;
    if(!validChatList(data))throw Error('Некорректный ответ сервера о диалогах');
    notice('chatError','');
    const entry=chat.workspaces.find(w=>w.wa_workspace_id===chat.workspace);
    chat.chats=chatTurn.compact?data.chats.filter(c=>!entry?.hidden_chats?.includes(c.chat_id)):data.chats;
    if(chatTurn.compact&&entry)entry.chats=chat.chats;
    const hidden=chatCount(data.excluded);
    text('chatListState',data.state!=='ok'?chatReason(data.reason):(data.chats.length?'Диалогов: '+data.chats.length:'В этом Workspace нет сохранённых диалогов.')+(hidden?' · не показано посторонних записей: '+hidden:''));
    if(chat.chat&&!chat.chats.some(c=>c.chat_id===chat.chat&&c.status==='ok')){chat.chat=null;clearChatHistory('Выберите диалог')}
    renderChatList();
    if(chat.chat)return loadChatHistory(false);
    const saved=modelChat()?testChatSelection():null;
    const newest=chat.chats.find(c=>c.status==='ok'&&saved?.workspace===chat.workspace&&c.chat_id===saved?.chat)||chat.chats.filter(c=>c.status==='ok').at(-1);
    if(newest)return selectChat(newest.chat_id)
  }catch(e){if(ticket===dialogRead&&epoch===chat.epoch){text('chatListState','Список диалогов не загружен');chatFailure(e)}}
}
function selectChat(id){
  if(chatEdit.mode==='rename'&&chatEdit.chatId!==id)closeChatName();
  chat.epoch++;chat.chat=id;chat.messages=[];chat.page=null;chat.olderBusy=false;
  if(modelChat()){try{localStorage.setItem(chatTurn.ordinary?'webAlarm.ordinaryChatSelection':'webAlarm.testChatSelection',JSON.stringify({workspace:chat.workspace,chat:id}))}catch(_){/* selection is a preference; blocked storage must not block history */}}
  renderChatList();clearChatHistory('Загружаем историю…');renderTurnComposer();
  const epoch=chat.epoch;
  const model=chatTurn.ordinary||chatTurn.testModelPreferences?loadChatModel():Promise.resolve();
  const history=()=>epoch===chat.epoch?loadChatHistory(false):undefined;
  const reads=chatTurn.ordinary?Promise.all([model,history()]):model.then(history);
  return reads.then(()=>epoch===chat.epoch?checkTurn():undefined)
}

/* UI assembly boundary */
// Чат Нейрополис stage 2: create and rename a dialogue in the shared Ultra core. The write token is a second capability
// of its own scope, asked for only when the user saves a change, kept only here and sent only with these POSTs in
// its own header; the read token never goes with a write. The list is always re-read from the server afterwards.
const CHAT_WRITE_HEADER='X-WebAlarm-Ultra-Chat-Write-Token';
const chatEdit={token:null,mode:null,busy:false,workspace:null,chatId:null,expected:null,pendingId:null,initialize:false};
const CHAT_WRITE_REASON={title_changed:'Название уже изменено в другом окне. Список обновлён; нажмите «Сохранить» ещё раз, чтобы заменить новое название.',
  chat_not_found:'Диалог не найден — список обновлён.',chat_id_conflict:'Не удалось создать диалог: этот идентификатор уже занят. Откройте форму заново.',
  workspace_unavailable:'В этом Workspace нет доступной истории Ultra — изменение не выполнено.',workspace_busy:'Workspace занят другой записью — повторите через несколько секунд.',
  chats_limit_reached:'В этом Workspace слишком много диалогов.',invalid_title:'Название пустое, длиннее 200 символов или содержит перевод строки.',
  foreign_identity:'Диалог принадлежит другому Workspace — изменение запрещено.',chat_damaged:'Карточка диалога повреждена — изменение запрещено.',
  unsupported_version:'Данные сохранены более новой версией — изменение запрещено.',unsafe_storage_link:'Внутри хранилища Ultra ссылка вместо папки или файла — запись запрещена.',
  workspace_identity_changed:'В папке теперь другой Workspace Ultra — обновите список.',storage_write_failed:'Изменение не сохранено: ошибка записи на диск.',
  unknown_workspace:'Workspace больше не зарегистрирован — обновите список.'};
function newChatId(){const b=new Uint8Array(16);crypto.getRandomValues(b);return 'chat_'+Array.from(b,x=>x.toString(16).padStart(2,'0')).join('')}
function syncChatActions(){
  const w=chat.workspaces.find(x=>x.wa_workspace_id===chat.workspace);
  $('chatNew').disabled=chatEdit.busy||!w||!['ok','missing_history'].includes(w.history);
  $('chatRename').disabled=chatEdit.busy||!chat.chats.some(c=>c.chat_id===chat.chat&&c.status==='ok')
}
async function loadChatWriteAccess(){
  const c=(await api('/ui/ultra-chat/write-capability'))?.ultra_chat_write;
  if(!c||typeof c.available!=='boolean'||c.header!==CHAT_WRITE_HEADER)throw Error('Некорректный ответ сервера о праве изменения');
  chatEdit.token=c.available&&typeof c.token==='string'&&c.token.length>=32?c.token:null;
  if(!chatEdit.token)throw Object.assign(Error(c.reason==='disabled'?'Создание и переименование диалогов выключены при запуске сервера.':
    c.reason==='non_loopback_bind'?'Создание и переименование недоступны: сервер запущен не на локальном адресе.':'Создание и переименование недоступны в этом режиме сервера.'),{chatWriteUnavailable:true})
}
async function chatPost(path,body,timeoutMs){
  if(!chatEdit.token)await loadChatWriteAccess();
  try{return await api(path,{method:'POST',headers:{[CHAT_WRITE_HEADER]:chatEdit.token},body,timeoutMs})}
  catch(e){
    if(e.code!=='ultra_chat_write_token_invalid')throw e;
    chatEdit.token=null;await loadChatWriteAccess();// the server was restarted: the refused request wrote nothing, one repeat
    return await api(path,{method:'POST',headers:{[CHAT_WRITE_HEADER]:chatEdit.token},body,timeoutMs})
  }
}
function openChatName(mode){
  if(chatEdit.busy||chat.renamingWorkspace?.busy)return;
  const current=chat.chats.find(c=>c.chat_id===chat.chat&&c.status==='ok');
  if(mode==='rename'?!current:$('chatNew').disabled)return;
  const initialize=mode==='create'&&chat.workspaces.find(w=>w.wa_workspace_id===chat.workspace)?.history==='missing_history';
  closeWorkspaceName();
  chat.expanded=chat.workspace;renderChatWorkspaces();
  // A new dialogue gets its ID now: saving again after a lost answer repeats the same request, never a second chat.
  Object.assign(chatEdit,{mode,workspace:chat.workspace,chatId:current&&mode==='rename'?current.chat_id:null,
    expected:mode==='rename'?current.title:null,pendingId:mode==='create'?newChatId():null,initialize});
  text('chatNameLabel',mode==='create'?'Название нового диалога (пусто — «Чат N»)':'Новое название диалога');
  notice('chatInitializeNotice',initialize?'После нажатия «Создать первый диалог» будет создано хранилище Ultra в выбранной папке и первый чат. Отмена ничего не создаёт.':'');
  text('chatNameSave',initialize?'Создать первый диалог':mode==='create'?'Создать':'Сохранить');
  $('chatNameInput').value=mode==='rename'?current.title:'';notice('chatNameError','');
  $('chatNameForm').hidden=false;$('chatNameInput').focus()
}
function closeChatName(){
  if(chatEdit.busy)return;
  Object.assign(chatEdit,{mode:null,workspace:null,chatId:null,expected:null,pendingId:null,initialize:false});
  $('chatNameForm').hidden=true;notice('chatNameError','')
}
async function saveChatName(){
  if(chatEdit.busy||!chatEdit.mode)return;
  const mode=chatEdit.mode,ws=chatEdit.workspace,initialize=chatEdit.initialize,title=String($('chatNameInput').value||'').trim();
  if(mode==='rename'&&!title){notice('chatNameError','Название не может быть пустым.');return}
  const base='/ultra/chat/workspaces/'+encodeURIComponent(ws)+'/chats';
  chatEdit.busy=true;$('chatNameSave').disabled=true;notice('chatNameError','');syncChatActions();
  let saved=null;
  try{
    const payload={chat_id:chatEdit.pendingId};if(title)payload.title=title;if(initialize)payload.initialize_workspace=true;
    const r=mode==='create'?await chatPost(base,payload):
      await chatPost(base+'/'+encodeURIComponent(chatEdit.chatId)+'/title',{title,expected_title:chatEdit.expected});
    if(!r?.chat||typeof r.chat.chat_id!=='string')throw Error('Некорректный ответ сервера об изменении диалога');
    saved=r.chat.chat_id
  }catch(e){
    notice('chatNameError',CHAT_WRITE_REASON[e.code]||(e.chatWriteUnavailable?e.message:
      'Не удалось подтвердить сохранение диалога. Обновите список перед повтором.'));
    if(['title_changed','chat_not_found','chat_id_conflict'].includes(e.code)&&ws===chat.workspace){
      await loadChatList();// what is stored now; a second «Сохранить» replaces the newer title knowingly
      const fresh=chat.chats.find(c=>c.chat_id===chatEdit.chatId&&c.status==='ok');
      if(fresh)chatEdit.expected=fresh.title
    }
  }finally{chatEdit.busy=false;$('chatNameSave').disabled=false;syncChatActions()}
  if(ws!==chat.workspace){closeChatName();return}// the user moved to another Workspace meanwhile: nothing of the old one stays
  if(!saved)return;
  closeChatName();
  chat.epoch++;chat.chat=saved;chat.messages=[];chat.page=null;chat.olderBusy=false;clearChatHistory('Загружаем историю…');
  return initialize?loadChatWorkspaces():loadChatList()
}
$('viewChat').onclick=()=>showView('chat');
async function createTestWorkspace(){
  if(!stage5Offline||!chatTurn.available||chat.creatingWorkspace)return;
  const title=$('chatTestWorkspaceTitle').value.trim();
  if(!title)return;
  chat.creatingWorkspace=true;$('chatTestWorkspaceSave').disabled=true;
  notice('chatTestWorkspaceError','');
  try{
    const result=await chatPost('/ultra/chat/workspaces',{title});
    $('chatTestWorkspaceForm').hidden=true;
    closeWorkspaceName();closeChatName();
    chat.epoch++;chat.workspace=result.wa_workspace_id;chat.expanded=chat.workspace;chat.chat=null;chat.chats=[];chat.messages=[];chat.page=null;
    clearChatHistory('Создайте диалог');await loadChatWorkspaces()
  }catch(e){
    notice('chatTestWorkspaceError','Не удалось подтвердить создание TEST Workspace. Обновите список перед повтором.')
  }finally{chat.creatingWorkspace=false;$('chatTestWorkspaceSave').disabled=false}
}
async function createChatWorkspace(){
  if(chat.creatingWorkspace||chat.renamingWorkspace?.busy||chatEdit.busy)return;
  if(chatTurn.compact)return createCompactWorkspace();
  if(stage5Offline){
    $('chatTestWorkspaceForm').hidden=false;$('chatTestWorkspaceTitle').value='';$('chatTestWorkspaceTitle').focus();
    return
  }
  let registrationStarted=false,registered=false;
  chat.creatingWorkspace=true;$('chatRegisterWorkspace').disabled=true;notice('chatError','');notice('chatWorkspaceResult','');
  try{
    const capability=(await api('/ui/capabilities'))?.folder_picker;
    if(!capability?.available||typeof capability.token!=='string'||capability.token.length<32)throw Error('picker_unavailable');
    const picked=await api('/ui/pick-workspace-folder',{method:'POST',body:{},headers:{'X-WebAlarm-Folder-Token':capability.token},timeoutMs:125000});
    if(picked?.status==='CANCELLED')return;
    if(picked?.status!=='SELECTED'||typeof picked.workspace_root!=='string'||! /^(?:[A-Za-z]:[\\/]|\\\\)/.test(picked.workspace_root))throw Error('picker_invalid');
    const root=picked.workspace_root,parts=root.replace(/[\\/]+$/,'').split(/[\\/]/),name=parts.at(-1)||'Workspace';
    registrationStarted=true;
    const result=await api('/workspaces',{method:'POST',body:{display_name:name,workspace_root:root}});
    if(typeof result?.workspace?.workspace_id!=='string')throw Error('registration_unconfirmed');
    registered=true;notice('chatWorkspaceResult','Workspace подключён. История загружается отдельно.');
    closeWorkspaceName();closeChatName();
    chat.epoch++;chat.workspace=result.workspace.workspace_id;chat.expanded=chat.workspace;chat.chat=null;chat.chats=[];chat.messages=[];chat.page=null;
    await loadChatWorkspaces();
  }catch(e){
    notice('chatError',registered?'Workspace подключён, но загрузить его данные не удалось. Нажмите «Обновить».':
      registrationStarted?(e.serverRejected&&e.httpStatus>=400&&e.httpStatus<500?
        'Сервер отклонил регистрацию Workspace. Проверьте выбранную папку и обновите список.':
        'Не удалось подтвердить регистрацию Workspace. Обновите список перед повтором. Автоматического повтора нет.'):
      'Не удалось выбрать папку Workspace. Проверьте доступность системного выбора папки.');
  }finally{chat.creatingWorkspace=false;$('chatRegisterWorkspace').disabled=false}
}
async function createPersonalChat(){
  if(chatTurn.compact)return createCompactChat();
  const target=chatTurn.personalWorkspaceId;
  const personal=chat.workspaces.find(w=>w.wa_workspace_id===target&&w.history==='ok');
  if(!chatTurn.ordinary||chatEdit.busy)return;
  chatEdit.busy=true;$('chatPersonalNew').disabled=true;
  const id=newChatId();
  try{
    if(!personal){
      const enrolled=await chatPost('/ultra/chat/personal',{});
      if(typeof enrolled?.wa_workspace_id!=='string')throw Error('Личное хранилище не подтверждено');
      await loadChatAccess();
      if(!await loadChatWorkspaces())throw Error('Личные чаты не загружены');
      if(chat.workspace!==enrolled.wa_workspace_id)await selectChatWorkspace(enrolled.wa_workspace_id);
      return;
    }
    const created=await chatPost('/ultra/chat/workspaces/'+encodeURIComponent(target)+'/chats',{chat_id:id});
    if(created?.chat?.chat_id!==id)throw Error('Личный чат не подтверждён');
    if(chat.workspace!==target){await selectChatWorkspace(target)}
    else{chat.expanded=target;renderChatWorkspaces()}
    await loadChatList();
    await selectChat(id)
  }catch(_){notice('chatError','Не удалось подтвердить создание личного чата. Проверьте список перед повтором.')}
  finally{chatEdit.busy=false;renderChatWorkspaces()}
}
