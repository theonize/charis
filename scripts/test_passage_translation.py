"""Regression tests for the mechanical passage translation (stdlib only)."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('passage_translation', Path(__file__).with_name('passage_translation.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def entry(id, rendering, strongs, forms=None, status='decided', alternates=None):
    return {'id': id, 'rendering': rendering, 'status': status, 'forms': forms or {}, 'alternates': alternates or [],
            'lemmas': [{'lang': 'heb', 'strongs': strongs}]}


class TranslationTests(unittest.TestCase):
    def test_each_morpheme_is_english_or_original_and_nothing_is_supplied(self):
        index = m.glossary_index({'entries': [entry('shamayim', 'heavens', 'H8064'), entry('mayim', 'water', 'H4325', {'plural': 'waters'})]})
        row = {'lemmaRaw': 'd/8064', 'morphology': 'HTd/Ncmpa', 'surface': 'הַ/שָּׁמַ֖יִם'}
        self.assertEqual([p['text'] for p in m.render_token(row, index)], ['הַ', 'heavens'])
        plural = {'lemmaRaw': 'd/4325', 'morphology': 'HTd/Ncmpa', 'surface': 'הַ/מָּֽיִם'}
        self.assertEqual([p['text'] for p in m.render_token(plural, index)], ['הַ', 'waters'])
        # No entry: the word stays in Hebrew, without cantillation. A suffix with no lemma stays in Hebrew.
        self.assertEqual([p['text'] for p in m.render_token({'lemmaRaw': '853', 'morphology': 'HTo', 'surface': 'אֵ֥ת'}, index)], ['אֵת'])
        suffix = {'lemmaRaw': '5869 a', 'morphology': 'HNcbdc/Sp3ms', 'surface': 'עֵינֵי/ו'}
        self.assertEqual([(p['text'], p['english']) for p in m.render_token(suffix, index)], [('עֵינֵי', False), ('ו', False)])

    def test_homograph_letters_and_unresolved_entries(self):
        index = m.glossary_index({'entries': [entry('bara', 'bara', 'H1254'), entry('chesed-b', 'reproach', 'H2617b'), entry('charis', None, 'H9999')]})
        self.assertEqual(m.render_morpheme('1254 a', 'Vqp3ms', '', index)[0], 'bara')
        self.assertEqual(m.render_morpheme('2617 b', 'Ncmsa', '', index)[0], 'reproach')
        self.assertIsNone(m.render_morpheme('2617 a', 'Ncmsa', '', index)[0])
        self.assertIsNone(m.render_morpheme('9999', 'Ncmsa', '', index)[0])

    def test_prefixes_render_and_markers_without_english_produce_nothing(self):
        prefixes = [dict(entry('and', 'and', None), mode='translation'), dict(entry('the', 'the', None), mode='translation'),
                    dict(entry('in', 'in', None), mode='translation'), dict(entry('et', None, 'H853'), mode='unrendered')]
        for e, marker in zip(prefixes, ['c', 'd', 'b', None]):
            if marker:
                e['lemmas'][0]['prefix'] = marker
        index = m.glossary_index({'entries': prefixes + [entry('reshith', 'reshith', 'H7225')]})
        texts = lambda row: [p['text'] for p in m.render_token(row, index) if p['text']]
        self.assertEqual(texts({'lemmaRaw': 'b/7225', 'morphology': 'HR/Ncfsa', 'surface': 'בְּ/רֵאשִׁית'}), ['in', 'reshith'])
        self.assertEqual(texts({'lemmaRaw': 'c/853', 'morphology': 'HC/To', 'surface': 'וְ/אֵת'}), ['and'])
        # The article heard in the preposition's vowel is rendered (OSHB morphology Rd).
        self.assertEqual(texts({'lemmaRaw': 'b/7225', 'morphology': 'HRd/Ncfsa', 'surface': 'בָּ/רֵאשִׁית'}), ['in', 'the', 'reshith'])

    def test_a_pronoun_suffix_takes_its_case_from_its_host(self):
        he = dict(entry('hu', 'he', None, {'object': 'him', 'possessive': 'his'}), mode='translation')
        he['lemmas'][0]['suffix'] = '3ms'
        index = m.glossary_index({'entries': [he]})
        on_noun = {'lemmaRaw': '4327', 'morphology': 'HNcmsc/Sp3ms', 'surface': 'מִינ/וֹ'}
        on_verb = {'lemmaRaw': '1254 a', 'morphology': 'HVqp3ms/Sp3ms', 'surface': 'בָּרָא/וֹ'}
        self.assertEqual([p['text'] for p in m.render_token(on_noun, index)][-1], 'his')
        self.assertEqual([p['text'] for p in m.render_token(on_verb, index)][-1], 'him')
        # A directional ה is not a pronoun and stays in Hebrew.
        self.assertEqual([p['english'] for p in m.render_token({'lemmaRaw': '776', 'morphology': 'HNcbsa/Sd', 'surface': 'אַרְצ/ָה'}, index)], [False, False])

    def test_genesis_1_draft_is_generated_and_current(self):
        artifacts = m.build()
        text = artifacts['docs/translation/GENESIS-1.md']
        self.assertIn('**Not Charis text.**', text)
        self.assertIn('reshith bara elohim', text.split('**1:1**')[1].split('\n')[0])
        self.assertIn('**1:31**', text)
        self.assertNotIn('  ', ''.join(l for l in text.splitlines() if l.startswith('**1:')))
        self.assertEqual(m.main(['--check']), 0)


if __name__ == '__main__':
    unittest.main()
