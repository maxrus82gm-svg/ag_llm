import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from test_web_alarm_colibri_bridge_transport import ReadOnlyCatalogTests
from web_alarm.colibri_bridge_transport import BridgeFault
from web_alarm.ultra_connections import UltraConnections

class IndependentTrustRace(unittest.TestCase):
    def test_explicit_connect_success_not_overwritten_by_older_poll_failure(self):
        fixture = ReadOnlyCatalogTests('test_only_health_and_models_get_with_empty_body')
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        root = fixture.root / 'connect-race'
        manager = UltraConnections(root).managed_client()
        body = {'profile': str(fixture.profile), 'bridge_id': fixture.bridge_id}
        self.assertEqual(manager.act('connect', body)['state'], 'AVAILABLE')
        connect_entered, release_connect = threading.Event(), threading.Event()
        poll_entered, release_poll = threading.Event(), threading.Event()
        original = manager._read
        count = []
        lock = threading.Lock()
        def controlled(candidate):
            with lock:
                count.append(1)
                n = len(count)
            if n == 1:
                result = original(candidate)
                connect_entered.set()
                if not release_connect.wait(10):
                    raise AssertionError('connect barrier timeout')
                return result
            poll_entered.set()
            if not release_poll.wait(10):
                raise AssertionError('poll barrier timeout')
            raise BridgeFault('transport_error')
        with patch.object(manager, '_read', side_effect=controlled):
            with ThreadPoolExecutor(max_workers=2) as pool:
                try:
                    reconnect = pool.submit(manager.act, 'connect', body)
                    self.assertTrue(connect_entered.wait(5))
                    poll = pool.submit(manager.act, 'refresh', {})
                    overlap = poll_entered.wait(2)
                    release_connect.set()
                    self.assertEqual(reconnect.result(timeout=8)['state'], 'AVAILABLE')
                    release_poll.set()
                    result = poll.result(timeout=8)
                    print('H60_CONNECT_OVERLAP', overlap, 'LATE_POLL', result['state'], 'FINAL', manager._status()['state'])
                    self.assertEqual(manager._status()['state'], 'AVAILABLE',
                        'a probe started before explicit connect completed must not invalidate its newer successful publication')
                finally:
                    release_connect.set()
                    release_poll.set()