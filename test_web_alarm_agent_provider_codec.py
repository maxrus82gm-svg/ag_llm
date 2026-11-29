"""A1d: synthetic protocol and real legacy READ round trips; no network."""
import json
from copy import deepcopy
import unittest
from web_alarm.agent_loop import AgentLoop
from web_alarm.agent_provider_codec import OpenAIReadStep, ProtocolRejected, encode_tools, encode_messages
import test_web_alarm_agent_legacy_read as legacy_fixture

MODEL = "synthetic-tool-model"


def reply(content="done", *, finish="stop", **extra):
    return {"model": MODEL, "choices": [{"finish_reason": finish, "message":
            {"role": "assistant", "content": content, **extra}}]}


def call(cid="c1", name="read_file", args='{"path":"docs/sample.txt"}'):
    return reply(None, finish="tool_calls", tool_calls=[
        {"id": cid, "type": "function", "function": {"name": name, "arguments": args}}])


# Inherit fixture setup only, not its tests; avoid duplicate discovery.
class CodecTests(unittest.TestCase):
    setUp = legacy_fixture.LegacyReadTests.setUp
    make = legacy_fixture.LegacyReadTests.make

    def run_script(self, *replies, budget=32):
        if budget != 32:
            from web_alarm.agent_tool_runtime import ReadGrant
            from web_alarm.agent_legacy_read import make_legacy_read_session
            g = ReadGrant("run", "workspace", str(self.root), "docs", budget)
            self.session = make_legacy_read_session(g, self.legacy, lambda x:self.allowed and x==g)
        requests, it = [], iter(replies)
        def send(payload):
            requests.append(deepcopy(payload))
            response = next(it)
            return response(payload) if callable(response) else response
        step = OpenAIReadStep(model=MODEL, supports_tools=True, transport=send)
        result = AgentLoop(self.session, step, lambda:False).run("read")
        return result, requests

    def test_capability_fail_closed(self):
        for cap in (False, None, 1, "true"):
            with self.assertRaises(ProtocolRejected):
                OpenAIReadStep(model=MODEL, supports_tools=cap, transport=lambda x: None)

    def test_real_read_tool_roundtrip_and_correlation(self):
        r, req = self.run_script(call(), reply("verified"))
        self.assertEqual((r.status,r.text,r.tool_attempts),("COMPLETED","verified",1))
        self.assertEqual({x["function"]["name"] for x in req[0]["tools"]},
                         {"list_dir","read_file","find_text","read_file_range"})
        self.assertFalse(req[0]["stream"])
        self.assertEqual(req[1]["messages"][1]["tool_calls"][0]["id"],"c1")
        m = req[1]["messages"][2]
        self.assertEqual((m["role"],m["tool_call_id"]),("tool","c1"))
        self.assertEqual(json.loads(m["content"])["content"],self.content)
        self.assertEqual(self.file.read_bytes(),self.content.encode())

    def test_multi_round_distinct_ids(self):
        r, req = self.run_script(call(),call("c2","find_text",
            '{"path":"docs/sample.txt","text":"needle"}'),reply())
        self.assertEqual((r.status,r.tool_attempts),("COMPLETED",2))
        self.assertEqual([m["tool_call_id"] for m in req[-1]["messages"] if m["role"]=="tool"],["c1","c2"])

    def test_budget_omits_tools_but_keeps_transcript(self):
        r,req = self.run_script(call(),reply(),budget=1)
        self.assertEqual(r.status,"COMPLETED")
        self.assertNotIn("tools",req[-1])
        self.assertNotIn("tool_choice",req[-1])
        self.assertEqual(req[-1]["messages"][-1]["tool_call_id"],"c1")

    def test_budget_rejects_unadvertised_call(self):
        r,req = self.run_script(call(),call("c2"),budget=1)
        self.assertEqual((r.status,r.tool_attempts),("INVALID_RESPONSE",1))
        self.assertEqual(len(req),2)

    def test_duplicate_id_does_not_execute_twice(self):
        r,req = self.run_script(call(),call())
        self.assertEqual((r.status,r.tool_attempts),("INVALID_RESPONSE",1))
        self.assertEqual(len(self.session.events()),1)

    def assert_invalid(self, response):
        r,req = self.run_script(response)
        self.assertEqual((r.status,r.tool_attempts),("INVALID_RESPONSE",0))
        self.assertEqual(self.session.events(),[])
        self.assertEqual(len(req),1)

    def test_unadvertised_mutation(self):
        self.assert_invalid(call(name="write_file"))

    def test_duplicate_json_argument_keys(self):
        self.assert_invalid(call(args='{"path":"docs/sample.txt","path":"other/secret.txt"}'))

    def test_extra_arg(self):
        self.assert_invalid(call(args='{"path":"docs/sample.txt","extra":1}'))

    def test_invalid_arg_type(self):
        self.assert_invalid(call(args='{"path":true}'))

    def test_bool_not_int(self):
        self.assert_invalid(call(name="read_file_range",
            args='{"path":"docs/sample.txt","start_line":true,"end_line":2}'))

    def test_invalid_json(self):
        self.assert_invalid(call(args='{"path":NaN}'))

    def test_batch_calls_rejected(self):
        a = call()
        a["choices"][0]["message"]["tool_calls"].append(call("c2")["choices"][0]["message"]["tool_calls"][0])
        self.assert_invalid(a)

    def test_wrong_model_rejected(self):
        a=call()
        a["model"]="other-model"
        self.assert_invalid(a)

    def test_truncated_call_rejected(self):
        a=call()
        a["choices"][0]["finish_reason"]="length"
        self.assert_invalid(a)

    def test_mixed_text_and_call_rejected(self):
        a=call()
        a["choices"][0]["message"]["content"]="answer"
        self.assert_invalid(a)

    def test_legacy_format_rejected(self):
        self.assert_invalid(reply(None,finish="function_call",function_call={"name":"read_file","arguments":{}}))

    def test_final_with_calls_rejected(self):
        a=call()
        a["choices"][0]["finish_reason"]="stop"
        a["choices"][0]["message"]["content"]="done"
        self.assert_invalid(a)

    def test_provider_error_rejected(self):
        a=call()
        a["error"]={"message":"private"}
        self.assert_invalid(a)

    def test_oversize_response(self):
        self.assert_invalid(reply("x"*(512*1024)))

    def test_malformed_role(self):
        a=call()
        a["choices"][0]["message"]["role"]="user"
        self.assert_invalid(a)

    def test_final_without_tools(self):
        r,req=self.run_script(reply())
        self.assertEqual((r.status,r.tool_attempts),("COMPLETED",0))

    def test_transport_error_no_retry_no_leak(self):
        def fail(_):
            raise RuntimeError("secret")
        r,req=self.run_script(fail,reply())
        self.assertEqual((r.status,r.reason,r.tool_attempts),("UNKNOWN","model_step_error",0))
        self.assertEqual(len(req),1)
        self.assertNotIn("secret",repr(r))

    def test_grant_revoked_after_transport(self):
        def revoke(_):
            self.allowed=False
            return call()
        r,req=self.run_script(revoke)
        self.assertEqual((r.status,r.reason,r.tool_attempts),("DENIED","grant_denied",0))

    def test_scope_still_runtime_enforced(self):
        r,req=self.run_script(call(args='{"path":"other/secret.txt"}'))
        self.assertEqual((r.status,r.reason),("DENIED","outside_read_scope"))

    def test_schema_mismatch_before_send(self):
        schemas=self.session.schemas()
        schemas[0]["parameters"]["required"]=[]
        sent=[]
        step=OpenAIReadStep(model=MODEL,supports_tools=True,transport=lambda x:sent.append(x))
        self.assertEqual(step([{"role":"user","content":"read"}],schemas),{})
        self.assertEqual(sent,[])

    def test_schema_mutation_rejected(self):
        with self.assertRaises(ProtocolRejected):
            encode_tools([{"name":"write_file","parameters":{"type":"object"}}])

    def test_transcript_mismatch_rejected(self):
        a={"kind":"tool_call","call_id":"a","name":"read_file","arguments":{"path":"docs/sample.txt"}}
        with self.assertRaises(ProtocolRejected):
            encode_messages([{"role":"user","content":"read"},{"role":"assistant","tool_call":a},
                             {"role":"tool","call_id":"b","result":{}}])

    def test_oversize_arguments_rejected(self):
        self.assert_invalid(call(args=json.dumps({"path":"x"*17000})))

    def test_multiple_choices_rejected(self):
        a=call()
        a["choices"].append(deepcopy(a["choices"][0]))
        self.assert_invalid(a)


if __name__ == "__main__":
    unittest.main()
