"""Regression checks for the read-only handoff inventory."""
import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import check_report_scope as scope
else:
    import check_report_scope as scope


class ReportScopeTests(unittest.TestCase):
    def check(self, files, staged=True):
        with contextlib.redirect_stdout(io.StringIO()):
            return scope.check(files, staged=staged)

    def test_history_and_review(self):
        files = ["reports/task_history_sequences.json"] + [
            "reports/T-1/" + name for name in (*scope.STANDARD, "review_web57.md")
        ]
        self.assertEqual(self.check(files), 0)
        self.assertEqual(scope.classify("reports/T/issues/D7/example.json"), "issue")
        self.assertEqual(self.check(["reports/T/issues/snapshot.png"]), 1)

    def test_local_processing_is_distinct_from_publication(self):
        for path in ("_transfer/Codex/task/manifest.json", "_local/T/run/log.txt",
                     "T/evidence/run.json", "T/runs/probe.txt", "T/raw/log.txt",
                     "T/screenshots/ui.png", "T/traces/x.json"):
            with self.subTest(path=path):
                self.assertEqual(self.check(["reports/" + path], staged=False), 0)
                self.assertEqual(self.check(["reports/" + path]), 1)

    def test_unsorted_output_needs_review(self):
        for path in ("screen.png", "review_web_backup.md", "nested/report.md"):
            self.assertEqual(self.check(["reports/T/" + path]), 1)

    def test_disk_scan_without_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            folder = root / "reports/T-1"
            folder.mkdir(parents=True)
            (folder / "report.md").write_bytes(b"ok")
            with patch.object(subprocess, "check_output", side_effect=AssertionError):
                self.assertEqual(list(scope.task_files(root, "T-1")), ["reports/T-1/report.md"])
            for task in ("..", "../T-1", "", "_local", "missing"):
                with self.assertRaises(ValueError):
                    list(scope.task_files(root, task))

    def test_staged_scan_preserves_whitespace_and_checks_tracked_files(self):
        data = b"reports/T/evidence/old name.txt\0reports/T/report.md\0"
        with patch.object(subprocess, "check_output", return_value=data) as call:
            files = list(scope.staged_files(Path.cwd()))
            self.assertIn("--cached", call.call_args.args[0])
            self.assertIn("--no-renames", call.call_args.args[0])
            self.assertEqual(files, ["reports/T/evidence/old name.txt", "reports/T/report.md"])
            self.assertEqual(self.check(files), 1)


if __name__ == "__main__":
    unittest.main()
