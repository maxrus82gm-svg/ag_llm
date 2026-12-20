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
output={}
md=['# Контроль порядка измерений','',
    'Серия A сравнивает исходный и исправленный код, серия B выполняет обратный порядок. Основные серии нагрузочного измерения запускались отдельно от функциональной регрессии. Системный кеш Windows и фоновые процессы владельца оставались в штатном состоянии. Порядок версий в сериях A и B менялся на обратный. В каждой серии по восемь ответов для одной конфигурации и версии. Порядок можно восстановить по имени, меткам времени и командам. Времена в мс, память в МиБ. В ячейках медиана / p95 / максимум. При малых n p95 по ближайшему рангу совпадает с максимумом.','',
    'Отсчёт браузера идёт от действия, сервера от обработки запроса. Для каждой пары сверены SHA-256 и размер запроса, идентификаторы RAW и итоговое состояние. Суммы времени вложенных операций могут пересекаться. Кадры дольше 50 мс и интервал между изменениями текста измеряются раздельно. Интервал включает ожидание сервера.','']
for unit in ('M','S'):
    d=E/'runs'/unit
    out=output[unit]={}
    def check(v,name):
        rec=js(d/(name+'.json'))
        assert rec['exit']==0 and rec['layout']==v and rec['source_sha256']==pins[v]['source_sha256'],name
    md+=['## '+unit,'','| Вариант | Версия | n | Enter | Свой текст | POST | До поставщика | Первый фрагмент | Первый текст | Полный ответ | Освобождение |',
         '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for case in ('ProChromeSolo','ProChromePeer','ProEdgeSolo'):
        out[case]={}
        wires={}
        for v in versions:
            samples=[]
            for suffix in ('','Reverse'):
                name='edge'+v+'Bench'+case+suffix
                check(v,name)
                rows=records(d,name,'SERVER')
                pages=js(d/(name+'.dom.json'))
                assert len(rows)==len(pages)==8
                for i,(r,p) in enumerate(zip(rows,pages)):
                    h=(r['wire_sha256'],r['wire_bytes'])
                    assert wires.setdefault((suffix,i),h)==h
                    assert r['final']=='SUCCEEDED' and r['ids']==p['ids'] and p['copies']==1 and p['done'] and p['pair']
                    http=r['ms']
                    c=r['cost']
                    assert http['provider_post']<=http['first_byte']<=http['first_content']<=http['assistant_raw_end']
                    t=p['ms']
                    samples.append(dict(enter=t['action'],self=t['self'],post=t['post'],ready=http['saved_READY'],provider=http['provider_post'],
                        first_byte=http['first_byte'],first_content=http['first_content'],first=t['first'],full=t['full'],
                        raw=http['assistant_raw_end']-http['assistant_raw'],receipt=t['post_receipt'],settled=t['settled'],
                        writes=c['_atomic_json'][0],write_ms=c['_atomic_json'][1],syncs=c['fsync'][0],sync_ms=c['fsync'][1],
                        index=c['load_workspace_run_index'][0],index_ms=c['load_workspace_run_index'][1],
                        read_ms=c['_read_file_bounded'][1],ram=r['ram']/1048576,writer=r['writer']['process']['peak']/1048576,
                        browser=p['browser']['total']/1048576,heap=p['heap']/1048576,longframes=p['longFrames'],
                        gap=max((b-a for a,b in zip(p['changes'],p['changes'][1:])),default=0)))
            m=out[case][v]={k:stats(row[k] for row in samples) for k in samples[0]}
            m['A']={k:stats(x[k] for x in samples[:8]) for k in samples[0]}
            m['B']={k:stats(x[k] for x in samples[8:]) for k in samples[0]}
            md.append('| '+case+' | '+v+' | 16 | '+' | '.join(cell(m[k])for k in ('enter','self','post','provider','first_content','first','full','settled'))+' |')
    for keys,cols in [(('index','index_ms','writes','syncs','sync_ms','ram','writer','browser','longframes','gap'),
             'Чтения индекса | Время индекса | Записи JSON | fsync | Время fsync | Сервер | Писатель | Браузер | Долгие кадры | Интервал текста')]:
        md+=['','| Вариант | Версия | '+cols+' |','|---|---|'+'---:|'*len(keys)]
        for case in ('ProChromeSolo','ProChromePeer','ProEdgeSolo'):
            for v,m in out[case].items():
                md.append('| '+case+' | '+v+' | '+' | '.join(cell(m[k]) for k in keys)+' |')
    md+=['','| Вариант | Версия | Первый текст A | Первый текст B | Полный ответ A | Полный ответ B |','|---|---|---:|---:|---:|---:|']
    for case in ('ProChromeSolo','ProChromePeer','ProEdgeSolo'):
        for v,m in out[case].items():
            md.append('| '+case+' | '+v+' | '+' | '.join(cell(m[q][k]) for k in ('first','full') for q in ('A','B'))+' |')
    md+=['','### Выбор модели на '+unit,'',
         'Дополнительная серия с чередованием версий на каждом шаге. В обоих процессах проверены запись и перечитывание выбора. Время снято на сервере и на клиенте HTTP.','',
         '| Маршрут | Версия | n | HTTP | fsync | Сервер за вычетом fsync |','|---|---|---:|---:|---:|---:|']
    def route(r):
        a,b=r['previous'],r['selected']
        if b=='local':return 'API → Client'
        if a=='local':return 'Client → API'
        return 'Между API' if 'cloud' in (a,b) else 'Внутри одного API'
    lines=(E/('alternate-'+unit+'-Quiet.txt')).read_text('utf-8-sig').splitlines()
    for v in versions:
        assert 'ALTERNATE PIN '+v+' '+pins[v]['source_sha256'] in lines
        assert any(l.startswith(v+' ALTERNATE PASS')for l in lines)
    data=[json.loads(l[4:])for l in lines if l.startswith('ALT ')]
    assert len(data)==108
    for i in range(54):
        a,b=data[2*i:2*i+2]
        assert a['n']==b['n']==i and a['selected']==b['selected'] and a['previous']==b['previous']
        assert a['writes']==b['writes']==1 and a['build']!=b['build']
    for k in ('Внутри одного API','Между API','API → Client','Client → API'):
        for v in versions:
            rows=[r for r in data if r['build']==v and route(r)==k]
            t=dict(http=stats(r['http'] for r in rows),fsync=stats(r['fsync']for r in rows),rest=stats(r['server']-r['fsync']for r in rows))
            out.setdefault('alternating',{}).setdefault(k,{})[v]=t
            md.append('| '+k+' | '+v+' | '+str(len(rows))+' | '+' | '.join(cell(t[c])for c in t)+' |')
    md+=['','### Открытие истории на '+unit,'',
         'Отдельный замер HTTP в трёх новых процессах на том же корпусе из 2 000 записей. В первом процессе кеш приложения обнулён ещё раз, затем выполнено 100 тёплых повторов и 40 запросов страниц. Системная память файлов Windows не сбрасывалась. Эта серия выполнялась отдельно от браузерных замеров A и B.','',
         '| Фаза | Версия | n | HTTP | Файлов RAW на запрос | Чтение RAW | Память кеша |','|---|---|---:|---:|---:|---:|---:|']
    hist=records(d,'timedFinalHistory','SAMPLE')
    assert len(hist)==6
    for label,count in [('cold',3),('cold_cache',1),('warm',100),('page',40)]:
        for v in versions:
            rows=[r for h in hist if h['version']==v for r in h['rows'] if r['label']==label]
            assert len(rows)==count and all(x['reads']==(2000 if label.startswith('cold') else 0)for x in rows)
            m={k:stats(r[k] if k!='ram' else r[k]/1048576 for r in rows) for k in ['ms','reads','read_ms','ram']}
            out.setdefault('history',{}).setdefault(label,{})[v]=m
            md.append('| '+label+' | '+v+' | '+str(count)+' | '+' | '.join(cell(m[k])for k in m)+' |')
    md+=['']
    print(unit,'48 matched sends, 54 alternate, 288 read requests')
(E/'quiet.json').write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n','utf8')
(E.parent/'quiet.md').write_text('\n'.join(md)+'\n','utf8')
