// Sections share one shell; their URL hashes also support direct navigation.
const VIEWS={chat:['chatView','viewChat','#chatMain','К истории диалога'],blueprint:['blueprintView','viewBlueprint','#blueprintHeading','К редактору схемы'],operator:['layout','viewOperator','#main','К состоянию TASK'],evm:['evmView','viewEvm','#evmHeading','К подключениям']};
function initialView(){
  try{return {'#operator':'operator','#evm':'evm','#chat':'chat','#blueprint':'blueprint'}[typeof location==='undefined'?'':String(location.hash||'')]||'chat'}catch(_){return 'chat'}
}
function rememberView(name){
  try{if(typeof history!=='undefined'&&typeof location!=='undefined'&&history.replaceState)history.replaceState(null,'','#'+name)}catch(_){}
}
function showView(name,initial=false){
  if(stage5Offline)name='chat';
  if(name!=='evm'&&evm.window?.kind==='settings'){
    if(externalApiBusy)return;
    if(editor.dirty)return changeContext(()=>{editor.dirty=false;closeWindow();return showView(name,initial)});
    closeWindow();
  }
  if(!VIEWS[name])name='chat';const previous=evm.view;evm.view=name;
  if(name!=='evm'){closePeek();pinCancel();$('externalApiKey').value=''}  // pinned windows stay (hidden with EVM), the preview goes
  for(const [key,[region,button]] of Object.entries(VIEWS)){$(region).hidden=key!==name;$(button).setAttribute('aria-pressed',String(key===name))}
  $('showWorkspaces').hidden=name!=='operator';$('showTasks').hidden=name!=='operator';
  $('skipLink').setAttribute('href',VIEWS[name][2]);text('skipLink',VIEWS[name][3]);
  if(!initial)rememberView(name);
  if(!stage5Offline&&name!=='operator'&&(initial||previous==='operator')&&!apiSession.directory)syncApiSession();
  if(name==='blueprint'){if(!initial)$('blueprintHeading').focus();if(window.UltraBlueprint)window.UltraBlueprint.open();return}
  if(name==='evm'){if(!initial)$('evmHeading').focus();return loadEvm()}
  if(name==='chat'){
    if(!initial)$('chatHeading').focus();
    if(previous==='operator'&&chat.started)return loadChatWorkspaces();
    return startChat()
  }
  if(!initial)$('main').focus()
}

/* UI assembly boundary */
function escapeKey(e){
  if(e?.key!=='Escape')return;
  if($('chatPreferences').open&&!$('chatView').hidden){$('chatPrefsClose').click();return}
  if($('chatDialogSide').getAttribute('data-open')==='true'&&!$('chatView').hidden){$('chatHideSide').click();return}
  if(picker.open){closePicker(true);return}
  if(evm.drag){cancelDrag();return}
  if(evm.winDrag){pinCancel();return}
  if(editor.decision)return;
  if(evm.window){closeWindow();return}
  if(evm.peek.id)closePeek({focus:true})  // the preview only: pinned windows close with their own «×»
}
function evmKeyDown(e){
  if(e?.key==='Control'){evm.ctrl=true;ctrlPeek();return}  // Ctrl pressed over a card shows its side panel
  escapeKey(e)
}
function evmKeyUp(e){if(e?.key==='Control'){evm.ctrl=false;if(evm.peek.id&&!evm.promote)closePeek()}}  // pinned windows stay
function evmBlur(){evm.ctrl=false;cancelDrag();pinCancel();if(evm.peek.id&&!evm.promote)closePeek()}  // keys and buttons are lost with the window
if(typeof window!=='undefined'&&window.addEventListener){
  window.addEventListener('keydown',evmKeyDown);
  window.addEventListener('keyup',evmKeyUp);
  window.addEventListener('blur',evmBlur);
  window.addEventListener('pointermove',pressMove,{passive:false});
  window.addEventListener('pointermove',pinMove,{passive:false});
  window.addEventListener('pointerup',pressEnd);
  window.addEventListener('pointerup',pinEnd);
  window.addEventListener('pointerup',previewRelease);
  window.addEventListener('pointercancel',pressCancel);
  window.addEventListener('pointercancel',pinCancel);
  window.addEventListener('resize',()=>{if(evm.peek.id)positionPeek();placeAllPins()});
  window.addEventListener('scroll',()=>{if(evm.peek.id)positionPeek()},true)  // narrow screens scroll the page, not the board
}
