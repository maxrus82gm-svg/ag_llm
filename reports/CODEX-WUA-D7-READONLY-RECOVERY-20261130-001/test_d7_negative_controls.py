"""Expected RED controls on a disposable copy, with temporary test-process faults."""
import unittest
from unittest.mock import patch

from test_readonly_recovery import ReadOnlyRecoveryTests, cs
from web_alarm import turn_service
from web_alarm.ordinary_provider import OrdinaryApplicationChatService


class D7NegativeControls(unittest.TestCase):
    def red(self, identifier, selector, fault, reason):
        before = unittest.TestResult()
        ReadOnlyRecoveryTests(selector).run(before)
        self.assertEqual((len(before.failures), len(before.errors), len(before.skipped)), (0, 0, 0))
        after = unittest.TestResult()
        with fault:
            ReadOnlyRecoveryTests(selector).run(after)
        self.assertEqual((len(after.failures), len(after.errors), len(after.skipped)), (1, 0, 0))
        self.assertIn(reason, after.failures[0][1])
        print(f"{identifier} EXPECTED RED: {reason}")

    def test_N01(self):
        read = OrdinaryApplicationChatService.capability

        def writing_capability(service):
            (service.registry.storage_root / "synthetic-get-side-effect").mkdir(exist_ok=True)
            return read(service)

        self.red("N01", "test_capability_creates_no_store_lock",
                 patch.object(OrdinaryApplicationChatService, "capability", writing_capability),
                 "capability changed storage")

    def test_N02(self):
        read = OrdinaryApplicationChatService.messages

        def writing_history(service, ws, chat, before, limit):
            result = read(service, ws, chat, before, limit)
            path = service.registry.storage_root / "synthetic-index.json"
            if path.exists():
                path.write_text('{"revision":2}', encoding="utf-8")
            return result

        exact = ReadOnlyRecoveryTests.case

        def fixture(case):
            objects = exact(case)
            (objects[0].api.registry.storage_root / "synthetic-index.json").write_text('{"revision":1}', encoding="utf-8")
            return objects

        from contextlib import ExitStack
        with ExitStack() as faults:
            faults.enter_context(patch.object(ReadOnlyRecoveryTests, "case", fixture))
            self.red("N02", "test_history_with_existing_lock_is_read_only",
                     patch.object(OrdinaryApplicationChatService, "messages", writing_history),
                     "history changed storage")

    def test_N03(self):
        self.red("N03", "test_missing_writer_lock_stays_absent",
                 patch.object(turn_service.TurnService, "_read_session", turn_service.TurnService._session),
                 "missing writer lock was created by GET")

    def test_N04(self):
        self.red("N04", "test_foreign_chat_metadata_is_refused",
                 patch.object(cs, "_chat_metadata_problem", return_value=None),
                 "foreign chat metadata was accepted")

    def test_N05(self):
        self.red("N05", "test_reparse_lock_directory_is_refused",
                 patch.object(turn_service, "_observed_writer_lock", return_value=None),
                 "reparse lock directory was accepted")
