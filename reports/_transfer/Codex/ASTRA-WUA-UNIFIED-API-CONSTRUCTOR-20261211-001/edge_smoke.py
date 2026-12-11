"""Isolated file-page run of the shipped editor in Edge. No runtime, real keys or remote fetch."""
import html
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote
from web_alarm.ui import INDEX_HTML
from web_alarm.server import WebAlarmApi

def main():
    edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
    if not edge.is_file():
        raise RuntimeError("Edge unavailable")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root=Path(tmp)
        api=WebAlarmApi(root/"private-fixture")
        state=api.model_cards.external_api()
        card_data=api.model_cards.catalog()
        marker="""<script>
        (async()=>{
          const el=id=>document.getElementById(id);
          const facts={writes:0};
          try{
            const server=STATE;
            api=async(path)=>{if(path==='/ultra/model-cards/external-api')return server;throw Error('offline fixture')};
            chatPost=async()=>{facts.writes++;throw Error('unexpected write')};
            evm.cards=CARDS;
            document.querySelectorAll('main,section,#evmView').forEach(n=>{if(n.id==='evmView'||n.contains(el('evmSettingsWindow')))n.hidden=false});
            await openConstructor('gigachat_2_max');
            const win=el('evmSettingsWindow'),tabs=Array.from(win.querySelectorAll('[role=tab]')).map(v=>v.textContent);
            facts.native=el('evmSetProvider').value;facts.hiddenKey=el('apiSecretLabel').hidden;
            facts.alias=el('apiModelLabel').value;
            await openConstructor();
            facts.sameWindow=win===el('evmSettingsWindow')&&el('evmPaneConn').contains(el('externalApiPanel'));
            facts.tabs=tabs;
            el('externalApiTemplate').value='cloudru';el('externalApiTemplate').onchange();
            const key=el('externalApiKey');key.value='OFFLINE-SMOKE-VALUE';key.oninput();
            facts.mask=getComputedStyle(key).webkitTextSecurity;
            facts.autocomplete=key.autocomplete;facts.save=!el('externalApiSave').disabled;facts.visible=key.getBoundingClientRect().width>0;
            facts.cloud=el('evmSetProvider').value;
            facts.overflow=win.querySelector('[role=dialog]').scrollWidth>win.querySelector('[role=dialog]').clientWidth+1;
            closeWindow();facts.cleared=!key.value;
          }catch(e){facts.error=e.name}
          document.body.dataset.constructorSmoke=encodeURIComponent(JSON.stringify(facts));
        })();</script>""".replace("STATE",json.dumps(state,ensure_ascii=True)).replace("CARDS",json.dumps(card_data,ensure_ascii=True))
        csp="""<meta http-equiv="Content-Security-Policy" content="connect-src 'none'; img-src data:; font-src 'none'; object-src 'none'">"""
        page=root/"editor.html"
        page.write_text(INDEX_HTML.replace("<head>","<head>"+csp).replace("</body>",marker+"</body>"),encoding="utf-8")
        for width in (1280,460):
            out=subprocess.run([edge,"--headless=new","--disable-gpu","--disable-background-networking","--disable-sync",
                "--disable-component-update","--disable-extensions","--no-first-run","--no-default-browser-check",
                "--host-resolver-rules=MAP * ~NOTFOUND","--no-proxy-server","--user-data-dir="+str(root/("edge-"+str(width))),
                "--window-size="+str(width)+",920","--virtual-time-budget=1500","--dump-dom",page.as_uri()],
                capture_output=True,timeout=45,check=True)
            match=re.search(rb'data-constructor-smoke="([^"]+)"',out.stdout)
            assert match,"DOM receipt missing"
            facts=json.loads(unquote(html.unescape(match[1].decode())))
            print(json.dumps({"width":width,**facts},ensure_ascii=False),flush=True)
            assert facts=={"writes":0,"native":"gigachat","hiddenKey":True,"alias":"GigaChat 2 Max","sameWindow":True,
                "tabs":["Подключение","Модель","Дополнительно"],"mask":"disc","autocomplete":"off","save":True,
                "visible":True,"cloud":"cloudru","overflow":False,"cleared":True}
if __name__=="__main__":
    main()
