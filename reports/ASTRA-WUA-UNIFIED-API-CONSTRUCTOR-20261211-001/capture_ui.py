"""Capture the two branches of the same OFFLINE editor using real DOM and synthetic server projections."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from web_alarm.server import WebAlarmApi
from web_alarm.ui import INDEX_HTML

def main():
    out=Path(sys.argv[1]).resolve(strict=True)
    edge=Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root=Path(tmp)
        api=WebAlarmApi(root/"fixture")
        cards=api.model_cards
        state=cards.save_external_api({"base_revision":0,"edit":{"provider_id":"cloudru","protocol":"openai-chat",
            "profile_id":None,"title":"Учебный профиль","timeout_seconds":30,
            "provider_model_id":cards.EXTERNAL_WIRE_ID,"api_key":"OFFLINE-CLOUDRU-UI-ONLY-EXAMPLE"}})
        fixtures={"/ultra/model-cards/external-api":state,"/ultra/model-cards":cards.catalog(),
                  "/ultra/connections":api.ultra_connections.catalog()}
        assert "OFFLINE-CLOUDRU-UI-ONLY-EXAMPLE" not in json.dumps(fixtures)
        for provider,model in [("gigachat","gigachat_2_max"),("cloudru",cards.EXTERNAL_MODEL_ID)]:
            marker="""<script>
            (async()=>{const routes=FIXTURES;
              api=async(path)=>routes[path]||{};chatPost=async()=>{throw Error('offline')};
              showView('evm');await loadEvm();await openConstructor(MODEL,'conn');})();
            </script>""".replace("FIXTURES",json.dumps(fixtures,ensure_ascii=True)).replace("openConstructor(MODEL","openConstructor("+json.dumps(model))
            page=root/(provider+".html")
            csp="""<meta http-equiv="Content-Security-Policy" content="connect-src 'none'; img-src data:; font-src 'none'; object-src 'none'">"""
            page.write_text(INDEX_HTML.replace("<head>","<head>"+csp).replace("</body>",marker+"</body>"),encoding="utf-8")
            image=out/("constructor-"+provider+".png")
            if image.exists():
                raise FileExistsError(image.name)
            subprocess.run([edge,"--headless=new","--disable-gpu","--disable-extensions","--disable-background-networking",
                "--disable-sync","--disable-component-update","--no-first-run","--no-default-browser-check",
                "--host-resolver-rules=MAP * ~NOTFOUND","--no-proxy-server","--user-data-dir="+str(root/("edge-"+provider)),
                "--window-size=1280,1180","--hide-scrollbars","--virtual-time-budget=2000","--screenshot="+str(image),
                page.as_uri()],capture_output=True,timeout=45,check=True)
            assert image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            print(json.dumps({"provider":provider,"png_bytes":image.stat().st_size}),flush=True)
if __name__=="__main__":
    main()
