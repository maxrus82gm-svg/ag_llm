"""Reconstruct the table from raw measurements. Python 3.12 stdlib only."""
from pathlib import Path
import json
import re
import sys

def parse(path, after):
    lines = path.read_text("utf8").splitlines()
    def data(prefix):
        return [json.loads(v[len(prefix):]) for v in lines if v.startswith(prefix)]
    client, server = data('BROWSER '), data('SERVER ')
    assert len(client) == len(server) == len(set(r["request"] for r in client)) == 4
    control, = data('BARRIER ')
    assert control == dict(user=after, waiting=after, accepted=False)
    assert 'PASS BROWSER 4' in lines and any(v.startswith('PASS 4 POST / 4 attempts / 8 new RAW') for v in lines)
    matrix = {}
    for c in client:
        name, key = c['name'], c['request']
        s, = [v for v in server if v['request'] == key]
        assert s['case']['name'] == name and s['final'] == 'SUCCEEDED'
        assert s['saves'] == ['ACCEPTING','READY','ATTEMPTING','SUCCEEDED']
        assert c['posts'] == c['history'] == 1 and c['done']
        b,t = c['ms'],s['ms']
        assert t['turn_started'] <= t['reserve'] < t['sent_end'] < t['api_call']
        assert t['api_chunk'] <= t['api_content'] <= t['continuation'] < t['api_end']
        assert t['api_end'] < t['turn_result'] < t['assistant_raw_end'] <= t['saved_SUCCEEDED']
        assert b['received'] <= b['first'] <= b['full'] <= b['settled']
        assert (b['self'] < b['accepted']) == after
        assert (b['self'] < b['post_receipt']) == after
        entry = matrix[name] = dict(client=c,server=s)
        if 'gap' in s['case']:
            gap, = data("GAP "+name+" ")
            assert gap == dict(user=after,first=after,full=False,reasoning=False)
            assert s['peer']['status']==200 and s['peer']['during_gap']
            if after:
                assert b['first'] < b['full'] and b['first'] < b['post_receipt']
            else:
                assert b['first'] >= b['history_response'] and b['full'] - b['first'] < 1
            entry['gap']=gap
        if after:
            display, = data("DISPLAY "+name+" ")
            assert 'REAL' in display[0] and 'Запрос' in display[0] and 'всего 12' in display[0]
            entry['display']=display
        entry['summary'] = dict(wait_max=max(x[1] for x in s['locks']),hold_max=max(x[2] for x in s['locks']),
            peer=s.get('peer',{}).get('ms'), polls=c['polls'], history_count=c['history'],
            first_lead=round(b['full']-b['first'],2), context_duration=round(t['context_end']-t['context'],3))
    return matrix

client_rows = [
('action','Enter или кнопка'),('self_frame','Кадр собственной реплики'),('self','Собственная реплика видна'),
('http','Вызов fetch POST'),('accepted','Первое подтверждение статуса после ACCEPTING'),
('received','Первый непустой текст из Turn'),('first_frame','Кадр первого текста'),
('first','Первый видимый текст'),('full','Полный ответ виден'),('post_receipt','Ответ на POST разобран'),
('history_response','Страница истории получена'),('settled','История, полный ответ и доступная кнопка')]
server_rows = [
('http_in','Вход HTTP в обработчик'),('dispatch','Старт маршрута после задержки приёма'),
('cloud_check','Проверки Cloud.ru'),('submit','Вход в Turn.submit'),('prepare','Подготовка запроса'),
('context','Начало контекста'),('context_end','Контекст получен'),('prepare_end','Подготовка завершена'),
('saved_ACCEPTING','ACCEPTING записан'),('user_raw','Начало записи RAW пользователя'),
('user_raw_end','Конец записи RAW пользователя'),('saved_READY','READY'),('saved_ATTEMPTING','ATTEMPTING'),
('turn_started','Событие turn_started'),('admit','Проверка допуска'),('reserve','Начало резерва'),
('reserve_end','Резерв сохранён'),('sent','Начало SENT'),('sent_end','SENT сохранён'),('admit_end','Допуск закончен'),
('api_call','HTTP поступил в имитатор API'),('api_chunk','Первое событие SSE, без текста'),
('api_content','Переданы все байты первого content'),('continuation','Передано продолжение'),
('api_end','Конец потока'),('account','Начало учёта'),('terminal','Запись в BudgetLedger'),
('terminal_end','Запись учёта закончена'),('account_end','Учёт завершён'),('turn_result','Событие turn_result'),
('assistant_raw','Вход в сохранение RAW ответа'),('assistant_raw_end','RAW ответа записан'),
('saved_SUCCEEDED','Последняя запись состояния Turn'),('submit_end','Возврат Turn.submit'),
('evm','Начало публикации EVM'),('evm_end','Конец публикации EVM'),
('http_out','Выход из обработчика POST'),('history','Вход в выдачу истории'),('history_end','Страница подготовлена')]
summary_rows = [('wait_max','Максимум ожидания writer lock, мс'),('hold_max','Максимум удержания writer lock, мс'),
    ('context_duration','Длительность чтения контекста, мс'),('peer','GET соседнего чата в паузе, мс'),
    ('first_lead','Опережение полного ответа первым текстом, мс'),('polls','GET статуса, шт.'),('history_count','GET истории, шт.')]
