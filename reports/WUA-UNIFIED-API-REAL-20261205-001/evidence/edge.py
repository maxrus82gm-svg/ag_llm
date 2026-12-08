"""Edge DOM smoke with isolated profile, synthetic editor and network disabled."""
import json, os, re, subprocess, tempfile
from pathlib import Path
from web_alarm.ui import INDEX_HTML
from web_alarm.server import WebAlarmApi
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    root=Path(tmp)
    state=WebAlarmApi(root/"registry").model_cards.external_api()
    page=INDEX_HTML.replace("<head>", """<head><meta http-equiv="Content-Security-Policy" content="connect-src 'none'">""")
    check="""<script>
    (async()=>{
      try {
        api=async()=>(STATE);
        document.getElementById('viewEvm').click();await openExternalApi();
        const sel=document.getElementById('externalApiTemplate');
        sel.value='cloudru';sel.onchange();
        const key=document.getElementById('externalApiKey');
        key.value='synthetic';key.oninput();
        const facts={type:key.type,mask:getComputedStyle(key).webkitTextSecurity,autocomplete:key.autocomplete,
          save:!document.getElementById('externalApiSave').disabled,options:sel.options.length,
          width:key.getBoundingClientRect().width,overflow:document.getElementById('externalApiPanel').scrollWidth>
              document.getElementById('externalApiPanel').clientWidth};
        closeWindow();facts.cleared=!key.value;
        document.body.dataset.smoke=encodeURIComponent(JSON.stringify(facts));
      }catch(e){document.body.dataset.smoke=encodeURIComponent(JSON.stringify({error:String(e)}))}
    })()</script>""".replace("STATE",json.dumps(state))
    path=root/"editor.html"
    path.write_text(page.replace("</body>",check+"</body>"),encoding="utf-8")
    edge=Path(os.environ["ProgramFiles(x86)"])/"Microsoft/Edge/Application/msedge.exe"
    out=subprocess.run([edge,"--headless=new","--disable-gpu","--disable-background-networking","--disable-sync",
        "--disable-component-update","--no-first-run","--no-default-browser-check","--host-resolver-rules=MAP * ~NOTFOUND",
        "--no-proxy-server","--user-data-dir="+str(root/"edge"),"--window-size=1280,920","--virtual-time-budget=1200",
        "--dump-dom",path.as_uri()],capture_output=True,timeout=40,check=True)
    from urllib.parse import unquote
    facts=json.loads(unquote(re.search(rb'data-smoke="([^"]+)"',out.stdout)[1].decode()))
    print(facts)
    assert facts["type"]=="text" and facts["mask"]=="disc" and facts["autocomplete"]=="off"
    assert facts["save"] and facts["cleared"] and facts["options"]>=2 and facts["width"]>0 and not facts["overflow"]
