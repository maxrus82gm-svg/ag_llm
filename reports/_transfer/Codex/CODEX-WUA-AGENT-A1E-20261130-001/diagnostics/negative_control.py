import os,sys,unittest
from pathlib import Path
from unittest.mock import patch
root=Path(r"M:/GitHub/ag_llm/_ultra_agent_test/AG0006_INTEGRATION")
runtime=Path(__file__).resolve().parent/"runtime_negative"
runtime.mkdir(parents=True,exist_ok=True)
for key in ("TEMP","TMP","TMPDIR","APPDATA","LOCALAPPDATA"): os.environ[key]=str(runtime)
for key in list(os.environ):
 if key.startswith("GIGACHAT_"): os.environ.pop(key)
sys.path.insert(0,str(root));os.chdir(root)
sys.stdout.reconfigure(encoding="utf-8");sys.stderr.reconfigure(encoding="utf-8")
def guard(event,args):
 if event=="socket.connect" and args[1][0] not in ("127.0.0.1","::1","localhost"):
  raise RuntimeError("OFFLINE denied")
sys.addaudithook(guard)
from web_alarm.agent_loop import OfflineAgentBinding
from web_alarm import agent_provider_codec as codec
cases=[("permission",patch.object(OfflineAgentBinding,"check",return_value={"scope":"docs","revision":"x"*32}),
        "test_web_alarm_agent_chat.AgentChatTests.test_no_grant_browser_forgery_unsupported_and_cross_chat"),
       ("duplicate_json",patch.object(codec,"_unique_pairs",dict),
        "test_web_alarm_agent_provider_codec.CodecTests.test_duplicate_json_argument_keys")]
all_red=True
for name,mutation,selector in cases:
 with mutation:
  result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName(selector))
 red=bool(result.failures) and not result.errors
 print("NEGATIVE",name,"EXPECTED_RED",red,flush=True)
 all_red &= red
sys.exit(0 if all_red else 1)
