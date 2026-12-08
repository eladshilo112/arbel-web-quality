import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from quality import audit_run, report
from engine import dump, digest, load, safe, assess

class Evidence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d=Path(self.tmp.name)
        (self.d/'sample.png').write_bytes(b'sample')
        self.row=dict(name='sample',fail=[],review=[],unknown=[],images={'test':'sample.png'})
        report(self.d,dict(rows=[self.row]))

    def test_missing_entry(self):
        hashes=load(self.d/'hashes.json')
        del hashes['sample.png']
        dump(self.d/'hashes.json',hashes)
        with self.assertRaises(ValueError): audit_run(self.d)

    def test_false_success(self):
        v=load(self.d/'run.json')
        v['rows'][0]['fail']=['wrong destination']
        dump(self.d/'run.json',v)
        sums=load(self.d/'hashes.json')
        sums['run.json']=digest(self.d/'run.json')
        dump(self.d/'hashes.json',sums)
        with self.assertRaises(ValueError): audit_run(self.d)

    def test_changed_file(self):
        (self.d/'sample.png').write_bytes(b'changed')
        with self.assertRaises(ValueError):audit_run(self.d)

    def test_path_escape(self):
        with self.assertRaises(ValueError):safe(self.d,'../outside')

    def test_link_destination(self):
        ref=dict(keyboard=True,reachable=True,action='ok',links=['tel:000'])
        self.assertIn('links',assess(ref,dict(ref,links=['tel:111']))['fail'])

    def test_integrity(self):
        self.assertEqual(audit_run(self.d)['code'],0)

    def test_review(self):
        self.row['review']=['color']
        self.assertEqual(report(self.d,dict(rows=[self.row])),3)

    def test_unknown_cannot_pass(self):
        self.row['unknown']=['missing']
        self.assertEqual(report(self.d,dict(rows=[self.row])),2)
