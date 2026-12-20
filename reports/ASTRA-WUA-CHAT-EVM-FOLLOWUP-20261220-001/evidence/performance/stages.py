"""Recalculate the ordered physical pairs and process-cold HTTP tests."""
from pathlib import Path
import math, json, statistics, sys
E=Path(__file__).resolve().parents[1]
def js(f):
    return json.loads(f.read_text('utf-8-sig'))
def records(d,name,field):
    content=(d/(name+'.txt')).read_text('utf-8-sig')
    return [json.loads(s[len(field)+1:]) for s in content.splitlines() if s.startswith(field+' ')]
def stats(xs):
    a=sorted(xs)
    assert a
    return dict(n=len(a),p50=round(statistics.median(a),2),
                p95=round(a[math.ceil(.95*len(a))-1],2),max=round(a[-1],2))
def cell(s):
    return f"{s['p50']:g} / {s['p95']:g} / {s['max']:g}"
versions=('base','done')
pins={'base':js(E/'before.json'),'done':js(E.parent/'sources.json')}
out={}
md=['# На каких этапах возникала задержка','',
    'Этапы обеих контрольных серий сопоставлены по одному и тому же запросу и виду ответа. В ячейках медиана / p95 / максимум, мс. Раздельно учтены короткие и длинные ответы. Поставщик имитирует выдачу фрагментов по расписанию. Полное время включает ожидание этих фрагментов.','',
    'Серверные точки отсчитываются от входа HTTP. Время первого и полного текста измеряет браузер от действия. Разности вычислены только между метками одних часов. Последняя колонка показывает время от последнего фрагмента до выдачи подтверждения на сервере. Браузер может показать полный текст раньше подтверждения.','']
for unit in ('M','S'):
    d=E/'runs'/unit
    md+=['## '+unit,'','| Вариант | Версия | Тип | n | Первый текст | Полный текст | До поставщика | Выдача фрагментов | До подтверждения |',
         '|---|---|---|---:|---:|---:|---:|---:|---:|']
    lines=[]
    for case in ('ProChromeSolo','ProChromePeer','ProEdgeSolo'):
        for v in versions:
            samples=[]
            for suffix in ('','Reverse'):
                name='edge'+v+'Bench'+case+suffix
                rows=records(d,name,'SERVER')
                pages=js(d/(name+'.dom.json'))
                assert len(rows)==len(pages)==8
                for i,(r,p) in enumerate(zip(rows,pages)):
                    h=r['ms']; b=p['ms']
                    writes=r['writes']
                    assert h['provider_post']<=h['first_content']<=h['last_content']<=h['http_out']
                    samples.append(dict(trial=('B' if suffix else 'A')+str(i+1),long=r['case']['long'],wire=r['wire_sha256'],first=b['first'],full=b['full'],
                        post=h['provider_post'],emit=h['last_content']-h['first_content'],finish=h['http_out']-h['last_content'],
                        beforeWrites=sum(cost for label,start,cost in writes if start<h['provider_post']),
                        afterWrites=sum(cost for label,start,cost in writes if start>=h['last_content']),
                        beforeCount=sum(start<h['provider_post'] for label,start,cost in writes),sync=r['cost']['fsync'][1],
                        index=r['cost']['load_workspace_run_index'][1],account=h['account_end']-h['account'],
                        raw=h['assistant_raw_end']-h['assistant_raw'],evm=h['evm_end']-h['evm'],
                        terminal=h['saved_SUCCEEDED']-h['last_content'],writer=r['writer']['writes'],
                        early=b['full']<b['post_receipt'],cpu=r['cpu_ms']))
            out.setdefault(unit,{}).setdefault(case,{})[v]=samples
            for flag in (True,False):
                a=[r for r in samples if r['long']==flag]
                assert len(a)==8
                md.append('| '+case+' | '+v+' | '+('длинный'if flag else 'короткий')+' | 8 | '+' | '.join(cell(stats(r[k]for r in a))for k in ('first','full','post','emit','finish'))+' |')
            worst=max(samples,key=lambda r:r['first'])
            lines.append('| '+case+' | '+v+' | '+' | '.join(cell(stats(r[k]for r in samples))for k in ('beforeCount','beforeWrites','afterWrites','sync','index','writer'))+
                         ' | '+str(sum(r['early']for r in samples))+'/16 | '+worst['trial']+' · '+str(round(worst['first']))+' / '+str(round(worst['sync']))+' |')
    md+=['','Число вызовов и длительность _atomic_json и _replace_verified охватывают запись с проверкой на пути запроса. Время fsync для всего запроса входит в часть этих операций, складывать колонки нельзя. Номер худшего опыта обозначает серию и позицию от 1 до 8. Счётчик писателя относится к отдельному процессу сохранения черновика.','',
         '| Вариант | Версия | Вызовы записи до поставщика | Время записей до | Время записей после потока | fsync всего | Индекс | Записи писателя | Полный текст до квитанции | Худший первый текст / fsync всего |',
         '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|',*lines,'']
    for case,pair in out[unit].items():
        assert [x['wire']for x in pair['base']]==[x['wire']for x in pair['done']]
md+=['[Исходные вычисления по каждому ответу](evidence/stages.json) включают время учёта, записи ответа, подтверждения Turn и публикации в EVM.']
(E/'stages.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8')
(E.parent/'stages.md').write_text('\n'.join(md)+'\n','utf8')
