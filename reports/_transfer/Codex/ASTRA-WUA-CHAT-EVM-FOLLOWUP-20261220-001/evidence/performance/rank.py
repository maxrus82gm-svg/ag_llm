"""Final HDD distribution. Always include all scheduled samples."""
from pathlib import Path
import math, json, statistics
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
d=E/'runs/M'
plan=js(E/'rank-plan.json')
src=js(E.parent/'sources.json')
assert plan['version']==src['source_sha256']
pins={'base':js(E/'before.json'),'done':src}
out={}
md=['# HDD · три парные серии','',
    'Медиана / p95 / максимум в мс. По [фиксированному плану](evidence/rank-plan.json) включены две ранее измеренные серии и одна дополнительная для всех вариантов. При 24 наблюдениях p95 по ближайшему рангу занимает 23-е место, при 16 он совпадал с максимумом. Исходные две серии доступны в [отдельной таблице](quiet.md).','',
    '| Вариант | Версия | n | Своя реплика | До провайдера | Первый текст | Полный ответ | Суммарно fsync | Долгие кадры |','|---|---|---:|---|---|---|---|---|---|']
names=[]
for case in ('ProChromeSolo','ProChromePeer','ProEdgeSolo'):
    signatures={}
    for v in ('base','done'):
        samples=[]
        for suffix in plan['aggregate']:
            name='edge'+v+'Bench'+case+suffix
            if suffix=='Rank':names.append(name)
            receipt=js(d/(name+'.json'))
            assert receipt['exit']==0 and receipt['source_sha256']==pins[v]['source_sha256']
            rows=records(d,name,'SERVER')
            pages=js(d/(name+'.dom.json'))
            assert len(rows)==len(pages)==8
            for i,(r,p) in enumerate(zip(rows,pages)):
                sign=(r['wire_sha256'],r['wire_bytes'])
                assert signatures.setdefault((suffix,i),sign)==sign
                assert r['final']=='SUCCEEDED' and r['ids']==p['ids'] and p['copies']==1 and p['done'] and p['pair']
                samples.append(dict(self=p['ms']['self'],provider=r['ms']['provider_post'],first=p['ms']['first'],full=p['ms']['full'],
                 sync=r['cost']['fsync'][1],frames=p['longFrames'],index=r['cost']['load_workspace_run_index'][0],writer=r['writer']['writes']))
        m=out.setdefault(case,{})[v]={k:stats(x[k] for x in samples) for k in samples[0]}
        m['series']=[dict(first=stats(x['first']for x in samples[i:i+8]),full=stats(x['full']for x in samples[i:i+8]))for i in [0,8,16]]
        assert len(samples)==24
        md.append('| '+case+' | '+v+' | 24 | '+' | '.join(cell(m[k])for k in ('self','provider','first','full','sync','frames'))+' |')
assert sorted(names)==sorted(plan['labels'])
md+=['','### Выбор модели внутри одного API','','| Версия | n | HTTP | fsync | Сервер без fsync |','|---|---:|---|---|---|']
pairs=[]
for exp in ('Final','Quiet','Reverse'):
    text=(E/('alternate-M-'+exp+'.txt')).read_text('utf-8-sig').splitlines()
    for v in ('base','done'):
        assert 'ALTERNATE PIN '+v+' '+pins[v]['source_sha256'] in text
        assert any(l.startswith(v+' ALTERNATE PASS')for l in text)
    data=[json.loads(l[4:])for l in text if l.startswith('ALT ')]
    assert len(data)==108
    for i in range(54):
        a,b=data[2*i:2*i+2]
        assert a['n']==b['n']==i and a['selected']==b['selected'] and a['previous']==b['previous']
        assert a['writes']==b['writes']==1 and a['build']!=b['build']
    pairs.extend(r for r in data if {r['previous'],r['selected']}=={'ultra','pro'})
for v in ('base','done'):
    a=[r for r in pairs if r['build']==v]
    assert len(a)==54
    m=out.setdefault('choice',{})[v]=dict(http=stats(r['http']for r in a),fsync=stats(r['fsync']for r in a),other=stats(r['server']-r['fsync']for r in a))
    md.append('| '+v+' | 54 | '+' | '.join(cell(m[k])for k in m)+' |')
md+=['','Смена модели внутри GigaChat сравнивалась с одной подтверждённой записью для каждого изменения. [Детальные показатели](evidence/rank.json). Различие малых выборок не является гарантией для другого оборудования.']
(E/'rank.json').write_text(json.dumps(out,indent=2)+'\n','utf8')
(E.parent/'hdd.md').write_text('\n'.join(md)+'\n','utf8')
print('rank checks complete')
