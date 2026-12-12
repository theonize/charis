import copy
import json
import unittest
from pathlib import Path

import hybrid_translate as ht

ROOT = Path(__file__).resolve().parent.parent


class HybridTranslateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gen1 = json.loads((ROOT / 'data/translation/gen-1.json').read_text(encoding='utf-8'))

    def test_gen1_hybrid_passes_p1_verification(self):
        errors, stats = ht.verify_translation(self.gen1, ROOT)
        self.assertEqual(errors, [])
        self.assertEqual(stats['verses'], 31)
        self.assertEqual(stats['sourceMorphemes'], 675)
        self.assertEqual(stats['silentMarkers'], 26)
        self.assertGreater(stats['suppliedTokens'], 0)

    def test_rejects_unapproved_synonym(self):
        bad = copy.deepcopy(self.gen1)
        # Replace "land" (erets) in Gen.1.1 with unapproved synonym "world"
        for tok in bad['verses'][0]['tokens']:
            if tok.get('entry') == 'erets':
                tok['text'] = 'world'
                break
        errors, _ = ht.verify_translation(bad, ROOT)
        self.assertTrue(any("not an allowed primary form of 'erets'" in e for e in errors), errors)

    def test_rejects_dropped_source_morpheme(self):
        bad = copy.deepcopy(self.gen1)
        bad['verses'][0]['tokens'] = [t for t in bad['verses'][0]['tokens'] if t.get('source') != '7:1']
        errors, _ = ht.verify_translation(bad, ROOT)
        self.assertTrue(any('dropped source morpheme(s): 7:1' in e for e in errors), errors)

    def test_rejects_duplicate_source_morpheme(self):
        bad = copy.deepcopy(self.gen1)
        first = copy.deepcopy(bad['verses'][0]['tokens'][0])
        bad['verses'][0]['tokens'].append(first)
        errors, _ = ht.verify_translation(bad, ROOT)
        self.assertTrue(any('duplicate source morpheme' in e for e in errors), errors)

    def test_rejects_undecided_alternate(self):
        bad = copy.deepcopy(self.gen1)
        for tok in bad['verses'][0]['tokens']:
            if tok.get('entry') == 'erets':
                tok['alternate'] = 'earth'
                tok['text'] = 'earth'
                break
        errors, _ = ht.verify_translation(bad, ROOT)
        self.assertTrue(any("not a decided alternate of 'erets'" in e for e in errors), errors)

    def test_rejects_supplied_token_claiming_source(self):
        bad = copy.deepcopy(self.gen1)
        bad['verses'][0]['tokens'].append({'supplied': True, 'source': '1:0', 'text': 'the'})
        errors, _ = ht.verify_translation(bad, ROOT)
        self.assertTrue(any('supplied token cannot reference a source morpheme' in e for e in errors), errors)

    def test_cli_check_passes(self):
        self.assertEqual(ht.main(['--check'], root=ROOT), 0)


if __name__ == '__main__':
    unittest.main()
