// Чат Нейрополис (programme No.37 stage 1): saved dialogues of the shared Ultra core, read-only. The read token
// lives only in this object and goes only to /ultra/chat/* in its own header; nothing here writes anything.
const CHAT_TOKEN_HEADER='X-WebAlarm-Ultra-Chat-Token',CHAT_PAGE=50;
const stage5Offline=document.body?.getAttribute?.('data-stage5-offline')==='true';
const chat={epoch:0,historyRevision:0,titleRevision:0,started:false,token:null,workspaces:[],workspace:null,expanded:null,chats:[],chat:null,messages:[],page:null,olderBusy:false,creatingWorkspace:false,renamingWorkspace:false};
const chatTurn={available:false,busy:false,sending:new Set(),state:null,cancellationPending:false,models:[],model:null,revision:0,checkRevision:0,checking:0,checkCount:0,dismissed:new Map()};
const modelChat=()=>stage5Offline||chatTurn.ordinary===true;
function chatModelLabel(m){
  if(!m)return 'Выбрать модель';
  if(m.is_local&&typeof m.manager_name==='string'&&typeof m.slot_id==='string'){
    const mode=['CPU','CUDA'].includes(m.execution_mode)?m.execution_mode:'—';
    const speed=Number.isFinite(m.decode_tokens_per_second)?m.decode_tokens_per_second.toFixed(1):'—';
    return m.display_name+' · '+m.manager_name+' / '+m.slot_id+' · '+mode+' · '+speed+' tok/s';
  }
  return m.display_name;
}
const isColibriTurn=r=>['COLIBRI_OFFLINE','COLIBRI_STANDARD'].includes(r?.execution_mode);
function turnScope(){return chat.workspace&&chat.chat?(chatTurn.ordinary?'webAlarm.ordinaryTurn.':'webAlarm.testTurn.')+chat.workspace+'.'+chat.chat:null}
function chatDraftKey(){return turnScope()+'.draft'}
function saveChatDraft(value){
  if(!chatTurn.ordinary||!chat.workspace||!chat.chat)return;
  try{if(value)localStorage.setItem(chatDraftKey(),value);else localStorage.removeItem(chatDraftKey())}catch(_){}
}
function readChatDraft(){
  if(!chatTurn.ordinary||!chat.workspace||!chat.chat)return '';
  try{return localStorage.getItem(chatDraftKey())||''}catch(_){return ''}
}
function turnPending(){try{return JSON.parse(localStorage.getItem(turnScope())||'null')}catch(_){return null}}

/* UI assembly boundary */
function testChatSelection(){try{return JSON.parse(localStorage.getItem(chatTurn.ordinary?'webAlarm.ordinaryChatSelection':'webAlarm.testChatSelection')||'null')}catch(_){return null}}
function turnBase(){return '/ultra/chat/workspaces/'+encodeURIComponent(chat.workspace)+'/chats/'+encodeURIComponent(chat.chat)+'/turns'}
