"""Recompute all distributions from safe logs and DOM without a browser or external libraries."""
import json, math, statistics, re
from collections import defaultdict
from pathlib import Path
base=Path(__file__).parent
rows=[]
def dump(name,obj):
    (base/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')

def stats(data):
    d=sorted(x for x in data if x is not None)
    if not d:return None
    return [len(d),round(statistics.median(d),2),round(d[math.ceil(.95*len(d))-1],2),round(d[-1],2)]

def delta(seq):
    return [round(b-a,3) for a,b in zip(seq,seq[1:])]

for log in sorted((base/'runs').glob('*/*.txt')):
    name=log.stem
    dom=log.with_suffix('.dom.json')
    if not dom.exists():continue
    report=json.loads(log.with_suffix('.json').read_bytes())
    if report['exit']:continue
    data=log.read_text('utf8')
    tr=[json.loads(line[7:]) for line in data.splitlines() if line.startswith('SERVER ')]
    ui=json.loads(dom.read_bytes())
    assert len(tr)==len(ui)==8 and 'PASS counts 8' in data,log
    layout=report['layout']
    if layout=='writer':continue  # initial Windows path failure, no ACK
    sequence='paired' if name.endswith('P2') else 'quiet' if name.endswith('Q') else 'first'
    for s,b in zip(tr,ui):
        c=s['case']
        assert b['request']==s['request'] and b['ids']==s['ids'] and b['posts']==1 and b['pair'] and b['copies']==1
        assert s['final']==b['state']=='SUCCEEDED' and b['usage']==12
        if layout in ('writerB','final','ship','verify'):
            assert s['writer']['writes']>=1 and not s['writer']['restarts'],(name,s['writer'])
        m=s['ms'];t=b['ms']
        def elapsed(a,z):return round(m[z]-m[a],3) if a in m and z in m else None
        getter=b['gets']
        sent=[q['start'] for q in getter]
        lag=[]
        outstanding=[]
        for at,size in zip(b['changes'],b.get('sizes',[])):
            if layout=='base':break
            covers=[x for x,n in b.get('acks',[]) if n>=size]
            if covers:lag.append(max(0,min(covers)-at))
            outstanding.append(max(0,size-max([n for x,n in b.get('acks',[]) if x<=at] or [0])))
        item=dict(disk=log.parent.name,layout=layout,series=sequence,model=c['route'],
                  answer='long' if c['long'] else 'short',chat='second' if c['repeat'] else 'first',
                  area=c['area'],label=name,i=c['i'])
        io=[a-b for a,b in zip(s['io_end'],s['io_start'])]
        item['values']=dict(echo=t['self']-t['action'],post=t['post']-t['action'],prepare=m['provider_post'],
              headers=elapsed('provider_post','headers'),first_byte=m['first_byte'],content=m['first_content'],
              publish=elapsed('first_content','publish'),first=t['first']-t['action'],full=t['full']-t['action'],
              delivery=t['first']-t['received'],persist=elapsed('body_end','saved_SUCCEEDED'),saved=m['saved_SUCCEEDED'],
              settle=t['settled']-t['action'],capture=elapsed('prepare','prepare_end'),context=elapsed('context','context_end'),
              reserve=elapsed('reserve','reserve_end'),sent=elapsed('sent','sent_end'),get_count=len(getter),
              get_bytes=sum(q['bytes'] for q in getter),wire=s['wire_bytes'],chunks=len(b['changes']),
              visible_pause=max(delta(b['changes']),default=None),get_period=statistics.median(delta(sent)) if len(sent)>1 else None,
              writer_hold=sum(x[2] for x in s['locks']),wait=sum(x[1] for x in s['locks']),
              cancel_ms=s['cost']['cancelled'][1],cancel_calls=s['cost']['cancelled'][0],
              reads=s['cost']['_read_file_bounded'][0],index=s['cost']['load_workspace_run_index'][0],
              atomic_json=s['cost']['_atomic_json'][0],get_turn=s['cost']['_load'][0],
              io_read=io[0] or None,io_write=io[1] or None,io_read_bytes=io[3] or None,io_write_bytes=io[4] or None,
              server_rss=s['ram'],tree_rss=b.get('treeRSS'),heap=b['heap'],cards=b['maxCards'],long_frames=b['longFrames'],
              child_rss=s.get('child_rss'),screen_ack_ms=max(lag,default=None),screen_pending=max(outstanding,default=None),
              schedule_delay=elapsed('first_byte','last_content')-s['scheduled_last_ms'],
              **(s['writer'] or {}))
        rows.append(item)

def table(keys):
    grouped=defaultdict(list)
    for row in rows:
        grouped['/'.join(row[k] for k in keys)].append(row['values'])
    return {k:{name:stats([item.get(name) for item in v]) for name in sorted(set().union(*v))}
            for k,v in sorted(grouped.items())}
dump('samples.json',rows)
dump('distributions.json',dict(units='ms except counts and bytes, n / median / nearest-rank p95 / max',
    group=table(['disk','series','layout','model','answer','chat']),
    by_model=table(['disk','series','layout','model']),
    by_answer=table(['disk','series','layout','answer']),
    summary=table(['disk','series','layout'])))
print('validated',len(rows),'unique attempts, visible pairs, RAW, wire and ledger assertions')
for k,d in table(['disk','series','layout']).items():
    print(k,d['first'][0],*[round(d[n][1],1) for n in ('echo','prepare','first','full','persist','settle','cancel_ms','index')])


