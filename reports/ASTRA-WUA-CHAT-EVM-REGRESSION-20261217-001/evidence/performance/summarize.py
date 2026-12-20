"""Recompute paired samples from the scrubbed receipts. No server starts or calls."""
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
versions=('base','final')
pins={'base':js(E/'before.json'),'final':js(E.parent/'sources.json')}
output={}
md=['# Физические замеры до и после','',
    'Стенды Windows STANDARD с имитаторами API и Client. В ячейках медиана / p95 / максимум. Время в миллисекундах. Перцентиль взят по ближайшему рангу. При малых выборках он совпадает с максимумом. Исходная версия H90 и окончательный срез сопоставлены по контрольным суммам. Холодное открытие означает новый процесс с новым браузерным профилем. Системный кеш Windows принудительно не очищался.','',
    'Первые точки интерфейса отсчитываются от Enter, серверные от начала обработки HTTP. Время обычного показа и подтверждения разделено. Ожидание имитатора одинаковое. Все переключения требуют записи на диск. Испытания с задержкой и отказом диска проходят отдельно от замеров.','']
for unit in (sys.argv[1:] or ['M','S']):
    d=E/'runs'/unit
    def check(v,name):
        receipt=js(d/(name+'.json'))
        assert receipt['exit']==0,name
        assert receipt['layout']==v
        assert receipt['source_sha256'] in (pins[v]['source_sha256'],pins[v]['files']['web_alarm/ui.py']['bytes_sha256']),name
    first={}
    wire={}
    out=output[unit]={}
    prefix='HDD' if unit=='M' else 'SSD'
    md+=['## '+prefix+' '+unit,'','| Вариант | Версия | n | Свой текст | До поставщика | Первый фрагмент | Первый текст | Весь ответ | Запись RAW | Квитанция | Ввод готов |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for case,label in [('ProChromeSolo','Chrome'),('ProChromePeer','Chrome + соседний чат'),('ProEdgeSolo','Edge')]:
        for v in versions:
            name='edge'+v+'Bench'+case
            check(v,name)
            rows=records(d,name,'SERVER')
            pages=js(d/(name+'.dom.json'))
            assert len(rows)==len(pages)==8
            signatures=[(r['wire_sha256'],r['wire_bytes'])for r in rows]
            assert wire.setdefault(case,signatures)==signatures
            samples=[]
            for data,dom in zip(rows,pages):
                assert data['final']=='SUCCEEDED' and data['ids']==dom['ids'] and dom['copies']==1 and dom['done'] and dom['pair']
                http=data['ms']
                ui=dom['ms']
                cost=data['cost']
                assert http['provider_post']<=http['first_byte']<=http['first_content']<=http['assistant_raw_end']
                samples.append(dict(enter=ui['action'],self=ui['self'],post=ui['post'],ready=http['saved_READY'],provider=http['provider_post'],
                     first_byte=http['first_byte'],first_content=http['first_content'],first=ui['first'],full=ui['full'],
                     raw=http['assistant_raw_end']-http['assistant_raw'],receipt=ui['post_receipt'],settled=ui['settled'],
                     writes=cost['_atomic_json'][0],write_ms=cost['_atomic_json'][1],syncs=cost['fsync'][0],sync_ms=cost['fsync'][1],
                     index=cost['load_workspace_run_index'][0],ram=data['ram']/1048576,writer=data['writer']['process']['peak']/1048576,
                     browser=dom['browser']['total']/1048576,heap=dom['heap']/1048576,longframes=dom['longFrames'],
                     text_change_interval=max((b-a for a,b in zip(dom['changes'],dom['changes'][1:])),default=0)))
            metrics={k:stats(row[k]for row in samples) for k in samples[0]}
            if 'Peer' in case:
                metrics['peer_ms']=stats(ms for data in rows for ms in data['peer_ms'])
            out.setdefault(case,{})[v]=metrics
            md+=['| '+label+' | '+('до' if v=='base' else 'после')+' | 8 | '+' | '.join(cell(metrics[k])for k in ('self','provider','first_content','first','full','raw','receipt','settled'))+' |']
    md+=['','| Вариант | Версия | Чтения индекса | Записи JSON | fsync | Время fsync | Сервер, МиБ | Писатель, МиБ | Браузер, МиБ | Кадры > 50 мс |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for case in ('ProChromeSolo','ProChromePeer','ProEdgeSolo'):
        for v in versions:
            metrics=out[case][v]
            md.append('| '+case+' | '+('до' if v=='base' else 'после')+' | '+' | '.join(cell(metrics[k])for k in ('index','writes','syncs','sync_ms','ram','writer','browser','longframes'))+' |')
    md+=['','Счётчики относятся к потоку отправки. Отдельный процесс записи черновика имеет собственные счётчики. Подробные значения, время первого байта и чтение соседнего чата — в metrics.json.','',
         '| Открытие 2 000 сообщений | Версия | n | Холодное | F5 | Ползунок |',
         '|---|---|---:|---:|---:|---:|']
    for app in ('Chrome','Edge'):
        for v in versions:
            name='edge'+v+'BenchOpen'+app
            check(v,name)
            result=js(d/(name+'.dom.json'))
            assert all(result[k]['tail'] and result[k]['count']==50 for k in ('cold','reload'))
            assert result['jump']['requests']==1
            out.setdefault('open'+app,{})[v]=result
            md.append('| '+app+' | '+('до' if v=='base' else 'после')+' | 1 | '+' | '.join(str(round(result[k]['ms'],2)) for k in ('cold','reload','jump'))+' |')
    md+=['','| Браузер и переключение | Версия | n | От выбора до подтверждения | HTTP |',
          '|---|---|---:|---:|---:|']
    for app in ('Chrome','Edge'):
        for v in versions:
            groups={}
            for is_local in (False,True):
                name=('virtual'+v+'FlowLongDraft'+app if is_local else 'edge'+v+'BenchSwitch'+app+'LongDraft')
                check(v,name)
                switches=records(d,name,'SWITCH_TIME')
                assert len(switches)==(6 if is_local else 11)
                prev='cloud'
                for i,x in enumerate(switches):
                    if is_local:
                        route='API → Client' if x['route']=='local' else 'Client → API'
                    else:
                        provider='cloud' if x['mid'].startswith('cloudru_') else 'native'
                        route='внутри API' if prev==provider else 'между API'
                        prev=provider
                    label=route+(' · большой' if i>=(2 if is_local else 3) else ' · короткий')
                    groups.setdefault(label,[]).append(x)
                assert all(len(x['http'])==1 for x in switches)
            for label,rows in groups.items():
                timing=dict(click=stats(x['click']for x in rows),http=stats(x['http'][0]for x in rows))
                out.setdefault('switch_'+app,{}).setdefault(label,{})[v]=timing
                md.append('| '+app+' · '+label+' | '+('до' if v=='base' else 'после')+' | '+str(len(rows))+' | '+cell(timing['click'])+' | '+cell(timing['http'])+' |')
    alt=E/('alternate-'+unit+'-Final.txt')
    lines=alt.read_text('utf-8-sig').splitlines()
    for v in versions:
        assert 'ALTERNATE PIN '+v+' '+pins[v]['source_sha256'] in lines
        assert any(l.startswith(v+' ALTERNATE PASS')for l in lines)
    data=[json.loads(l[4:])for l in lines if l.startswith('ALT ')]
    assert len(data)==108
    for i in range(54):
        a,b=data[2*i:2*i+2]
        assert a['n']==b['n']==i and a['selected']==b['selected'] and a['previous']==b['previous']
        assert a['writes']==b['writes']==1 and a['build']!=b['build']
    md+=['','Попеременный контроль на двух копиях. В каждом из 54 шагов меняется порядок версий. Получение подтверждения включает принудительную запись. По завершении проверены сохранённый ID, отсутствие побочных отправок и начислений.','',
          '| Маршрут | Версия | n | HTTP | fsync | Сервер без fsync |','|---|---|---:|---:|---:|---:|']
    def route(r):
        a,b=r['previous'],r['selected']
        if b=='local':return 'API → Client'
        if a=='local':return 'Client → API'
        return 'Между API' if 'cloud' in (a,b) else 'Внутри одного API'
    for k in ('Внутри одного API','Между API','API → Client','Client → API'):
        for v in versions:
            rows=[r for r in data if r['build']==v and route(r)==k]
            t=dict(http=stats(r['http'] for r in rows),fsync=stats(r['fsync']for r in rows),rest=stats(r['server']-r['fsync']for r in rows))
            out.setdefault('alternating',{}).setdefault(k,{})[v]=t
            md.append('| '+k+' | '+('до' if v=='base' else 'после')+' | '+str(len(rows))+' | '+' | '.join(cell(t[c])for c in t)+' |')
    md+=['']
    print(unit,'24 matching wires, 54 alternating pairs')
target='metrics' if not sys.argv[1:] else 'partial_metrics'
(E/(target+'.json')).write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
if target=='metrics':
    (E.parent/'timings.md').write_text('\n'.join(md)+'\n',encoding='utf8')
