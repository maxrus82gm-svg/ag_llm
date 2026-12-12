"""Reproduce the observed generic status with a real synthetic store error and the shipped UI."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from web_alarm.server import WebAlarmApi, ApiError

root=Path.cwd()
with tempfile.TemporaryDirectory() as tmp:
    app=WebAlarmApi(Path(tmp)/"fixture")
    settings=app.model_cards.settings_path
    settings.parent.mkdir(parents=True,exist_ok=True)
    settings.write_bytes(b"{broken synthetic fixture")
    old=settings.read_bytes()
    try:
        app.dispatch("GET","/ultra/model-cards/external-api",None)
        raise AssertionError("corrupt store returned success")
    except ApiError as exc:
        status,code=exc.status,exc.code
    assert (status,code)==(409,"model_cards_state_error") and settings.read_bytes()==old
    print(json.dumps({"http":status,"code":code,"store_preserved":True}),flush=True)
    harness=(root/"test_web_alarm_evm_ui.js").read_text(encoding="utf-8").split("test('E1 Ultra Chat",1)[0]
    harness=harness.replace("path.join(__dirname, 'web_alarm/ui.py')","path.join(process.cwd(), 'web_alarm/ui.py')")
    script=Path(tmp)/"read_error.js"
    script.write_text(harness+"""
test('reports protected store error precisely and blocks a write',async()=>{
  const h=harness();await settle();await h.openEvm([]);
  h.routes.set('/ultra/model-cards/external-api',()=>({httpError:true,status:STATUS,data:{error:{code:CODE}}}));
  await h.el('externalApiOpen').onclick();
  const status=h.el('externalApiStatus').textContent;
  console.log('operator_status='+status);
  assert.equal(h.el('externalApiSave').disabled,true);
  assert.match(status,/хранилище настроек/);
});
""".replace("STATUS",str(status)).replace("CODE",json.dumps(code)),encoding="utf-8")
    # The existing harness uses only a local fake fetch. Its helper lives in the same source tree.
    source=script.read_text(encoding="utf-8").replace("path.join(__dirname,","path.join(process.cwd(),")
    script.write_text(source,encoding="utf-8")
    raise SystemExit(subprocess.run([shutil.which("node"),"--test",script],cwd=root).returncode)
