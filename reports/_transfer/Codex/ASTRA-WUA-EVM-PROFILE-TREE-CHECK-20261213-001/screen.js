// Headless OFFLINE UI exercise, injected only in the throwaway server after the product scripts.
(async()=>{
 const $=id=>document.getElementById(id), args=new URLSearchParams(location.search);
 const scene=args.get('scene'),pause=ms=>new Promise(r=>setTimeout(r,ms));
 const receipt={scene,checks:[]};
 function assert(ok,label){if(!ok)throw Error(label);receipt.checks.push(label)}
 async function wait(fn,label){
   for(let i=0;i<220;i++){if(fn())return;await pause(24)}
   throw Error('timeout '+label)
 }
 function click(n){if(!n||n.disabled)throw Error('disabled or missing '+(n?.id||n?.title||''));n.click()}
 async function choose(label,id='treeOwner'){
   const sel=$(id),opt=[...sel.options].find(v=>v.textContent.endsWith(label));if(!opt)throw Error('owner');
   sel.value=opt.value;sel.dispatchEvent(new Event('change'));
   await wait(()=>apiSession.owner===opt.value&&!apiSession.waiting,'selection');
 }
 try{
   await wait(()=>evm.cards&&apiSession.directory,'EVM');
   let surface=$('evmApiCol');
   if(scene==='empty'){
     click($('apiDirectory'));
     await wait(()=>externalApiState,'opening');
     assert($('apiTabs').hidden&&$('externalApiPanel').hidden&&!$('apiOwner').value,'no foreign data');
     surface=document.querySelector('.api-window')
   }else if(scene==='remote'){
     await wait(()=>apiSession.owner==='main','initial');
     await openConstructor(null,'conn',false,'cloudru-default');
     $('externalApiName').value='Cloud · окно 2';$('externalApiName').dispatchEvent(new Event('input'));
     window.opener.postMessage('ready',location.origin);
     return
   }else{
     await choose('Основной');
     await wait(()=>document.querySelectorAll('.api-branch').length===2,'two branches');
     const get=pid=>document.querySelector('.api-branch[data-profile="'+pid+'"]');
     const cloud=()=>get('cloudru-default'),native=()=>get('gigachat-default');
     const show=el=>{const b=el.querySelector('.branch-toggle');if(b.getAttribute('aria-expanded')!=='true')click(b)};
     show(cloud());show(native());
     assert(!cloud().querySelector('.branch-items').hidden&&!native().querySelector('.branch-items').hidden,'both open');
     const card=()=>cloud().querySelector('[data-connection*="gigachat4_708b"]');
     if(scene==='expanded')click(card().querySelector('.copen'));
     if(['connection','models','advanced'].includes(scene)){
       click(cloud().querySelector('.branch-settings'));
       await wait(()=>editor.profile==='cloudru-default'&&!apiSession.waiting,'open settings');
       surface=document.querySelector('.api-window');
       if(scene==='models'){
         click($('apiCheck'));await wait(()=>editor.catalog?.verified,'catalog');
         assert(evm.tab==='model'&&$('apiRows').children[0].querySelectorAll('input').length===4,'add and three masks')
       }
       if(scene==='advanced')click($('evmTabMore'));
     }else if(['preview','success','error'].includes(scene)){
       click(card().querySelector('.model-play'));
       surface=document.querySelector('#evmCheckWindow .evm-window');
       assert($('checkMessage').textContent===evm.window.preview.message,'exact preview');
       if(scene!=='preview'){
         window.confirm=()=>true; // dialog response in synthetic tests only
         click($('evmCheckSend'));
         await wait(()=>!evm.checking&&$('evmCheckOutput').textContent.includes('ИМИТАЦИЯ'),'OFFLINE response');
         assert($('evmCheckOutput').textContent.includes(scene==='success'?'Успешная проба':'Ошибка пробы'),'classified');
         assert(!card().querySelector('[data-api^="green"]'),'no false confirmation')
       }
     }else if(scene==='sync'){
       const second=window.open('/?scene=remote#evm','_blank');assert(second,'peer');
       await new Promise(resolve=>window.addEventListener('message',e=>{
         if(e.origin===location.origin&&e.source===second&&e.data==='ready')resolve()
       }));
       await choose('Личный');
       const sub=id=>second.document.getElementById(id);
       await wait(()=>sub('apiDecision').open,'decision');
       click(sub('apiDecisionSave'));
       await wait(()=>sub('apiOwner').value===apiSession.owner&&sub('externalApiName').value==='Личный адрес','remote selection');
       await wait(()=>apiSession.directory.profiles['cloudru-default'].title==='Cloud · окно 2','saved A');
       assert($('treeOwner').value===sub('apiOwner').value&&sub('treeOwner').value===apiSession.owner,'same B after save');
       receipt.windows=[$('treeOwner').selectedOptions[0].textContent,sub('apiOwner').selectedOptions[0].textContent];
       // A DOM snapshot of window 2, laid out next to window 1 only in the evidence scene.
       const pane=second.document.querySelector('.api-window').cloneNode(true);
       pane.querySelectorAll('select').forEach(n=>{if(n.id&&sub(n.id))n.value=sub(n.id).value});
       const box=document.createElement('div');box.style='position:fixed;inset:0;z-index:10000;display:grid;grid-template-columns:1fr 1.6fr;gap:24px;padding:24px;background:#101a24;align-items:start';
       box.append(surface.cloneNode(true),pane);document.body.append(box);surface=box;second.close();
     }
   }
   if(['tree','expanded','folded'].includes(scene)){
     const panel=$('evmView');
     if(panel.scrollHeight>panel.clientHeight)panel.scrollTop+=surface.getBoundingClientRect().top-panel.getBoundingClientRect().top-12;
     else window.scrollBy(0,surface.getBoundingClientRect().top-document.querySelector('.top').getBoundingClientRect().height-12)
   }
   await pause(125);
   const rect=surface.getBoundingClientRect();
   receipt.layout={dialog:rect.toJSON(),dpr:devicePixelRatio,width:innerWidth,height:innerHeight,
     overflow:surface.scrollWidth-surface.clientWidth};
   assert(receipt.layout.overflow<=1,'no horizontal overflow');
   assert(!JSON.stringify(localStorage).includes('OFFLINE-CLOUDRU-'),'storage clean');
   receipt.result='OK'
 }catch(error){receipt.error=String(error.message).slice(0,100);receipt.result='FAIL'}
 await fetch('/__offline_ux/'+args.get('label'),{method:'POST',body:JSON.stringify(receipt)})
})();
