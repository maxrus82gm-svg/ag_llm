from pathlib import Path
import json,re,hashlib,statistics
E=Path(__file__).resolve().parents[1]
D=E/'runs/M'
def read(p):return p.read_text('utf-8-sig')
def js(p):return json.loads(read(p))
plan=js(E/'network-plan-verified.json')
pin=js(E.parent/'sources.json')
assert plan['source']==pin['source_sha256']
assert plan['driver']==pin['files']['test_web_alarm_chat_recovery_browser.cjs']['bytes_sha256']
rows=[]
md=['# Два окна и потеря статуса','',
    'Серия заранее пронумерована в файле `evidence/network-plan-verified.json`. Chrome, затем Edge. Один опыт за раз, с новым временным профилем. Соседние испытания на время этой серии не запускались. Состояние сторонних приложений не изменялось. [Первая серия](network-first.md) и [серия с отказом T08](network-deliver.md) сохранены. Текущие номера относятся к третьей серии на verified. Сверка результата требует тех же условий, дополнительно сохранены счётчики каждого окна.','',
    '| Браузер | № | Секунд | Инъекций обрыва | POST / модель / учёт | RAW до → после | Черновик | Исход |',
    '|---|---|---:|---:|---|---|---|---|']
for label in plan['labels']:
    q=js(D/(label+'.json')); t=read(D/(label+'.txt')); name=label.split('Network')[1]; browser=name[:-3]; number=name[-3:]
    assert q['source_sha256']==plan['source'] and q['label']==label
    ok=False
    if not q['exit']:
        v=js(D/(label+'.dom.json'))
        assert v['cdp']['reason']=='ConnectionClosed' and v['cdp']['failed']==1 and v['cdp']['newDocument']
        assert v['draft']==dict(cleared=True,saved=True)
        assert v['navigation']['to']!=v['navigation']['from']
        assert len(v['terminal'])==2 and all(r['copies']==1 and r['answer']==1 and r['cleared'] for r in v['terminal'])
        assert len(v['ids'])==len(set(v['ids']))==2 and v['final'][-2:]==v['ids']
        assert all(r['ids'][-2:]==v['ids'] for r in v['terminal'])
        assert 'COUNTS POST=1 mock=1 ledger=1 old=224 new=2 unique=226 draft=checked' in t
        assert 'PASS 1 POST / 1 mock call / 1 ledger attempt / 2 new RAW' in t
        details=[json.loads(line.split(' ',1)[1]) for line in t.splitlines() if line.startswith('WINDOW_FINAL ')]
        assert [x['window'] for x in details]==['A','B']
        for pos,x in enumerate(details):
            assert x['ordered'] and x['cleared'] and x['fresh'] and x['localDraftOk']
            assert x['userCopies']==x['answerCopies']==1 and x['posts']==1-pos
        ok=True
    rows.append(dict(browser=browser,number=number,seconds=q['seconds'],exit=q['exit'],ok=ok))
    facts='1 | 1 / 1 / 1 | 224 → 226 | сохранён | PASS' if ok else '— | не подтверждено | — | — | FAIL'
    md.append(f"| {browser} | [{number}](evidence/runs/M/{label}.txt) | {q['seconds']} | {facts} |")
assert len(rows)==20 and len(set(plan['labels']))==20
counts={b:sum(x['ok'] for x in rows if x['browser']==b) for b in ('Chrome','Edge')}
md+=['',f"**Итог** · Chrome {counts['Chrome']}/10, Edge {counts['Edge']}/10. Каждый номер относится к исходному запуску.",'',
     'В успешном опыте проверяются открытие двух окон, обрыв GET поиска по ключу после F5, сверка старых ID и текстов, переход от 50 к 100 сообщениям и обратно, граница страницы, полная копия исходных 224 RAW и одна добавленная пара, один POST, одно обращение к имитатору, одна запись расхода. У каждого лога есть отдельные параметры и данные страницы.','',
     '## Управляемое соединение','',
     '| Контроль | Клиент получил HTTP | Записей сервера до закрытия | Состояние |','|---|---|---:|---|']
for i in range(1,4):
    name=f'releaseClientTrace{i}'
    a=[json.loads(l[6:]) for l in read(D/(name+'.txt')).splitlines() if l.startswith('TRACE ')]
    codes=[v['status'] for v in a if v['what']=='CLIENT_END']
    writes=[v for v in a if v['what']=='WRITE']
    md.append(f"| [{i}](evidence/runs/M/{name}.txt) | {codes} | {len(writes)} | {'PASS' if not js(D/(name+'.json'))['exit'] else 'FAIL'} |")
md+=['','## Как различались отказы','',
     '- WEB_55 зафиксировал на H87 Chrome 10/10, Edge 9/10, восстановление 20/21 и Managed Client 2/3. В Edge W04 истекло ожидание подготовительного POST до F5. В этом цикле такой же участок остановил исходные C2 в Chrome и C1 в Edge под нагрузкой. Событие произошло до инъекции обрыва. Отдельные повторы имеют другие имена и не меняют исходные результаты.',
     '- В опытах [FIN](evidence/runs/M/releaseFin.txt) и [RST](evidence/runs/M/releaseLoop.txt) управляемый клиент разрывает соединение после фиксации результата. Сервер не формирует второй ответ 500 в тот же закрытый канал. Состояние сверяется отдельным GET, одним вызовом и одной парой RAW.',
     '- WinError 10053 фиксирует разрыв сокета. В промежуточной версии успели зафиксировать ошибку при записи результата и повторную попытку отправить ошибку на закрытом соединении. При WinError 32 во временной копии удаление файла началось, пока обработчик ещё удерживал ресурс после тайм-аута. Эти механизмы различаются. Для всех старых случаев единственная причина не доказана.',
     '- Тайм-аут 12 секунд является параметром испытательного HTTP-клиента. В обычной отправке интерфейса отсутствует этот тестовый тайм-аут. Пределы пользовательского соединения, отказ при потере авторизации и статус UNKNOWN не подменялись повторной отправкой.']
(E/'network-summary.json').write_text(json.dumps({'counts':counts,'rows':rows},indent=2)+'\n',encoding='utf-8')
(E.parent/'network.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
print(counts)
