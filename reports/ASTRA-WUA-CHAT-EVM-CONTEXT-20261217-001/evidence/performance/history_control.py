from pathlib import Path
import json
E=Path(__file__).resolve().parents[1]
def js(f):return json.loads(f.read_bytes())
logs=E/'runs/M'
doc=['# Повторное чтение списка при открытии истории','',
     'Chrome, временные профили, 2 000 синтетических сообщений на HDD. В этом опыте deliver уже содержит изменение боковой панели. Измерения относятся к состоянию перед доработкой поведения при завершении запроса в другом окне. Объём передачи включает служебные поля. Время в миллисекундах.','',
     '| Попытка в порядке запуска | До первого обращения | Панель | Дополнительный GET списка | GET сообщений | Передано для страницы, байт | Видимый конец | F5 |',
     '|---|---:|---:|---:|---:|---:|---:|---:|']
for label in ['baseBenchOpenChromeTrace1','deliverBenchOpenChromeTrace1','deliverBenchOpenChromeTrace2','baseBenchOpenChromeTrace2']:
    key='edge'+label
    trial=js(logs/(key+'.json'))
    data=js(logs/(key+'.dom.json'))
    assert trial['exit']==0
    pin=js(E/('ast/before.json' if label.startswith('base') else 'sources-deliver.json'))
    assert pin['source_sha256']==trial['source_sha256']
    def parse(marker):
        row=next(l for l in (logs/(key+'.txt')).read_text('utf-8-sig').splitlines() if l.startswith('RESOURCES '+marker+' '))
        entries=json.loads(row.split(' ',2)[2])
        q={name:(start,ms,n)for name,start,ms,n in entries}
        assert 'sidebar'in q and 'messages'in q and ('chats'in q)==label.startswith('base')
        return [min(x[1] for x in entries),q['sidebar'][1],q.get('chats',[0,'нет'])[1],q['messages'][1],q['messages'][2]]
    result=parse('cold')
    parse('reload')
    assert all(data[k]['tail'] and data[k]['count']==50 for k in ('cold','reload'))
    result += [round(data[k]['ms'],1) for k in ('cold','reload')]
    doc.append('| ['+label+'](evidence/runs/M/'+key+'.txt) | '+' | '.join(map(str,result))+' |')
doc+=['','В обоих порядках после изменения исчез один запрос списка. Сервер по-прежнему проверяет страницу сообщений, счётчик активного окна показывает 50 строк, последняя запись видна. Различия времени до первого обращения к данным нельзя приписывать операции чтения истории. Это отдельная серия с малой выборкой.','',
      'В предварительном опыте под нагрузкой до первого запроса ресурсов прошло около 5,51 и 6,84 секунды. Передача панели заняла 1,98 и 2,37 секунды. Дальше ожидали повторный запрос списка, хотя данные уже были в панели. [Исходная версия](evidence/runs/M/edgebaseBenchTraceChromeActive.txt) и [до исправления панели](evidence/runs/M/edgesealedBenchTraceChromeActive.txt).']
(E.parent/'history-control.md').write_text('\n'.join(doc)+'\n',encoding='utf-8')
print('\n'.join(doc[5:9]))