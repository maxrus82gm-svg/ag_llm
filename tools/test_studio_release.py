"""Synthetic delivery of a single accepted plan item. No product storage or network."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import task_history as h


class StudioRelease(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.docs = self.root / 'Документация'
        self.docs.mkdir()
        self.catalog = self.docs / h.STUDIO_REGISTRY
        self.catalog.write_bytes((
            '# Реестр\n\n## Start\n\n| Тема | Адрес |\n|---|---|\n| Чат | [Чат](#pr-203) |\n\n'
            '## PR-203\n\nЧат.\n\n[↑ Оглавление](#start)\n\n## PR-303\n\nМодели.\n'
        ).encode())
        self.plan = self.docs / h.STUDIO_PLANS['37']
        self.row = '- **37.301** Сохранить текст.\r\n'
        self.other = '- **37.302** Проверить переключение.\r\n'
        self.plan.write_bytes((self.row + self.other).encode())
        self.wa = self.docs / h.STUDIO_PLANS['24']
        self.wa.write_bytes('- **24.101** Показать сверку.\n'.encode())
        self.source = self.root / 'input.md'
        self.source.write_bytes(b'original')
        self.evidence = self.root / 'review.md'
        self.evidence.write_bytes(b'CODEX-TEST-001 37.301 24.101')
        h.register(self.root, 'CODEX-TEST-001', 'codex', 'Тест истории', '2026-12-16',
                   {'assignment':h.source_ref(self.root,'input.md')})
        self.hid = 'H-CODEX-000001'
        self.release = ['--released', '37.301', 'PR-203', 'v1.0', 'Текст сохраняется.']

    def review(self, verdict='PASS', apply=True, fields=None):
        args = ['--repo', str(self.root), 'review', '--id', self.hid, '--verdict', verdict,
                '--scope', 'synthetic', '--evidence', 'review.md', *(self.release if fields is None else fields)]
        if apply:
            args.append('--apply')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            return h.main(args)

    def state(self):
        return [p.read_bytes() for p in (self.catalog,self.plan,self.wa,h.record_path(self.root,'CODEX-TEST-001'))]

    def test_preview_and_no_implicit_release(self):
        before = self.state()
        self.assertEqual(self.review(apply=False),0)
        self.assertEqual(self.state(),before)
        self.assertEqual(self.review(fields=[]),0)
        self.assertEqual(self.state()[:3],before[:3])

    def test_exact_row_history_and_repeat(self):
        before = self.state()
        self.assertEqual(self.review(),0)
        after = self.state()
        self.assertEqual(after[1],self.other.encode())
        self.assertEqual(after[2],before[2])
        self.assertIn('Текст сохраняется.',after[0].decode().split('## PR-303')[0])
        record = h.load_record(self.root,self.hid)
        self.assertEqual(record['releases']['37.301']['item_text'],self.row.strip())
        self.assertEqual(self.review(),0)
        self.assertEqual(self.state(),after)
        self.release[-1]='Подмена.'
        self.assertEqual(self.review(),2)
        self.assertEqual(self.state(),after)

    def test_no_partial_or_failure(self):
        before = self.state()
        for verdict in ['PARTIAL','REVISE','FAIL','BLOCKED']:
            self.assertEqual(self.review(verdict),2)
            self.assertEqual(self.state(),before)

    def test_new_feature_and_other_plan(self):
        self.catalog.write_bytes(self.catalog.read_bytes().replace(b'\n',b'\r\n'))
        before = self.state()
        self.assertEqual(self.review(fields=['--released','24.101','PR-405','№123','Показана сверка.']),0)
        self.assertEqual(self.wa.read_bytes(),b'')
        self.assertEqual(self.plan.read_bytes(),before[1])
        text = self.catalog.read_bytes().decode()
        self.assertEqual(text.count('## PR-405'),1)
        self.assertEqual(text.count('](#pr-405)'),1)
        self.assertNotIn('\n',text.replace('\r\n',''))

    def test_stale_evidence_invalid_reference_and_duplicate(self):
        before = self.state()
        for pos,bad in [(1,'../../37'),(1,'37.999'),(2,'../PR-203'),(3,'pending'),(4,'[[link]]'),(4,'A\nB')]:
            fields = self.release.copy()
            fields[pos] = bad
            self.assertEqual(self.review(fields=fields),2)
            self.assertEqual(self.state(),before)
        for bad in [b'CODEX-TEST-001 37.3010',b'CODEX-TEST-002 37.301',b'CODEX-TEST-001 37.302']:
            self.evidence.write_bytes(bad)
            self.assertEqual(self.review(),2)
            self.assertEqual(self.state(),before)
        self.evidence.write_bytes(b'CODEX-TEST-001 37.301')
        self.plan.write_bytes((self.row*2).encode())
        self.assertEqual(self.review(),2)
        self.plan.write_bytes(before[1])
        self.source.write_bytes(b'changed source')
        self.assertEqual(self.review(),2)
        self.assertEqual(self.state(),before)

    def test_interrupted_transfer_retries_without_loss(self):
        put = h.atomic
        for fail in (self.catalog,self.plan):
            def lose(path,data):
                if path == fail:
                    raise OSError('injected')
                put(path,data)
            with patch.object(h,'atomic',side_effect=lose):
                self.assertEqual(self.review(),2)
            self.assertIn(self.row.encode(),self.plan.read_bytes())
        self.assertEqual(self.review(),0)
        self.assertEqual(self.plan.read_bytes(),self.other.encode())
        self.assertEqual(self.catalog.read_bytes().count(b'STUDIO-RELEASE'),1)

    def test_concurrent_edit_not_overwritten(self):
        put = h.atomic
        def edit(path,data):
            put(path,data)
            if path==self.catalog:
                self.plan.write_bytes(self.plan.read_bytes()+b'external')
        with patch.object(h,'atomic',side_effect=edit):
            self.assertEqual(self.review(),2)
        self.assertEqual(self.plan.read_bytes(),(self.row+self.other).encode()+b'external')
        self.assertEqual(self.review(),0)
        self.assertEqual(self.plan.read_bytes(),self.other.encode()+b'external')
