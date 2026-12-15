from pathlib import Path
src=Path('reports/ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001')
p=Path(__file__).parent
text=(src/'cadence.py').read_text('utf8')
text=text.replace('calls.append(1000*(clock()-start))', '''duration=1000*(clock()-start)
            if __import__('sys')._getframe(1).f_code.co_name=='chunks':
                calls.append(duration)''')
(p/'cadence.py').write_text(text,'utf8')
source=Path('reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py').read_text('utf8')
source=source.replace("scratch.is_relative_to((root/'reports/_local').resolve())","scratch.name==here.parents[1].name and scratch.parent.name=='_ultra_agent_test'")
source=source.replace("elif kind=='direct': cmd+=args","elif kind=='direct': cmd+=args")
(p/'run_ssd.py').write_text(source,'utf8')
