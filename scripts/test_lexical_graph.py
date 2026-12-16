import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import lexical_graph as lg

# H1 is spirit or wind; H2 is always land, and sometimes stands beside H1.
PAIRS = ([(['H1'], ['spirit'])] * 6 + [(['H1'], ['wind'])] * 6 + [(['H2'], ['land'])] * 6 + [(['H1', 'H2'], ['land', 'spirit'])] * 2) * 4
ENTRY = dict(mode='translation', status='decided', forms={}, correspondence=dict(status='unresolved'))


def entry(name, rendering, lemmas, **more):
    return dict(ENTRY, id=name, rendering=rendering, lemmas=lemmas, **more)


def hebrew(number):
    return dict(lang='heb', lemma='x', strongs=number)


class Graph(unittest.TestCase):
    def estimates(self):
        return lg.align(PAIRS), lg.align(lg.backward(PAIRS))

    def database(self, *entries):
        connection = sqlite3.connect(':memory:')
        self.addCleanup(connection.close)
        lg.write_evidence(connection, {'ylt-ot': PAIRS}, {'H1': 'heb', 'H2': 'heb'}, {'ylt-ot': self.estimates()})
        lg.write_glossary(connection, dict(entries=list(entries)))
        return connection

    def test_alignment_tells_a_counterpart_from_a_word_that_only_stands_nearby(self):
        found = {(a, b): verses for a, b, verses, *_ in lg.links(PAIRS, *self.estimates())}
        self.assertEqual(set(found), {('H1', 'spirit'), ('H1', 'wind'), ('H2', 'land')})
        self.assertGreater(found['H1', 'spirit'], found['H1', 'wind'])

    def test_alignment_is_reproducible(self):
        self.assertEqual(lg.align(PAIRS), lg.align(PAIRS))

    def test_inflections_fold_only_into_a_word_the_text_has(self):
        vocabulary = {'love', 'wing', 'know', 'city', 'even', 'thing'}
        for word, base in {'loveth': 'love', 'loved': 'love', 'wings': 'wing', 'known': 'know', 'cities': 'city',
                           'evening': 'evening', 'thing': 'thing', 'earth': 'earth', 'righteousness': 'righteousness'}.items():
            self.assertEqual(lg.base_form(word, vocabulary), base)
        self.assertEqual(lg.base_form('went', {'went'}), 'went')

    def test_a_split_lists_each_word_and_an_unsplit_lemma_is_left_out(self):
        rows = lg.splits(self.database(entry('ruach', 'spirit', [hebrew('H1')]), entry('erets', 'land', [hebrew('H2')])))
        self.assertEqual([(row[0], [word for word, _, _ in row[3]]) for row in rows], [('H1', ['spirit', 'wind'])])

    def test_every_charis_term_traces_to_one_entry(self):
        with self.assertRaisesRegex(ValueError, "P1: the English term 'wind' is owned by both a and b"):
            self.database(entry('a', 'Wind', [hebrew('H1')]), entry('b', 'breeze', [hebrew('H2')], alternates=[dict(rendering='wind', status='candidate', forms={})]))

    def test_the_glossary_layer_is_replaced_and_the_evidence_kept(self):
        connection = self.database(entry('ruach', 'ruach', [hebrew('H1')]))
        before = connection.execute('SELECT count(*) FROM link').fetchone()
        connection.commit()
        with self.assertRaises(ValueError), connection:
            connection.execute('BEGIN IMMEDIATE')
            lg.write_glossary(connection, dict(entries=[entry('a', 'x', [hebrew('H1')]), entry('b', 'x', [hebrew('H2')])]))
        self.assertEqual(connection.execute('SELECT term FROM trace').fetchall(), [('ruach',)], 'a failed copy changes nothing')
        lg.write_glossary(connection, dict(entries=[entry('ruach', 'spirit', [hebrew('H1')])]))
        self.assertEqual(connection.execute('SELECT term, lemma FROM trace').fetchall(), [('spirit', 'H1')])
        self.assertEqual(connection.execute('SELECT count(*) FROM link').fetchone(), before)

    def test_a_number_without_a_letter_covers_its_lettered_words(self):
        connection = self.database(entry('a', 'x', [hebrew('H1')]), entry('b', 'y', [hebrew('H2c')]))
        self.assertEqual(lg.entry_of(connection, 'H1b')[0], 'a')
        self.assertIsNone(lg.entry_of(connection, 'H2'))
        self.assertIsNone(lg.entry_of(connection, 'H10'))

    def test_the_real_glossary_loads_and_queries_cannot_write(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / 'graph.sqlite'
            with closing(sqlite3.connect(database)) as connection, connection:
                lg.write_evidence(connection, {'ylt-ot': PAIRS}, {'H1': 'heb', 'H2': 'heb'}, {'ylt-ot': self.estimates()})

            def run(*arguments):
                out = io.StringIO()
                with mock.patch.object(lg, 'current', return_value=True), redirect_stdout(out), redirect_stderr(out):
                    return lg.main(list(arguments), database=database), out.getvalue()
            entries = json.loads((lg.ROOT / 'dict.json').read_text(encoding='utf-8'))['entries']
            self.assertEqual(run('--sql', 'SELECT count(*) FROM entry'), (0, f'{len(entries)}\n'))
            self.assertEqual(run('--sql', 'DELETE FROM entry')[0], 1)
            self.assertEqual(run('H999')[0], 1)
            self.assertEqual(run('--sql', 'SELECT count(*) FROM entry')[1], f'{len(entries)}\n')


if __name__ == '__main__':
    unittest.main()
