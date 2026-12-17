"""Recompute the before/after summary only from sanitized local measurements."""
from pathlib import Path
import math,json,statistics,sys

E=Path(__file__).resolve().parents[1]
def read(p):
    return p.read_text(encoding="utf-8-sig")
def lines(d, name, key):
    return [json.loads(l[len(key)+1:]) for l in read(d/(name+'.txt')).splitlines() if l.startswith(key+' ')]
def stats(seq):
    a=sorted(seq)
    if a:return dict(n=len(a),p50=round(statistics.median(a),2),p95=round(a[math.ceil(.95*len(a))-1],2))
    return dict(n=0)
def dot(data):
    return '—' if not data['n'] else f"{data['p50']:g} / {data['p95']:g}"
def dom(path):
    assert json.loads(read(path.with_suffix('.json')))['exit']==0,path
    return json.loads(read(path.parent/(path.name+'.dom.json')))
def measure(storage,version,name):
    f='edge'+version+'Bench'+name
    browser=dom(storage/f)
    server=lines(storage,f,'SERVER')
    assert len(server)==len(browser)==8,(name,len(server),len(browser))
    result=[]
    peers=[]
    for web,call in zip(browser,server):
        ui=web['ms']; api=call['ms']
        assert web['posts']==1 and web['state']=='SUCCEEDED' and web['pair'] and web['done'] and web['copies']==1
        assert web['ids']==call['ids'] and call['final']=='SUCCEEDED'
        assert api['provider_post']<=api['first_byte']<=api['first_content']<=api['assistant_raw_end']
        peers+=call['peer_ms']
        result.append(dict(
            enter=ui['action'],self_visible=ui['self'],post=ui['post'],ready_server=api['saved_READY'],
            acceptance_seen=ui.get('accepted'),provider_call=api['provider_post'],first_byte=api['first_byte'],
            first_content=api['first_content'],first_visible=ui['first'],full_visible=ui['full'],
            full_received=api['last_content'],raw=api['assistant_raw_end']-api['assistant_raw'],
            accounting=api['account_end']-api['account'],confirmed=ui['post_receipt'],settled=ui['settled'],
            secured=api['saved_SUCCEEDED'],writer_rss=call['writer']['process']['peak']/1048576,
            server_rss=call['ram']/1048576,browser_rss=web['browser']['total']/1048576,heap=web['heap']/1048576,
            frames_over_50=web['longFrames'],wire_bytes=call['wire_bytes'],chunks=len(web['sizes'])))
    values={k:stats(e[k] for e in result if e[k] is not None) for k in result[0]}
    values['peer_read']=stats(peers)
    return [v['wire_sha256'] for v in server],values

report={}
text=['# Скорость обычного чата · синтетический STANDARD','',
      'Сравниваются исходная версия и итоговый комплект verified. Замеры до изменения взяты из исходной серии на том же диске. Прямой HTTP-замер чтения без браузера проведён до двух завершающих исправлений. В них изменены интерфейс, тесты и обработка оборванного GET прав доступа. Чтение истории в этих версиях совпадает. См. [сверку панели](evidence/layout-delivery.json) и [сверку обработки обрывов](evidence/layout-verified.json). На строку приходится восемь отправок в личных чатах и Workspace, первый и следующий вопросы, короткие и длинные ответы. Сводка сохраняет медиану и p95 в миллисекундах. Для восьми наблюдений p95 совпадает с наибольшим значением. Меньшие разницы чувствительны к состоянию диска и планировщику Windows.','',
      'Шкала браузера начинается при действии пользователя. Серверное время отсчитывается от получения HTTP-запроса. Они не вычитаются напрямую друг из друга. Точка первого текста на экране отличается от первого сетевого байта. Засечка подтверждения означает возврат POST. В JSON дополнительно сохранены момент устойчивой записи, стоимость учёта, размер передачи, число порций и кадры с интервалом более 50 мс.','']
