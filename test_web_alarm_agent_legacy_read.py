"""Exercise exact legacy READ functions without importing side-effectful server startup.

AST selects unmodified production definitions from server.py, not a fake backend.
No model or network code is loaded. Whole-module startup is a later integration gate.
"""
import ast
from bisect import bisect_right
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import ModuleType
import unittest

from web_alarm.agent_legacy_read import make_legacy_read_session, LegacyReadAdapter
from web_alarm.agent_tool_runtime import ReadGrant, AgentToolDenied
from web_alarm.agent_loop import AgentLoop

CONSTANTS = {
    "ALLOWED_TEXT_SUFFIXES", "ALLOWED_TEXT_FILENAMES", "MAX_AGENT_FILE_BYTES",
    "MAX_FIND_TEXT_MATCHES", "MAX_FIND_TEXT_SNIPPET_CHARS", "MAX_READ_RANGE_LINES",
    "MAX_READ_RANGE_BYTES", "MAX_AGENT_LIST_ENTRIES", "MAX_AGENT_LIST_BYTES",
    "MAX_AGENT_TOOL_ITERATIONS", "MAX_CONFIGURABLE_TOOL_ITERATIONS",
    "READ_TOOL_NAMES", "MUTATION_TOOL_NAMES", "TEXT_MUTATION_TOOL_NAMES",
    "VERIFICATION_TOOL_NAMES", "CAPABILITY_BY_TOOL", "AGENT_FUNCTIONS",
}
FUNCTIONS = {
    "_validate_workspace_root", "_resolve_workspace_path", "_is_within",
    "_normalize_permissions", "_prepare_policy_for_workspace", "_deny_backup_area",
    "_deny_context_storage_area", "_require_operation_permission",
    "_functions_for_policy", "_require_text_suffix", "_agent_list_dir",
    "_logical_text_encoding", "_logical_line_starts", "_read_logical_text",
    "_agent_read_file", "_agent_find_text", "_agent_read_file_range",
    "_parse_agent_arguments", "_sha256_utf8", "_execute_agent_function",
}


def load_legacy(backup):
    p = Path(__file__).with_name("server.py")
    tree = ast.parse(p.read_bytes(), filename=str(p))
    nodes, found = [], set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS:
            nodes.append(node)
            found.add(node.name)
        elif isinstance(node, ast.Assign):
            names = {t.id for t in node.targets if isinstance(t, ast.Name)}
            if names & CONSTANTS:
                nodes.append(node)
                found.update(names & CONSTANTS)
    if found != CONSTANTS | FUNCTIONS:
        raise RuntimeError("legacy source definitions changed: " + repr((CONSTANTS | FUNCTIONS) - found))
    module = ModuleType("isolated_legacy_read")
    module.__dict__.update(Path=Path, json=json, hashlib=hashlib,
                           bisect_right=bisect_right, BACKUP_BASE=backup)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(p), "exec"), module.__dict__)
    return module


class LegacyReadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.root = self.base / "workspace"
        self.root.mkdir()
        self.docs = self.root / "docs"
        self.docs.mkdir()
        self.outside = self.root / "other"
        self.outside.mkdir()
        (self.outside / "secret.txt").write_text("outside", encoding="utf-8")
        self.content = "alpha\r\nneedle needle\r\nomega"
        self.file = self.docs / "sample.txt"
        self.file.write_bytes(self.content.encode("utf-8"))
        self.backup = self.docs / "backup"
        self.backup.mkdir()
        (self.backup / "secret.txt").write_text("backup", encoding="utf-8")
        self.legacy = load_legacy(self.backup)
        self.allowed = True
        self.serial = 0
        self.session = self.make()

    def make(self, scope="docs", root=None):
        grant = ReadGrant("run", "workspace", str(root or self.root), scope, 32)
        return make_legacy_read_session(grant, self.legacy,
                                        lambda g: self.allowed and g == grant)

    def call(self, name, **kwargs):
        self.serial += 1
        return self.session.dispatch(str(self.serial), name, kwargs)

    def deny(self, name, **kwargs):
        with self.assertRaises(AgentToolDenied):
            self.call(name, **kwargs)

    def test_exact_catalog(self):
        self.assertEqual({x["name"] for x in self.session.schemas()},
                         {"list_dir", "read_file", "find_text", "read_file_range"})
        self.assertTrue(all("parameters" in x for x in self.session.schemas()))

    def test_list_hides_backup_and_service_names(self):
        for n in (".git", ".ultra"):
            (self.docs / n).mkdir()
        result = self.call("list_dir", path="docs")
        self.assertEqual(result["entries"], [{"name": "sample.txt", "type": "file"}])

    def test_read_preserves_crlf_and_hash(self):
        r = self.call("read_file", path="docs/sample.txt")
        self.assertEqual(r["content"], self.content)
        self.assertEqual(r["content_sha256"], hashlib.sha256(self.content.encode()).hexdigest())

    def test_find_real_positions(self):
        r = self.call("find_text", path="docs/sample.txt", text="needle")
        self.assertEqual(r["count"], 2)
        self.assertEqual([(x["line"], x["column"]) for x in r["matches"]], [(2, 1), (2, 8)])
        self.assertFalse(r["truncated"])

    def test_range_inclusive_and_full_hash(self):
        r = self.call("read_file_range", path="docs/sample.txt", start_line=2, end_line=3)
        self.assertEqual(r["content"], "needle needle\r\nomega")
        self.assertEqual(r["total_lines"], 3)
        self.assertEqual(r["content_sha256"], hashlib.sha256(self.content.encode()).hexdigest())

    def test_utf16_jsonl(self):
        p = self.docs / "data.jsonl"
        value = '{"text":"\u041f\u0440\u0438\u0432\u0435\u0442"}\r\n'
        p.write_bytes(value.encode("utf-16"))
        self.assertEqual(self.call("read_file", path="docs/data.jsonl")["content"], value)

    def test_no_match_is_valid(self):
        r = self.call("find_text", path="docs/sample.txt", text="absent")
        self.assertEqual((r["count"], r["matches"], r["truncated"]), (0, [], False))

    def test_scope_and_protected_paths(self):
        for p in ("other/secret.txt", "docs/../other/secret.txt", "docs/.git/config",
                  "docs/.ultra/data.txt", "docs/backup/secret.txt", "docs/NUL.txt"):
            self.deny("read_file", path=p)

    def test_invalid_format_and_missing_and_range(self):
        (self.docs / "x.bin").write_bytes(b"\x00")
        (self.docs / "bad.txt").write_bytes(b"\xff")
        for p in ("docs/x.bin", "docs/bad.txt", "docs/missing.txt", "docs"):
            self.deny("read_file", path=p)
        self.deny("read_file_range", path="docs/sample.txt", start_line=1, end_line=4)

    def test_hardlink_denied(self):
        os.link(self.outside / "secret.txt", self.docs / "alias.txt")
        self.deny("read_file", path="docs/alias.txt")

    @unittest.skipUnless(os.name == "nt", "Windows junction test")
    def test_junction_denied_before_legacy_dispatch(self):
        link = self.docs / "junction"
        run = subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(link), str(self.outside)],
                             capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 0, repr(run.stderr))
        try:
            original = self.legacy._execute_agent_function
            calls = []
            def tracked(*a):
                calls.append(1)
                return original(*a)
            self.legacy._execute_agent_function = tracked
            self.deny("read_file", path="docs/junction/secret.txt")
            self.deny("list_dir", path="docs")
            self.assertEqual(calls, [])
        finally:
            os.rmdir(link)

    @unittest.skipIf(os.name == "nt", "POSIX symlink test")
    def test_symlink_denied(self):
        (self.docs / "link").symlink_to(self.outside, target_is_directory=True)
        self.deny("read_file", path="docs/link/secret.txt")
        self.deny("list_dir", path="docs")

    @unittest.skipUnless(os.name == "nt", "Windows ACL test")
    def test_windows_acl_refusal(self):
        sid = next(csv.reader(subprocess.check_output(
            ["whoami", "/user", "/fo", "csv", "/nh"], text=True).strip().splitlines()))[1]
        token = "*" + sid
        deny = subprocess.run(["icacls", str(self.file), "/deny", token + ":(RD)"],
                              capture_output=True, timeout=10)
        self.assertEqual(deny.returncode, 0, repr(deny.stderr))
        try:
            with self.assertRaisesRegex(AgentToolDenied, "^backend_refused$"):
                self.call("read_file", path="docs/sample.txt")
        finally:
            restore = subprocess.run(["icacls", str(self.file), "/remove:d", token],
                                     capture_output=True, timeout=10)
            self.assertEqual(restore.returncode, 0, repr(restore.stderr))
        self.assertEqual(self.file.read_bytes(), self.content.encode())

    def test_bad_backend_result_not_success(self):
        self.legacy._execute_agent_function = lambda *a: {"error": "synthetic"}
        with self.assertRaisesRegex(AgentToolDenied, "^backend_error$"):
            self.call("read_file", path="docs/sample.txt")

    def test_revoked_before_dispatch(self):
        self.allowed = False
        with self.assertRaisesRegex(AgentToolDenied, "^grant_denied$"):
            self.call("read_file", path="docs/sample.txt")

    def test_fake_model_real_read_roundtrip_no_mutation(self):
        before = {p.relative_to(self.root).as_posix(): p.read_bytes()
                  for p in self.root.rglob("*") if p.is_file()}
        def model(messages, schemas):
            if len(messages) == 1:
                return {"kind": "tool_call", "call_id": "a", "name": "read_file",
                        "arguments": {"path": "docs/sample.txt"}}
            self.assertEqual(messages[-1]["result"]["content"], self.content)
            return {"kind": "final", "text": "verified"}
        result = AgentLoop(self.session, model, lambda: False).run("read")
        self.assertEqual((result.status, result.text, result.tool_attempts),
                         ("COMPLETED", "verified", 1))
        after = {p.relative_to(self.root).as_posix(): p.read_bytes()
                 for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
