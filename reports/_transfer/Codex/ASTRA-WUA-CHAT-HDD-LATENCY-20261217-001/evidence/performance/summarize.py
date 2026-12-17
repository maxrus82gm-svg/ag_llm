"""Verify matching synthetic requests and summarize browser/server timings."""
from pathlib import Path
import json
import math
import statistics

E = Path(__file__).resolve().parents[1]
R = E.parent
P = E / 'runs'
plan = json.loads((E/'paired-plan.json').read_bytes())
past = json.loads((E/'before.json').read_bytes())
present = json.loads((E/'storage-after.json').read_bytes())
assert past['source_sha256']==plan['history'] and present['source_sha256']==plan['candidate']
builds = {'before': past, 'finalfix': present}

def read(name, suffix='.txt'):
    return (P/(name+suffix)).read_text('utf-8-sig')

def json_read(name, suffix='.json'):
    return json.loads(read(name,suffix))

def rows(name, key):
    return [json.loads(line[len(key)+1:]) for line in read(name).splitlines() if line.startswith(key+' ')]

def assert_pass(name, build, *, flow=False):
    j=json_read(name)
    assert not j['exit'] and j['layout']==build,(name,j['exit'])
    pin=builds[build]
    expected = pin['files']['web_alarm/ui.py']['bytes_sha256'] if flow else pin['source_sha256']
    assert j['source_sha256']==expected,name

def stats(values):
    xs=sorted(values)
    return dict(n=len(xs),median=round(statistics.median(xs),2),p95=round(xs[math.ceil(.95*len(xs))-1],2))

def cell(metrics):
    return f'{metrics["median"]:g} / {metrics["p95"]:g}'

results={'turns':{},'switch':{},'flow':{}}
wires={}
for mode,trial,*order in plan['order']:
    for build in order:
        if mode==2:
            name='virtual'+build+trial
            assert_pass(name,build,flow=True)
            data=rows(name,'SWITCH_TIME')
            assert len(data)==6 and [x['route'] for x in data]==['local','api']*3,name
            assert 'POST COUNTS 2 1' in read(name) and 'PASS 6 unique RAW, 3 attempts, 21 synthetic tokens' in read(name)
            group='Chrome' if trial.endswith('Chrome') else 'Edge'
            items=results['flow'].setdefault(group,{}).setdefault(build,[])
            items.extend(data)
            continue
        name='edge'+build+'Bench'+trial
        assert_pass(name,build)
        group='Chrome' if 'Chrome' in trial else 'Edge'
        if mode==1:
            raw=rows(name,'SWITCH_TIME')
            assert len(raw)==11 and all(len(x['http'])==1 and x['click']>0 for x in raw),name
            stats_scoped=rows(name,'SCOPES')
            assert len(stats_scoped)==1 and len(stats_scoped[0])==11
            assert 'VERIFIED 2 explicit POST / 2 attempts / 3 unique RAW / saved Ultra after reopen' in read(name)
            previous='cloud'
            items=results['switch'].setdefault(group,{}).setdefault(build,[])
            for num, (x, (model, total, stages)) in enumerate(zip(raw,stats_scoped[0]),1):
                assert x['mid']==model
                provider='cloud' if model.startswith('cloudru_') else 'native'
                route='same' if provider==previous else 'cross'
                previous=provider
                items.append(dict(case=trial,num=num,route=route,to=provider,server=total,stages=stages,**x))
            continue
        server=rows(name,'SERVER')
        dom=json_read(name,'.dom.json')
        assert len(server)==len(dom)==8,name
        wire=[(x['wire_bytes'],x['wire_sha256']) for x in server]
        assert wire==wires.setdefault(trial,wire),trial
        group=trial[:-1]
        points=[]
        for s,b in zip(server,dom):
            times=s['ms']
            ui=b['times'] if 'times' in b else b['ms']
            assert s['ids']==b['ids'] and s['final']=='SUCCEEDED'
            assert s.get('writer') and b['copies']==1 and b['done']
            assert times['provider_post']<=times['first_byte']<=times['first_content']<=times['last_content']<=times['assistant_raw_end']
            if 'Peer' in group:
                assert s['peer_ms']
            points.append(dict(browser=group,case=trial,disk_writes=s['cost']['_atomic_json'][0],
                disk_ms=s['cost']['_atomic_json'][1],echo=ui['self'],ready_raw=times['saved_READY'],
                to_provider=times['provider_post'],first_content=times['first_content'],
                first=ui['first'],full=ui['full'],receipt=ui['post_receipt'],settled=ui['settled'],
                raw_ms=times['assistant_raw_end']-times['assistant_raw'],ram_writer=s['writer']['process']['peak']/1048576,
                ram_server=s['ram']/1048576,frames=b['longFrames'],peer=s['peer_ms'],
                hash=s['wire_sha256'],bytes=s['wire_bytes']))
        results['turns'].setdefault(group,{}).setdefault(build,[]).extend(points)

