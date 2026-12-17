"""Persistent 16-state EVM matrix. Uses temporary, server-issued synthetic IDs only."""
from test_web_alarm_api_profiles import ProfileTests,selection,WIRE
from web_alarm.api_profiles import destinations

assert __debug__
c=ProfileTests()
c.setUp()
try:
    masks=set()
    pid=None
    for i in range(16):
        args={k:bool(i & (1<<j)) for j,k in enumerate(['chat','blueprints','overview'])}
        reply=c.save(pid,[selection(WIRE,**args)])
        pid=reply['saved_profile_id']
        mid=c.cards._cloud_model_id(pid,WIRE)
        conn=c.cards.card(mid)['connection_id']
        fav=bool(i&8)
        c.cards.save_view(dict(section='favorites',order=[conn] if fav else [],base_revision=c.cards.view()['revision']))
        c.restart()
        row=c.state()['constructor']['models'][mid]
        current={k:row[k] for k in args}
        actual=conn in c.cards.view()['sections']['favorites']
        assert current==args and fav==actual and c.cards.is_enabled(mid)
        masks.add(tuple(current.values())+(actual,))
        print('PERSISTED',i,current,'favorite',actual)
    assert len(masks)==16
    card=c.cards.card(mid)
    assert card['params_billion'] is None and card['params_source']=='unknown'
    print('PASS 16/16 independent selections. Absent parameter metadata remains unknown.')
finally:
    c.doCleanups()
