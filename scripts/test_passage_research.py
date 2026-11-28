"""Regression tests for the source-led research apparatus (stdlib only)."""
import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name('passage_research.py')

class ResearchTests(unittest.TestCase):
    def test_native_inventory_keeps_function_markers_and_excludes_note_readings(self):
        self.assertTrue(SCRIPT.exists(), 'source inventory implementation is missing')
        spec = importlib.util.spec_from_file_location('research', SCRIPT)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        xml = '<osis><verse osisID="Gen.1.1"><w lemma="b/7225" morph="HR/Ncfsa" id="a">בְּ/רֵאשִׁית</w><w lemma="1254 a" morph="HVqp3ms" id="b">בָּרָא</w><w lemma="c" morph="HC" id="c">ו</w><note><w lemma="430">א</w></note></verse></osis>'
        rows = module.parse_tokens(xml, 'fixture.xml')
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]['lexicalIds'], ['H7225'])
        self.assertEqual(rows[0]['markers'], ['b'])
        self.assertEqual(rows[1]['lemmaRaw'], '1254 a')
        self.assertEqual(rows[1]['lexicalComponents'], ['1254 a'])
        self.assertEqual(rows[2]['lexicalIds'], [])
        self.assertEqual(rows[2]['markers'], ['c'])
        self.assertEqual(rows[0]['ref'], 'Gen.1.1')
        self.assertEqual(rows[0]['position'], 1)
        self.assertEqual(rows[0]['surface'], 'בְּ/רֵאשִׁית')

    def test_index_counts_tokens_not_verses_and_preserves_variants(self):
        spec = importlib.util.spec_from_file_location('research', SCRIPT)
        assert spec is not None and spec.loader is not None
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        self.assertTrue(hasattr(m, 'index_targets'), 'occurrence index is missing')
        rows = m.parse_tokens('<osis><verse osisID="Gen.1.1"><w lemma="1254 a"/><w lemma="c/1254 b"/></verse></osis>', 'x')
        index = m.index_targets(rows, ['H1254', 'H922'])
        self.assertEqual(index['H1254']['tokenCount'], 2)
        self.assertEqual(index['H1254']['verseCount'], 1)
        self.assertEqual(index['H1254']['componentCounts'], {'1254 a': 1, '1254 b': 1})
        self.assertEqual(index['H1254']['occurrences'], rows)
        self.assertEqual(index['H922']['tokenCount'], 0)

    def test_gloss_uses_dictionary_and_exposes_unresolved_grammar(self):
        spec = importlib.util.spec_from_file_location('research', SCRIPT)
        assert spec is not None and spec.loader is not None
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        self.assertTrue(hasattr(m, 'token_gloss'), 'mechanical gloss is missing')
        row = m.parse_tokens('<osis><verse osisID="Gen.1.1"><w lemma="b/7225" morph="HR/Ncfsa">X</w></verse></osis>', 'x')[0]
        d = {'entries': [{'rendering': 'reshith', 'status': 'candidate', 'lemmas': [{'lang': 'heb', 'strongs': 'H7225'}]}]}
        self.assertEqual(m.token_gloss(row, d), '⟦marker:b?⟧ + ⟦candidate:reshith⟧ ⟦grammar:HR/Ncfsa?⟧')
        d['entries'][0]['rendering'] = None
        self.assertIn('unresolved:H7225', m.token_gloss(row, d))
        d['entries'] = []
        self.assertIn('unresolved:H7225', m.token_gloss(row, d))

    def test_real_generation_is_complete_and_reproducible(self):
        spec = importlib.util.spec_from_file_location('research', SCRIPT)
        assert spec is not None and spec.loader is not None
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        self.assertTrue(hasattr(m, 'build_artifacts'), 'artifact generator is missing')
        artifacts = m.build_artifacts(SCRIPT.parent.parent)
        import json
        inventory = json.loads(artifacts['data/research/genesis-1-1-5.json'])
        self.assertEqual(len(inventory['tokens']), 52)
        self.assertEqual([sum(t['ref'] == f'Gen.1.{v}' for t in inventory['tokens']) for v in range(1, 6)], [7, 14, 6, 12, 13])
        evidence = json.loads(artifacts['data/research/genesis-1-1-5-evidence.json'])
        psalm = next(e for e in evidence['passages'] if e['ref'] == 'Ps.51.12')
        self.assertEqual(psalm['yltRef'], 'Ps.51.10')
        self.assertIn('heart', psalm['ylt'])
        for target, item in json.loads(artifacts['data/research/genesis-1-1-5-occurrences.json'])['targets'].items():
            self.assertEqual(item['tokenCount'], len(item['occurrences']))
            self.assertTrue(all(target in t['lexicalIds'] for t in item['occurrences']))
        self.assertTrue('docs/research/GENESIS-1-1-5.md' in artifacts, 'combined dossier missing')
        self.assertIn('## Human review agenda', artifacts['docs/research/GENESIS-1-1-5.md'])
        self.assertIn('Gen.1.5 / 13 / 01NFp', artifacts['docs/research/GENESIS-1-1-5.md'])
        self.assertEqual(artifacts, m.build_artifacts(SCRIPT.parent.parent))

if __name__ == '__main__':
    unittest.main()