md=['# Замеры пунктов 04 и 10 на диске M','',
    'Испытания прошли на HDD Windows на одинаковом синтетическом наборе. Имитатор отвечает с заданным расписанием, исходящие запросы сверены по длине и SHA-256. Время в миллисекундах, в каждой ячейке медиана и p95. p95 по правилу ближайшего ранга при восьми наблюдениях соответствует максимуму. Группы и порядок запуска указаны в [плане](evidence/paired-plan.json). Основная серия проведена после исправления журнала и выбора модели. Отличия окончательной сборки перечислены в [сверке версий](evidence/ui-only.json).','',
    '## 04 · Отправка и отображение ответа','',
    '| Маршрут и нагрузка | Версия | n | Своя реплика | До имитатора | Первый видимый текст | Весь текст | Запись ответа | Квитанция | Готов ввод |',
    '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
summaries={}
labels={'ProChromeSolo':'Pro · Chrome','ProChromePeer':'Pro · Chrome с чтением соседнего чата',
        'CloudChromeSoloMatched':'Cloud.ru · Chrome','ProEdgeSolo':'Pro · Edge'}
for case, versions in results['turns'].items():
    for v in builds:
        group=versions[v]
        metrics={k:stats(x[k] for x in group) for k in ('echo','ready_raw','to_provider','first_content','first','full','raw_ms','receipt','settled','disk_writes','disk_ms','ram_writer','ram_server','frames')}
        if any(x['peer'] for x in group):metrics['peer']=stats(y for x in group for y in x['peer'])
        summaries.setdefault(case,{})[v]=metrics
        md.append('| '+labels[case]+' | '+('до' if v=='before' else 'после')+' | '+str(len(group))+' | '+' | '.join(cell(metrics[k])for k in ('echo','to_provider','first','full','raw_ms','receipt','settled'))+' |')
md+=['','Своя реплика и видимый текст отсчитаны от нажатия Enter. Серверное время до вызова отсчитано от получения POST. Запись ответа в таблице измерена от начала записи реплики до завершения записи RAW. Квитанция учитывает полную обработку и HTTP.','',
     '| Маршрут и нагрузка | Версия | Синхронных записей JSON | Время этих записей | Пик памяти писателя, МиБ | Рабочий набор сервера, МиБ | Длинные кадры |',
     '|---|---|---:|---:|---:|---:|---:|']
for case, versions in summaries.items():
    for v in builds:
        metrics=versions[v]
        md.append('| '+labels[case]+' | '+('до' if v=='before' else 'после')+' | '+' | '.join(cell(metrics[k]) for k in ('disk_writes','disk_ms','ram_writer','ram_server','frames'))+' |')
md+=['','## 10 · Смена модели','',
     'Время подтверждения определяется моментом завершения обработчика выбора. Оно включает ответ HTTP, сохранённый модельный ID и обновление интерфейса. Засечка начинается при выборе модели в меню. Для проверки локальной модели используется контракт Client и имитатор Manager. Сохранность следующего черновика и число физических вызовов проверены в тех же сценариях.','',
     '| Браузер и вид перехода | Версия | n | Подтверждение в интерфейсе | HTTP |',
     '|---|---|---:|---:|---:|']
sm={}
for a,sub in (('switch',('same','cross')),('flow',('local','api'))):
    for app, versions in results[a].items():
        for key in sub:
            display={'same':'внутри API','cross':'между API','local':'API → Client','api':'Client → API'}[key]
            for v,group in versions.items():
                sample=[x for x in group if x['route']==key]
                st=dict(click=stats(x['click'] for x in sample),http=stats(x['http'][0]for x in sample))
                if a=='switch':
                    st['writes']=stats(x['stages'].get('_replace_verified',[0,0])[0] for x in sample)
                    st['write_ms']=stats(x['stages'].get('_replace_verified',[0,0])[1] for x in sample)
                    st['ledger_reads']=stats(x['stages'].get('_load',[0,0])[0] for x in sample)
                    st['external_profiles']=stats(x['stages'].get('_external_snapshot',[0,0])[0] for x in sample)
                sm.setdefault(app,{}).setdefault(key,{})[v]=st
                md.append('| '+app+' · '+display+' | '+('до' if v=='before' else 'после')+' | '+str(len(sample))+' | '+cell(st['click'])+' | '+cell(st['http'])+' |')
md+=['','Единичные исходные отказы драйвера остались в необработанных протоколах. Здесь использованы только заранее зафиксированные полные пары из плана.']
out={'summary':summaries,'switch_summary':sm,'same_wire':{k:len(v)for k,v in wires.items()},'samples':results}

alt = (E/'alternate.txt').read_text('utf-8-sig').splitlines()
assert {l for l in alt if l.startswith('ALTERNATE PIN ')}=={f"ALTERNATE PIN {v} {pin['source_sha256']}" for v,pin in builds.items()}
assert all(any(l.startswith(v+' ALTERNATE PASS') for l in alt)for v in builds)
data=[json.loads(l[4:]) for l in alt if l.startswith('ALT ')]
assert len(data)==108 and all(r['writes']==1 and r['fsync']<=r['server']<=r['http'] for r in data)
for n in range(54):
    a,b=data[2*n:2*n+2]
    assert [a['build'],b['build']]==(['before','finalfix'] if n%2==0 else ['finalfix','before'])
    assert (a['n'],a['previous'],a['selected'])==(b['n'],b['previous'],b['selected']) and a['n']==n

def switch_route(row):
    a,b=row['previous'],row['selected']
    if b=='local':
        return 'API → Client'
    if a=='local':
        return 'Client → API'
    return 'Между API' if 'cloud' in (a,b) else 'Внутри одного API'

md+=['','## Попеременный контроль серверной записи модели','',
     'Два изолированных сервера на M получили одинаковую последовательность из 54 выборов. На каждом шаге менялся порядок версий. Считывался сохранённый модельный ID. Во всём опыте не возникло вызовов модели, сообщений или расходов. В обеих версиях подтверждена ровно одна синхронная запись на выбор. Полная длительность и время вызова fsync отсчитаны отдельно. [Протокол](evidence/alternate.txt).','',
     '| Маршрут | Версия | n | Весь HTTP | fsync | Остальная обработка на сервере |','|---|---|---:|---:|---:|---:|']
alt_metrics={}
for route in ('Внутри одного API','Между API','API → Client','Client → API'):
    for v in builds:
        sample=[r for r in data if r['build']==v and switch_route(r)==route]
        info=dict(http=stats(r['http'] for r in sample),fsync=stats(r['fsync'] for r in sample),
                  other=stats(r['server']-r['fsync'] for r in sample))
        alt_metrics.setdefault(route,{})[v]=info
        md.append('| '+route+' | '+('до' if v=='before' else 'после')+' | '+str(len(sample))+' | '+' | '.join(cell(info[k]) for k in ('http','fsync','other'))+' |')
draft=json.loads((E/'draft-cost.json').read_text('utf-8-sig'))
assert draft['utf8']==1000003 and draft['characters']==600001
draft_results={}
for build in ('before','smooth'):
    selected=[d for d in draft['details'] if d['build']==build]
    assert len(selected)==4 and all(s['redraws']==30 for s in selected)
    draft_results[build]=dict(time=stats(s['ms'] for s in selected), full_encodes=sorted(set(s['fullEncodes'] for s in selected)))
md+=['','## Длинный черновик','',
     'Измеряется только пересчёт счётчика и размера транспортного пакета в Node.js. Это не время записи на диск. В перерисовках менялся выбранный ID модели, неизменный черновик содержал 600 001 символ и 1 000 003 байта UTF-8. Измерялся исходный код интерфейса обеих версий. [Протокол](evidence/draft-cost.json).','',
     '| Версия | 30 перерисовок, медиана / p95 | Полных кодирований текста за пробу |','|---|---:|---:|']
for v,d in draft_results.items():
    md.append('| '+('до' if v=='before' else 'после')+' | '+cell(d['time'])+' | '+str(d['full_encodes'][0])+' |')
out['alternating']=alt_metrics
out['draft']=draft_results


def new_browser_results():
    dist={}
    p=P
    for app in ('Chrome','Edge'):
        for build in ('before','smooth'):
            label='virtual'+build+'LongDraft'+app
            receipt=json_read(label)
            final=json.loads((R/'sources.json').read_text('utf-8-sig')) if build=='smooth' else past
            assert receipt['exit']==0 and receipt['layout']==build
            assert receipt['source_sha256']==final['files']['web_alarm/ui.py']['bytes_sha256']
            data=rows(label,'SWITCH_TIME')
            assert len(data)==6
            assert 'POST COUNTS 2 1' in read(label) and 'PASS 6 unique RAW, 3 attempts, 21 synthetic tokens' in read(label)
            for route in ('local','api'):
                z=[m['click'] for m in data[2:] if m['route']==route]
                assert len(z)==2
                dist.setdefault(app,{}).setdefault(route,{})[build]=stats(z)
    bench={}
    for build in ('before','smooth'):
        label='edge'+build+'BenchSwitchChromeLongDraft'
        final=json.loads((R/'sources.json').read_text('utf-8-sig')) if build=='smooth' else past
        pin=json_read(label)
        assert pin['exit']==0 and pin['source_sha256']==final['source_sha256']
        s=rows(label,'SWITCH_TIME')
        assert len(s)==11
        prev='gigachat_ultra'
        for j in ('same','cross'):
            measured=[]
            previous=prev
            for r in s[3:]:
                to_native=r['mid'].startswith('gigachat_')
                same=to_native and previous.startswith('gigachat_')
                previous=r['mid']
                if ('same' if same else 'cross')==j:
                    measured.append(r['click'])
            bench.setdefault(j,{})[build]=stats(measured)
    md.extend(['','## Браузер и длинный черновик','',
              'После завершения штатных генераций в том же чате набран один синтетический черновик из 600 000 символов. Время меряется от выбора до подтверждения. Три коротких перехода из первого опыта и два из второго оставлены в журналах. В таблицу включены только переходы с большим черновиком. Во всех переходах проверены его полное значение и отсутствие дополнительных генераций.','',
              '| Браузер и маршрут | Версия | n | Подтверждение, медиана / p95 |','|---|---|---:|---:|'])
    for j,item in bench.items():
        name='Внутри одного API' if j=='same' else 'Между API'
        for build,info in item.items():
            md.append('| Chrome · '+name+' | '+('до' if build=='before' else 'после')+' | '+str(info['n'])+' | '+cell(info)+' |')
    for app,group in dist.items():
        for route,item in group.items():
            name='API → Client' if route=='local' else 'Client → API'
            for build,info in item.items():
                md.append('| '+app+' · '+name+' | '+('до' if build=='before' else 'после')+' | '+str(info['n'])+' | '+cell(info)+' |')
    smoke='edgesmoothBenchProChromeSoloVerify'
    final=json.loads((R/'sources.json').read_text('utf-8-sig'))
    check=json_read(smoke)
    assert check['exit']==0 and check['source_sha256']==final['source_sha256']
    trials=rows(smoke,'SERVER')
    example=json_read(smoke,'.dom.json')
    assert len(trials)==len(example)==8 and all(x['cost']['_atomic_json'][0]==11 for x in trials)
    assert [(r['wire_bytes'],r['wire_sha256']) for r in trials]==wires['ProChromeSoloB']
    assert all(t['ids']==v['ids'] and v['done'] and v['pair'] and v['copies']==1 for t,v in zip(trials,example))
    receipt=dict(first=stats(x['ms']['first'] for x in example),full=stats(x['ms']['full'] for x in example),
                 post=stats(x['ms']['post_receipt'] for x in example))
    md.extend(['','## Повтор отправки на окончательной сборке','',
      'Восемь отправок Pro Chrome повторены после правки счётчика. Все тела совпали с основной серией. Снова сделано по 11 записей JSON. Первый текст '+cell(receipt['first'])+' мс, полный '+cell(receipt['full'])+' мс, квитанция '+cell(receipt['post'])+' мс. Это дополнительный контроль одной версии. [Протокол](evidence/runs/'+smoke+'.txt).'])
    out['long_browser']=dict(local=dist,external=bench,send=receipt)

if (P/'virtualsmoothLongDraftEdge.json').exists():
    new_browser_results()

(E/'metrics.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(R/'timings.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
print(json.dumps({'pairs':out['same_wire'],'switch_groups':len(sm)},ensure_ascii=False))
