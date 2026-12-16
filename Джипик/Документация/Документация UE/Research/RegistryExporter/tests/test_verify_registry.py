"""Synthetic transport fixtures only. These are not Unreal Engine exports."""
import json
from pathlib import Path
import tempfile
import unittest
from verify_registry import validate


class CaptureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.mid = "f" * 32
        self.row = dict(schema="gipik.ue.registry.action.v1", run_id=self.mid,
                        id_candidate="UE-ACT-"+"a"*40, category="Synthetic Category",
                        template_status="not_requested_or_not_selected",
                        availability="registered_context_not_validated", pins=None)
        self.man = dict(schema="gipik.ue.registry.manifest.v1", run_id=self.mid, engine_version="5.8.0-test",
                        project="GipikRegistryFixture", complete_for_engine=False, mode="registry_only",
                        enabled_plugins=[], discovered=1, exported=1, missing_spawner=0, missing_id_candidate=0,
                        templates_attempted=0, templates_present=0, rows_with_pins=0, verified=0, described=0,
                        exported_per_category={"Synthetic Category":1})

    def write(self, rows=None, newline=True):
        if rows is None:
            rows = [self.row]
        (self.root/"manifest.json").write_text(json.dumps(self.man), encoding="utf-8")
        (self.root/"actions.jsonl").write_text("\n".join(map(json.dumps, rows))+("\n" if newline else ""), encoding="utf-8")

    def test_good(self):
        self.write()
        self.assertEqual(validate(self.root, "5.8")["rows"], 1)

    def test_wrong_branch(self):
        self.write()
        with self.assertRaisesRegex(ValueError, "wrong engine"):
            validate(self.root, "5.9")

    def test_different_run(self):
        self.row["run_id"] = "b"*32
        self.write()
        with self.assertRaisesRegex(ValueError, "wrong schema/run"):
            validate(self.root, "5.8")

    def test_incomplete(self):
        self.write()
        (self.root/"actions.jsonl.part").touch()
        with self.assertRaisesRegex(ValueError, "unfinished"):
            validate(self.root, "5.8")

    def test_truncated(self):
        self.write(newline=False)
        with self.assertRaisesRegex(ValueError, "truncated"):
            validate(self.root, "5.8")

    def test_count(self):
        self.man["exported_per_category"]["Synthetic Category"] = 2
        self.write()
        with self.assertRaisesRegex(ValueError, "counter mismatch"):
            validate(self.root, "5.8")

    def test_coverage_lie(self):
        self.man["complete_for_engine"] = True
        self.write()
        with self.assertRaisesRegex(ValueError, "completeness claim"):
            validate(self.root, "5.8")

    def test_duplicate_not_deleted(self):
        self.man["discovered"] = self.man["exported"] = 2
        self.man["exported_per_category"]["Synthetic Category"] = 2
        self.write([self.row, self.row])
        self.assertEqual(validate(self.root, "5.8")["duplicate_id_candidates"], 1)

    def test_pins(self):
        self.row.update(template_status="template_returned", pins=[{"name":"Target", "direction":"input"}])
        self.man.update(mode="registry_plus_template_sample", templates_attempted=1, templates_present=1, rows_with_pins=1)
        self.write()
        self.assertEqual(validate(self.root, "5.8")["templates_with_pins"], 1)

    def test_ascii_case_alias(self):
        second = dict(self.row, category="synthetic Category")
        self.man.update(discovered=2, exported=2, exported_per_category={"Synthetic Category": 2})
        self.write([self.row,second])
        self.assertTrue(validate(self.root, "5.8")["category_case_aliases"])

    def test_unrelated_category_is_not_merged(self):
        self.man["exported_per_category"] = {"Different Category": 1}
        self.write()
        with self.assertRaisesRegex(ValueError, "counter mismatch"):
            validate(self.root, "5.8")
