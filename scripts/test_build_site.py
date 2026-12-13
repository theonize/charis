import csv
import io
import json
import unittest
from pathlib import Path

import build_site as bs

ROOT = Path(__file__).resolve().parent.parent


class BuildSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.passages = bs.load_passages(ROOT)

    def test_passages_carry_every_verse_with_source_detail(self):
        gen1 = self.passages[0]
        self.assertEqual((gen1['book'], gen1['chapter'], len(gen1['verses'])), ('Gen', 1, 31))
        first = gen1['verses'][0]
        self.assertEqual(first['text'], 'In reshith, elohim bara the heavens and the land.')
        sourced = [t for t in first['tokens'] if not t['supplied']]
        self.assertTrue(all(t['entry'] and t['surface'] for t in sourced))
        strongs = {t['entry']: t['strongs'] for t in sourced}
        self.assertEqual(strongs['elohim'], 'H430')  # the Hebrew word's number, not Aramaic H426
        self.assertIsNone(strongs['be'])  # a prefix has no number
        second = {t['entry']: t['strongs'] for t in gen1['verses'][1]['tokens'] if not t['supplied']}
        self.assertEqual(second['al'], 'H5921a')  # homograph letter kept, no space

    def test_csv_has_one_row_per_verse_and_marks_supplied_words(self):
        rows = list(csv.DictReader(io.StringIO(bs.build_csv(self.passages))))
        self.assertEqual(len(rows), sum(len(p['verses']) for p in self.passages))
        row = next(r for r in rows if r['ref'] == 'Gen.1.3')
        self.assertIn('[Let]', row['text'])
        self.assertNotIn('[', row['text_plain'])

    def test_json_download_is_labelled_a_draft(self):
        data = json.loads(bs.build_json(self.passages, 'abc1234'))
        self.assertEqual(data['status'], 'draft')
        self.assertEqual(data['passages'][0]['verses'][0]['ref'], 'Gen.1.1')

    def test_html_escapes_and_marks_supplied_words(self):
        page = bs.build_html(self.passages, '')
        self.assertIn('not approved Charis text', page)
        self.assertIn('class="s"', page)
        self.assertIn('id="gen-1-31"', page)
        self.assertIn('&quot;', page)


if __name__ == '__main__':
    unittest.main()
