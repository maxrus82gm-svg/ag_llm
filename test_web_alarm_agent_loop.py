"""A1b author checks: fake model and fake legacy dispatcher only."""
import unittest
from copy import deepcopy
from threading import Barrier, Thread
from tempfile import TemporaryDirectory

from web_alarm.agent_loop import AgentLoop, MAX_TEXT_BYTES
from web_alarm.agent_tool_runtime import ReadGrant, ReadOnlyToolSession, READ_TOOLS, AgentToolDenied
from test_web_alarm_agent_tool_runtime import FakeLegacy


def call(cid='c1', name='read_file', args=None):
    return {'kind':'tool_call','call_id':cid,'name':name,
            'arguments':{'path':'docs/a.md'} if args is None else args}


def final(text='готово'):
    return {'kind':'final','text':text}


class TestAgentLoop(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.allowed = True
        self.cancelled = False
        self.fake = FakeLegacy()
        self.model_inputs = []

    def session(self, budget=4, run='r1'):
        grant = ReadGrant(run,'w1',self.temp.name,'docs',budget)
        return ReadOnlyToolSession(grant,self.fake,lambda g: self.allowed and g==grant)

    def script(self,*replies):
        iterator = iter(replies)
        def model(messages, schemas):
            self.model_inputs.append((deepcopy(messages),deepcopy(schemas)))
            reply = next(iterator)
            return reply(messages, schemas) if callable(reply) else reply
        return model

    def execute(self,*replies,budget=4,max_steps=8,prompt='Прочитай документ',session=None):
        s = session if session is not None else self.session(budget)
        loop = AgentLoop(s,self.script(*replies),lambda:self.cancelled,max_model_steps=max_steps)
        return loop.run(prompt),s

    def test_final_without_tools(self):
        r,s=self.execute(final())
        self.assertEqual((r.status,r.text,r.model_steps,r.tool_attempts),('COMPLETED','готово',1,0))
        self.assertEqual(self.fake.calls,[])
        self.assertEqual(s.schemas(),[])

    def test_read_round_trip_and_result_correlated(self):
        r,s=self.execute(call(),final('ответ'))
        self.assertEqual((r.status,r.text,r.model_steps,r.tool_attempts),('COMPLETED','ответ',2,1))
        self.assertEqual(len(self.fake.calls),1)
        messages,schemas=self.model_inputs[1]
        self.assertEqual([m['role'] for m in messages],['user','assistant','tool'])
        self.assertEqual(messages[1]['tool_call'],call())
        self.assertEqual(messages[2],{'role':'tool','call_id':'c1','result':{'content':'synthetic','name':'read_file'}})
        self.assertEqual({s['name'] for s in schemas},READ_TOOLS)
        self.assertEqual(s.events(),[{'sequence':1,'name':'read_file','status':'RESULT'}])

    def test_multiple_rounds(self):
        r,s=self.execute(call('a','list_dir',{'path':'docs'}),call('b'),final())
        self.assertEqual((r.status,r.model_steps,r.tool_attempts),('COMPLETED',3,2))
        self.assertEqual([x['name'] for x in self.fake.calls],['list_dir','read_file'])
        self.assertEqual([m['call_id'] for m in self.model_inputs[-1][0] if m['role']=='tool'],['a','b'])

    def test_unknown_tool_denied(self):
        r,s=self.execute(call(name='invented'),final())
        self.assertEqual((r.status,r.reason,r.tool_attempts),('DENIED','tool_denied',1))
        self.assertEqual(self.fake.calls,[])
        self.assertEqual(len(self.model_inputs),1)

    def test_all_mutating_and_verify_tools_denied(self):
        for name in ('write_file','replace_text','insert_before','insert_after','delete_file','verify_file_content','python_compile','git_status','git_diff','ui_smoke_test'):
            with self.subTest(name=name):
                r,_=self.execute(call(name=name))
                self.assertEqual((r.status,r.reason),('DENIED','tool_denied'))
        self.assertEqual(self.fake.calls,[])

    def test_wrong_scope_and_traversal(self):
        for path,reason in [('other/a','outside_read_scope'),('docs/../a','invalid_path'),('docs/.git/config','protected_path')]:
            with self.subTest(path=path):
                r,_=self.execute(call(args={'path':path}))
                self.assertEqual((r.status,r.reason),('DENIED',reason))
        self.assertEqual(self.fake.calls,[])

    def test_invalid_tool_arguments(self):
        for args in ({},{'path':1},{'path':'docs/a','extra':1}):
            r,_=self.execute(call(args=args))
            self.assertEqual(r.status,'DENIED')
        self.assertEqual(self.fake.calls,[])

    def test_invalid_provider_reply_shapes(self):
        for bad in (None,[],{}, {'kind':'final','text':''}, {'kind':'final','text':'x','tool_calls':[]},call(cid='bad id'),{'kind':'tool_call','call_id':'c','name':'read_file','arguments':'{}'}, {'kind':'tool_calls','calls':[call()]}):
            with self.subTest(bad=bad):
                r,_=self.execute(bad)
                self.assertEqual((r.status,r.reason,r.tool_attempts),('INVALID_RESPONSE','invalid_reply',0))
        self.assertEqual(self.fake.calls,[])

    def test_oversized_text_and_prompt(self):
        r,_=self.execute(final('я'*MAX_TEXT_BYTES))
        self.assertEqual(r.status,'INVALID_RESPONSE')
        before=len(self.model_inputs)
        r,_=self.execute(final(),prompt='x'*(MAX_TEXT_BYTES+1))
        self.assertEqual((r.status,r.model_steps),('INVALID_REQUEST',0))
        self.assertEqual(len(self.model_inputs),before)

    def test_duplicate_never_reexecutes(self):
        r,s=self.execute(call(),call(),final())
        self.assertEqual((r.status,r.reason,r.tool_attempts),('DENIED','duplicate_call_id',2))
        self.assertEqual(len(self.fake.calls),1)
        self.assertEqual([e['status'] for e in s.events()],['RESULT','DENIED'])

    def test_tool_budget_allows_final_but_no_more_dispatch(self):
        r,s=self.execute(call(),final(),budget=1)
        self.assertEqual(r.status,'COMPLETED')
        self.assertEqual(self.model_inputs[-1][1],[])
        self.assertEqual(len(self.fake.calls),1)
        r,s=self.execute(call(),call('other'),budget=1)
        self.assertEqual((r.status,r.reason),('LIMIT','tool_budget_exhausted'))
        self.assertEqual(len(self.fake.calls),2)

    def test_model_budget_stops_before_unconsumable_tool(self):
        r,_=self.execute(call(),max_steps=1)
        self.assertEqual((r.status,r.reason,r.model_steps,r.tool_attempts),('LIMIT','model_step_budget_exhausted',1,0))
        self.assertEqual(self.fake.calls,[])

    def test_cancellation_before_first_step(self):
        self.cancelled=True
        r,_=self.execute(call())
        self.assertEqual((r.status,r.model_steps,r.tool_attempts),('CANCELLED',0,0))
        self.assertEqual(self.model_inputs,[])

    def test_cancellation_during_model_step(self):
        def reply(*_):
            self.cancelled=True
            return call()
        r,_=self.execute(reply)
        self.assertEqual((r.status,r.tool_attempts),('CANCELLED',0))
        self.assertEqual(self.fake.calls,[])

    def test_cancellation_during_backend(self):
        orig=self.fake._execute_agent_function
        def backend(*args):
            result=orig(*args)
            self.cancelled=True
            return result
        self.fake._execute_agent_function=backend
        r,_=self.execute(call(),final())
        self.assertEqual((r.status,r.model_steps,r.tool_attempts),('CANCELLED',1,1))
        self.assertEqual(len(self.fake.calls),1)
        self.assertEqual(len(self.model_inputs),1)
        self.assertIsNone(r.text)

    def test_revoke_after_model_reply(self):
        def reply(*_):
            self.allowed=False
            return call()
        r,_=self.execute(reply)
        self.assertEqual((r.status,r.reason),('DENIED','grant_denied'))
        self.assertEqual(self.fake.calls,[])

    def test_revoke_after_last_tool_even_when_budget_empty(self):
        orig=self.fake._execute_agent_function
        def backend(*args):
            result=orig(*args)
            self.allowed=False
            return result
        self.fake._execute_agent_function=backend
        r,_=self.execute(call(),final(),budget=1)
        self.assertEqual((r.status,r.reason,r.model_steps,r.tool_attempts),('DENIED','grant_denied',1,1))
        self.assertEqual(len(self.model_inputs),1)
        self.assertEqual(len(self.fake.calls),1)

    def test_revoke_after_final_reply(self):
        def reply(*_):
            self.allowed=False
            return final()
        r,_=self.execute(reply)
        self.assertEqual((r.status,r.reason,r.text),('DENIED','grant_denied',None))

    def test_backend_unknown_does_not_retry_or_leak(self):
        self.fake.error=RuntimeError('sensitive data')
        r,s=self.execute(call(),call('new'),final())
        self.assertEqual((r.status,r.reason,r.model_steps,r.tool_attempts),('UNKNOWN','tool_result_unavailable',1,1))
        self.assertEqual(len(self.fake.calls),1)
        self.assertNotIn('sensitive',repr(r)+repr(s.events()))

    def test_backend_permission_refusal(self):
        self.fake.error=PermissionError('secret')
        r,_=self.execute(call(),final())
        self.assertEqual((r.status,r.reason),('DENIED','backend_refused'))
        self.assertEqual(len(self.fake.calls),1)

    def test_model_failure_does_not_retry_or_leak(self):
        def broken(*_): raise RuntimeError('secret')
        r,_=self.execute(call(),broken,final())
        self.assertEqual((r.status,r.reason,r.model_steps,r.tool_attempts),('UNKNOWN','model_step_error',2,1))
        self.assertNotIn('secret',repr(r))
        self.assertEqual(len(self.fake.calls),1)

    def test_cancellation_probe_exception_and_non_bool(self):
        def broken(): raise RuntimeError('secret')
        for check in (broken,lambda:1):
            loop=AgentLoop(self.session(),self.script(final()),check)
            r=loop.run('test')
            self.assertEqual((r.status,r.reason,r.model_steps),('UNKNOWN','cancellation_check_error',0))
        self.assertEqual(self.model_inputs,[])

    def test_single_use_and_close(self):
        s=self.session()
        loop=AgentLoop(s,self.script(final()),lambda:False)
        self.assertEqual(loop.run('test').status,'COMPLETED')
        self.assertEqual(loop.run('again').reason,'loop_already_started')
        with self.assertRaisesRegex(AgentToolDenied,'session_closed'):
            s.dispatch('a','list_dir',{'path':'docs'})
        self.assertEqual(len(self.model_inputs),1)

    def test_parallel_second_run_same_loop_rejected(self):
        started, release = Barrier(2), Barrier(2)
        def model(*_):
            started.wait(timeout=5)
            release.wait(timeout=5)
            return final()
        loop=AgentLoop(self.session(),model,lambda:False)
        results=[]
        t=Thread(target=lambda:results.append(loop.run('first')))
        t.start()
        started.wait(timeout=5)
        try:
            self.assertEqual(loop.run('second').reason,'loop_already_started')
        finally:
            release.wait(timeout=5)
            t.join(timeout=5)
        self.assertFalse(t.is_alive())
        self.assertEqual(results[0].status,'COMPLETED')

    def test_second_loop_cannot_claim_or_close_first_session(self):
        started, release = Barrier(2), Barrier(2)
        def model(*_):
            started.wait(timeout=5)
            release.wait(timeout=5)
            return final()
        s=self.session()
        first=AgentLoop(s,model,lambda:False)
        second=AgentLoop(s,self.script(call()),lambda:False)
        results=[]
        t=Thread(target=lambda:results.append(first.run('first')))
        t.start()
        started.wait(timeout=5)
        try:
            self.assertEqual(second.run('second').reason,'session_already_claimed')
            self.assertEqual(len(s.schemas()),4)
        finally:
            release.wait(timeout=5)
            t.join(timeout=5)
        self.assertFalse(t.is_alive())
        self.assertEqual(results[0].status,'COMPLETED')
        self.assertEqual(self.fake.calls,[])

    def test_two_sessions_independent(self):
        r,_=self.execute(call('same'),final(),session=self.session(1,'a'))
        s,_=self.execute(call('same'),final(),session=self.session(1,'b'))
        self.assertEqual((r.status,s.status),('COMPLETED','COMPLETED'))
        self.assertEqual(len(self.fake.calls),2)

    def test_used_session_rejected(self):
        s=self.session()
        s.dispatch('old','list_dir',{'path':'docs'})
        r,_=self.execute(call(),session=s)
        self.assertEqual((r.status,r.reason,r.model_steps),('DENIED','session_not_fresh',0))
        self.assertEqual(len(self.fake.calls),1)

    def test_model_mutation_does_not_modify_transcript(self):
        def mutate(messages, schemas):
            messages[0]['content']='tampered'
            schemas.clear()
            return call()
        r,_=self.execute(mutate,final())
        self.assertEqual(r.status,'COMPLETED')
        self.assertEqual(self.model_inputs[1][0][0]['content'],'Прочитай документ')
        self.assertEqual(len(self.model_inputs[1][1]),4)


if __name__=='__main__':
    unittest.main()
