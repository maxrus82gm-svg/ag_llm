(()=>{
  const $=id=>document.getElementById(id);
  let current=null,busy=false;
  const labels={listener_inventory_unavailable:'Windows не подтвердил владельца TCP-порта; управление ядром недоступно',listener_mismatch:'Владелец порта не совпадает с ядром',identity_mismatch:'Принадлежность процесса не подтверждена',accepted:'Заявка принята',waiting_saved_results:'Ожидание сохранения ответов',waiting_scheduler:'Ожидание свободного планировщика',ready:'Ожидание безопасного переключения',updated:'Обновление завершено',rolled_back:'Восстановлен предыдущий выпуск',rolled_back_interrupted:'Восстановлен предыдущий выпуск',cancelled:'Заявка отменена',revoked:'Право отозвано',expired:'Срок заявки истёк',configuration_changed:'Настройки изменились',rejected:'Обновление отклонено',idle:'Нет активной заявки',available:'Доступен новый выпуск',up_to_date:'Текущая версия актуальна',installed:'Программа установлена'};
  function render(value){
    current=value||null;
    $('delivery-panel').hidden=!current;
    if(!current)return;
    $('delivery-versions').textContent='Установлен: '+(value.kit_version||'не подтверждено')+' · Доступен: '+(value.available||'не подтверждено')+' · Последняя успешная проверка: '+(value.last_success||'не выполнялась');
    $('delivery-phase').textContent=(labels[value.phase]||labels[value.result]||'Состояние не подтверждено')+(Number.isInteger(value.pending_results)?' · несохранённых ответов: '+value.pending_results:'')+(value.expires?' · срок: '+new Date(value.expires*1000).toLocaleString():'');
    $('delivery-check').disabled=busy||!value.can_update||!!value.request_id;
    $('delivery-approve').disabled=busy||!value.can_update||!value.offer||!!value.request_id;
    $('delivery-cancel').disabled=busy||!value.can_cancel;
  }
  window.renderDelivery=render;
  async function action(req){
    if(busy)return;
    busy=true;render(current);$('delivery-feedback').textContent='Выполняется…';
    try{
      const answer=await window.managerCore.command(req);
      if(answer.error)throw Error(answer.error);
      render(answer.delivery);$('delivery-feedback').textContent='Состояние получено.';
    }catch(error){$('delivery-feedback').textContent='Действие не подтверждено. Код: '+error.message+'. Проверьте источник, состояние и права.';}
    finally{busy=false;render(current);}
  }
  $('delivery-check').addEventListener('click',()=>action({op:'update-check',source:$('delivery-source').value.trim()}));
  $('delivery-approve').addEventListener('click',()=>{if(current?.offer&&confirm('Подтвердить установку подписанного выпуска '+current.offer.release+' после сохранения всех ответов?'))action({op:'update-approve',release:current.offer.release,manifest_sha256:current.offer.manifest_sha256});});
  $('delivery-cancel').addEventListener('click',()=>{if(current?.request_id)action({op:'update-cancel',request_id:current.request_id});});
})();