def build(before,after):
    a,b=parse(before,False),parse(after,True)
    cases=['small-cold','small-warm','large-cold','large-warm']
    assert all(a[n]['server']['case']==b[n]['server']['case'] for n in cases)
    txt=['# Измерения ДО и ПОСЛЕ','',
    'В каждой ячейке слева исходная версия, справа кандидат. Метки в миллисекундах от начала своего процесса измерения. Перекрывающиеся интервалы не складываются. Показаны отдельные прогоны без усреднения.','',
    '«Холодный» означает первый запрос из нового окна к данному набору данных в тесте. Кэш ОС не сбрасывался. Малый диалог пуст, большой содержит 222 исторических пользовательских записи и одну завершённую пару Ultra. В контекст допускается только проверенная пара. Повторный запуск в каждом чате добавляет историю первого запуска.','',
    'При повторе малого диалога раздельные барьеры задерживают приём на 2600 мс, подготовку на 300, первый content на 400, продолжение на 2350, запись ответа на 320 и историю на 450. При повторе большого другой писатель держит общую блокировку 360 мс, пауза потока 1600 мс. В холодные сценарии паузы не внесены. Сценарии с задержками нужны для проверки причинности. Они не оценивают скорость платного API.','']
    for heading,which,rows in [('Браузер · performance.now()', 'client',client_rows),('Сервер · perf_counter()', 'server',server_rows),('Длительности и счётчики', 'summary',summary_rows)]:
        txt.extend(['## '+heading,'','|Этап|Малый, первый|Малый, повтор|Большой, первый|Большой, повтор|','|---|---:|---:|---:|---:|'])
        def cell(record,k):
            series=record[which] if which=='summary' else record[which]['ms']
            return '—' if series[k] is None else str(round(series[k],2))
        for k,name in rows:
            txt.append('|'+name+'|'+'|'.join(cell(a[c],k)+' → '+cell(b[c],k) for c in cases)+'|')
        txt.append('')
    txt.extend(['## Ключи измерений и показания интерфейса','','|Сценарий|ДО|ПОСЛЕ|Строки под ответом ПОСЛЕ|','|---|---|---|---|'])
    for n in cases:
        txt.append('|'+n+'|'+a[n]['client']['request']+'|'+b[n]['client']['request']+'|'+' / '.join(b[n]['display'])+'|')
    txt.extend(['','Общий ключ — первые 16 цифр SHA-256 синтетического ключа идемпотентности. У клиента начало отсчёта непосредственно перед вводом, действие имеет собственную метку. Наблюдатель проверяет текст, видимость документа и пересечение с прокручиваемой областью в requestAnimationFrame и повторно в следующей задаче. Это наблюдение кадра Edge headless, не измерение физического вывода монитора. Первый текст от сервера измерен при разборе JSON Turn. Время статуса означает первое наблюдение клиентом, запись на сервере измерена отдельно.','',
    'У сервера отсчёт от входа в обработчик. Первая порция полезного текста фиксируется при выдаче имитатором байтов, завершающих событие UTF-8. После этого обработка события продолжается. Уведомление о паузе появляется после передачи этого фрагмента парсеру. Через 1040 мс драйвер проверяет DOM и снимает кадр. Признак BARRIER снят примерно через 360 мс от отправки. Отдельный GET во время паузы читает соседний чат. Все замеры lock представлены как [начало, ожидание, удержание] в matrix.json для потока POST, включая вложенные захваты. В таблице приведены максимумы. Запрос истории может опередить возврат POST при получении финала через чтение статуса.',''])
    return {'before':a,'after':b},'\n'.join(txt)

if __name__=='__main__':
    assert __debug__
    pkg=Path(__file__).resolve().parent
    ev=pkg/'evidence'
    matrix,doc=build(ev/'logs/edgeRed7.txt',ev/'logs/edgeFinal.txt')
    assert json.loads((ev/'matrix.json').read_bytes())==matrix and (pkg/'timings.md').read_text('utf8')==doc
    print('PASS 4 paired requests / 8 correlation IDs / 4 gap observations')
