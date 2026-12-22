import json
from pathlib import Path
import tempfile
import unittest
from scripts import reference_sync as sync


def row(i=1, name='example/sample', description=None, license='MIT'):
    return {'id': i, 'repo': name, 'url': None,
            'description': description, 'license': license, 'language': 'Python',
            'archived': False, 'sources': ['example']}


class ReferenceSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'catalog.json'
        self.old = sync.merge([], [row(description='Animação')])
        self.old[0]['categories'] = ['creative']
        self.path.write_text(json.dumps(self.old, ensure_ascii=False), encoding='utf-8')

    def test_preview_and_idempotent_apply(self):
        before = self.path.read_bytes()
        report = sync.refresh(self.path, fetch=lambda: [row(description='Animação')])
        self.assertEqual(report['changed'], 0)
        sync.refresh(self.path, apply=True, fetch=lambda: [row(description='Animação')])
        self.assertEqual(before, self.path.read_bytes())

    def test_rename_preserves_categories_and_null(self):
        renamed = row(name='example/renamed', license=None)
        report = sync.refresh(self.path, apply=True, fetch=lambda: [renamed])
        result = json.loads(self.path.read_text(encoding='utf-8'))[0]
        self.assertEqual(report['added'], 0)
        self.assertEqual(result['categories'], ['creative'])
        self.assertIsNone(result['description'])
        self.assertEqual(result['reuse_status'], 'license-review')

    def test_removal_needs_explicit_review(self):
        before = self.path.read_bytes()
        current = [row(2, 'example/other')]
        self.assertTrue(sync.refresh(self.path, fetch=lambda: current)['blocked'])
        with self.assertRaises(RuntimeError):
            sync.refresh(self.path, apply=True, fetch=lambda: current)
        self.assertEqual(before, self.path.read_bytes())

    def test_duplicate_and_empty_are_rejected(self):
        for bad in ([], [row(), row()]):
            with self.assertRaises((ValueError, RuntimeError)):
                sync.refresh(self.path, apply=True, fetch=lambda: bad)

    def test_concurrent_change_blocks_write(self):
        def fetch():
            self.path.write_text('[]', encoding='utf-8')
            return [row()]
        with self.assertRaises(RuntimeError):
            sync.refresh(self.path, apply=True, fetch=fetch)
        self.assertEqual(self.path.read_text(encoding='utf-8'), '[]')


if __name__ == '__main__':
    unittest.main()
