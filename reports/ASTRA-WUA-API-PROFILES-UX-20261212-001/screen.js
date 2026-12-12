// Runs in a disposable, loopback-only process. No overrides of product functions or styles.
(async()=>{
  const args=new URLSearchParams(location.search);
  const scene=args.get('scene'),pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  const assert=(ok,label)=>{if(!ok)throw Error(label)};
  async function wait(fn,label){
    for(let i=0;i<180;i++){if(fn())return;await pause(24)}
    throw Error('timeout '+label)
  }
  async function choose(label){
    const select=$('apiOwner'),option=[...select.options].find(v=>v.textContent.endsWith(label));
    assert(option,'no owner');select.value=option.value;select.dispatchEvent(new Event('change'));
    await wait(()=>apiSession.owner&&!apiSession.waiting&&select.value===option.value,'owner')
  }
  const receipt={scene,checks:[]};
  try{
    await wait(()=>!!evm.cards,'EVM');
    await openConstructor();
    assert(externalApiState,'opening');
    if(scene==='before')await openConstructor(externalApiState.constructor.model_id);
    else if(scene==='empty'){
      assert(!$('apiOwner').value&&$('externalApiName').disabled&&!$('externalApiName').value&&!$('apiConnections').children.length,'empty');
    }else{
      await choose('Рабочий');
      assert($('externalApiName').value==='Neuropolis Cloud.ru','connection');
      await checkConstructor();assert(editor.catalog?.verified,'catalog');
      assert(!$('externalApiKey').value,'stored secret');
      if(scene==='models')$('evmTabModel').click();
      if(scene==='advanced')$('evmTabMore').click();
      if(scene==='second'){
        $('evmTabModel').click();window.opener.postMessage('ready',location.origin);return
      }
      if(scene==='chat'){
        const ids=Object.fromEntries([...editor.rows.values()].filter(r=>r.id).map(r=>[r.wire,r.id]));
        const inMenu=mid=>[...$('chatModelMenu').querySelectorAll('[data-model-id]')].some(b=>b.getAttribute('data-model-id')===mid);
        const first=editor.rows.values().next().value.id;
        $('externalApiCancel').click();await showView('chat');await openPicker();
        await wait(()=>inMenu(ids.Kimi),'chat both');
        assert(inMenu(first)&&!inMenu(ids.Qwen),'chat flags');
        assert(chatTurn.models.some(m=>m.model_id===ids.Qwen),'hidden exists in original registry');
        receipt.checks.push('ordinary chat selector includes chat and both, excludes blueprint-only');
        closePicker(false);await showView('evm');await openConstructor();
        await choose('Личный');$('externalApiCancel').click();await showView('chat');await openPicker();
        assert(!inMenu(ids.Kimi)&&!inMenu(first),'old profile filtered');
        receipt.checks.push('other profile hides prior chat options')
      }
      if(scene==='interactive'){
        const second=window.open('/?scene=second&label=remote#evm','_blank');assert(second,'new window');
        const loaded=new Promise(done=>window.addEventListener('message',e=>{
          if(e.origin===location.origin&&e.source===second&&e.data==='ready')done()
        }));
        await Promise.race([loaded,pause(4800)]);
        const sub=id=>second.document.getElementById(id);
        assert(sub('apiRows')&&!sub('evmPaneModel').hidden,'second ready');
        $('evmTabMore').click();await choose('Личный');
        await wait(()=>sub('externalApiName').value==='Личный адрес','remote selection');
        assert(!$('evmPaneMore').hidden&&!sub('evmPaneModel').hidden,'tab persistence');
        receipt.checks.push('same origin windows, changed owner and retained tabs');
        await choose('Рабочий');await wait(()=>sub('externalApiName').value==='Neuropolis Cloud.ru','second switch');
        $('evmTabConn').click();await checkConstructor();
        $('evmTabModel').click();
        document.querySelector('[aria-label="В блюпринты · DeepSeek"]').click();
        await saveConstructor();
        await wait(()=>!!editor.rows.get('DeepSeek')?.id,'add');
        await wait(()=>sub('apiRows').textContent.includes('DeepSeek'),'remote rows');
        const mid=editor.rows.get('DeepSeek').id;
        assert(apiModelVisible({model_id:mid},'blueprints')&&!apiModelVisible({model_id:mid},'chat'),'destination');
        receipt.checks.push('DeepSeek added to blueprints only');
        $('evmTabMore').click();$('externalApiTimeout').value=67;$('externalApiTimeout').dispatchEvent(new Event('input'));
        $('externalApiCancel').click();assert($('apiDecision').open,'dialog');$('apiStay').click();await pause(50);
        assert($('externalApiTimeout').value==='67','stay');
        $('externalApiCancel').click();$('apiDiscard').click();await wait(()=>$('evmSettingsWindow').hidden,'discard');
        receipt.checks.push('dirty stay and discard');
        showView('blueprint');await window.UltraBlueprint.open();
        $('bpAdd').click();
        const options=()=>[...$('bpExecutor').options];
        const deep=options().find(o=>o.textContent.includes('DeepSeek'));
        assert(deep&&deep.disabled,'blueprint entry keeps registry restriction');
        assert(options().some(o=>o.textContent.includes('Qwen'))&&!options().some(o=>o.textContent.includes('GigaChat 4')),'blueprint flags');
        const switchOther=title=>{
          sub('apiOwner').value=[...sub('apiOwner').options].find(o=>o.textContent.endsWith(title)).value;
          sub('apiOwner').dispatchEvent(new Event('change'))
        };
        switchOther('Основной');
        const available=()=>options().find(o=>o.value&&!o.disabled);
        await wait(()=>!apiSession.waiting&&available()&&!options().includes(deep),'legacy choices');
        const ref=available().value;
        $('bpExecutor').value=ref;$('bpExecutor').dispatchEvent(new Event('change'));
        $('bpInstruction').value='Keep draft';$('bpInstruction').dispatchEvent(new Event('input'));
        switchOther('Личный');
        await wait(()=>!apiSession.waiting&&options().find(o=>o.value===ref)?.disabled,'hidden pinned executor');
        assert($('bpExecutor').value===ref&&$('bpInstruction').value==='Keep draft','blueprint preserved');
        switchOther('Основной');
        await wait(()=>options().some(o=>o.value===ref&&!o.disabled),'restore executor');
        assert($('bpInstruction').value==='Keep draft','blueprint restored');
        receipt.checks.push('live blueprint picker, excluded chat-only, retained unsaved graph and bound executor');
        second.close();
      }
    }
    await pause(80);
    if(scene!=='interactive'&&scene!=='chat'){
      const w=document.querySelector('#evmSettingsWindow .evm-window');
      w.scrollTop=0;
      const pos=id=>$(id).getBoundingClientRect();
      const labels=[...w.querySelectorAll('label[for]')].filter(n=>n.getBoundingClientRect().height);
      receipt.layout={width:innerWidth,height:innerHeight,dpr:devicePixelRatio,dialog:w.getBoundingClientRect().toJSON(),
        scrollHeight:w.scrollHeight,overflow:w.scrollWidth-w.clientWidth,labels:labels.map(n=>Math.round(pos(n.htmlFor).top-n.getBoundingClientRect().bottom)),
        buttonGap:Math.round(pos('externalApiCancel').left-pos('externalApiSave').right)};
      if(scene!=='before'){
        const visible=pos('externalApiName').height;
        if(visible)Object.assign(receipt.layout,{controlHeight:visible,fieldGap:Math.round(document.querySelector('[for="externalApiName"]').getBoundingClientRect().top-pos('externalApiTemplate').bottom),columnGap:Math.round(pos('apiProtocol').left-pos('externalApiName').right)});
        assert(!receipt.layout.overflow,'horizontal overflow');
        assert(receipt.layout.labels.every(n=>n===6),'label gap');
        if(visible&&innerWidth>720)assert(receipt.layout.fieldGap===16,'field gap');
        assert(!w.textContent.includes('Демо без сети'),'demo');
      }
    }
    receipt.result='OK'
  }catch(error){receipt.error=String(error.message).slice(0,100);receipt.result='FAIL'}
  await fetch('/__offline_ux/'+args.get('label'),{method:'POST',body:JSON.stringify(receipt)})
})();
