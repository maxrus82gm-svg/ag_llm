"""Run via the OFFLINE guard. Temporary registry, real local HTTP and a synthetic Cloud.ru adapter."""
import json
import os
from pathlib import Path
import subprocess
import sys

from test_web_alarm_ordinary_application import CloudRuApplicationTests
from test_web_alarm_api_constructor import ROUTE
from model_registry import CLOUDRU_WIRE_ID


def main():
    mode, out = sys.argv[1:]
    case = CloudRuApplicationTests("test_cloudru_stream_standard_turn_reopen_and_ledger")
    case.setUp()
    try:
        cards = case.api.model_cards
        def put(**data):
            data.update(base_revision=cards.external_api()["revision"])
            return case.api.dispatch("POST", ROUTE, data)[1]
        pid = cards.external_api()["constructor"]["models"][case.model]["profile_id"]
        put(edit=dict(provider_id="cloudru", protocol="openai-chat", profile_id=pid,
                      title="Neuropolis Cloud.ru", timeout_seconds=30))
        case.catalog_ids = [CLOUDRU_WIRE_ID, "Qwen", "DeepSeek", "GLM", "Kimi"]
        if mode != "before":
            other = put(new_api_profile="Рабочий")["saved_api_profile"]
            person = put(new_api_profile="Личный")["saved_api_profile"]
            # Use two profiles to check that no stored secret follows a switch.
            for owner, name in [(person, "Личный адрес"), (other, "Neuropolis Cloud.ru")]:
                resp = put(api_profile=owner, connection=dict(provider_id="cloudru", protocol="openai-chat",
                        profile_id=None, title=name, timeout_seconds=30, diagnostic_limit_chars=1000,
                        base_url=cards.EXTERNAL_URL, api_key=case.key),
                        selections=[dict(provider_model_id=wire,chat=c,blueprints=b)
                                    for wire,c,b in [(CLOUDRU_WIRE_ID,True,False),("Qwen",False,True),("Kimi",True,True)]])
            put(api_profile=other, connection=dict(provider_id="gigachat",protocol="gigachat-oauth",
                        profile_id=None,title="Основной",timeout_seconds=30,diagnostic_limit_chars=1000,
                        base_url=cards.external_api()["constructor"]["providers"]["gigachat"]["base_url"]),selections=[])
        import web_alarm.server as app
        from concurrent.futures import ThreadPoolExecutor
        import struct
        addon = Path(__file__).with_name("screen.js").read_text("utf8")
        app.INDEX_HTML = app.INDEX_HTML.replace("</body>", "<script>\n"+addon+"\n</script></body>")
        class Capture(app._JsonHandler):
            def do_POST(self):
                if not self.path.startswith('/__offline_ux/'):
                    return super().do_POST()
                size = int(self.headers["Content-Length"])
                assert self.client_address[0]=="127.0.0.1" and 0 < size < 8000
                result = json.loads(self.rfile.read(size))
                assert case.key not in str(result)
                receipts[self.path.split("/")[-1]] = result
                self._send_json(200,{})
        server = case.serve(ordinary_factory=case.factory)
        server.RequestHandlerClass=Capture
        receipts={}
        home=Path(os.environ["CODEX_REVIEW_SANDBOX"]).resolve()
        target=Path(out).resolve()
        assert target.parent==Path.cwd().parent
        target.mkdir(exist_ok=False)
        def capture(item):
            name,scale=item
            label=name+'-'+str(scale)
            # Edge has a minimum layout width, smaller PNG sizes silently crop the right edge.
            width,height=(516,1350) if scale==0 else (round(150000/scale),round(150000/scale))
            edge=Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
            png=target/(label+".png")
            args=[edge,"--headless=new","--disable-gpu","--disable-background-networking","--disable-sync",
                  "--disable-component-update","--disable-extensions","--no-first-run","--no-default-browser-check",
                  "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1","--no-proxy-server",
                  "--user-data-dir="+str(home/label),"--window-size=%d,%d"%(width,height),
                  "--force-device-scale-factor="+str((scale or 100)/100),"--disable-popup-blocking","--virtual-time-budget=14000",
                  "--screenshot="+str(png),f"http://127.0.0.1:{server.server_address[1]}/?scene={name}&label={label}#evm"]
            proc=subprocess.run(args,capture_output=True,timeout=60)
            result=receipts.get(label,{})
            if png.exists():
                result["pixels"]=struct.unpack(">II",png.read_bytes()[16:24])
            if result.get("layout"):
                layout = result["layout"]
                assert layout["dialog"]["right"] * layout["dpr"] <= result["pixels"][0] + 1
                assert layout["dialog"]["bottom"] * layout["dpr"] <= result["pixels"][1] + 1
            print(label,proc.returncode,json.dumps(result,ensure_ascii=False),flush=True)
            return proc.returncode==0 and result.get("result")=="OK" and png.exists()
        items=[("before",100)] if mode=="before" else [("empty",100)]+[
            (n,k) for k in ([100] if mode=="quick" else [100,125,150,0]) for n in ("connection","models","advanced")]
        if mode=="flow":items=[]
        if mode=="chat":items=[("chat",100)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            checked=list(pool.map(capture,items))
        if mode not in ("before","quick","chat"):
            checked.append(capture(("interactive",100)))
        (target/"measurements.json").write_text(json.dumps(receipts,ensure_ascii=False,indent=2)+"\n","utf8")
        print(json.dumps({"adapter_calls":[c[0] for c in case.calls],"results":checked}))
        assert all(c[0]=="GET" for c in case.calls)
        assert all(checked)
    finally:
        case.doCleanups()


if __name__ == "__main__":
    main()
