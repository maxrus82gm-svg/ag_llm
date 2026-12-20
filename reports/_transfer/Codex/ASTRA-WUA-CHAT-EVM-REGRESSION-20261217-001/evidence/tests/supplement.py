"""Independent summary of the original Edge early exits and fixed supplementary series."""
import json,re
from pathlib import Path
E=Path(__file__).resolve().parents[1]
def js(f):
    return json.loads(f.read_text('utf-8-sig'))
plan=js(E/'network-supplement-plan.json')
src=js(E.parent/'sources.json')
d=E/'runs/M'
assert plan['source']==src['source_sha256']
records=[]
md=['# Контроль Edge после первичной серии','',
    'Два из десяти исходных опытов остановились на шаге post, до создания второй страницы и запланированного обрыва. Условие этого шага объединяет единственный POST, вычисленный идентификатор и видимую на двух наблюдениях собственную реплику. Невыполнение составного условия не позволяет само по себе установить, какое из трёх полей отсутствовало. В обоих случаях сервер зарегистрировал SUCCEEDED. В исходных T05 и T08 не была выполнена последующая независимая сверка всех RAW, черновика и счётчика.',
    '','[Заранее записанный план дополнительной серии](evidence/network-supplement-plan.json). Repeat использует прежний драйвер. В Trace добавлено наблюдение страницы. В Foreground дополнительно явно активируется собственная временная страница перед вводом. Условия успешного исхода и время ожидания сохранены. Исходные T05 и T08 остаются неуспешными.','',
    '| Номер | Проверка | Видимость до ввода | Состояние отправки | Итог сервера | Строка и история |','|---|---|---|---|---|---|']
for label in ['T05','T08']+[key+n for key,nums in plan['series'].items() for n in nums]:
    name='edgefinalBenchNetworkEdge'+label
    rec=js(d/(name+'.json'))
    text=(d/(name+'.txt')).read_text('utf-8-sig')
    assert rec['source_sha256']==plan['source'] and rec['label']==name
    data={'exit':rec['exit'],'label':label}
    for key in ('PRE_SEND','FRONT','SUBMIT','CONFIRMED','TIMEOUT','SERVER'):
        for row in text.splitlines():
            if row.startswith(key+' {'):
                item=json.loads(row[len(key)+1:])
                data[key]=item if key!='SERVER' else {k:item[k] for k in ('ms','final','ids','saves')}
    active=data.get('FRONT',data.get('PRE_SEND',{}))
    stage='PASS'
    frame='—'
    state=data.get('TIMEOUT',data.get('CONFIRMED',{}))
    dispatch='—' if not state else 'POST '+str(state['posts'])+', ID '+str(state['request'])+', кадры '+str(state['frames'])+', эхо '+str(state['marks'].get('self','—'))
    if rec['exit']:
        fail=re.search(r'failed at (.*?) confirms',text)
        if 'AFTER_FAILURE ' in text:data['after']=text.split('AFTER_FAILURE ',1)[1].splitlines()[0]
        stage='FAIL · '+(fail[1] if fail else 'см. журнал')
    else:
        dom=js(d/(name+'.dom.json'))
        assert dom['cdp']['reason']=='ConnectionClosed' and dom['cdp']['failed']==1 and dom['cdp']['newDocument']
        assert dom['post_count']==1 and dom['draft']==dict(cleared=True,saved=True)
        assert len(dom['terminal'])==2 and all(r['copies']==r['answer']==1 and r['fresh'] and r['cleared'] and r['ids'][-2:]==dom['ids']for r in dom['terminal'])
        assert 'COUNTS POST=1 mock=1 ledger=1 old=224 new=2 unique=226 draft=checked' in text
        frames=[dom['beforeNavigation']]+[r['frames'] for r in dom['terminal']]
        assert all(w['observed']['sidebar'] and w['observed']['history'] and not w['losses'] for w in frames)
        data['frames']=sum(w['frames']for w in frames)
        frame=str(data['frames'])+' кадров без потерь'
    records.append(data)
    md.append(f"| [{label}](evidence/runs/M/{name}.txt) | {stage} | {active.get('visible','—')} | {dispatch} | {data.get('SERVER',{}).get('final','—')} | {frame} |")
counts={k:sum(not x['exit']for x in records if x['label'].startswith(k))for k in plan['series']}
md+=['',f"Повторы исходного сценария {counts['Repeat']}/2. С наблюдением страницы {counts['Trace']}/5. С предварительной активацией {counts['Foreground']}/3. [Детальные данные](evidence/supplement.json)."]
(E/'supplement.json').write_text(json.dumps(dict(counts=counts,rows=records),indent=2,ensure_ascii=False)+'\n','utf8')
(E.parent/'edge.md').write_text('\n'.join(md)+'\n','utf8')
print(counts)
