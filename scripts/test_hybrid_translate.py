import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path

import hybrid_translate as ht

ROOT = Path(__file__).resolve().parent.parent


def pronoun(id, rendering, obj, pgn, status='decided'):
    return {'id': id, 'status': status, 'rendering': rendering, 'forms': {'object': obj, 'possessive': 'x'},
            'lemmas': [{'lang': 'heb', 'suffix': pgn}]}


# Synthetic rules and entries, so that these tests do not move when the author changes dict.json.
RULES = {rule['id']: rule for rule in [
    {'id': 'construct', 'status': 'candidate', 'check': [{'state': ['construct']}],
     'words': [{'word': 'of'}, {'word': 'the', 'entry': 'ha'}, {'word': 'yon', 'entry': 'sham'},
               {'word': 'become', 'entry': 'hayah'}, {'word': 'happened', 'entry': 'hayah'}]},
    {'id': 'subject', 'status': 'candidate', 'agreement': 'pronoun', 'check': [{'pos': ['verb'], 'person': ['1', '2', '3']}],
     'words': [{'word': 'it', 'when': [{'pos': ['verb'], 'person': ['3'], 'number': ['singular']}]}]},
    {'id': 'copula', 'status': 'candidate', 'words': [{'word': 'is'}], 'check': None},
]}
ENTRIES = {entry['id']: entry for entry in [
    {'id': 'ha', 'status': 'decided', 'rendering': 'the', 'forms': {}, 'lemmas': [{'lang': 'heb', 'prefix': 'd'}]},
    {'id': 'sham', 'status': 'candidate', 'rendering': 'yon', 'forms': {}, 'lemmas': [{'lang': 'heb', 'strongs': 'H8033'}]},
    {'id': 'hayah', 'status': 'decided', 'rendering': 'be', 'forms': {}, 'lemmas': [{'lang': 'heb', 'strongs': 'H1961'}],
     'alternates': [{'rendering': 'become', 'status': 'candidate', 'forms': {}}, {'rendering': 'happen', 'status': 'decided', 'forms': {'past': 'happened'}}]},
    pronoun('ani', 'I', 'me', '1cs'), pronoun('hu', 'he', 'him', '3ms'), pronoun('hi', 'she', 'her', '3fs'),
    pronoun('hem', 'they', 'them', '3mp'), pronoun('hen', 'they (f)', 'them (f)', '3fp'), pronoun('attah', 'thou', 'thee', '2ms', 'candidate'),
]}
MORPHEMES = {id: {'default': word, 'features': ht.morph_features(morphology, morphology[1:].split('/')[-1])} for id, word, morphology in [
    ('1:0', 'face', 'HNcbpc'), ('2:0', 'fowl', 'HNcmsa'), ('3:0', 'call', 'HVqp3ms'), ('4:0', 'be', 'HVqq3cp'),
    ('5:0', 'give', 'HVqp1cs'), ('6:0', 'good', 'HAamsa'), ('7:0', 'say', 'HVqp2ms'),
]}


def supplied(text, rule=None, anchor=None, **more):
    return {'supplied': True, 'text': text, **({'rule': rule} if rule else {}), **({'anchor': anchor} if anchor else {}), **more}


