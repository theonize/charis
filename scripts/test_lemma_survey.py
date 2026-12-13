"""Regression tests for the lemma source survey (stdlib only).

Counts are asserted against the vendored source texts, which are pinned and never edited.
Glossary ownership is tested against a synthetic dictionary, because real entries change.
"""
import contextlib
import gc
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


def entry(identifier, rendering, lemmas, forms=None, alternates=None, suggestions=None):
    correspondence = {'status': 'candidate' if len(lemmas) > 1 else 'suggested' if suggestions else 'unresolved'}
    if suggestions:
        correspondence['suggestions'] = suggestions
    return {'id': identifier, 'rendering': rendering, 'status': 'candidate', 'forms': forms or {},
            'correspondence': correspondence, 'lemmas': lemmas, 'alternates': alternates or []}


class SurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.rows, cls.notes = cls.m.load_hebrew()
        cls.greek = cls.m.load_greek()
        cls.lxx = cls.m.load_lxx()

    @classmethod
    def tearDownClass(cls):
        # Release the corpus so that later test modules are not slowed by a very large heap.
        del cls.rows, cls.notes, cls.greek, cls.lxx
        gc.collect()

    def run_main(self, argv, root=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = self.m.main(argv, root) if root else self.m.main(argv)
        return status, out.getvalue()

    def test_lexical_numbers_cover_prefixes_homographs_and_multiword_names(self):
        m = self.m
        self.assertEqual(m.lexical_numbers('c/b/4438'), ['4438'])
        self.assertEqual(m.lexical_numbers('1254 a'), ['1254'])
        self.assertEqual(m.lexical_numbers('1008+'), ['1008'])
        self.assertEqual(m.lexical_numbers('c'), [])

    def test_note_readings_are_listed_in_full_and_never_counted(self):
        m = self.m
        xml = ('<osis><verse osisID="Gen.1.1"><w lemma="113">a</w><note type="variant">'
               '<rdg type="x-qere"><w lemma="l/113">b</w></rdg></note></verse></osis>')
        self.assertEqual(m.note_readings(xml), [('Gen.1.1', 'l/113')])
        adon = m.survey_hebrew('H113', self.rows, self.notes, {})
        self.assertEqual((adon['tokens'], adon['verses'], adon['noteReadings']), (328, 281, ['Prov.30.10']))
        davar = m.survey_hebrew('H1697', self.rows, self.notes, {})
        self.assertEqual(len(davar['noteReadings']), 13)
        # The text view shortens the list, and says that it has.
        self.assertIn('… and 5 more', '\n'.join(m.render(davar)))

    def test_hebrew_survey_reports_morphology_and_usable_attestations(self):
        m = self.m
        result = m.survey_hebrew('H3068', self.rows, self.notes, {'H3068': {'entry': 'x'}})
        self.assertTrue(result['found'])
        self.assertEqual((result['tokens'], result['properNounTokens'], result['hapax']), (6521, 6521, False))
        self.assertEqual(result['languages'], {'Hebrew': 6521})
        self.assertEqual(result['morphology'], {'Np': 6521})
        self.assertEqual(result['rareMorphology'], {})
        self.assertEqual(result['glossary'], {'entry': 'x'})
        self.assertEqual(len({s['ref'].split('.')[0] for s in result['samples']}), 3)
        attested = {(r['ref'], r['lemmaRaw']) for r in self.rows}
        for sample in result['samples']:
            self.assertEqual(sample['attestation']['source'], 'oshb')
            self.assertIn((sample['attestation']['ref'], sample['attestation']['token']), attested)
            self.assertEqual(m.lexical_numbers(sample['attestation']['token'])[-1], '3068')

    def test_rare_tagging_languages_and_spellings_are_located(self):
        m = self.m
        davar = m.survey_hebrew('H1697', self.rows, self.notes, {})
        self.assertEqual(davar['morphology'], {'Nc': 1441, 'Np': 1})
        self.assertEqual(davar['rareMorphology'], {'Np': ['Amos.6.13']})
        self.assertEqual(sum(davar['lemmaAttributes'].values()), 1442)
        self.assertEqual(len(davar['lemmaAttributes']), 12)
        aramaic_name = m.survey_hebrew('H5020', self.rows, self.notes, {})
        self.assertEqual(aramaic_name['languages'], {'Aramaic': 31, 'Hebrew': 1})
        self.assertIn('language: Aramaic ×31, Hebrew ×1', '\n'.join(m.render(aramaic_name)))
        name = m.survey_hebrew('H5019', self.rows, self.notes, {})
        self.assertEqual(name['forms'], {'נבוכדראצר': 32, 'נבוכדנאצר': 14, 'נבכדנאצר': 7, 'נבכדנצר': 3,
                                         'נבוכדנצר': 2, 'נבוכדראצור': 1})

    def test_homograph_letters_and_multiword_names_are_kept_visible(self):
        m = self.m
        chesed = m.survey_hebrew('H2617', self.rows, self.notes, {})
        self.assertEqual(chesed['components'], {'2617 a': 245, '2617 b': 2})
        self.assertEqual(len(chesed['noteReadings']), 4)
        bethel = m.survey_hebrew('H1008', self.rows, self.notes, {})
        self.assertEqual(bethel['components'], {'1008+': 72, '1008': 72})
        self.assertEqual(bethel['forms'], {'בית': 72, 'אל': 72})
        self.assertIn('multi-word lemma', '\n'.join(m.render(bethel)))

    def test_a_homograph_letter_narrows_the_identity(self):
        m = self.m
        kindness = m.survey_hebrew('H2617a', self.rows, self.notes, {'H2617': {'entry': 'chesed'}})
        self.assertEqual((kindness['tokens'], kindness['components'], kindness['glossary']), (245, {'2617 a': 245}, {'entry': 'chesed'}))
        other = m.survey_hebrew('H2617b', self.rows, self.notes, {'H2617b': {'entry': 'own'}, 'H2617': {'entry': 'chesed'}})
        self.assertEqual((other['tokens'], other['glossary']), (2, {'entry': 'own'}))
        self.assertEqual([o['ref'] for o in m.list_occurrences('H2617b', self.rows, self.greek)['occurrences']], ['Lev.20.17', 'Prov.14.34'])
        self.assertEqual(self.run_main(['H2617b'])[0], 0)
        # Note readings and the cross-reference filter follow the letter as well.
        self.assertEqual(m.lexical_identities('c/7760 a'), {'7760', '7760a'})
        self.assertIn('Gen.24.33', m.survey_hebrew('H7760a', self.rows, self.notes, {})['noteReadings'])
        self.assertNotIn('Gen.24.33', m.survey_hebrew('H7760b', self.rows, self.notes, {})['noteReadings'])
        out = self.run_main(['--xref', 'JOHN.1.1', '--has', 'H1254a'])[1]
        self.assertIn('Gen.1.1', out)
        self.assertIn('has H1254a', out)

    def test_an_absent_identity_is_a_result_not_an_error(self):
        m = self.m
        hebrew = m.survey_hebrew('H99999', self.rows, self.notes, {})
        self.assertFalse(hebrew['found'])
        self.assertEqual((hebrew['tokens'], hebrew['samples']), (0, []))
        self.assertIn('not in the OSHB main text', m.render(hebrew)[0])
        greek = m.survey_greek('Ναβουχοδονοσόρ', self.greek, self.lxx, {})
        self.assertFalse(greek['found'])
        self.assertIn('not in MorphGNT', m.render(greek)[0])
        if self.lxx is not None:
            self.assertEqual(greek['lxx']['tokens'], 129)
        status, _ = self.run_main(['Ναβουχοδονοσόρ'])
        self.assertEqual(status, 0)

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

    def test_occurrence_lists_are_complete_and_filter_by_book(self):
        m = self.m
        everything = m.list_occurrences('H1697', self.rows, self.greek)
        self.assertEqual((everything['tokens'], len(everything['occurrences'])), (1442, 1442))
        amos = m.list_occurrences('h1697', self.rows, self.greek, 'Amos')
        self.assertEqual((amos['identity'], amos['tokens'], len(amos['occurrences'])), ('H1697', 1442, 10))
        self.assertEqual(amos['occurrences'][5], {
            'ref': 'Amos.6.13', 'surface': 'דָבָ֑ר', 'lemma': '1697', 'morphology': 'HNp',
            'attestation': {'source': 'oshb', 'ref': 'Amos.6.13', 'token': '1697'}})
        romans = m.list_occurrences('ῥῆμα', self.rows, self.greek, 'ROM')
        self.assertEqual([o['ref'] for o in romans['occurrences']], ['ROM.10.8', 'ROM.10.8', 'ROM.10.17', 'ROM.10.18'])
        self.assertEqual(romans['occurrences'][0]['attestation'], {'source': 'morphgnt', 'ref': 'ROM.10.8', 'token': 'ῥῆμα'})

    def test_verse_view_keeps_source_order_and_shows_the_reference_english(self):
        m = self.m
        genesis = m.show_verse('Gen.1.1')
        self.assertEqual((genesis['source'], len(genesis['tokens']), genesis['tokens'][0]['lemma']), ('oshb', 7, 'b/7225'))
        self.assertEqual([r['coordinate'] for r in genesis['reference']], ['GEN/1:1'])
        self.assertTrue(genesis['reference'][0]['text'].startswith('In the beginning'))
        # WLC Ps 51:6 is English Ps 51:4, and the coordinate is the one the reference tools print.
        psalm = m.show_verse('Ps.51.6')['reference']
        self.assertEqual([(r['coordinate'], r['mapping']) for r in psalm], [('PSLM/51:4', 'renumbered by VerseMap, full')])
        self.assertIn('Against Thee', psalm[0]['text'])
        matthew = m.show_verse('MATT.3.3')
        self.assertEqual((matthew['source'], matthew['reference'][0]['coordinate']), ('morphgnt', 'MATT/3:3'))
        self.assertIn('κύριος', [t['lemma'] for t in matthew['tokens']])
        self.assertEqual(m.show_verse('Exod.20.3')['reference'][0]['coordinate'], 'EX/20:3')
        self.assertIn('reference English', '\n'.join(m.render(matthew)))
        self.assertFalse(m.show_verse('Gen.99.1')['found'])
        self.assertIn('npm run lxx', m.show_verse('Nope.1.1')['hint'])
        self.assertEqual(self.run_main(['--verse', 'Gen.99.1'])[0], 1)

    def test_a_verse_divided_by_the_verse_map_shows_every_english_verse_it_answers(self):
        m = self.m
        # VerseMap writes a divided verse with a part suffix: wlc 1Kgs.22.44 is kjv 1Kgs.22.43!b.
        self.assertEqual(m.base_reference('1Kgs.22.43!b'), '1Kgs.22.43')
        whole = m.show_verse('1Kgs.22.44')['reference']
        self.assertEqual([(r['coordinate'], r['mapping']) for r in whole], [('1KGS/22:43', 'renumbered by VerseMap, partial')])
        self.assertTrue(whole[0]['text'])
        # Both parts of WLC Ps 13:6 are listed, so it answers to two English verses.
        self.assertEqual([r['coordinate'] for r in m.show_verse('Ps.13.6')['reference']], ['PSLM/13:5', 'PSLM/13:6'])
        # Only the first part of WLC 1 Kgs 18:34 is listed; the rest keeps its own number.
        self.assertEqual([r['coordinate'] for r in m.show_verse('1Kgs.18.34')['reference']], ['1KGS/18:33', '1KGS/18:34'])
        status, out = self.run_main(['--verse', '1Kgs.22.44', '--xref', '1Kgs.22.44'])
        self.assertEqual(status, 0)
        self.assertIn('English reference used by the table: 1Kgs.22.43', out)
        # English 1 Kgs 18:33 is fed by two WLC verses: its own number and the part moved into it.
        mark = m.cross_references('MARK.9.2')['otherTestament']
        self.assertEqual(sorted(i['native'] for i in mark if i['xref'] == '1Kgs.18.33'), ['1Kgs.18.33', '1Kgs.18.34'])
        # English Isa 64:1 is only the second part of WLC Isa 63:19, because WLC 64:1 is English 64:2.
        self.assertEqual([i['native'] for i in m.cross_references('MARK.1.10')['otherTestament'] if i['xref'] == 'Isa.64.1'], ['Isa.63.19'])

    def test_cross_references_cross_the_testaments_in_native_coordinates(self):
        m = self.m
        psalm = m.cross_references('Ps.16.10')
        self.assertEqual((psalm['source'], psalm['english']), ('oshb', 'Ps.16.10'))
        self.assertIn({'xref': 'Acts.2.27-Acts.2.31', 'native': 'ACTS.2.27', 'through': 'ACTS.2.31'}, psalm['otherTestament'])
        self.assertTrue(all(item['native'].split('.')[0] in m.MORPHGNT_BOOKS for item in psalm['otherTestament']))
        self.assertGreater(psalm['sameTestament'], 0)
        # A single verse inside a listed range is the same lead twice, so it is dropped.
        natives = [item['native'] for item in psalm['otherTestament'] if not item['through']]
        self.assertNotIn('ACTS.2.31', natives)
        # English Ps 51:4 is WLC Ps 51:6: the retained VerseMap converts it back to the native verse.
        romans = m.cross_references('ROM.3.4')
        self.assertEqual(romans['english'], 'Rom.3.4')
        self.assertIn({'xref': 'Ps.51.4', 'native': 'Ps.51.6', 'through': None}, romans['otherTestament'])
        self.assertEqual(m.cross_references('Ps.51.6')['english'], 'Ps.51.4')
        self.assertFalse(m.cross_references('Nope.1.1')['found'])
        self.assertIn('leads', m.XREF_CAVEAT)

    def test_cross_references_can_be_narrowed_to_verses_holding_a_lemma(self):
        m = self.m
        lemmas_at = {}
        for row in self.greek:
            lemmas_at.setdefault(row['ref'], set()).add(row['lemma'])
        everything = m.cross_references('Isa.40.8')
        narrowed = m.cross_references('Isa.40.8', has={'ῥῆμα'}, lemmas_at=lemmas_at)
        self.assertLess(len(narrowed['otherTestament']), len(everything['otherTestament']))
        self.assertEqual(narrowed['dropped'], len(everything['otherTestament']) - len(narrowed['otherTestament']))
        self.assertTrue(all(item['has'] == ['ῥῆμα'] for item in narrowed['otherTestament']))
        self.assertTrue(any(m.within('PETE/1.1.25', item['native'], item['through']) for item in narrowed['otherTestament']))

    def test_ranges_may_cross_chapters(self):
        m = self.m
        self.assertTrue(m.within('ACTS.2.28', 'ACTS.2.27', 'ACTS.2.29'))
        self.assertTrue(m.within('ACTS.2.27', 'ACTS.2.27'))
        self.assertFalse(m.within('ACTS.2.30', 'ACTS.2.27', 'ACTS.2.29'))
        # Heb 6:20-7:3: the last verse of one chapter and the first of the next are inside, others are not.
        for inside in ['HEB.6.20', 'HEB.7.1', 'HEB.7.3']:
            self.assertTrue(m.within(inside, 'HEB.6.20', 'HEB.7.3'), inside)
        for outside in ['HEB.6.19', 'HEB.7.4', 'HEB.6.3', 'ROM.7.1']:
            self.assertFalse(m.within(outside, 'HEB.6.20', 'HEB.7.3'), outside)
        lemmas_at = {}
        for row in self.greek:
            lemmas_at.setdefault(row['ref'], set()).add(row['lemma'])
        priest = m.cross_references('Gen.14.18', has={'ἀρχιερεύς'}, lemmas_at=lemmas_at)
        self.assertIn({'xref': 'Heb.6.20-Heb.7.3', 'native': 'HEB.6.20', 'through': 'HEB.7.3', 'has': ['ἀρχιερεύς']}, priest['otherTestament'])
        # A verse that a cross-chapter range points at finds that range from the other side too.
        self.assertIn('Gen.14.18', [i['native'] for i in m.cross_references('HEB.7.1')['otherTestament']])

    def test_term_ownership_follows_the_glossary_key_and_reports_every_owner(self):
        m = self.m
        malkut = entry('malkut', 'kingdom', [{'lang': 'heb', 'strongs': 'H4438'}, {'lang': 'grk', 'lemma': 'βασιλεία'}],
                       forms={'plural': 'kingdoms'},
                       alternates=[{'rendering': 'Steadfast  Reign', 'status': 'candidate', 'forms': {'plural': 'reigns'}}])
        charis = entry('charis', None, [{'lang': 'grk', 'lemma': 'χάρις'}])
        rival = entry('mamlakah', 'realm', [{'lang': 'heb', 'strongs': 'H4467'}], forms={'plural': 'Kingdoms'})
        amar = entry('amar', 'say', [{'lang': 'heb', 'strongs': 'H559'}], forms={'past': 'said', 'pastParticiple': 'said'})
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'dict.json').write_text(json.dumps({'entries': [malkut, charis, amar]}), encoding='utf-8')
            identities, terms, _ = m.load_glossary(root)
            clean_status, clean_out = self.run_main(['--json', '--term', 'KINGDOM', '--term', 'nothing'], root)
            same_status, same_out = self.run_main(['--term', 'said'], root)
            (root / 'dict.json').write_text(json.dumps({'entries': [malkut, charis, rival]}), encoding='utf-8')
            clash_status, clash_out = self.run_main(['--term', 'kingdoms'], root)
        self.assertEqual(identities['H4438']['entry'], 'malkut')
        self.assertEqual(identities['grk:βασιλεία']['lemmas'], ['H4438', 'βασιλεία'])
        self.assertEqual(identities['grk:χάρις']['rendering'], None)
        self.assertEqual([o['role'] for o in terms['kingdom']], ['rendering'])
        self.assertEqual([o['role'] for o in terms['kingdoms']], ['form (plural)'])
        self.assertEqual([o['role'] for o in terms[m.term_key(' steadfast reign ')]], ['alternate (candidate)'])
        self.assertEqual([o['role'] for o in terms['reigns']], ['form (plural) of alternate Steadfast  Reign'])
        self.assertEqual(len(terms), 6)
        # One entry listing a spelling in two slots is one owner, not a collision.
        self.assertEqual([o['role'] for o in terms['said']], ['form (past)', 'form (pastParticiple)'])
        self.assertEqual(same_status, 0)
        self.assertIn("'said': owned by amar as form (past) and form (pastParticiple)", same_out)
        self.assertNotIn('COLLISION', same_out)
        owners = [r['owners'] for r in json.loads(clean_out)['results']]
        self.assertEqual((clean_status, [o['entry'] for o in owners[0]], owners[1]), (0, ['malkut'], []))
        # Two entries claiming one spelling is the collision I2 forbids: both owners are named and the run fails.
        self.assertEqual(clash_status, 1)
        self.assertIn('COLLISION', clash_out)
        self.assertIn('malkut as form (plural)', clash_out)
        self.assertIn('mamlakah as form (plural)', clash_out)

    def test_term_ownership_reports_the_supply_rules_that_reserve_or_borrow_a_word(self):
        ha = entry('ha', 'the', [{'lang': 'heb', 'prefix': 'd'}])
        rules = [{'id': 'construct', 'status': 'candidate', 'words': [{'word': 'of'}, {'word': 'The', 'entry': 'ha'}]},
                 {'id': 'copula', 'status': 'decided', 'words': [{'word': 'was'}, {'word': 'of'}]}]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'dict.json').write_text(json.dumps({'entries': [ha], 'supply': rules}), encoding='utf-8')
            status, out = self.run_main(['--term', 'OF', '--term', 'the', '--term', 'was', '--term', 'nothing'], root)
            json_status, json_out = self.run_main(['--json', '--term', 'the'], root)
            # A word a rule reserves may be owned by no entry (I9): the run names both and fails.
            (root / 'dict.json').write_text(json.dumps({'entries': [entry('hayah', 'be', [{'lang': 'heb', 'strongs': 'H1961'}], forms={'past': 'was'})], 'supply': rules}), encoding='utf-8')
            clash_status, clash_out = self.run_main(['--term', 'was'], root)
            # A glossary with no supply rules reads as before.
            (root / 'dict.json').write_text(json.dumps({'entries': [ha]}), encoding='utf-8')
            plain_status, plain_out = self.run_main(['--term', 'of'], root)
        lines = out.splitlines()
        self.assertEqual(status, 0)
        self.assertEqual(lines[0], "'OF': unowned in dict.json; reserved by supply rule construct (candidate), copula (decided): no entry may claim it")
        self.assertTrue(lines[1].startswith("'the': owned by ha as rendering") and lines[1].endswith('; borrowed by supply rule construct (candidate)'), lines[1])
        self.assertEqual(lines[2], "'was': unowned in dict.json; reserved by supply rule copula (decided): no entry may claim it")
        self.assertEqual(lines[3], "'nothing': unowned in dict.json")
        self.assertEqual((json_status, json.loads(json_out)['results'][0]['supply']), (0, [{'rule': 'construct', 'status': 'candidate', 'entry': 'ha'}]))
        self.assertEqual(clash_status, 1)
        self.assertIn("owned by hayah as form (past)", clash_out)
        self.assertIn('COLLISION: reserved by supply rule copula (decided)', clash_out)
        self.assertEqual((plain_status, plain_out.strip()), (0, "'of': unowned in dict.json"))

    def test_the_verse_view_finds_an_entry_held_by_homograph_letter(self):
        m = self.m
        lettered = entry('chesed', 'steadfast love', [{'lang': 'heb', 'strongs': 'H2617a'}])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for part in ['data/sources/oshb', 'asset']:
                (root / part).parent.mkdir(parents=True, exist_ok=True)
                (root / part).symlink_to(m.ROOT / part)
            (root / 'dict.json').write_text(json.dumps({'entries': [lettered]}), encoding='utf-8')
            tokens = m.show_verse('Gen.19.19', root)['tokens']
            other = m.show_verse('Lev.20.17', root)['tokens']
        self.assertEqual([t['entries'] for t in tokens if t['lemma'] == '2617 a'], [['chesed']])
        self.assertEqual([t['entries'] for t in other if t['lemma'] == '2617 b'], [[]])

    def test_suggested_counterparts_are_reported_without_becoming_owners(self):
        m = self.m
        logos = {'lang': 'grk', 'lemma': 'λόγος', 'strongs': None}
        davar = entry('davar', 'word', [{'lang': 'heb', 'strongs': 'H1697'}],
                      suggestions=[{'lang': 'grk', 'lemma': 'ῥῆμα', 'strongs': None}, logos])
        millah = entry('millah', None, [{'lang': 'arc', 'strongs': 'H4406'}],
                       suggestions=[logos, {'lang': 'heb', 'strongs': 'H4405', 'lemma': 'מלה'}])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'dict.json').write_text(json.dumps({'entries': [davar, millah]}), encoding='utf-8')
            identities, _, suggested_by = m.load_glossary(root)
        self.assertEqual(suggested_by, {'grk:ῥῆμα': ['davar'], 'grk:λόγος': ['davar', 'millah'], 'H4405': ['millah']})
        # An Aramaic lemma is identified by its number, like a Hebrew one; a suggested lemma is owned by no one.
        self.assertEqual((identities['H4406']['entry'], identities['H4406']['correspondence']), ('millah', 'suggested'))
        self.assertNotIn('grk:λόγος', identities)
        greek = m.survey_greek('λόγος', self.greek, None, identities, suggested_by)
        self.assertEqual((greek['glossary'], greek['suggestedBy']), (None, ['davar', 'millah']))
        self.assertIn('suggested as a counterpart, not claimed, by: davar, millah', '\n'.join(m.render(greek)))
        hebrew = m.survey_hebrew('H4405', self.rows, self.notes, identities, suggested_by)
        self.assertEqual(hebrew['suggestedBy'], ['millah'])
        self.assertEqual(m.survey_hebrew('H1697', self.rows, self.notes, identities, suggested_by)['suggestedBy'], [])


if __name__ == '__main__':
    unittest.main()
