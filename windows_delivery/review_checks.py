"""Offline failure/recovery regressions. No app launch, socket or real profile."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent / 'colibri'))
import maintenance as m


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.conf = self.root / 'manager.json'
        self.client = dict(client_id='K1', sha256='a'*64, update_programs=True, allowed_slots=['s1'])
        self.cfg = dict(manager_id='local', clients=[self.client])
        self.offer = dict(node='local', release='B', manifest_sha256='b'*64, candidate='verified-test')
        self.offer['from'] = 'A'
        self.req = dict(id='c'*32, release='B', manifest_sha256='b'*64)
        self.ack = dict(request_id='a'*32, slot_id='s1', reply_sha256=digest('ok'))
        m.write(self.conf, self.cfg)
        m.write(self.root / 'maintenance-offer.json', self.offer)
        self.idle = True
        self.g = m.Gate(self.root, self.conf, self.cfg, lambda: self.idle)

    def test_unverified_ack_cannot_release(self):
        key = self.g.begin(self.client, 's1', self.ack['request_id'])
        self.g.request(self.client, self.req)
        with self.assertRaises(m.GateError):
            self.g.ack(self.client, self.ack)
        self.g.expect_reply(key, digest('ok'))
        with self.assertRaises(m.GateError):
            self.g.ack(self.client, dict(self.ack, reply_sha256='d'*64))
        self.g.ack(self.client, self.ack)
        self.assertEqual(self.g.s['phase'], 'waiting_saved_results')
        self.g.complete(key, True)
        self.assertEqual(self.g.s['phase'], 'ready')

    def test_ready_is_rechecked(self):
        self.g.request(self.client, self.req)
        self.assertEqual(self.g.s['phase'], 'ready')
        self.idle = False
        self.g.advance()
        self.assertEqual(m.read(self.g.path)['phase'], 'waiting_scheduler')
        with self.assertRaises(m.GateError):
            self.g.admission()
        self.idle = True
        self.g.advance()
        self.assertEqual(self.g.s['phase'], 'ready')

    def test_failed_write_not_reported_as_accepted(self):
        with mock.patch.object(m, 'write', side_effect=PermissionError):
            with self.assertRaises(m.GateError):
                self.g.request(self.client, self.req)
        self.assertIsNone(m.read(self.g.path)['request'])
        with self.assertRaises(m.GateError):
            self.g.request(self.client, self.req)

    def test_revoke_before_acceptance(self):
        m.write(self.conf, dict(self.cfg, clients=[dict(self.client, update_programs=False)]))
        with self.assertRaises(m.GateError):
            self.g.request(self.client, self.req)
        self.assertIsNone(m.read(self.g.path)['request'])

    def test_offer_does_not_survive_success(self):
        self.g.request(self.client, self.req)
        m.write(self.g.outcome, dict(id=self.req['id'], phase='updated', active='B'))
        self.assertIsNone(self.g.public(self.client)['offer'])
        with self.assertRaises(m.GateError):
            self.g.request(self.client, dict(self.req, id='e'*32))

    def test_expiry_and_retry(self):
        self.idle = False
        with mock.patch.object(m.time, 'time', return_value=10):
            before = self.g.request(self.client, self.req)['request']['expires']
        with mock.patch.object(m.time, 'time', return_value=20):
            self.assertEqual(self.g.request(self.client, self.req)['request']['expires'], before)
            with self.assertRaises(m.GateError):
                self.g.request(self.client, dict(self.req, manifest_sha256='4'*64))
        self.g.advance()
        self.assertEqual(self.g.s['phase'], 'expired')
        self.g.admission()

    def test_cancel_then_new_work(self):
        self.g.request(self.client, self.req)
        with self.assertRaises(m.GateError):
            self.g.cancel(dict(self.client, client_id='other'), {'id':self.req['id']})
        self.g.cancel(self.client, {'id':self.req['id']})
        self.g.admission()
        self.assertEqual(m.read(self.g.path)['phase'], 'cancelled')


if __name__ == '__main__':
    unittest.main(verbosity=2)
