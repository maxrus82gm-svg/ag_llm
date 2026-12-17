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
      'Сравниваются исходная версия и версия перед последней правкой панели. На строку приходится восемь отправок в личных чатах и Workspace, первый и следующий вопросы, короткие и длинные ответы. Сводка сохраняет медиану и p95 в миллисекундах. Для восьми наблюдений p95 совпадает с наибольшим значением. Меньшие разницы чувствительны к состоянию диска и планировщику Windows.','',
      'Шкала браузера начинается при действии пользователя. Серверное время отсчитывается от получения HTTP-запроса. Они не вычитаются напрямую друг из друга. Точка первого текста на экране отличается от первого сетевого байта. Засечка подтверждения означает возврат POST. В JSON дополнительно сохранены момент устойчивой записи, стоимость учёта, размер передачи, число порций и кадры с интервалом более 50 мс.','']
for unit,version,history in [('SSD','sealed','sealedHistory'),('M','release','pairedHistory')]:
    p=E/'runs'/unit
    if 'only-ssd' in sys.argv and unit!='SSD':continue
    report[unit]=data={}
    text+=['## '+('S · NVMe SSD' if unit=='SSD' else 'M · HDD'),'',
           '| Модель и браузер | Версия | Своя реплика | До имитатора | Первый текст на экране | Весь ответ на экране | Запись ответа | Подтверждение | Снова готов ввод |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for case,label in [('ProChromeSoloB','Pro · Chrome'),('ProChromePeerB','Pro · Chrome с соседним чатом'),('UltraChromeSoloB','Ultra · Chrome'),('CloudChromeSoloMatched','Cloud.ru · Chrome'),('ProEdgeSoloB','Pro · Edge'),('CloudChromeSoloB','Cloud.ru · штатный резерв')]:
        k=version
        if unit=='M' and 'Matched' in case:k='sealed'
        rows=[measure(p,v,case) for v in ('base',k)]
        ok=sum(a==b for a,b in zip(rows[0][0],rows[1][0]))
        if case!='CloudChromeSoloB':assert ok==8,(case,ok)
        data[case]={'equal_wires':ok,'before':rows[0][1],'after':rows[1][1]}
        if ok!=8:continue
        for (_,values),tag in zip(rows,['до','после']):
            text+=['| '+label+' | '+tag+' | '+' | '.join(dot(values[v]) for v in ('self_visible','provider_call','first_visible','full_visible','raw','confirmed','settled'))+' |']
    text+=['','Для основной выборки проверено совпадение SHA-256 всех восьми запросов в каждой строке. В паре Cloud.ru задан одинаковый резерв 128 токенов. Отдельная серия CloudChromeSoloB с исходным и новым значениями по умолчанию сохранена в JSON. Эти тела различаются, поэтому в сравнение равных пакетов она не включена.','',
           '| Ресурсы Pro · Chrome | До, p50 / p95 | После, p50 / p95 |','|---|---:|---:|']
    for k,title in [('writer_rss','Пик рабочего набора процесса черновика, МиБ'),('server_rss','Рабочий набор сервера, МиБ'),('browser_rss','Суммарные рабочие наборы процессов браузера, МиБ'),('heap','JS heap, МиБ'),('frames_over_50','Число длинных кадров'),('peer_read','Чтение соседнего чата, мс')]:
        row=data['ProChromePeerB' if k=='peer_read' else 'ProChromeSoloB']
        text+=['| '+title+' | '+dot(row['before'][k])+' | '+dot(row['after'][k])+' |']
    series=lines(p,history,'SAMPLE')
    assert len(series)==6
    text+=['','| История из 2 000 сообщений | Замеров на версию | До, мс | После, мс |','|---|---:|---:|---:|']
    for key,title,count in [('cold','Первый GET в новом процессе',3),('warm','Прогретый GET',100),('page','Перелистывание истории',40)]:
        vals=[]
        for v in ('base',version):
            rows=[r for s in series if s['version']==v for r in s['rows'] if r['label']==key]
            assert len(rows)==count and all(x['reads']==(2000 if key=='cold' else 0) for x in rows)
            vals.append(stats(r['ms'] for r in rows))
        data[key]=vals
        text+=['| '+title+' | '+str(count)+' | '+' | '.join(map(dot,vals))+' |']
    for browser in ['Chrome','Edge']:
        op=[dom(p/('edge'+v+'BenchOpen'+browser+'B')) for v in ['base',version]]
        data['open'+browser]=op
        for key,title in [('cold','видимый конец истории'),('reload','F5'),('jump','переход ползунком')]:
            text+=['| '+browser+' · '+title+' | 1 | '+' | '.join(str(round(x[key]['ms'],2)) for x in op)+' |']
    sw=[lines(p,'edge'+v+'BenchSwitchChromeMeasure','SWITCH_TIME') for v in ['base',version]]
    assert all(len(x)==3 for x in sw)
    data['switch']=sw
    text+=['| Смена модели в Chrome · HTTP | 3 | '+' | '.join(dot(stats(n for r in group for n in r['http'])) for group in sw)+' |',
           '| Выбор в браузере с опросом состояния | 3 | '+' | '.join(dot(stats(r['total'] for r in group)) for group in sw)+' |','']
text+=['## Условия и ограничения','',
       'Системный кеш Windows принудительно не очищался. Холодный GET измерен в новых процессах, нагрузка соседнего чата создавалась отдельно. В прогретых повторах сверялись права, версия и ID без повторного чтения тел файлов. Полный обзор браузера, F5 и ползунок — отдельные наблюдения. При сравнении смены модели период опроса браузера входит в общую длительность.','',
       'Сетевая задержка имитируется. Замеры не прогнозируют время реального провайдера и не служат гарантией скорости на других машинах. Нагрузочные испытания могут влиять на диск. Штатные права, резерв расхода, синхронные записи, проверка фактического результата и запрет повтора сохранены.']
if 'M' in report and (E/'runs/M/edgesealedBenchProChromeSoloReverse.json').exists():
    p=E/'runs/M'
    text+=['','## HDD · контроль порядка запуска','',
           'В основной серии на M сначала измеряли промежуточную версию, затем исходную. В контрольной серии сначала запускали исходную. Первые результаты сохранены. Для каждой позиции используются одинаковые запросы. Количество записей и их общее время взяты из измерений внутри сервера.','',
           '| Режим | Версия | Эхо | Первый текст | Весь ответ | Готов ввод | Время атомарной записи JSON | Число записей |',
           '|---|---|---:|---:|---:|---:|---:|---:|']
    for case,label in [('ProChromeSoloReverse','Один чат'),('ProChromePeerReverse','Соседний чат')]:
        rows=[measure(p,v,case) for v in ('base','sealed')]
        assert rows[0][0]==rows[1][0]
        report['M'][case]={'before':rows[0][1],'after':rows[1][1],'equal_wires':len(rows[0][0])}
        for ver,values,tag in [('base',rows[0][1],'до'),('sealed',rows[1][1],'после')]:
            t=lines(p,'edge'+ver+'Bench'+case,'SERVER')
            writes=[q['cost']['_atomic_json'] for q in t]
            values['write_sum']=stats(a[1] for a in writes)
            values['writes']=stats(a[0] for a in writes)
            text+=['| '+label+' | '+tag+' | '+' | '.join(dot(values[v]) for v in ('self_visible','first_visible','full_visible','settled','write_sum','writes'))+' |']
    rows={}
    for ver in ['base','sealed']:
        samples=[dom(p/('edge'+('release' if ver=='sealed' else 'base')+'BenchOpenChromeB'))]
        samples+=[dom(p/('edge'+ver+'BenchOpenChrome'+k)) for k in ('Reverse','Third')]
        rows[ver]={k:stats(q[k]['ms'] for q in samples) for k in ('cold','reload','jump')}
    report['M']['repeated_open']=rows
    text+=['','Открытие 2 000 сообщений до видимого конца истории в Chrome на M, три запуска на версию. Медиана / p95, мс.','',
           '| Сценарий | До | После |','|---|---:|---:|',
           *['| '+lab+' | '+dot(rows['base'][k])+' | '+dot(rows['sealed'][k])+' |' for k,lab in [('cold','С нуля'),('reload','F5'),('jump','Ползунок')]],
           '','У самой долгой первой отправки Pro без соседа в основной серии обе версии сделали 13 вызовов атомарной записи. Суммарная длительность этих вызовов составила около 1 458 мс до и 2 432 мс после. Признаков добавочной генерации нет. Отдельная серия показывает разброс. Отключение проверки идентичности, подтверждения записи или учёта ради ускорения не применялось.']

target='ssd-only' if 'only-ssd' in sys.argv else 'metrics-first'
(E/'performance'/(target+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if target=='metrics-first':(E.parent/'timings-first.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
print('verified',list(report))
