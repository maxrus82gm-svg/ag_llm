// Positions are offsets in a single verified snapshot, never DOM child indices.
// The server still owns order, visibility, content and access to every range.
const CHAT_ROW=140,CHAT_GAP=12;
function chatNode(id){
  return Array.from($('chatHistory').children).find(n=>n.getAttribute('data-message')===id);
}
function clearChatViewport(){
  const view=chat.viewport;
  view?.observer?.disconnect();
  chat.viewport=null;
  const nav=$('chatHistoryNav'),list=$('chatHistory');
  nav.hidden=true;list.style.paddingTop='';list.style.paddingBottom='';
  $('chatFind').value='';$('chatFindNext').textContent='Найти далее';
  $('chatFind').hidden=$('chatFindNext').hidden=$('chatLatest').hidden=true;
  text('chatPosition','');
}
function invalidateChatRanges(e){
  if(chat.viewport&&(e.httpStatus===403||e.httpStatus===404||e.chatUnavailable||e.chatTokenRejected)){
    // Keep the already displayed H83 snapshot and pending bubble intact.
    // Off-screen rows require a fresh authorized read after a denial.
    const mounted=Array.from($('chatHistory').children);
    for(const node of mounted)node.style.marginBottom='';
    chat.messages=mounted.map(node=>node.row).filter(Boolean);
    clearChatViewport();chat.page=null;$('chatOlder').hidden=true;
    return true;
  }
  return false;
}
function chatOffsets(v){
  for(let i=0;i<v.total;i++)v.y[i+1]=v.y[i]+(v.heights[i]||CHAT_ROW);
}
function chatRowAt(v,y){
  let low=0,high=v.total;
  while(high-low>1){
    const mid=(low+high)>>>1;
    if(v.y[mid]>y)high=mid;else low=mid;
  }
  return low;
}
function chatTextPoint(node,start,length=1){
  const textNode=node?.children[1]?.firstChild;
  if(textNode?.nodeType!==3||start<0||start+length>textNode.length)return null;
  const range=document.createRange();
  range.setStart(textNode,start);range.setEnd(textNode,start+length);
  return range;
}
// Remember a character at the top line, not just a pixel fraction of a long card.
function rememberChatAnchor(v){
  const box=$('chatScroll'),y=box.scrollTop||0;
  const index=chatRowAt(v,y),row=v.rows.get(index);
  if(!row||!box.clientHeight)return;
  const saved=v.saved&&v.saved.getBoundingClientRect&&v.saved.getBoundingClientRect().top<=box.getBoundingClientRect().top;
  const node=saved?v.saved:chatNode(row.message_id),body=node?.children[1];
  const anchor={index,id:saved?node.getAttribute('data-message'):row.message_id,
    offset:saved?box.getBoundingClientRect().top-node.getBoundingClientRect().top:y-v.y[index],follow:chatAtBottom(box)};
  if(!anchor.follow&&body?.firstChild?.nodeType===3){
    const top=box.getBoundingClientRect().top,rect=body.getBoundingClientRect();
    if(rect.top<top&&rect.bottom>top){
      let a=0,b=body.firstChild.length;
      while(a<b){
        const m=(a+b)>>>1;
        if(chatTextPoint(node,m).getBoundingClientRect().bottom<=top)a=m+1;else b=m;
      }
      if(a<body.firstChild.length){
        anchor.character=a;anchor.line=chatTextPoint(node,a).getBoundingClientRect().top-top;
      }
    }
  }
  v.anchor=anchor;
  try{
    if(anchor.follow)sessionStorage.removeItem(v.storage);
    else sessionStorage.setItem(v.storage,JSON.stringify(anchor));
  }catch(_){}
}
function rangePage(data){
  return Number.isSafeInteger(data.total_messages)&&data.total_messages>0&&
    Number.isSafeInteger(data.page.offset)&&data.page.offset>=0&&data.messages.length>0&&
    data.page.offset+data.messages.length<=data.total_messages&&
    typeof data.page.version==='string'&&data.page.version.length>0;
}
function addChatRows(v,data){
  data.messages.forEach((m,j)=>v.rows.set(data.page.offset+j,m));
  // Hold the original tail plus a small window of recently used pages. Search
  // walks one page at a time without retaining all matching text or markup.
  if(v.rows.size>4*CHAT_PAGE){
    const target=chatRowAt(v,$('chatScroll').scrollTop||0);
    for(const i of v.rows.keys())if(i<v.total-CHAT_PAGE&&Math.abs(i-target)>CHAT_PAGE&&
      (i<data.page.offset||i>=data.page.offset+data.messages.length))v.rows.delete(i);
  }
}
async function loadChatRange(v,offset,before=null){
  if(v!==chat.viewport||v.epoch!==chat.epoch||offset<0||offset>=v.total)return false;
  const query=before?'&before='+encodeURIComponent(before):'&offset='+offset;
  const path=turnBase().replace(/\/turns$/,'/messages?limit='+CHAT_PAGE+query);
  try{
    const data=await chatGet(path);
    if(v!==chat.viewport||v.epoch!==chat.epoch)return false;
    if(!validChatHistory(data)||data.wa_workspace_id!==chat.workspace||data.chat_id!==chat.chat||
       (data.chat&&data.chat.chat_id!==chat.chat)||new Set(data.messages.map(m=>m.message_id)).size!==data.messages.length)
      throw Error('Некорректная страница истории');
    if(!rangePage(data)||data.page.version!==v.version||data.total_messages!==v.total){
      // Imports, appends or repairs invalidate every ordinal. Re-open the tail.
      if(!chat.historyRefresh)await loadChatHistory(false);
      return false;
    }
    if(before?data.page.offset+data.messages.length!==offset+1:data.page.offset!==offset)
      throw Error('Неверная позиция истории');
    addChatRows(v,data);
    return true;
  }catch(e){
    if(v===chat.viewport&&v.epoch===chat.epoch){
      invalidateChatRanges(e);
      chatFailure(e);
    }
    return false;
  }
}
function requestChatRows(v,offset){
  if(v.loading)return;
  v.loading=true;
  if(!v.searching)text('chatPosition','Загружаем…');
  // When reading upwards, use the next known ID so one click or wheel
  // movement does not become a sequence of single-row requests.
  loadChatRange(v,offset,v.rows.get(offset+1)?.message_id).then(ok=>{
    v.loading=false;
    if(ok&&v===chat.viewport)paintChatRows(v);
  });
}
async function locateChatAnchor(v,anchor){
  // A new import can have inserted rows before this same ID. Locate it
  // through a checked cursor without walking through intervening pages.
  const path=turnBase().replace(/\/turns$/,'/messages?limit=1&before='+encodeURIComponent(anchor.id));
  try{
    const data=await chatGet(path);
    if(v!==chat.viewport||v.pendingAnchor!==anchor)return;
    if(validChatHistory(data)&&data.wa_workspace_id===chat.workspace&&data.chat_id===chat.chat&&
       data.page.version===v.version&&Number.isSafeInteger(data.page.offset)){
      const index=data.page.offset+data.messages.length;
      if(index>=0&&index<v.total)anchor.index=index;
    }
  }catch(e){
    if(v!==chat.viewport||v.pendingAnchor!==anchor)return;
    if(e.code!=='cursor_not_found'&&invalidateChatRanges(e)){chatFailure(e);return}
  }
  anchor.located=true;paintChatRows(v,anchor);
}
function paintChatRows(v,anchor=null){
  if(!v||v!==chat.viewport||v.epoch!==chat.epoch)return;
  const box=$('chatScroll'),list=$('chatHistory'),height=box.clientHeight||600;
  if(v.pendingAnchor)anchor=v.pendingAnchor;
  const follow=anchor?.follow??chatAtBottom(box);
  const y=follow?v.y[v.total]-height:anchor?v.y[anchor.index]+anchor.offset:box.scrollTop||0;
  // An old in-card offset can exceed the estimate by thousands of lines
  // after reflow. Mount the identified row before resolving that offset.
  const target=anchor&&!follow?anchor.index:chatRowAt(v,y);
  const row=v.rows.get(target),pixels=y-v.y[target];
  if(!row){
    v.pendingAnchor=anchor;
    requestChatRows(v,target);
    return;
  }
  if(!follow&&anchor?.id&&anchor.id!==row.message_id&&!anchor.located){
    if(!anchor.locating){
      anchor.locating=true;v.pendingAnchor=anchor;
      locateChatAnchor(v,anchor);
    }
    return;
  }
  v.pendingAnchor=null;
  let first=target,last=target;
  const center=anchor&&!follow&&!v.heights[target]?v.y[target]:y;
  const lower=chatRowAt(v,center-height),upper=chatRowAt(v,center+2*height);
  while(first>lower&&target-first<16&&v.rows.has(first-1))first--;
  while(last<upper&&last-first<63&&v.rows.has(last+1))last++;
  // Preserve focused copy buttons and the browser selection on retained nodes.
  const mounted=new Map(Array.from(list.children,n=>[n.getAttribute('data-message'),n]));
  const nodes=[];
  for(let i=first;i<=last;i++){
    const m=v.rows.get(i);
    let node=mounted.get(m.message_id);
    if(!node||node.row!==m){
      node=chatMessage(m);node.row=m;
      node.setAttribute('aria-posinset',i+1);node.setAttribute('aria-setsize',v.total);
    }
    nodes.push(node);
  }
  if(chat.echo)nodes.push(chat.echo);
  if(v.saved)nodes.push(v.saved);
  if(list.insertBefore){
    const keep=new Set(nodes);
    for(const n of Array.from(list.children))if(!keep.has(n)){v.observer?.unobserve(n);n.remove()}
    let prev=null;
    for(const node of nodes){
      const next=prev?prev.nextSibling:list.firstChild;
      if(next!==node)list.insertBefore(node,next);
      prev=node;
    }
  }else list.replaceChildren(...nodes);
  let resized=false;
  for(let i=first;i<=last;i++){
    const node=nodes[i-first],h=node.getBoundingClientRect?.().height;
    if(h>0&&h+CHAT_GAP!==v.heights[i]){v.heights[i]=h+CHAT_GAP;resized=true}
    v.observer?.observe(node);
  }
  if(resized)chatOffsets(v);
  list.style.paddingTop=v.y[first]+'px';
  // Trailing space must precede the provisional echo, which is not yet a RAW.
  for(let i=first;i<=last;i++)nodes[i-first].style.marginBottom=i===last?v.y[v.total]-v.y[last+1]+'px':'';
  if(follow)box.scrollTop=box.scrollHeight;
  else{
    if(anchor?.id===row.message_id&&Number.isSafeInteger(anchor.character)&&Number.isFinite(anchor.line)){
      const range=chatTextPoint(nodes[target-first],anchor.character);
      if(range)box.scrollTop+=range.getBoundingClientRect().top-box.getBoundingClientRect().top-anchor.line;
      else box.scrollTop=v.y[target]+anchor.offset;
    }else{
      // Removing cards can temporarily clamp scrollTop before the new
      // padding is applied, even when every height was already known.
      box.scrollTop=v.y[target]+pixels;
    }
  }
  $('chatLatest').hidden=chatAtBottom(box);
  if(!v.searching&&!$('chatFind').value)text('chatPosition','');
  rememberChatAnchor(v);
  v.paintedTop=box.scrollTop;
  if(last<upper&&!v.rows.has(last+1))requestChatRows(v,last+1);
}
function queueChatPaint(v,resize=false){
  if(!v||v!==chat.viewport)return;
  v.resize=v.resize||resize;
  if(v.queued)return;
  v.queued=true;
  window.requestAnimationFrame(()=>{
    v.queued=false;
    const box=$('chatScroll');
    if(v!==chat.viewport||!box.clientWidth)return;
    if(v.match?.pin&&v.paintedTop===box.scrollTop)v.match.top=box.scrollTop;
    const widthChanged=box.clientWidth!==v.width;
    if(widthChanged){
      v.width=box.clientWidth;v.heights.fill(0);chatOffsets(v);
    }
    // A thumb jump can occur after ResizeObserver queued this frame but
    // before the scroll event. Never replay a stale tail anchor over it.
    const moved=box.scrollTop!==v.paintedTop;
    const leftTail=v.anchor?.follow&&box.scrollTop<v.paintedTop&&!chatAtBottom(box);
    const jumped=moved&&!widthChanged&&!v.pendingAnchor&&!v.rows.has(chatRowAt(v,box.scrollTop));
    if(leftTail||jumped){
      v.pendingAnchor=null;
      v.scrolling=true;
      if(v.match)v.match.pin=false;
    }
    let anchor=(v.resize||widthChanged)&&!v.scrolling&&!v.saved?v.anchor:null;
    if(!v.scrolling&&(v.resize||widthChanged)&&v.match?.pin&&$('chatFind').value===v.match.term){
      const m=v.match;
      anchor={index:m.index,id:m.id,offset:0,follow:false,character:m.pos,line:box.clientHeight/3};
    }
    v.resize=v.scrolling=false;
    paintChatRows(v,anchor);
  });
}
function startChatViewport(data,older,pending,follow){
  const old=chat.viewport,box=$('chatScroll');
  const storage='chat.reading.'+turnScope();
  // An older page can arrive after scrollTop changed but before the scroll
  // event or its animation frame. Capture that position on the old layout.
  if(old&&!follow&&old.paintedTop!==box.scrollTop&&!old.pendingAnchor)rememberChatAnchor(old);
  let anchor=follow?null:old?.anchor;
  if(chat.openingHistory){
    try{anchor=JSON.parse(sessionStorage.getItem(storage))}catch(_){}
  }
  if(!older||!old){
    old?.observer?.disconnect();
    const total=data.total_messages;
    const v=chat.viewport={epoch:chat.epoch,version:data.page.version,storage,total,rows:new Map(),
      y:new Float64Array(total+1),heights:new Float64Array(total),width:box.clientWidth};
    chatOffsets(v);
    if(window.ResizeObserver){
      v.observer=new window.ResizeObserver(()=>queueChatPaint(v,true));
      v.observer.observe(box);
    }
    // Keep the mounted rows until the new range is ready to paint.
    // Clearing them first resets scrollTop and can expose a blank frame.
    chat.echo=null;$('chatFindNext').textContent='Найти далее';
  }
  const v=chat.viewport;
  addChatRows(v,data);
  if(chatTurn.ordinary&&(!older||pending?.userId))chatEcho(pending);
  $('chatHistoryNav').hidden=$('chatFind').hidden=$('chatFindNext').hidden=false;
  $('chatOlder').hidden=!chat.page?.has_more;
  if(!Number.isSafeInteger(anchor?.index)||anchor.index<0||!Number.isFinite(anchor.offset)||typeof anchor.id!=='string')anchor=null;
  if(anchor){
    const known=data.messages.findIndex(row=>row.message_id===anchor.id);
    anchor={...anchor,index:known>=0?data.page.offset+known:Math.min(anchor.index,v.total-1),locating:false,located:false};
  }
  if(anchor&&!v.rows.has(anchor.index)){
    if(!old||old.epoch!==v.epoch||!$('chatHistory').children.length)paintChatRows(v,{follow:true});
    v.anchor=anchor;
  }
  paintChatRows(v,anchor||{follow:true});
}
async function findChatText(){
  const v=chat.viewport,field=$('chatFind'),button=$('chatFindNext'),term=field.value;
  if(!v||!term){text('chatPosition','');field.focus();return}
  if(v.searching){v.searching=null;button.textContent='Найти далее';text('chatPosition','');return}
  const ticket=v.searching={};
  const current=()=>v===chat.viewport&&v.searching===ticket&&field.value===term;
  button.textContent='Остановить поиск';
  const previous=v.match?.term===term?v.match:null;
  // Keep offsets and counts only. Pages can be evicted during a complete scan.
  let first=null,next=null,count=0,skipped=false;
  try{
    for(let i=0;i<v.total;i++){
      if(!current())return;
      if(!v.rows.has(i)){
        text('chatPosition','Поиск… '+(i+1)+' / '+v.total);
        if(!await loadChatRange(v,i)||!current())return;
      }
      const m=v.rows.get(i);
      if(!m||m.too_large_for_page){skipped=true;continue}
      for(let pos=m.text.indexOf(term);pos!==-1;pos=m.text.indexOf(term,pos+term.length)){
        count++;
        if(!first)first={index:i,id:m.message_id,pos,ordinal:count};
        if(!next&&previous&&(i>previous.index||i===previous.index&&pos>previous.pos))
          next={index:i,id:m.message_id,pos,ordinal:count};
        if(count%8192===0){await new Promise(r=>setTimeout(r,0));if(!current())return}
      }
    }
    const match=next||first;
    if(!match){text('chatPosition',skipped?'Нет в доступном тексте':'Не найдено');return}
    if(!v.rows.has(match.index)&&!await loadChatRange(v,match.index))return;
    if(!current()||v.rows.get(match.index)?.message_id!==match.id)return;
    const box=$('chatScroll');
    v.pendingAnchor=null;v.scrolling=false;
    v.match={...match,term,pin:true};
    paintChatRows(v,{index:match.index,id:match.id,offset:0,follow:false,character:match.pos,line:box.clientHeight/3});
    const range=chatTextPoint(chatNode(match.id),match.pos,term.length);
    if(range){
      const selection=window.getSelection();
      selection.removeAllRanges();selection.addRange(range);
      box.scrollTop+=range.getBoundingClientRect().top-box.getBoundingClientRect().top-box.clientHeight/3;
      v.paintedTop=v.match.top=box.scrollTop;rememberChatAnchor(v)
    }
    text('chatPosition',match.ordinal+' из '+count+(skipped?' · доступный текст':''));
  }finally{
    if(v===chat.viewport&&v.searching===ticket){v.searching=null;button.textContent='Найти далее'}
  }
}
