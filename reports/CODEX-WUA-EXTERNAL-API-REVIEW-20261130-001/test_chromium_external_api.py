"""Use a disposable Chromium profile and the actual loopback EVM page."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from web_alarm import server

PROBE = """
<output id="review-result">PENDING</output>
<script>
async function independentExternalReview(){
  const node=id=>document.getElementById(id);
  const require=(flag,name)=>{if(!flag)throw Error(name)};
  const wait=async predicate=>{
    for(let i=0;i<200;i++){if(predicate())return;await new Promise(r=>setTimeout(r,30))}
    throw Error('wait');
  };
  const key='OFFLINE-BROWSER-CANARY-5567';
  const open=node('externalApiOpen'),field=node('externalApiKey'),save=node('externalApiSave');
  const close=node('externalApiCancel'),remove=node('externalApiDelete');
  const panel=node('externalApiPanel'),report=node('review-result');
  const url='/ultra/model-cards/external-api';
  try{
    await node('viewEvm').onclick();
    require(open.getBoundingClientRect().width>0 && open.closest('#evmApiCol'),'button');
    await open.onclick();
    require(!panel.hidden && field.type==='password' && field.labels.length===1,'accessible field');
    require(document.activeElement===node('externalApiName'),'focus entry');
    field.value=key;
    close.click();
    require(panel.hidden && field.value==='' && document.activeElement===open,'cancel');
    require((await (await fetch(url)).json()).connection===null,'cancel persistence');
    await open.onclick();
    field.value=key;
    const first=save.onclick();
    require(save.disabled && close.disabled && field.value==='','single flight');
    await save.onclick();
    await first;
    await wait(()=>!remove.hidden);
    let metadata=await (await fetch(url)).json();
    require(metadata.revision===1 && metadata.generation_allowed===false,'save');
    require(!JSON.stringify([localStorage,sessionStorage]).includes(key),'browser stores');
    const cards=(await (await fetch('/ultra/connections')).json()).columns.api.connections;
    require(cards.length===7 && cards.some(x=>x.provider==='cloudru'&&!x.selectable),'seven cards');
    const width=panel.getBoundingClientRect().width;
    require(width>0 && width<=innerWidth && panel.scrollWidth<=panel.clientWidth+2,'form layout');
    await open.onclick();
    require(field.value==='' && !remove.hidden,'reopen');
    window.confirm=()=>false;
    await remove.onclick();
    metadata=await (await fetch(url)).json();
    require(metadata.revision===1,'cancel deletion');
    window.confirm=()=>true;
    await remove.onclick();
    metadata=await (await fetch(url)).json();
    require(metadata.revision===2 && metadata.connection===null,'confirmed deletion');
    report.textContent='PASS';
  }catch(error){report.textContent='FAIL '+error.message}
}
independentExternalReview();
</script>
"""


class BrowserReview(unittest.TestCase):
    def test_standard_chromium_evm(self):
        chrome = Path(os.environ["CODEX_REVIEW_CHROMIUM"])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            page = server.INDEX_HTML.replace("</body>", PROBE + "</body>")
            with patch.object(server, "INDEX_HTML", page), server.create_server(server.WebAlarmApi(root / "store"), port=0) as http:
                thread = threading.Thread(target=http.serve_forever, daemon=True)
                thread.start()
                try:
                    profile = root / "chromium"
                    launch_log = root / "chromium-start.log"
                    browser = subprocess.Popen([
                        str(chrome), "--headless=new", "--disable-gpu", "--no-first-run",
                        "--disable-background-networking", "--disable-component-update",
                        "--disable-sync", "--disable-extensions", "--disable-default-apps",
                        "--disable-quic", "--proxy-server=http://127.0.0.1:1",
                        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost",
                        f"--user-data-dir={profile}", "--window-size=1280,900",
                        "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0",
                        "--enable-logging=stderr", "about:blank",
                    ], stdout=subprocess.DEVNULL, stderr=launch_log.open("wb"),
                       stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
                    try:
                        endpoint = profile / "DevToolsActivePort"
                        port = None
                        for _ in range(120):
                            if endpoint.is_file() and endpoint.stat().st_size:
                                port = int(endpoint.read_text(encoding="ascii").splitlines()[0])
                                break
                            startup = launch_log.read_text(encoding="utf-8", errors="replace")
                            announce = re.search(r"DevTools listening on ws://127\.0\.0\.1:(\d+)/", startup)
                            if announce:
                                port = int(announce.group(1))
                                break
                            time.sleep(0.1)
                        self.assertIsNotNone(port, f"isolated Chromium did not expose DevTools; exit={browser.poll()} "
                                                   f"startup_log_bytes={launch_log.stat().st_size}")
                        result = subprocess.run(
                            ["node", str(Path(__file__).with_name("browser_loopback_check.cjs")),
                             str(port), f"http://127.0.0.1:{http.server_port}/ui"],
                            capture_output=True, encoding="utf-8", errors="replace", timeout=25, check=False)
                    finally:
                        try:
                            browser.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            browser.terminate()
                            browser.wait(timeout=5)
                finally:
                    http.shutdown()
                    thread.join(5)
            self.assertEqual(result.returncode, 0, result.stdout.strip())
            self.assertEqual(result.stdout.strip(), "PASS")
