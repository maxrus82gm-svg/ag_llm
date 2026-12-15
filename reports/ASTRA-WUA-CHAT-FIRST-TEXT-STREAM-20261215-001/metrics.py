"""Rebuild the timing table from synthetic paired SERVER and DOM events. No online calls."""
from pathlib import Path
from statistics import median
import json
import sys
import collections

here=Path(__file__).resolve().parent
proof=here/'evidence'
routes=('Pro','Ultra','Cloud')
versions=('before','after')
def read(p):
    return json.loads(p.read_bytes())

def measurements():
    final=read(here/'sources.json')['source_sha256']
    initial=read(proof/'provenance.json')['source_sha256']
    inventory=read(proof/'runs.json')['entries']
    samples=[]
    for route in routes:
        for version in versions:
            base=version=='before'
            label=('edgeRedBench' if base else 'edgeGreenBench')+route+('1' if base else '3')
            run=inventory[label]
            assert run['exit']==0 and run['source_sha256']==(initial if base else final)
            log=(here/run['log']).read_text('utf-8')
            assert 'PASS counts 32 unique POST, attempts, wire SHA and RAW matched' in log
            cases=[json.loads(line[7:]) for line in log.splitlines() if line.startswith('SERVER ')]
            dom=read(proof/'dom'/(label+'.json'))
            assert len(cases)==len(dom)==32
            assert len(set(d['attempt'] for d in dom))==len(set(d['request'] for d in dom))==32
            for i,(tr,d) in enumerate(zip(cases,dom)):
                c=tr['case']
                assert c['i']==i and c['route']==route and d['model']==c['model']
                assert d['request']==tr['request'] and d['ids']==tr['ids'] and d['pair']
                assert d['posts']==d['copies']==1 and d['usage']==12 and d['cleared']
                assert tr['final']==d['state']=='SUCCEEDED' and tr['saves']==['ACCEPTING','READY','ATTEMPTING','SUCCEEDED']
                assert tr['stream']==(not base or route=='Cloud')
                st,ui=tr['ms'],d['ms']
                assert st['provider_post']<st['first_content']<=st['body_end']<st['saved_SUCCEEDED']
                assert ui['action']<ui['self']<ui['first']<=ui['full']<=ui['settled']
                assert ui['post']<ui['post_receipt'] and ui['received']<=ui['first']+.01
                if c['gate']:
                    assert i==0 and d['gateVisible']==tr['stream']
                    assert st['barrier']<st['released']<st['last_content']
                    assert (proof/'screens'/label/'held.png').exists()
                    if tr['stream']:
                        assert st['publish']<=st['barrier']
                # Best of five local monotonic calibration round trips in the same page.
                # Midpoint estimate, no symmetry assumed. Bound includes clock quantization.
                half=d['clock']['rtt']/2+.25
                origin=tr['start']*1000-(d['start']+d['clock']['offset'])
                def dt(b,a='action'):
                    return ui[b]-ui[a]
                client={k:dt(k) for k in ('self','post','accepted','received','first','full','post_receipt','settled')}
                starts=[v[1] for v in tr['locks']]
                gets=d['gets']
                assert all(x['bytes']>0 for x in gets)
                transfer=ui['first']-origin-st['first_content']
                assert transfer>=-half
                if c['gate'] and tr['stream']:
                    assert ui['first']+half<origin+st['released']
                facts=dict(**client,server_in=origin-ui['action'],setup=st['provider_post'],
                     content_wait=st['first_content']-st['provider_post'],sim_ready=st['first_content_ready']-st['provider_post'],
                     auth=st.get('auth_end',0)-st.get('auth',0) if 'auth' in st else None,
                     context=st['context_end']-st['context'],prepare=st['prepare_end']-st['prepare'],
                     admit=st['admit_end']-st['admit'],header_wait=st['headers']-st['provider_post'],
                     byte_wait=st['first_byte']-st['provider_post'],total_lock_wait=sum(starts),max_lock_wait=max(starts,default=0),
                     publication=st['publish']-st['first_content'] if 'publish' in st else None,
                     content_to_frame=transfer,receive_to_frame=dt('first','received'),get_count=len(gets),
                     get_ms=sum(x['duration'] for x in gets),get_bytes=sum(x['bytes'] for x in gets),
                     get_chars=sum(x['chars'] for x in gets),distinct_visible_lengths=len(d['lengths']),
                     last_to_save=st['saved_SUCCEEDED']-st['last_content'],sync_bound=half)
                assert abs(facts['server_in']+facts['setup']+facts['content_wait']+transfer-facts['first'])<.01
                samples.append(dict(route=route,version=version,area=c['area'],filled=c['filled'],long=c['long'],
                    repeat=c['repeat'],rep=c['rep'],barrier=c['gate'],visible_on_hold=d['gateVisible'],key_hash16=d['request'],
                    label=label,index=i,metrics={k:None if v is None else round(v,3) for k,v in facts.items()}))
    return samples

def stats(rows):
    out={}
    for k in rows[0]['metrics']:
        values=[p['metrics'][k] for p in rows if p['metrics'][k] is not None]
        out[k]=dict(n=len(values),min=min(values),median=round(median(values),3),max=max(values)) if values else None
    return out

def summary(samples):
    data=[]
    for route in routes:
        for version in versions:
            allrows=[p for p in samples if p['route']==route and p['version']==version and not p['barrier']]
            assert len(allrows)==31
            groups=[{}]+[{k:v} for k,options in [('area',('personal','workspace')),('filled',(False,True)),('long',(False,True)),('repeat',(False,True))] for v in options]
            groups.extend(dict(area=a,filled=f,long=l,repeat=r) for a in ('personal','workspace') for f in (False,True) for l in (False,True) for r in (False,True))
            for dims in groups:
                subset=[p for p in allrows if all(p[k]==v for k,v in dims.items())]
                data.append(dict(route=route,version=version,filters=dims,n=len(subset),stats=stats(subset)))
    return data

if __name__=='__main__':
    s=measurements()
    groups=summary(s)
    if '--build' in sys.argv:
        for f,d in [('samples',s),('distribution',groups)]:
            p=proof/(f+'.json')
            with p.open('x',encoding='utf8',newline='\n') as out:
                json.dump(d,out,ensure_ascii=False,indent=1)
                out.write('\n')
    assert s==read(proof/'samples.json') and groups==read(proof/'distribution.json')
    print('PASS',len(s),'attempts,',len(groups),'groups, all barrier states and pair IDs verified')
