"""Isolated integration test for the WA4-O Windows double-click launcher."""
from io import BytesIO
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import call, patch

import wa4o_ui_launcher
from web_alarm.ui import INDEX_HTML, UI_VERSION


class DemoLauncherTests(unittest.TestCase):
    def test_launcher_starts_local_fixture_and_serves_ui_without_browser(self):
        repo = Path(__file__).resolve().parent
        result = subprocess.run(
            [sys.executable, "-B", "wa4o_ui_launcher.py", "--self-test"],
            cwd=repo, capture_output=True, text=True, encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + "\n" + result.stderr)
        self.assertIn("WA4-O launcher self-test PASS", result.stdout)


class DemoResponseTests(unittest.TestCase):
    url = "http://127.0.0.1:8765"
    ready = {"service": "web_alarm_server", "status": "ok"}

    def assert_refused(self, status, html, *, read_ui=True):
        responses = [BytesIO(json.dumps(status).encode("utf-8")), BytesIO(html.encode("utf-8"))]
        with patch.object(wa4o_ui_launcher, "urlopen", side_effect=responses) as fetch:
            with self.assertRaises(RuntimeError):
                wa4o_ui_launcher.verify_response(self.url)
        expected = [call(self.url + "/status", timeout=8)]
        if read_ui:
            expected.append(call(self.url + "/ui", timeout=8))
        self.assertEqual(fetch.call_args_list, expected)

    def test_refuses_foreign_service_before_reading_ui(self):
        self.assert_refused({**self.ready, "service": "fixture_foreign"}, INDEX_HTML, read_ui=False)

    def test_refuses_non_ok_status_before_reading_ui(self):
        self.assert_refused({**self.ready, "status": "starting"}, INDEX_HTML, read_ui=False)

    def test_refuses_old_title_without_studio_page(self):
        self.assert_refused(self.ready, "<html><title>Web Alarm Workspace</title></html>")

    def test_refuses_page_with_wrong_ui_version(self):
        html = INDEX_HTML.replace(f'content="{UI_VERSION}"', 'content="fixture-stale"', 1)
        self.assertNotEqual(html, INDEX_HTML)
        self.assert_refused(self.ready, html)

    def test_refuses_incomplete_page_with_current_version(self):
        html = INDEX_HTML.partition("</head>")[0]
        self.assertIn(UI_VERSION, html)
        self.assert_refused(self.ready, html)


if __name__ == "__main__":
    unittest.main()