for unit,backend,history in [('SSD','sealed','sealedHistory'),('M','release','pairedHistory')]:
    version='verified'
    def location(v):return E/'runs/NVMe' if v=='verified' and unit=='SSD' else p
    def stem(v,kind):
        x=location(v)/('edge'+v+'Bench'+kind)
        pin=json.loads(read(E.parent/'sources.json' if v=='verified' else E/'ast/before.json'))
        receipt=json.loads(read(x.with_suffix('.json')))
        assert receipt['exit']==0 and receipt['source_sha256']==pin['source_sha256'],x
        return x
    p=E/'runs'/unit
    if 'only-ssd' in sys.argv and unit!='SSD':continue
    report[unit]=data={}
    text+=['## '+('S · NVMe SSD' if unit=='SSD' else 'M · HDD'),'',
           '| Модель и браузер | Версия | Своя реплика | До имитатора | Первый текст на экране | Весь ответ на экране | Запись ответа | Подтверждение | Снова готов ввод |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for case,label in [('ProChromeSoloB','Pro · Chrome'),('ProChromePeerB','Pro · Chrome с соседним чатом'),('UltraChromeSoloB','Ultra · Chrome'),('CloudChromeSoloMatched','Cloud.ru · Chrome'),('ProEdgeSoloB','Pro · Edge'),('CloudChromeSoloB','Cloud.ru · штатный резерв')]:
        k=version
        if case=='CloudChromeSoloB':continue
        for v in ('base',k):stem(v,case)
        rows=[measure(location(v),v,case) for v in ('base',k)]
        ok=sum(a==b for a,b in zip(rows[0][0],rows[1][0]))
        if case!='CloudChromeSoloB':assert ok==8,(case,ok)
        data[case]={'equal_wires':ok,'before':rows[0][1],'after':rows[1][1]}
        if ok!=8:continue
        for (_,values),tag in zip(rows,['до','после']):
            text+=['| '+label+' | '+tag+' | '+' | '.join(dot(values[v]) for v in ('self_visible','provider_call','first_visible','full_visible','raw','confirmed','settled'))+' |']
    text+=['','Для основной выборки проверено совпадение SHA-256 всех восьми запросов в каждой строке. В паре Cloud.ru задан одинаковый резерв 128 токенов. Серию со сменой резерва по умолчанию см. в [первом сравнении](timings-first.md).','',
           '| Ресурсы Pro · Chrome | До, p50 / p95 | После, p50 / p95 |','|---|---:|---:|']
    for k,title in [('writer_rss','Пик рабочего набора процесса черновика, МиБ'),('server_rss','Рабочий набор сервера, МиБ'),('browser_rss','Суммарные рабочие наборы процессов браузера, МиБ'),('heap','JS heap, МиБ'),('frames_over_50','Число длинных кадров'),('peer_read','Чтение соседнего чата, мс')]:
        row=data['ProChromePeerB' if k=='peer_read' else 'ProChromeSoloB']
        text+=['| '+title+' | '+dot(row['before'][k])+' | '+dot(row['after'][k])+' |']
    series=lines(p,history,'SAMPLE')
    assert len(series)==6
    text+=['','| История из 2 000 сообщений | Замеров на версию | До, мс | После, мс |','|---|---:|---:|---:|']
    for key,title,count in [('cold','Первый GET в новом процессе',3),('warm','Прогретый GET',100),('page','Перелистывание истории',40)]:
        vals=[]
        for v in ('base',backend):
            rows=[r for s in series if s['version']==v for r in s['rows'] if r['label']==key]
            assert len(rows)==count and all(x['reads']==(2000 if key=='cold' else 0) for x in rows)
            vals.append(stats(r['ms'] for r in rows))
        data[key]=vals
        text+=['| '+title+' | '+str(count)+' | '+' | '.join(map(dot,vals))+' |']
    for browser in ['Chrome','Edge']:
        op=[dom(stem(v,'Open'+browser+'B')) for v in ['base',version]]
        data['open'+browser]=op
        for key,title in [('cold','видимый конец истории'),('reload','F5'),('jump','переход ползунком')]:
            text+=['| '+browser+' · '+title+' | 1 | '+' | '.join(str(round(x[key]['ms'],2)) for x in op)+' |']
    sw=[lines(location(v),stem(v,'SwitchChromeMeasure').name,'SWITCH_TIME') for v in ['base',version]]
    assert all(len(x)==3 for x in sw)
    data['switch']=sw
    text+=['| Смена модели в Chrome · HTTP | 3 | '+' | '.join(dot(stats(n for r in group for n in r['http'])) for group in sw)+' |',
           '| Выбор в браузере с опросом состояния | 3 | '+' | '.join(dot(stats(r['total'] for r in group)) for group in sw)+' |','']
text+=['## Условия и ограничения','',
       'Системный кеш Windows принудительно не очищался. Холодный GET измерен в новых процессах, нагрузка соседнего чата создавалась отдельно. В прогретых повторах сверялись права, версия и ID без повторного чтения тел файлов. Полный обзор браузера, F5 и ползунок — отдельные наблюдения. При сравнении смены модели период опроса браузера входит в общую длительность.','',
       'Сетевая задержка имитируется. Замеры не прогнозируют время реального провайдера и не служат гарантией скорости на других машинах. Нагрузочные испытания могут влиять на диск. Штатные права, резерв расхода, синхронные записи, проверка фактического результата и запрет повтора сохранены.']

if 'M' in report:
    out={}
    text+=['','## Время открытия в Chrome на HDD','',
           'К первой паре браузерных замеров добавлены две пары с регистрацией длительности запросов. На исходной версии использованы сохранённые результаты Trace1 и Trace2. Сравнение двух порядков до обработки обрыва приведено в [дополнительном опыте](history-control.md). Время первого вызова приложения измеряется от начала навигации. Оно включает запуск страницы в новом временном профиле. До этого вызова чтение данных чата ещё не началось.','',
           '| Показатель | До, p50 / p95 | После, p50 / p95 |','|---|---:|---:|']
    for v in ('base','verified'):
        stems=[stem(v,'OpenChrome'+tail) for tail in ('B','Trace1','Trace2')]
        rows=[dom(x) for x in stems]
        controls=[]
        for x in stems[1:]:
            sets=lines(x.parent,x.name,'RESOURCES cold')
            assert len(sets)==1
            q={k:(start,duration,body) for k,start,duration,body in sets[0]}
            assert ('chats' in q)==(v=='base'),q
            controls.append(dict(first=min(i[1] for i in sets[0]),sidebar=q['sidebar'][1],chats=q.get('chats',[0,0])[1],
                                 messages=q['messages'][1],body=q['messages'][2]))
        out[v]={k:stats(r[k]['ms']for r in rows) for k in ('cold','reload','jump')}
        out[v].update({k:stats(r[k]for r in controls)for k in controls[0]})
    for k,name in [('cold','Последняя видимая запись, n=3'),('reload','F5, n=3'),('jump','Ползунок, n=3'),
                   ('first','До первого ресурса, n=2'),('sidebar','Боковая панель, n=2'),('chats','Повторный запрос списка, n=2'),('messages','Страница сообщений, n=2'),('body','Передача страницы, байт, n=2')]:
        text+=['| '+name+' | '+dot(out['base'][k])+' | '+dot(out['verified'][k])+' |']
    report['M']['paired_open']=out
    text+=['','Для интерфейса по умолчанию повторный запрос списка исключён. Ноль в этой строке означает отсутствие запроса. Запрос страницы сообщений и проверка прав выполнялись в каждом случае. При неполном ответе панели проверен запасной путь. Первые отказы и первые замеры, включая проверку в обратном порядке, сохранены отдельно. [До правки панели](timings-first.md) · [Пример до](evidence/runs/M/edgebaseBenchOpenChromeTrace1.txt) · [Пример после](evidence/runs/M/edgeverifiedBenchOpenChromeTrace1.txt).']

    p=E/'runs/M'
    text+=['','## HDD · контроль порядка и отдельная серия смены модели','',
           'Для пары OrderC первой запущена исправленная версия. Восемь браузерных действий, равенство тела каждого запроса проверяется по SHA-256. Время операций записи измерялось внутри сервера, оно включает ожидание диска.','',
           '| Режим | Версия | Своя реплика | Первый текст | Весь ответ | Готов ввод | Время атомарной записи JSON | Число записей |',
           '|---|---|---:|---:|---:|---:|---:|---:|']
    for case,label in [('ProChromeSoloOrderC','Pro · Chrome')]:
        for v in ('base','verified'):stem(v,case)
        rows=[measure(p,v,case) for v in ('base','verified')]
        assert rows[0][0]==rows[1][0]
        report['M'][case]={'before':rows[0][1],'after':rows[1][1],'equal_wires':len(rows[0][0])}
        for ver,values,tag in [('base',rows[0][1],'до'),('verified',rows[1][1],'после')]:
            t=lines(p,'edge'+ver+'Bench'+case,'SERVER')
            writes=[q['cost']['_atomic_json'] for q in t]
            values['write_sum']=stats(a[1] for a in writes)
            values['writes']=stats(a[0] for a in writes)
            text+=['| '+label+' | '+tag+' | '+' | '.join(dot(values[v]) for v in ('self_visible','first_visible','full_visible','settled','write_sum','writes'))+' |']
    text+=['','Отдельно проверены три выбора модели за запуск. В OrderA сначала проверен итоговый комплект, в OrderB сначала исходный. Для сводки объединены первичная серия Measure и обе контрольные, включая самый медленный переход. Время браузера включает опрос состояния.','',
           '| Версия | Наблюдений | Подтверждение HTTP, p50 / p95 | Завершение выбора в браузере, p50 / p95 |','|---|---:|---:|---:|']
    for v,tag in [('base','до'),('verified','после')]:
        allrows=[]
        for suffix in ('Measure','OrderA','OrderB'):
            x=stem(v,'SwitchChrome'+suffix)
            series=lines(p,x.name,'SWITCH_TIME')
            assert len(series)==3 and all(len(r['http'])==1 for r in series)
            assert [r['mid'] for r in series]==[r['mid'] for r in report['M']['switch'][0]]
            allrows.extend(series)
        values=dict(http=stats(r['http'][0]for r in allrows),total=stats(r['total']for r in allrows))
        report['M']['switch_'+v]=dict(rows=allrows,**values)
        text+=['| '+tag+' | '+str(len(allrows))+' | '+dot(values['http'])+' | '+dot(values['total'])+' |']
    text+=['','Полные журналы отправок [до](evidence/runs/M/edgebaseBenchProChromeSoloOrderC.txt) и [после](evidence/runs/M/edgeverifiedBenchProChromeSoloOrderC.txt). Выбор модели в порядке A, [исходная](evidence/runs/M/edgebaseBenchSwitchChromeOrderA.txt) и [итоговая](evidence/runs/M/edgeverifiedBenchSwitchChromeOrderA.txt) версии. В порядке B, [исходная](evidence/runs/M/edgebaseBenchSwitchChromeOrderB.txt) и [итоговая](evidence/runs/M/edgeverifiedBenchSwitchChromeOrderB.txt) версии. По каждой попытке прежний ответ привязан к своей модели.']

target='ssd-only' if 'only-ssd' in sys.argv else 'metrics'
(E/'performance'/(target+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if target=='metrics':(E.parent/'timings.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
print('verified',list(report))
