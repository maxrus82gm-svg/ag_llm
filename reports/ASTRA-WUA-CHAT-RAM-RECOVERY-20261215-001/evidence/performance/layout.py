from pathlib import Path
import hashlib,sys,json,ast
repo=Path.cwd()
task=Path(__file__).resolve().parents[2].name
box=repo/'reports/_local'/task
layout=sys.argv[1]
src=box/'base'
out=Path(sys.argv[2]) if len(sys.argv)>2 else box
dest=out/layout
dest.mkdir(parents=True,exist_ok=False)
files=list(json.loads((repo/'reports/ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001/sources.json').read_bytes())['files'])
more=['web_alarm/chat_history_cache.py','web_alarm/chat_recovery_writer.py','test_web_alarm_chat_recovery.py','test_web_alarm_chat_history_cache.py','test_web_alarm_chat_performance.py']
pin={}
for f in [*files,*more]:
    if layout=='base':
        if f in more:continue
        origin=src/f
    else:
        origin=repo/f
        if origin.exists() and f in more:pass
        elif f in more:continue
        if layout in ('cache','writer','writerB','render'):
            use={'cache':['context_storage.py','web_alarm/ultra_chat.py','web_alarm/ordinary_provider.py','web_alarm/chat_sidebar.py','web_alarm/ordinary_chat_bridge.py','ordinary_chat_service.py','web_alarm/cloudru_transport.py'],
                 'writer':['web_alarm/turn_service.py'],'writerB':['web_alarm/turn_service.py'],
                 'render':['web_alarm/ui.py']}[layout]
            if f not in use and f not in more: origin=src/f
    path=dest/f
    path.parent.mkdir(parents=True,exist_ok=True)
    data=origin.read_bytes()
    if layout in ('writer','writerB') and f=='web_alarm/ultra_chat.py':
        source=Path(f).read_text('utf8')
        helper=next(x for x in ast.parse(source).body if getattr(x,'name','')=='_chat_metadata_bytes')
        data+=b'\n'+ast.get_source_segment(source,helper).encode()+b'\n'
    path.write_bytes(data)
    pin[f]=dict(lf_sha256=hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest(),bytes_sha256=hashlib.sha256(data).hexdigest())
(out/(layout+'.json')).write_text(json.dumps(dict(source_sha256=hashlib.sha256(json.dumps(pin,sort_keys=True).encode()).hexdigest(),files=pin),indent=2),'utf8')


