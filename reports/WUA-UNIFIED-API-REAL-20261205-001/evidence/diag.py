from pathlib import Path
import unittest
import test_web_alarm_ordinary_test_activation as t
s=Path(t.__file__).read_text().replace('self.assertEqual(http("POST", base, body, write)[0], 201)','status,data=http("POST",base,body,write); self.assertEqual(status,201,data.get("error"))')
exec(compile(s,t.__file__,'exec'),vars(t))
unittest.main(module=t,argv=['diag','ActivationTests.test_permanent_cmd_chat_flow_and_cleanup'])
