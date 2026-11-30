"""Regression tests for the lemma source survey (stdlib only).

Counts are asserted against the vendored source texts, which are pinned and never edited.
Glossary ownership is tested against a synthetic dictionary, because real entries change.
"""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('lemma_survey.py')


def load_module():
    spec = importlib.util.spec_from_file_location('lemma_survey', SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.rows, cls.notes = cls.m.load_hebrew()
        cls.greek = cls.m.load_greek()
        cls.lxx = cls.m.load_lxx()

    def test_lexical_numbers_cover_prefixes_homographs_and_multiword_names(self):
        m = self.m
        self.assertEqual(m.lexical_numbers('c/b/4438'), ['4438'])
        self.assertEqual(m.lexical_numbers('1254 a'), ['1254'])
        self.assertEqual(m.lexical_numbers('1008+'), ['1008'])
        self.assertEqual(m.lexical_numbers('c'), [])

    def test_note_readings_are_listed_and_never_counted(self):
        m = self.m
        xml = ('<osis><verse osisID="Gen.1.1"><w lemma="113">a</w><note type="variant">'
               '<rdg type="x-qere"><w lemma="l/113">b</w></rdg></note></verse></osis>')
        self.assertEqual(m.note_readings(xml), [('Gen.1.1', 'l/113')])
        result = m.survey_hebrew('H113', self.rows, self.notes, {})
        self.assertEqual((result['tokens'], result['verses']), (328, 281))
        self.assertEqual(result['noteReadings'], {'count': 1, 'refs': ['Prov.30.10']})

    def test_hebrew_survey_reports_morphology_and_usable_attestations(self):
        m = self.m
        result = m.survey_hebrew('H3068', self.rows, self.notes, {'H3068': {'entry': 'x'}})
        self.assertTrue(result['found'])
        self.assertEqual((result['tokens'], result['properNounTokens'], result['hapax']), (6521, 6521, False))
        self.assertEqual(result['language'], 'Hebrew')
        self.assertEqual(result['morphology'], {'Np': 6521})
        self.assertEqual(result['glossary'], {'entry': 'x'})
        self.assertEqual(len({s['ref'].split('.')[0] for s in result['samples']}), 3)
        attested = {(r['ref'], r['lemmaRaw']) for r in self.rows}
        for sample in result['samples']:
            self.assertEqual(sample['attestation']['source'], 'oshb')
            self.assertIn((sample['attestation']['ref'], sample['attestation']['token']), attested)
            self.assertEqual(m.lexical_numbers(sample['attestation']['token'])[-1], '3068')

    def test_homograph_letters_and_multiword_names_are_kept_visible(self):
        m = self.m
        chesed = m.survey_hebrew('H2617', self.rows, self.notes, {})
        self.assertEqual(chesed['components'], {'2617 a': 245, '2617 b': 2})
        self.assertEqual(chesed['noteReadings']['count'], 4)
        bethel = m.survey_hebrew('H1008', self.rows, self.notes, {})
        self.assertEqual(bethel['components'], {'1008+': 72, '1008': 72})
        self.assertIn('multi-word lemma', '\n'.join(m.render(bethel)))

    def test_unknown_hebrew_identity_is_not_found(self):
        result = self.m.survey_hebrew('H99999', self.rows, self.notes, {})
        self.assertFalse(result['found'])
        self.assertEqual((result['tokens'], result['samples']), (0, []))
        self.assertIn('not found', '\n'.join(self.m.render(result)))

    def test_greek_survey_counts_tokens_and_verses_at_native_references(self):
        m = self.m
        result = m.survey_greek('κύριος', self.greek, self.lxx, {})
        self.assertEqual((result['tokens'], result['verses'], result['hapax'], result['capitalized']), (713, 656, False, False))
        self.assertEqual(result['samples'][0]['attestation'], {'source': 'morphgnt', 'ref': 'MATT.1.20', 'token': 'κύριος'})
        self.assertEqual(result['books']['THES/1'], 24)
        if self.lxx is not None:
            self.assertEqual(result['lxx']['tokens'], 8605)
            self.assertIn('not an alignment', result['lxx']['caveat'])

    def test_greek_hapax_proper_names_and_spelling_suggestions(self):
        m = self.m
        hapax = m.survey_greek('χαρακτήρ', self.greek, None, {})
        self.assertEqual((hapax['tokens'], hapax['hapax'], hapax['samples'][0]['ref']), (1, True, 'HEB.1.3'))
        self.assertNotIn('lxx', hapax)
        self.assertTrue(m.survey_greek('Ἀβραάμ', self.greek, None, {})['capitalized'])
        missing = m.survey_greek('κυριος', self.greek, None, {})
        self.assertFalse(missing['found'])
        self.assertEqual(missing['suggestions'], ['κύριος'])

    def test_verse_view_keeps_source_order_and_native_references(self):
        m = self.m
        genesis = m.show_verse('Gen.1.1')
        self.assertEqual((genesis['source'], len(genesis['tokens']), genesis['tokens'][0]['lemma']), ('oshb', 7, 'b/7225'))
        matthew = m.show_verse('MATT.3.3')
        self.assertEqual(matthew['source'], 'morphgnt')
        self.assertIn('κύριος', [t['lemma'] for t in matthew['tokens']])
        self.assertFalse(m.show_verse('Gen.99.1')['found'])
        self.assertIn('npm run lxx', m.show_verse('Nope.1.1')['hint'])

    def test_cross_references_cross_the_testaments_in_native_coordinates(self):
        m = self.m
        psalm = m.cross_references('Ps.16.10')
        self.assertEqual((psalm['source'], psalm['english']), ('oshb', 'Ps.16.10'))
        self.assertIn({'xref': 'Acts.2.27-Acts.2.31', 'native': 'ACTS.2.27', 'through': 'ACTS.2.31'}, psalm['otherTestament'])
        self.assertTrue(all(item['native'].split('.')[0] in m.MORPHGNT_BOOKS for item in psalm['otherTestament']))
        self.assertGreater(psalm['sameTestament'], 0)
        # English Ps 51:4 is WLC Ps 51:6: the retained VerseMap converts it back to the native verse.
        romans = m.cross_references('ROM.3.4')
        self.assertEqual(romans['english'], 'Rom.3.4')
        self.assertIn({'xref': 'Ps.51.4', 'native': 'Ps.51.6', 'through': None}, romans['otherTestament'])
        self.assertEqual(m.cross_references('Ps.51.6')['english'], 'Ps.51.4')
        self.assertFalse(m.cross_references('Nope.1.1')['found'])
        self.assertIn('leads', m.XREF_CAVEAT)

    def test_term_ownership_follows_the_glossary_key_for_every_owned_term(self):
        m = self.m
        entry = {'id': 'malkut', 'rendering': 'kingdom', 'status': 'candidate', 'forms': {'plural': 'kingdoms'},
                 'correspondence': {'status': 'candidate'},
                 'lemmas': [{'lang': 'heb', 'strongs': 'H4438'}, {'lang': 'grk', 'lemma': 'βασιλεία'}],
                 'alternates': [{'rendering': 'Steadfast  Reign', 'status': 'candidate', 'forms': {'plural': 'reigns'}}]}
        unresolved = {'id': 'charis', 'rendering': None, 'status': 'candidate', 'forms': {},
                      'correspondence': {'status': 'unresolved'}, 'lemmas': [{'lang': 'grk', 'lemma': 'χάρις'}]}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'dict.json').write_text(json.dumps({'entries': [entry, unresolved]}), encoding='utf-8')
            identities, terms = m.load_glossary(root)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = m.main(['--json', '--term', 'KINGDOM', '--term', 'nothing'], root)
        self.assertEqual(identities['H4438']['entry'], 'malkut')
        self.assertEqual(identities['grk:βασιλεία']['lemmas'], ['H4438', 'βασιλεία'])
        self.assertEqual(identities['grk:χάρις']['rendering'], None)
        self.assertEqual(terms['kingdom']['role'], 'rendering')
        self.assertEqual(terms['kingdoms']['role'], 'form (plural)')
        self.assertEqual(terms[m.term_key(' steadfast reign ')]['role'], 'alternate (candidate)')
        self.assertEqual(terms['reigns']['role'], 'form (plural) of alternate Steadfast  Reign')
        self.assertEqual(len(terms), 4)
        self.assertEqual(status, 0)
        owners = [r['owner'] for r in json.loads(out.getvalue())['results']]
        self.assertEqual((owners[0]['entry'], owners[1]), ('malkut', None))


if __name__ == '__main__':
    unittest.main()
