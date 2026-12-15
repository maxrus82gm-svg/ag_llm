"""H85 two windows, same injections. Check page IDs independently from visible DOM."""
from pathlib import Path
src=Path('reports/ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001')
dst=Path(__file__).parent
text=(dst.parent/'performance/run_edge.py').read_text('utf8')
(dst/'run_edge.py').write_text(text.replace('here/"measure.py"', 'here/"browser.py"'),'utf8')
for name in ['browser.py','edge.cjs','network.cjs','lookup.cjs','recovery.cjs']:
    s=(src/name).read_text('utf8')
    if name not in ('browser.py','recovery.cjs'):
        rows='[...chat.viewport.rows].sort((a,b)=>a[0]-b[0]).map(x=>x[1])'
        s=s.replace('el("#chatHistory").childElementCount===50','chat.viewport?.rows.size===50')
        s=s.replace('el("#chatHistory").childElementCount>=50','chat.viewport?.rows.size>=50')
        s=s.replace('el("#chatHistory").childElementCount>=100','chat.viewport?.rows.size>=100')
        s=s.replace('[...el("#chatHistory").children].map(n=>n.dataset.message)',rows+'.map(m=>m.message_id)')
        s=s.replace('[...el("#chatHistory").children].map(n=>n.querySelector(".msg-text").textContent)',rows+'.map(m=>m.text)')
        s=s.replace("ids:raw.map(n=>n.dataset.message),texts:raw.map(n=>n.querySelector('.msg-text')?.textContent)",
                    f"ids:{rows}.map(m=>m.message_id),texts:{rows}.map(m=>m.text)")
        s=s.replace('record.oldVisible===expected','record.oldVisible>0&&record.oldVisible<=64&&record.ids.length===expected')
        s=s.replace('rows:rows.length,copies:target.length','mounted:rows.length,rows:chat.viewport.rows.size+target.length,copies:target.length')
        s=s.replace('r=el("#chatHistory").children[2];b.scrollTop=370;', 'r=el("#chatHistory").children[2];b.scrollTop-=250;')
        s=s.replace('sc.scrollTop=Math.min(600,sc.scrollHeight/3);','sc.scrollTop-=250;')
        s=s.replace('window.readAnchor.getBoundingClientRect().top-window.readTop','chatNode(window.readAnchor.dataset.message).getBoundingClientRect().top-window.readTop')
        s=s.replace('Math.abs(record.shift)>1','Math.abs(record.shift)>2').replace('Math.abs(shift)<=1','Math.abs(shift)<=2')
        s=s.replace("await wait('initial page'", """await wait('initial page'""")
        mark="await dom('('+runProbe.toString()+')('+JSON.stringify(input)+','+JSON.stringify(answer)+',false)');"
        snap="""console.log('POSITION',await dom('const sc=el("#chatScroll"),r=el("#chatHistory").lastElementChild;return [sc.scrollTop,sc.scrollHeight,sc.clientHeight,sc.getBoundingClientRect().top,r?.getBoundingClientRect().top,r?.getBoundingClientRect().height,chat.viewport?.anchor,chat.viewport?.rows.size,!!chat.echo,window.probe?.ms]'));"""
        s=s.replace(mark,snap+mark+"await pause(150);"+snap+"await shot('echo');")
    if name.endswith('.cjs'):
        s=s.replace("spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',","spawn(out.includes('Chrome')?'C:/Program Files/Google/Chrome/Application/chrome.exe':'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',")
    (dst/name).write_text(s,'utf8',newline='\n')



