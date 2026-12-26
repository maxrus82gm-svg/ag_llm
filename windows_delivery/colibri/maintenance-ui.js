(() => {
  const refresh = document.getElementById('maintenance-refresh');
  const area = document.getElementById('maintenance-nodes');
  if (!refresh || !area) return;
  const labels = {idle:'Свободен', accepted:'Принято', waiting_saved_results:'Ожидание сохранения ответов',waiting_scheduler:'Ожидание подтверждения занятости',ready:'Завершение работ и перезапуск',updated:'Обновлено',rolled_back:'Восстановлена версия А',revoked:'Право отозвано',expired:'Срок истёк',cancelled:'Отменено',unavailable:'Нет связи'};
  async function send(data) {
    const s = await fetch('/api/session').then(r=>r.json());
    const r = await fetch('/api/maintenance',{method:'POST',headers:{'Content-Type':'application/json','X-Ultra-CSRF':s.csrf},body:JSON.stringify(data)});
    if (!r.ok) throw Error((await r.json()).error || 'Отказ');
  }
  async function render() {
    try {
      const {managers} = await fetch('/api/maintenance').then(r=>r.json());
      area.replaceChildren();
      for (const node of managers) {
        const row=document.createElement('div'); const text=document.createElement('span');
        text.textContent=node.manager_id+': '+(labels[node.phase]||node.phase);
        row.append(text);
        if (node.can_update && node.offer && !node.request) {
          const button=document.createElement('button');button.textContent='Установить после завершения задач';
          button.onclick=async()=>{if(!confirm('Подтвердить обновление выбранного Менеджера?'))return;button.disabled=true;
            try{await send({manager_id:node.manager_id,operation:'request',id:crypto.randomUUID().replaceAll('-',''),release:node.offer.release,manifest_sha256:node.offer.manifest_sha256});await render();}catch(e){text.textContent+=' — '+e.message;button.disabled=false;}};
          row.append(button);
        }
        if(node.can_update&&node.request){const b=document.createElement('button');b.textContent='Отменить';b.onclick=async()=>{try{await send({manager_id:node.manager_id,operation:'cancel',id:node.request.id});await render();}catch(e){text.textContent+=' — '+e.message;}};row.append(b);}
        area.append(row);
      }
    }catch(e){area.textContent='Состояние обновлений неизвестно';}
  }
  refresh.onclick=render;render();setInterval(render,5000);
})();