def check(text, rule=None, anchor=None, **more):
    return ht.check_supplied(supplied(text, rule, anchor, **more), RULES, MORPHEMES, ENTRIES)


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
        # Replace "heavens" (shamayim) in Gen.1.1 with "sky", which dict.json does not hold
        for tok in bad['verses'][0]['tokens']:
            if tok.get('entry') == 'shamayim':
                tok['text'] = 'sky'
                break
        errors, _ = ht.verify_translation(bad, ROOT)
        self.assertTrue(any("not an allowed primary form of 'shamayim'" in e for e in errors), errors)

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

    @contextlib.contextmanager
    def glossary(self, change):
        """A root whose dict.json is the real one after `change`, so a test does not move with the author's decisions."""
        dictionary = json.loads((ROOT / 'dict.json').read_text(encoding='utf-8'))
        change({e['id']: e for e in dictionary['entries']}, dictionary)
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'data').symlink_to(ROOT / 'data')
            (Path(folder) / 'dict.json').write_text(json.dumps(dictionary), encoding='utf-8')
            yield Path(folder)

    @staticmethod
    def earth(status):
        """Give erets a stand-in alternate: the real glossary holds none."""
        def change(by_id, _):
            by_id['erets']['alternates'] = [{'rendering': 'earth', 'status': status, 'forms': {}, 'rationale': 'x', 'decision': None}]
        return change

    def with_earth(self, **change):
        draft = copy.deepcopy(self.gen1)
        next(t for t in draft['verses'][0]['tokens'] if t.get('entry') == 'erets').update(
            {'alternate': 'earth', 'text': 'earth', 'approved': 'land', 'why': 'the world as a whole', **change})
        return draft

    def test_a_candidate_alternate_names_the_approved_term_and_a_reason(self):
        with self.glossary(self.earth('candidate')) as root:
            self.assertEqual(ht.verify_translation(self.with_earth(), root)[0], [])
            for change, message in [({'approved': None}, 'needs `approved`'), ({'approved': 'world'}, 'needs `approved`'),
                                    ({'why': None}, 'needs `why`'), ({'why': 'two\nlines'}, 'needs `why`'),
                                    ({'text': 'world'}, 'not an allowed form of alternate'), ({'alternate': 'world'}, "not an alternate of 'erets'"),
                                    ({'alternate': None, 'text': 'land'}, 'only a token that selects an alternate')]:
                errors, _ = ht.verify_translation(self.with_earth(**change), root)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(message, errors[0])

    def test_deciding_an_alternate_moves_it_to_the_final_track_without_a_draft_edit(self):
        draft = self.with_earth()
        with self.glossary(self.earth('decided')) as root:
            errors, stats = ht.verify_translation(draft, root)
            self.assertEqual(errors, [])
            self.assertIn('the earth.', ht.render_markdown(draft, stats, 'x', 'final', root).split('**1:2**')[0])

    def test_the_tracks_differ_only_in_what_is_not_approved(self):
        by_id = {'a': {'status': 'decided', 'rendering': 'land', 'alternates': [{'rendering': 'earth', 'status': 'candidate'}]},
                 'b': {'status': 'candidate', 'rendering': 'grace'}, 'c': {'status': 'candidate', 'rendering': None}}
        rules = {'yes': {'status': 'decided'}, 'no': {'status': 'candidate'}}
        tokens = [{'supplied': True, 'text': 'The', 'rule': 'no', 'lead': '"'},
                  {'source': '1:0', 'entry': 'a', 'text': 'earth', 'alternate': 'earth', 'approved': 'land', 'why': 'x'},
                  {'supplied': True, 'text': 'is', 'rule': 'yes'}, {'source': '2:0', 'entry': 'b', 'text': 'grace'},
                  {'source': '3:0', 'entry': 'c', 'text': 'חן'}, {'source': '4:0', 'entry': None, 'text': 'נח', 'punct': '."'}]
        self.assertEqual([ht.token_standing(t, by_id, rules) for t in tokens],
                         ['candidate', 'candidate', 'approved', 'candidate', 'missing', 'missing'])
        originals = {'1:0': 'ארץ', '2:0': 'חסד', '3:0': 'חן', '4:0': 'נח'}
        final = lambda: ht.format_verse_tokens(ht.final_tokens(tokens, by_id, rules, originals))
        self.assertEqual(final(), '"land [is] חסד חן נח."')
        self.assertEqual(ht.format_verse_tokens(tokens, italic=lambda t: ht.token_standing(t, by_id, rules) == 'candidate'),
                         '"[*The*] *earth* [is] *grace* חן נח."')
        # Approval in the glossary is enough: the draft itself does not change.
        by_id['a']['alternates'][0]['status'] = by_id['b']['status'] = rules['no']['status'] = 'decided'
        self.assertEqual(final(), '"[The] earth [is] grace חן נח."')

    def test_a_word_without_english_stands_in_hebrew_in_a_draft(self):
        def without_tehom(_, dictionary):
            dictionary['entries'] = [e for e in dictionary['entries'] if e['id'] != 'tehom']
        with self.glossary(without_tehom) as root:
            draft = copy.deepcopy(self.gen1)
            gap = next(t for t in draft['verses'][1]['tokens'] if t.get('entry') == 'tehom')
            gap.update(entry=None)
            errors, _ = ht.verify_translation(draft, root)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn('the text must be the Hebrew', errors[0])
            verses, _ = ht.extract_chapter_morphemes('Gen', 1, root)
            gap['text'] = next(m['original'] for m in verses[1]['morphemes'] if m['id'] == gap['source'])
            errors, stats = ht.verify_translation(draft, root)
            self.assertEqual(errors, [])
            self.assertEqual(len(stats['missing']), 1)
            for track in ht.TRACKS:
                self.assertIn(gap['text'], ht.render_markdown(draft, stats, 'x', track, root).split('**1:3**')[0])
            gap['why'] = 'x'
            self.assertEqual(len(ht.verify_translation(draft, root)[0]), 1)

    def test_nothing_in_a_token_can_undo_the_marks(self):
        for change in ({'lead': '*', 'punct': '*'}, {'punct': '()'}, {'punct': '_'}, {'lead': '\\'}):
            self.assertIsNotNone(ht.token_shape_error({'text': 'was', **change}), change)
        self.assertIsNone(ht.token_shape_error({'text': 'was', 'lead': '(', 'punct': '),'}))
        draft = copy.deepcopy(self.gen1)
        draft['verses'][0]['tokens'][0]['text'] = 'In '
        self.assertIn('single spaces', ht.verify_translation(draft, ROOT)[0][0])

    def test_the_final_track_of_gen1_shows_no_candidate(self):
        errors, stats = ht.verify_translation(self.gen1, ROOT)
        self.assertEqual(errors, [])
        dictionary = json.loads((ROOT / 'dict.json').read_text(encoding='utf-8'))
        by_id = {e['id']: e for e in dictionary['entries']}
        rules = {r['id']: r for r in dictionary['supply']}
        verses, _ = ht.extract_chapter_morphemes('Gen', 1, ROOT)
        for verse, source in zip(self.gen1['verses'], verses):
            shown = ht.final_tokens(verse['tokens'], by_id, rules, {m['id']: m['original'] for m in source['morphemes']})
            self.assertTrue(all(ht.token_standing(t, by_id, rules) == 'approved' for t in shown), verse['ref'])
            self.assertEqual(sum(not t.get('supplied') for t in shown), len(source['morphemes']))

    def test_rejects_supplied_token_claiming_source(self):
        bad = copy.deepcopy(self.gen1)
        bad['verses'][0]['tokens'].append({'supplied': True, 'source': '1:0', 'text': 'the'})
        errors, _ = ht.verify_translation(bad, ROOT)
        self.assertTrue(any('supplied token cannot reference a source morpheme' in e for e in errors), errors)

    def test_cli_check_passes(self):
        self.assertEqual(ht.main(['--check'], root=ROOT), 0)

    def test_decodes_the_oshb_tags_a_supply_rule_may_name(self):
        def decoded(morphology, segment):
            f = ht.morph_features(morphology, segment)
            return f['pos'], f['stem'], f['conjugation'], f['person'], f['gender'], f['number'], f['state'], f['article']
        self.assertEqual(decoded('HC/Vqw3ms', 'Vqw3ms'), ('verb', 'qal', 'sequential imperfect', '3', 'm', 'singular', None, False))
        self.assertEqual(decoded('HVNj3mp', 'VNj3mp'), ('verb', 'niphal', 'jussive', '3', 'm', 'plural', None, False))
        # A participle declines like a noun; the article belongs to the whole word.
        self.assertEqual(decoded('HTd/Vqrfsa', 'Vqrfsa'), ('verb', 'qal', 'participle active', None, 'f', 'singular', 'absolute', True))
        self.assertEqual(decoded('HVqc', 'Vqc'), ('verb', 'qal', 'infinitive construct', None, None, None, None, False))
        self.assertEqual(decoded('HR/Ncbpc', 'Ncbpc'), ('noun', None, None, None, 'b', 'plural', 'construct', False))
        # The article heard only in a preposition's vowel counts.
        self.assertEqual(decoded('HRd/Ncmsa', 'Ncmsa'), ('noun', None, None, None, 'm', 'singular', 'absolute', True))
        self.assertEqual(decoded('HAcmdc', 'Acmdc'), ('adjective', None, None, None, 'm', 'dual', 'construct', False))
        self.assertEqual(decoded('HNcmsc/Sp3ms', 'Sp3ms'), ('suffix', None, None, '3', 'm', 'singular', None, False))
        self.assertEqual(decoded('HNp', 'Np'), ('noun', None, None, None, None, None, None, False))
        # A stem the rules cannot name, and every Aramaic stem, matches no stem condition.
        self.assertEqual(decoded('HVoi3ms', 'Voi3ms')[:3], ('verb', None, 'imperfect'))
        self.assertEqual(decoded('AVqp3ms', 'Vqp3ms')[:3], ('verb', None, 'perfect'))
        self.assertTrue(ht.condition_holds({'pos': ['noun', 'adjective'], 'state': ['construct'], 'article': False}, ht.morph_features('HR/Ncbpc', 'Ncbpc')))
        self.assertFalse(ht.condition_holds({'pos': ['noun'], 'article': False}, ht.morph_features('HRd/Ncmsa', 'Ncmsa')))
        self.assertFalse(ht.condition_holds({'stem': ['qal']}, ht.morph_features('AVqp3ms', 'Vqp3ms')))

    def test_a_chain_has_the_article_its_last_word_writes(self):
        for expected, *chain in [
            (True, 'HR/Ncbpc', 'HTd/Ncmpa'),                # face of the waters
            (True, 'HNcbpc', 'HNcmsc', 'HTd/Ncmpa'),        # face of expanse of the heavens
            (True, 'HR/Ncfsc', 'HTd/Ncmsa', 'HC/To'),
            (False, 'HNcbpc', 'HNcbsa', 'HTd/Ncmsa'),       # the chain closes before the article
            (False, 'HR/Ncmsc', 'HNcmpa'), (False, 'HNcmsc', 'HNp', 'HTd/Ncmsa'),
            (True, 'HNcfsc', 'HTd/Np'),                     # cave of the Machpelah (Gen.23.9)
            (False, 'HNcmsc/Sp3ms', 'HTd/Ncmsa'),           # a suffix closes it
            (False, 'HNcmsc', 'HRd/Ncmsa'), (False, 'HNcmsa', 'HTd/Ncmsa'), (False, 'HNcbpc'),
        ]:
            self.assertEqual(ht.chain_ends_with_article(chain, 0), expected, chain)
        self.assertTrue(ht.condition_holds({'chainArticle': True}, {'chainArticle': True}))
        self.assertFalse(ht.condition_holds({'chainArticle': True}, ht.morph_features('HNcbpc', 'Ncbpc')))

    def test_no_exception_admits_the_article_where_the_chain_writes_none(self):
        rules = {'r': {'id': 'r', 'status': 'decided', 'check': [{'state': ['construct']}],
                       'words': [{'word': 'the', 'entry': 'ha', 'when': [{'chainArticle': True}]}]}}
        for ends, reason, message in [(True, None, None), (True, 'x', 'stale exception'), (False, None, 'no exception is allowed'),
                                      (False, 'definite in sense', 'no exception is allowed')]:
            features = {**ht.morph_features('HNcbpc', 'Ncbpc'), 'chainArticle': ends}
            token = supplied('the', 'r', '1:0', **({'exception': reason} if reason else {}))
            error = ht.check_supplied(token, rules, {'1:0': {'default': 'face', 'features': features}}, ENTRIES)[0]
            self.assertTrue(error is None if message is None else message in error, error)

    def test_the_marks_around_a_word_are_punctuation_and_nothing_else(self):
        # `lead` and `punct` are printed as they stand. A word there would have no source and no mark (P1).
        def errors_after(index, **fields):
            bad = copy.deepcopy(self.gen1)
            bad['verses'][1]['tokens'][index].update(fields)  # Gen.1.2
            return ht.verify_translation(bad, ROOT)[0]
        sourced = next(i for i, tok in enumerate(self.gen1['verses'][1]['tokens']) if not tok.get('supplied'))
        added = next(i for i, tok in enumerate(self.gen1['verses'][1]['tokens']) if tok.get('supplied'))
        for index in (sourced, added):
            for fields in [{'punct': ' and destroyed'}, {'lead': 'Surely '}, {'punct': ' '}, {'lead': None}, {'punct': 7},
                           {'lead': '['}, {'punct': ']'}, {'punct': '.\n'}, {'lead': '1'}, {'punct': '+'}]:
                errors = errors_after(index, **fields)
                self.assertEqual(len(errors), 1, (index, fields, errors))
                self.assertIn('must be punctuation marks only', errors[0], (index, fields))
            for fields in [{'punct': ''}, {'lead': '“', 'punct': '”'}, {'punct': '—'}, {'lead': '('}, {'punct': ',"'}]:
                self.assertEqual(errors_after(index, **fields), [], (index, fields))

    def test_rejects_a_token_shape_the_renderers_would_misread(self):
        def errors_after(index, **fields):
            bad = copy.deepcopy(self.gen1)
            bad['verses'][1]['tokens'][index].update(fields)  # Gen.1.2
            return ht.verify_translation(bad, ROOT)[0]
        sourced = next(i for i, tok in enumerate(self.gen1['verses'][1]['tokens']) if not tok.get('supplied'))
        added = next(i for i, tok in enumerate(self.gen1['verses'][1]['tokens']) if tok.get('supplied'))
        # A misspelt key is refused, not ignored.
        self.assertTrue(any('unknown token key(s): execption, punc' in e for e in errors_after(added, punc=',', execption='why')))
        self.assertTrue(any('unknown token key(s): note' in e for e in errors_after(sourced, note='x')))
        # `supplied` chooses which pass checks the token, so it is true or false and nothing else.
        self.assertTrue(any('supplied must be true or false' in e for e in errors_after(added, supplied='yes')))
        self.assertTrue(any('supplied must be true or false' in e for e in errors_after(sourced, supplied=None)))
        self.assertEqual(errors_after(sourced, supplied=False), [])
        # An alternate is an entry's term: a supplied word has none to select.
        self.assertTrue(any('supplied token cannot select an alternate' in e for e in errors_after(added, alternate='bogus')))

    def test_an_exception_reason_is_one_line_and_cannot_break_the_generated_table(self):
        bad = copy.deepcopy(self.gen1)
        excepted = next(tok for verse in bad['verses'] for tok in verse['tokens'] if tok.get('exception'))
        excepted['exception'] = 'OSHB tags it absolute | the form serves both states'
        errors, stats = ht.verify_translation(bad, ROOT)
        self.assertEqual(errors, [])
        row = next(line for line in ht.render_markdown(bad, stats, 'x.json').splitlines() if 'the form serves both states' in line)
        self.assertIn('absolute \\| the form', row)
        self.assertEqual(row.replace('\\|', '').count('|'), 6)
        excepted['exception'] = 'first line\nsecond line'
        self.assertTrue(any('in one line' in e for e in ht.verify_translation(bad, ROOT)[0]))

    def test_a_supplied_word_needs_a_rule_that_licenses_it_at_its_anchor(self):
        self.assertEqual(check('of', 'construct', '1:0'), (None, 'of', None))
        self.assertEqual(check('The', 'construct', '1:0'), (None, 'the', None))
        self.assertIn('names no supply rule', check('of')[0])
        self.assertIn('names no supply rule of dict.json', check('of', 'genitive', '1:0')[0])
        self.assertIn('not a rendered source morpheme', check('of', 'construct', '9:9')[0])
        self.assertIn('not a rendered source morpheme', check('of', 'construct')[0])
        self.assertIn('not a rendered source morpheme', check('of', 'construct', ['1:0'])[0])
        self.assertIn('names no supply rule', check('of', ['construct'], '1:0')[0])
        self.assertIn("does not license 'from'", check('from', 'construct', '1:0')[0])
        # A borrowed word is an entry's term in English text, so the entry must be decided.
        self.assertIn("borrowed from entry 'sham', which is not decided", check('yon', 'construct', '1:0')[0])
        # A term of an alternate is decided with that alternate, not with its entry.
        self.assertIn("'become' is not a decided term of entry 'hayah'", check('become', 'construct', '1:0')[0])
        self.assertEqual(check('happened', 'construct', '1:0'), (None, 'happened', None))
        # A rule with no check licenses its words at any anchor.
        self.assertEqual(check('is', 'copula', '6:0'), (None, 'is', None))

    def test_a_failed_check_is_an_error_unless_the_token_says_why_and_a_stale_exception_is_an_error(self):
        self.assertIn('the check does not hold', check('of', 'construct', '2:0')[0])
        self.assertIn('noun, absolute', check('of', 'construct', '2:0')[0])
        self.assertEqual(check('of', 'construct', '2:0', exception='one form for both states'), (None, 'of', 'one form for both states'))
        self.assertIn('exception must say why', check('of', 'construct', '2:0', exception=' ')[0])
        self.assertIn('in one line', check('of', 'construct', '2:0', exception='one form\nfor both states')[0])
        self.assertIn('stale exception', check('of', 'construct', '1:0', exception='no longer needed')[0])
        self.assertIn('no check to except', check('is', 'copula', '6:0', exception='nothing to except')[0])
        # A word's own condition is checked as well as the rule's.
        self.assertEqual(check('it', 'subject', '3:0'), (None, 'it', None))
        self.assertIn('the check does not hold', check('it', 'subject', '4:0')[0])
        self.assertIn('the check does not hold', check('it', 'subject', '6:0')[0])

    def test_a_supplied_subject_is_the_pronoun_that_agrees_with_the_verb(self):
        self.assertEqual(check('he', 'subject', '3:0'), (None, 'he', None))
        self.assertEqual(check('him', 'subject', '3:0'), (None, 'him', None))  # after a supplied let
        self.assertEqual(check('i', 'subject', '5:0'), (None, 'I', None))
        # Common gender agrees with the masculine and the feminine pronoun.
        self.assertEqual(check('them', 'subject', '4:0'), (None, 'them', None))
        self.assertEqual(check('they (f)', 'subject', '4:0'), (None, 'they (f)', None))
        for wrong, anchor in [('she', '3:0'), ('his', '3:0'), ('they', '3:0'), ('he', '4:0'), ('he', '5:0')]:
            self.assertIn('does not license', check(wrong, 'subject', anchor)[0], (wrong, anchor))
        # A pronoun entry that is not decided lends nothing; neither does an anchor that is no finite verb.
        self.assertIn('does not license', check('thou', 'subject', '7:0')[0])
        self.assertIn('no pronoun agrees', check('he', 'subject', '6:0')[0])

    def test_gen1_supplied_words_all_pass_the_second_pass(self):
        errors, stats = ht.verify_translation(self.gen1, ROOT)
        self.assertEqual(errors, [])
        rules = {rule['id'] for rule in json.loads((ROOT / 'dict.json').read_text(encoding='utf-8'))['supply']}
        self.assertTrue(stats['supplyRules'] and set(stats['supplyRules']) <= rules)
        self.assertEqual(sum(sum(used['words'].values()) for used in stats['supplyRules'].values()), stats['suppliedTokens'])
        recorded = [tok for verse in self.gen1['verses'] for tok in verse['tokens'] if tok.get('exception')]
        self.assertEqual(len(stats['supplyExceptions']), len(recorded))

    def test_verification_rejects_supplied_words_outside_the_rules(self):
        def errors_after(mutate):
            bad = copy.deepcopy(self.gen1)
            mutate(bad['verses'][1]['tokens'])  # Gen.1.2
            return ht.verify_translation(bad, ROOT)[0]
        first = next(tok for tok in self.gen1['verses'][1]['tokens'] if tok.get('supplied'))
        self.assertTrue(any('names no supply rule' in e for e in errors_after(lambda t: t.append({'supplied': True, 'text': 'verily'}))))
        self.assertTrue(any('does not license' in e for e in errors_after(lambda t: t.append({**first, 'text': 'verily'}))))
        self.assertTrue(any('already supplies this word' in e for e in errors_after(lambda t: t.append(dict(first)))))
        self.assertTrue(any('only a supplied token names a rule' in e for e in errors_after(lambda t: t[0].update(rule=first['rule']))))

    def test_neighbouring_supplied_words_share_one_bracket_pair(self):
        tokens = [supplied('Let', lead='"'), supplied('an'), {'text': 'expanse', 'punct': ','}, {'text': 'great'},
                  supplied('ones', punct=':'), supplied('the'), {'text': 'luminary', 'punct': '."'}]
        self.assertEqual(ht.format_verse_tokens(tokens), '"[Let an] expanse, great [ones]: [the] luminary."')
        self.assertEqual(ht.format_verse_tokens(tokens, brackets=False), '"Let an expanse, great ones: the luminary."')
        # The first layer alone: supplied words go, and their punctuation moves to the sourced neighbour.
        self.assertEqual(ht.format_verse_tokens(ht.sourced_tokens(tokens)), '"expanse, great: luminary."')
        self.assertEqual(tokens[2], {'text': 'expanse', 'punct': ','})

    def test_the_packet_carries_the_supply_rules_and_each_morpheme_s_grammar(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ht.main(['--packet', 'Gen', '1'], root=ROOT), 0)
        packet = json.loads(out.getvalue())
        self.assertEqual([rule['id'] for rule in packet['supplyRules']],
                         [rule['id'] for rule in json.loads((ROOT / 'dict.json').read_text(encoding='utf-8'))['supply']])
        first = packet['verses'][0]['morphemes'][1]
        self.assertEqual((first['segment'], first['features']['pos'], first['features']['state']), ('Ncfsa', 'noun', 'absolute'))


if __name__ == '__main__':
    unittest.main()
