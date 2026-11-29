"""Author tests for the isolated boundary, using synthetic dispatcher only."""
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from web_alarm.agent_tool_runtime import AgentToolDenied, ReadGrant, ReadOnlyToolSession, READ_TOOLS


class FakeLegacy:
    def __init__(self):
        self.calls = []
        self.names = sorted(READ_TOOLS)
        self.result = None
        self.error = None
        self.bad_policy = False

    def _validate_workspace_root(self, root):
        return Path(root).resolve()

    def _normalize_permissions(self, p):
        return dict(p)

    def _prepare_policy_for_workspace(self, root, p):
        if self.bad_policy:
            p["allow_write"] = True
        return p

    def _functions_for_policy(self, p, caps):
        assert caps == {"READ"}
        return [{"name": name, "parameters": {"type": "object"}} for name in self.names]

    def _execute_agent_function(self, root, call, p, backup_session):
        assert backup_session is None
        assert not p["allow_write"] and not p["allow_delete"] and not p["allow_verify"]
        self.calls.append(deepcopy(call))
        if self.error:
            raise self.error
        if self.result is not None:
            return self.result
        return {"content": "synthetic", "name": call["name"]}


class TestReadOnlyToolSession(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.grant = ReadGrant("r1", "w1", self.tmp.name, "docs", 12)
        self.enabled = True
        self.fake = FakeLegacy()
        self.session = ReadOnlyToolSession(self.grant, self.fake, self.authorize)

    def authorize(self, grant):
        return self.enabled and grant == self.grant

    def deny(self, reason, *args):
        before = len(self.fake.calls)
        with self.assertRaisesRegex(AgentToolDenied, reason):
            self.session.dispatch(*args)
        self.assertEqual(len(self.fake.calls), before)

    def test_four_schemas_and_defensive_copy(self):
        schemas = self.session.schemas()
        self.assertEqual({s['name'] for s in schemas}, READ_TOOLS)
        schemas[0]['name'] = 'write_file'
        self.assertEqual({s['name'] for s in self.session.schemas()}, READ_TOOLS)

    def test_four_read_commands(self):
        for i, (name, args) in enumerate([
            ('list_dir', {'path':'docs'}), ('read_file', {'path':'docs/a.md'}),
            ('find_text', {'path':'docs/a.md','text':'needle'}),
            ('read_file_range', {'path':'docs/a.md','start_line':1,'end_line':2}),
        ]):
            self.assertEqual(self.session.dispatch(str(i),name,args)['name'],name)
        self.assertEqual(len(self.fake.calls),4)
        self.assertEqual([e['status'] for e in self.session.events()],['RESULT']*4)

    def test_mutation_and_verification_denied(self):
        for i, name in enumerate(['write_file','replace_text','insert_before','insert_after','delete_file','verify_file_content','python_compile','git_status','git_diff','ui_smoke_test']):
            self.deny('tool_denied', str(i),name,{'path':'docs/a.md'})

    def test_revoked_after_catalog(self):
        self.session.schemas()
        self.enabled=False
        self.deny('grant_denied','a','read_file',{'path':'docs/a.md'})
        with self.assertRaisesRegex(AgentToolDenied,'grant_denied'):
            self.session.schemas()

    def test_revoked_before_creation(self):
        self.enabled=False
        with self.assertRaisesRegex(AgentToolDenied,'grant_denied'):
            ReadOnlyToolSession(self.grant,self.fake,self.authorize)

    def test_authorizer_exception_fails_closed(self):
        def broken(_):
            raise RuntimeError('secret')
        with self.assertRaisesRegex(AgentToolDenied,'grant_denied'):
            ReadOnlyToolSession(self.grant,self.fake,broken)

    def test_no_truthy_grant(self):
        with self.assertRaisesRegex(AgentToolDenied,'grant_denied'):
            ReadOnlyToolSession(self.grant,self.fake,lambda _: 1)

    def test_path_escape_and_namespaces(self):
        for i,p in enumerate(['../x','docs/../x','C:\\x','/tmp/x','\\\\server\\share\\x','docs/x:ads','.ultra/raw','.git/config','docs/.ULTRA./raw']):
            self.deny('invalid_path|protected_path',str(i),'read_file',{'path':p})

    def test_scope_denial_before_backend(self):
        self.deny("outside_read_scope", "a", "list_dir", {"path":"."})
        self.deny("outside_read_scope", "b", "read_file", {"path":"other/a"})
        self.deny("invalid_path", "c", "read_file", {"path":"docs/.. /outside"})
        self.session.dispatch("d", "list_dir", {"path":"docs"})
        self.assertEqual(len(self.fake.calls), 1)

    def test_bad_arguments(self):
        for i,a in enumerate([{}, {'path':'docs/a','extra':1},{'path':1},{'path':''}]):
            self.deny('invalid_arguments|invalid_path',str(i),'read_file',a)
        self.deny('invalid_arguments','range','read_file_range',{'path':'docs/a','start_line':True,'end_line':2})
        self.deny('invalid_arguments','find','find_text',{'path':'docs/a','text':''})

    def test_call_budget_counts_denials(self):
        g=ReadGrant('r2','w1',self.tmp.name,'docs',2)
        self.session=ReadOnlyToolSession(g,self.fake,lambda x:x==g)
        self.deny('tool_denied','a','write_file',{})
        self.deny('invalid_arguments','b','read_file',{})
        self.deny('tool_budget_exhausted','c','list_dir',{'path':'docs'})
        self.assertEqual(self.session.schemas(),[])

    def test_duplicate_id_never_reexecutes(self):
        self.session.dispatch('a','list_dir',{'path':'docs'})
        self.deny('duplicate_call_id','a','read_file',{'path':'docs/a'})

    def test_closed_session(self):
        self.session.close()
        self.deny('session_closed','a','list_dir',{'path':'docs'})
        self.assertEqual(self.session.schemas(),[])

    def test_backend_refusal_and_no_secret(self):
        self.fake.error=PermissionError('private /path/secret')
        with self.assertRaisesRegex(AgentToolDenied,'^backend_refused$'):
            self.session.dispatch('a','read_file',{'path':'docs/a'})
        self.assertEqual(len(self.fake.calls),1)
        self.assertEqual(self.session.events()[0]['status'],'REFUSED')
        self.assertNotIn('secret',repr(self.session.events()))
        self.deny('duplicate_call_id','a','read_file',{'path':'docs/a'})

    def test_backend_error_is_not_success(self):
        self.fake.error=RuntimeError('secret')
        with self.assertRaisesRegex(AgentToolDenied,'^backend_error$'):
            self.session.dispatch('a','read_file',{'path':'docs/a'})
        self.assertEqual(self.session.events()[0]['status'],'ERROR')

    def test_bad_catalog_and_policy(self):
        self.fake.names.append('write_file')
        with self.assertRaisesRegex(AgentToolDenied,'invalid_catalog'):
            ReadOnlyToolSession(self.grant,self.fake,self.authorize)
        self.fake.names.pop()
        self.fake.bad_policy=True
        with self.assertRaisesRegex(AgentToolDenied,'unsafe_policy'):
            ReadOnlyToolSession(self.grant,self.fake,self.authorize)

    def test_oversize_and_malformed_result(self):
        self.fake.result={'content':'x'*150000}
        with self.assertRaisesRegex(AgentToolDenied,'result_too_large'):
            self.session.dispatch('a','read_file',{'path':'docs/a'})
        self.fake.result=[]
        with self.assertRaisesRegex(AgentToolDenied,'invalid_result'):
            self.session.dispatch('b','read_file',{'path':'docs/a'})
        self.assertEqual([e['status'] for e in self.session.events()],['ERROR','ERROR'])

    def test_oversize_arguments(self):
        self.deny('arguments_too_large','a','find_text',{'path':'docs/a','text':'x'*18000})

    def test_sessions_have_independent_ids_and_budgets(self):
        g=ReadGrant('r2','w2',self.tmp.name,'docs',1)
        other=ReadOnlyToolSession(g,self.fake,lambda x:x==g)
        self.session.dispatch('same','list_dir',{'path':'docs'})
        other.dispatch('same','list_dir',{'path':'docs'})
        self.assertEqual(other.schemas(),[])
        self.assertEqual(len(self.session.schemas()),4)

    def test_event_projection_does_not_leak_args(self):
        self.session.dispatch('a','find_text',{'path':'docs/secret','text':'sensitive'})
        events=self.session.events()
        self.assertNotIn('sensitive',repr(events))
        self.assertNotIn('secret',repr(events))
        events[0]['status']='altered'
        self.assertEqual(self.session.events()[0]['status'],'RESULT')


if __name__=='__main__':
    unittest.main()
