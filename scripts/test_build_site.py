import csv
import io
import json
import unittest
from pathlib import Path

import build_site as bs
import hybrid_translate as ht

ROOT = Path(__file__).resolve().parent.parent


class BuildSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.passages = bs.load_passages(ROOT)

    def test_passages_carry_every_verse_with_source_detail(self):
        gen1 = self.passages[0]
        self.assertEqual((gen1['book'], gen1['chapter'], len(gen1['verses'])), ('Gen', 1, 31))
        first = gen1['verses'][0]
        self.assertEqual(first['text'], 'In reshith, elohim created the heavens and the land.')
        sourced = [t for t in first['tokens'] if not t['supplied']]
        self.assertTrue(all(t['entry'] and t['surface'] for t in sourced))
        strongs = {t['entry']: t['strongs'] for t in sourced}
        self.assertEqual(strongs['elohim'], 'H430')  # the Hebrew word's number, not Aramaic H426
        self.assertIsNone(strongs['be'])  # a prefix has no number
        second = {t['entry']: t['strongs'] for t in gen1['verses'][1]['tokens'] if not t['supplied']}
        self.assertEqual(second['al'], 'H5921a')  # homograph letter kept, no space

    def test_a_proposed_alternate_is_not_published(self):
        draft = json.loads((ROOT / 'data/translation/gen-1.json').read_text(encoding='utf-8'))
        dictionary = json.loads((ROOT / 'dict.json').read_text(encoding='utf-8'))
        by_id = {e['id']: e for e in dictionary['entries']}
        rules = {r['id']: r for r in dictionary['supply']}
        for verse, published in zip(draft['verses'], self.passages[0]['verses']):
            for tok, item in zip(verse['tokens'], published['tokens']):
                if not tok.get('supplied') and ht.token_standing(tok, by_id, rules) == 'candidate':
                    self.assertEqual(item['text'], tok['approved'])
                    self.assertNotIn('alternate', item)

    def test_csv_has_one_row_per_verse_and_marks_supplied_words(self):
        rows = list(csv.DictReader(io.StringIO(bs.build_csv(self.passages))))
        self.assertEqual(len(rows), sum(len(p['verses']) for p in self.passages))
        row = next(r for r in rows if r['ref'] == 'Gen.1.3')
        self.assertIn('[Let]', row['text'])
        self.assertNotIn('[', row['text_plain'])
        self.assertIn('Let', row['text_plain'])
        # The first layer alone: no supplied word, and the punctuation it carried is kept.
        self.assertNotIn('Let', row['text_sourced'])
        self.assertTrue(row['text_sourced'].startswith('And elohim said, "light be,"'), row['text_sourced'])

    def test_supplied_words_name_their_rule_and_anchor(self):
        gen1 = self.passages[0]
        rules = {rule['id']: rule for rule in gen1['supplyRules']}
        supplied = [t for v in gen1['verses'] for t in v['tokens'] if t['supplied']]
        self.assertTrue(supplied)
        for tok in supplied:
            self.assertEqual(tok['ruleStatus'], rules[tok['rule']]['status'])
            self.assertTrue(tok['anchor'] and tok['anchorSurface'] and tok['anchorWord'])
        self.assertEqual(sum(rule['supplied'] for rule in rules.values()), len(supplied))
        first = next(t for t in gen1['verses'][1]['tokens'] if t['supplied'] and t['text'] == 'of')
        self.assertEqual((first['rule'], first['anchorWord']), ('construct', 'face'))

    def test_json_download_is_labelled_a_draft(self):
        data = json.loads(bs.build_json(self.passages, 'abc1234'))
        self.assertEqual(data['status'], 'draft')
        self.assertEqual(data['passages'][0]['verses'][0]['ref'], 'Gen.1.1')
        self.assertIn('supply rule', data['notice'])
        self.assertTrue(all(rule['status'] in ('candidate', 'decided') for rule in data['passages'][0]['supplyRules']))

    def test_html_escapes_and_marks_supplied_words(self):
        page = bs.build_html(self.passages, '')
        self.assertIn('not approved Charis text', page)
        self.assertIn('class="s"', page)
        self.assertIn('id="gen-1-31"', page)
        self.assertIn('&quot;', page)
        # A supplied word says which rule added it and for which source word; a candidate rule is named as one.
        self.assertIn('title="supplied · Construct chain', page)
        self.assertEqual('have not been approved' in page,
                         any(rule['status'] != 'decided' for p in self.passages for rule in p['supplyRules']))
        # The sourced-only view is rendered beside the full one, for every verse, and holds no supplied word.
        verses = sum(len(p['verses']) for p in self.passages)
        full_layers = [part.split('<span class="first">')[0] for part in page.split('<span class="full">')[1:]]
        first_layers = [part.split('</span></p>')[0] for part in page.split('<span class="first">')[1:]]
        self.assertEqual((len(full_layers), len(first_layers)), (verses, verses))
        self.assertTrue(all('class="s"' not in layer and 'class="w"' in layer for layer in first_layers))
        # The full view of the same verses does hold them, so the check above is not empty.
        supplied = sum(tok['supplied'] for p in self.passages for v in p['verses'] for tok in v['tokens'])
        self.assertEqual(sum(layer.count('class="s"') for layer in full_layers), supplied)
        self.assertGreater(supplied, 0)


if __name__ == '__main__':
    unittest.main()
