import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import patch
from test_web_alarm_colibri_bridge_transport import ReadOnlyCatalogTests
from web_alarm.ultra_connections import UltraConnections

class IndependentRecovery(unittest.TestCase):
    def test_slow_success_not_discarded_by_overlapping_status(self):
        fixture = ReadOnlyCatalogTests('test_only_health_and_models_get_with_empty_body')
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        root = fixture.root / 'independent'
        body = {'profile': str(fixture.profile), 'bridge_id': fixture.bridge_id}
        UltraConnections(root).managed_client().act('connect', body)
        manager = UltraConnections(root).managed_client()
        first_entered, second_entered = threading.Event(), threading.Event()
        release_first, release_second = threading.Event(), threading.Event()
        original = manager._read
        counter = []
        lock = threading.Lock()
        clock = [100.0]
        def delayed(candidate):
            with lock:
                counter.append(1)
                n = len(counter)
            if n == 1:
                first_entered.set()
                if not release_first.wait(10):
                    raise AssertionError('first barrier timeout')
            else:
                second_entered.set()
                if not release_second.wait(10):
                    raise AssertionError('second barrier timeout')
            return original(candidate)
        with patch('web_alarm.colibri_binding.time', SimpleNamespace(monotonic=lambda: clock[0])), patch.object(manager, '_read', side_effect=delayed):
            with ThreadPoolExecutor(max_workers=2) as pool:
                try:
                    first = pool.submit(manager.status)
                    self.assertTrue(first_entered.wait(5))
                    clock[0] += 1.1
                    second = pool.submit(manager.status)
                    overlap = second_entered.wait(2)
                    release_first.set()
                    result = first.result(timeout=8)
                    print('H59_OVERLAP', overlap, 'FIRST_RESULT', result['state'], 'PROBES', len(counter))
                    self.assertEqual(result['state'], 'AVAILABLE',
                                     'successful earlier read must not be discarded merely by later polling')
                finally:
                    release_first.set()
                    release_second.set()
            self.assertEqual(manager.status()['state'], 'AVAILABLE')
