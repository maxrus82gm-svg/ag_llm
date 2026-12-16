"""Recompute H86 vs current measurements. Each observation is from a sanitized raw log.
Use 'partial' only while the matrix is running. Final execution requires complete pairs.
"""
import json,sys,math,statistics,re,collections
from pathlib import Path
p=Path(__file__).parent
e=p.parent
partial='partial' in sys.argv
def read(f):return json.loads(f.read_bytes())
def write(name,obj):
    (p/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')
def pct(data):
    a=sorted(x for x in data if x is not None)
    if a:return [len(a),round(statistics.median(a),3),round(a[math.ceil(.95*len(a))-1],3),round(a[-1],3)]
def table(data,keys):
    g=collections.defaultdict(list)
    for x in data:g['/'.join(x[k] for k in keys)].append(x['metrics'])
    return {k:{name:pct([row.get(name) for row in obs]) for name in sorted(set().union(*obs))} for k,obs in sorted(g.items())}
def delta(a):return [z-y for y,z in zip(a,a[1:])]
def logs(d):return d.read_text('utf8').splitlines()
def objects(d,tag):return [json.loads(line.split(tag+' ',1)[1]) for line in logs(d) if line.startswith(tag+' ')]
def one(d,tag):
    a=objects(d,tag)
    assert len(a)==1,d
    return a[0]
rows=[];pairs=collections.defaultdict(dict);hist=[];gui=[];stop=[];cases=[]
for disk in ('M','S','C'):
    root=p/'runs'/disk
    f=root/'pairHistoryP.txt'
    if f.exists():
        for h in objects(f,'SAMPLE'):
            assert h['rows'][0]['label']=='cold' and h['rows'][0]['reads']==2000
            for sample in h['rows']:
                if sample['label'] in ('warm','page'):assert sample['reads']==0,sample
                hist.append(dict(disk=disk,version=h['version'],phase=sample['label'],rep=h['rep'],
                    metrics={k:v for k,v in sample.items() if k!='label'}))
    for f in sorted(root.glob('edge*Bench*.txt')):
        key=f.stem
        opened=re.fullmatch('edge(base|checked)BenchOpen(Chrome|Edge)W([123])',key)
        if opened:
            version,browser,rep=opened.groups()
            if read(f.with_suffix('.json'))['exit']:
                print('OBSERVED FAILURE',key)
                continue
            val=one(f,'OPEN')
            assert val['jump']['requests']==1 and val['cold']['count']==val['reload']['count']==50
            gui.append(dict(disk=disk,browser=browser,version=version,rep=rep,metrics={
                'cold':val['cold']['ms'],'F5':val['reload']['ms'],'jump':val['jump']['ms'],
                'cards':val['jump']['dom'],'start':float(next(x.split()[1] for x in logs(f) if x.startswith('READY_MS ')))}))
        match=re.fullmatch('edge(base|checked)Bench(Pro|Ultra|Cloud)(Chrome|Edge)(Solo|Peer)(P|R)',key)
        if not match:continue
        version,model,browser,load,trial=match.groups()
        if trial=='R':
            assert (disk,browser,load)==('M','Chrome','Solo')
            load='Reverse'
        assert read(f.with_suffix('.json'))['exit']==0,f
        traces=objects(f,'SERVER')
        dom=read(f.with_suffix('.dom.json'))
        assert len(traces)==len(dom)==8 and any(x.startswith('PASS counts 8') for x in logs(f)),key
        for tr,u in zip(traces,dom):
            c=tr['case']
            assert tr['request']==u['request'] and tr['ids']==u['ids'] and u['posts']==1
            assert u['pair'] and u['copies']==1 and u['usage']==12 and u['state']==tr['final']=='SUCCEEDED'
            assert c['route']==model and len(tr['emitted_ms'])==(26 if c['long'] else 4)
            assert bool(tr['peer_ms'])==(load=='Peer') and not tr.get('peer_error')
            a=tr['ms']; b=u['ms']; w=tr['writer']
            assert w['restarts']==0 and w['writes']>0
            pair=(disk,browser,load,model,c['area'],c['long'],c['repeat'])
            assert version not in pairs[pair]
            pairs[pair][version]=[tr['wire_sha256'],tr['scheduled_last_ms'],u['sizes'][-1]]
            lag=[];back=[]
            for at,size in zip(u['changes'],u['sizes']):
                covered=[ms for ms,n in u['acks'] if n>=size]
                assert covered
                lag.append(max(0,min(covered)-at))
                n=max([n for ms,n in u['acks'] if ms<=at] or [0])
                back.append(max(0,size-n))
            pause=delta(u['changes'])
            periods=delta([get['start'] for get in u['gets']])
            io=[x-y for x,y in zip(tr['io_end'],tr['io_start'])]
            vals=dict(echo=b['self']-b['action'],post=b['post']-b['action'],prepare=a['provider_post'],
              context=a['context_end']-a['context'],accept=a['saved_ACCEPTING'],user_raw=a['user_raw_end']-a['user_raw'],
              ready=a['saved_READY'],attempt=a['saved_ATTEMPTING'],reserve=a['reserve_end']-a['reserve'],
              sent=a['sent_end']-a['sent'],headers=a['headers']-a['provider_post'],content=a['first_content'],
              publish=a['publish']-a['first_content'],first=b['first']-b['action'],receive_frame=b['first']-b['received'],
              last=a['last_content'],full=b['full']-b['action'],save=a['saved_SUCCEEDED']-a['body_end'],
              assistant_raw=a['assistant_raw_end']-a['assistant_raw'],receipt=b['post_receipt']-b['action'],
              settled=b['settled']-b['action'],refresh=b['settled']-b['history'],
              visible_updates=len(u['changes']),max_pause=max(pause,default=None),median_pause=statistics.median(pause) if pause else None,
              api_slip=max(abs(when-(115+i*61)) for i,when in enumerate(tr['emitted_ms'])),
              status_bytes=sum(g['bytes'] for g in u['gets']),status_gets=len(u['gets']),
              status_period=statistics.median(periods) if periods else None,
              wait=sum(x[1] for x in tr['locks']),hold_nested=sum(x[2] for x in tr['locks']),
              load_turn=tr['cost']['_load'][0],read_calls=tr['cost']['_read_file_bounded'][0],
              read_ms=tr['cost']['_read_file_bounded'][1],write_json=tr['cost']['_atomic_json'][0],
              write_ms=tr['cost']['_atomic_json'][1],cancel_ms=tr['cost']['cancelled'][1],
              server_rss=tr['ram'],server_cpu_ms=tr['cpu_ms'],read_ops=io[0],write_ops=io[1],
              read_bytes=io[3],write_bytes=io[4],wire_bytes=tr['wire_bytes'],renderer_ms=u['renderer_ms'],
              browser_cpu_ms=sum(u['browser']['cpu_ms']),tree_rss=u['browser']['total'],heap=u['heap'],
              cards=u['maxCards'],long_frames=u['longFrames'],writer_depth=w['depth'],writer_writes=w['writes'],
              writer_age=w['age_ms'],writer_lag=w['lag_bytes'],drain=w['drain_ms'],writer_cpu_ms=w['process']['cpu_ms'],
              writer_rss=w['process']['peak'],writer_reads=w['process']['io'][0],writer_write_ops=w['process']['io'][1],
              screen_ack=max(lag),screen_bytes=max(back),peer_count=len(tr['peer_ms']),
              peer_ms=statistics.median(tr['peer_ms']) if tr['peer_ms'] else None,peer_max=max(tr['peer_ms'],default=None))
            rows.append(dict(disk=disk,browser=browser,load=load,model=model,area=c['area'],answer='long' if c['long'] else 'short',
                chat='second' if c['repeat'] else 'first',version=version,label=key,i=c['i'],
                metrics={k:round(v,3) if v is not None else None for k,v in vals.items()}))
for disk in ('M','S','C'):
    for path in sorted((e/'browser/runs'/disk).glob('*Bench*.txt')):
        m=re.fullmatch('edge(base|checked)BenchStop(Chrome|Edge)J([1-3])',path.stem)
        if m:
            x=one(path,'STOP')
            assert x['posts']==1 and x['result']['resends']==0 and len(x['checks'])==4 and all(c['refusal'] and c['kept'] and c['stillSame'] for c in x['checks'])
            stop.append(dict(version=m[1],browser=m[2],i=m[3],metrics=dict(receipt=x['receipt'],owner=x['owner'],peer=one(path,'SERVER')['peer']['ms'])))
        m=re.fullmatch('edgecheckedBenchNetwork(Chrome|Edge)T(\\d\\d)',path.stem)
        if m:
            x=read(path.with_suffix('.dom.json'))
            assert x['visible'] and x['post_count']==1 and x['cdp']['failed']==1 and x['cdp']['newDocument']
            assert not x['cdp'].get('protocolError') and x['terminal'][0]['ids'][-2:]==x['terminal'][1]['ids'][-2:]
            assert all(win['copies']==win['answer']==1 and win['fresh'] for win in x['terminal'])
            assert all(x['after'][tag]['correct'] for tag in ('after_reload','after_status','after_older','after_refresh'))
            assert any(line.startswith('PASS 1 POST') for line in logs(path))
            cases.append(dict(browser=m[1],n=int(m[2]),disk=disk,wait_ms=[w['waitForIdsMs'] for w in x['terminal']],
               shift=x['after']['after_older']['shift'],f5=x['navigation'],failure=x['cdp']['at'],shutdown=next(l.split()[1] for l in logs(path) if l.startswith('SERVER_STOPPED '))))
for k,v in pairs.items():
    if len(v)==2:assert v['base']==v['checked'],(k,v)
if not partial:
    assert len(rows)==624 and len(pairs)==312 and len(cases)==20 and len(stop)==12
    assert len(hist)==6*(3+1+100+40)
    for b in ('Chrome','Edge'):assert sorted(c['n'] for c in cases if c['browser']==b)==list(range(1,11))
group=['disk','browser','load']
stats=dict(series=table(rows,group+['version']),model=table(rows,group+['model','version']),
    length=table(rows,group+['answer','version']),detail=table(rows,group+['model','answer','chat','version']),
    neighbor=table([dict(v,metrics=dict(peer=v['metrics']['peer_ms'])) for v in rows if v['load']=='Peer'],['disk','browser','version']),
    history=table(hist,['disk','phase','version']),screen=table(gui,['disk','browser','version']),
    stop=table(stop,['browser','version']))
write('distributions.json',stats)
write('samples.json',rows)
write('opening.json',dict(history=hist,browser=gui,stop=stop))
write('network.json',cases)
print(len(rows),'attempts',len(pairs),'pairs',len(gui),'navigations',len(cases),'network',len(stop),'stop')
for g,metrics in [('series',['prepare','first','full','settled','save','status_bytes','peer_ms']),('history',['ms']),('screen',['cold','F5','jump']),('stop',['receipt','owner','peer'])]:
 for k,v in stats[g].items():
    print(k,' '.join(str(tuple(round(i,2) for i in v[f])) if v[f] else '-' for f in metrics))

