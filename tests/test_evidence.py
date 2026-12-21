from pathlib import Path
import tempfile
import unittest

from evidence import select


class EvidenceTests(unittest.TestCase):
    def test_bounds_and_ambiguous_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'a').write_text('not here\nMATCH an ERROR\nmatch other error\n')
            (root/'alias').symlink_to(root/'a')
            report = select(root,['a'],['match','error'],1,0)
            self.assertTrue(report['truncated'])
            self.assertEqual(report['total'],2)
            self.assertEqual(report['matches'][0]['line'],2)
            with self.assertRaises(ValueError):
                select(root,['alias'],['match'])
