from pathlib import Path
import json
E=Path(__file__).resolve().parents[1]
def js(f):
    return json.loads(f.read_text('utf-8-sig'))
plan=js(E/'network-plan-done.json')
src=js(E.parent/'sources.json')
assert plan['source']==src['source_sha256']
assert plan['driver']==src['files']['test_web_alarm_chat_recovery_browser.cjs']['bytes_sha256']
assert len(plan['labels'])==len(set(plan['labels']))==20
D=E/'runs/M'
md=['# Два окна и потеря запроса статуса','',
    'Серия объявлена до запуска в [плане](evidence/network-plan-done.json). Сначала Chrome, затем Edge. В каждой попытке новый временный профиль, локальный STANDARD и один обрыв GET поиска по ключу на странице после F5. Таблица сохраняет исходный результат каждого номера.','',
    'Покадровый контроль выполнен в исходном окне, во втором окне до и после обновления. Во время видимой сессии после первой подтверждённой отрисовки обеих частей фиксируется потеря строки выбранного диалога или видимых сообщений. В протоколе есть время, ID, позиция и источник последней перерисовки. Счётчики наблюдений включают также загрузку до готовности. Не наблюдаемые браузером периоды между кадрами и фоновые вкладки в результат видимости не включаются.','',
    '| Номер | Браузер | Секунд | Кадры | Потери строки / ленты | POST / вызов / учёт | RAW | Результат |','|---|---|---:|---:|---|---|---|---|']
out=[]
for name in plan['labels']:
    label=name.split('Network')[1]
    app,n=label[:-3],label[-3:]
    j=js(D/(name+'.json'))
    text=(D/(name+'.txt')).read_text('utf-8-sig')
    assert j['source_sha256']==plan['source'] and j['label']==name
    ok=j['exit']==0
    data=dict(browser=app,label=n,exit=j['exit'],seconds=j['seconds'],passed=ok)
    if ok:
        v=js(D/(name+'.dom.json'))
        assert len(v['terminal'])==2 and v['navigation']['to']!=v['navigation']['from']
        assert v['cdp']['reason']=='ConnectionClosed' and v['cdp']['failed']==1 and v['cdp']['newDocument']
        assert v['draft']==dict(cleared=True,saved=True)
        assert v['post_count']==1 and all(r['copies']==r['answer']==1 and r['fresh'] and r['cleared'] for r in v['terminal'])
        assert len(set(v['ids']))==2 and all(r['ids'][-2:]==v['ids'] for r in v['terminal'])
        assert 'COUNTS POST=1 mock=1 ledger=1 old=224 new=2 unique=226 draft=checked' in text
        assert 'PASS 1 POST / 1 mock call / 1 ledger attempt / 2 new RAW' in text
        frames=[v['beforeNavigation']]+[r['frames'] for r in v['terminal']]
        assert all(w['observed']['sidebar'] and w['observed']['history'] and not w['losses'] for w in frames)
        data['frames']=sum(f['frames'] for f in frames)
        data['windows']=frames
        result=str(data['frames'])+' | 0 / 0 | 1 / 1 / 1 | 224 → 226 | PASS'
    else:
        result='— | см. журнал | — | — | FAIL'
    md.append(f"| [{n}](evidence/runs/M/{name}.txt) | {app} | {j['seconds']} | {result} |")
    out.append(data)
counts={app:sum(r['passed'] for r in out if r['browser']==app)for app in ['Chrome','Edge']}
md+=['',f"Всего успешных исходов в Chrome {counts['Chrome']}/10, в Edge {counts['Edge']}/10. Подробные наблюдения — в [JSON](evidence/network-summary.json)."]
for name in ['edgedoneBenchLookupChrome','edgedoneBenchLookupEdge','virtualdoneFlowTraceLongDraftChrome','virtualdoneFlowTraceLongDraftEdge','edgedoneBenchSwitchChromeLongDraft','edgedoneBenchSwitchEdgeLongDraft']:
    if (D/(name+'.txt')).exists():
        s=(D/(name+'.txt')).read_text('utf-8-sig')
        frames=[json.loads(l[11:]) for l in s.splitlines() if l.startswith('VISIBILITY ')]
        if frames:
            # Two checkpoints from the same document are cumulative. Count
            # the last checkpoint once and retain the original observations.
            if 'Flow' in name and len(frames)==4 and frames[0]['changes']==frames[1]['changes'][:len(frames[0]['changes'])] and frames[0]['losses']==frames[1]['losses'][:len(frames[0]['losses'])]:
                frames=frames[1:]
            events=[event for doc in frames for event in doc['losses']]
            md.append(f"\n[{name}](evidence/runs/M/{name}.txt) · кадров {sum(x['frames'] for x in frames)}, без строки {sum(not x['sidebar'] for x in events)}, без видимого элемента истории {sum(not x['history'] for x in events)}.")
md+=['','В потоке API → Client → API первый и второй снимки исходной страницы накопительные. Первый не прибавлен к сумме повторно. Наблюдатель проверяет видимые элементы списка сообщений. Вывод текущего потока расположен в отдельном элементе и при длинном ответе может занимать весь экран. При переходе между чатами история сначала очищается. Поэтому такой кадр требует отдельной проверки. См. [разбор страницы](visibility.md) и [проверку собственного текста](regressions.md).']
(E/'network-summary.json').write_text(json.dumps(dict(counts=counts,rows=out),indent=2)+'\n',encoding='utf8')
(E.parent/'network.md').write_text('\n'.join(md)+'\n',encoding='utf8')
print(counts)
