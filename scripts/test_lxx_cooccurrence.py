import unittest

from lxx_cooccurrence import ranked, without_aggregates


class Ranked(unittest.TestCase):
    def test_counts_shared_verses_and_ranks_the_distinctive_word_first(self):
        hebrew = {'1': {'H1'}, '2': {'H1'}, '3': {'H2'}, '4': {'H2'}}
        greek = {'1': {'a', 'c'}, '2': {'a', 'b'}, '3': {'b', 'c'}, '4': {'c'}}
        n, rows = ranked('H1', hebrew, greek, list(hebrew))
        self.assertEqual(n, 2)
        # c and b are no commoner beside H1 than elsewhere, so only a is reported
        self.assertEqual([(word, shared) for _, word, shared in rows], [('a', 2)])

    def test_absent_word_is_a_result(self):
        self.assertEqual(ranked('H9', {'1': {'H1'}}, {'1': {'a'}}, ['1']), (0, []))

    def test_a_number_is_not_listed_beside_its_own_lettered_word(self):
        rows = [(3, 'H1a', 5), (2, 'H1', 5), (1, 'H2', 1)]
        self.assertEqual([w for _, w, _ in without_aggregates(rows, 'H9')], ['H1a', 'H2'])
        self.assertEqual([w for _, w, _ in without_aggregates(rows, 'H1')], ['H1a', 'H1', 'H2'])


if __name__ == '__main__':
    unittest.main()
