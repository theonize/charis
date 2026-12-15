"""Same-verse co-occurrence of the glossary's Hebrew-Greek pairs in OSHB and the LXX.

  python3 scripts/lxx_cooccurrence.py            every entry holding a Hebrew and a Greek lemma
  python3 scripts/lxx_cooccurrence.py berit tov  named entries (a Hebrew-only entry shows rivals only)

The vendored LXX is not aligned to the Hebrew. This counts, over verses with the same
reference in both, how often a Greek lexeme stands where a Hebrew lemma stands, and the
reverse. A Hebrew number entered without a letter covers all its lettered words. It ranks rivals by log-likelihood. It never shows which word renders which, and
establishes neither meaning nor equivalence. Method and limits: docs/research/LXX-RECHECK.md
"""
import json
import math
import sys
import unicodedata
from collections import Counter, defaultdict

from lemma_survey import ROOT, lexical_identities, lexical_numbers, load_hebrew, nfc

# Books whose LXX numbering or text order departs widely from the Hebrew, or that have two texts.
SKIPPED = {'Ps', 'Jer', 'Prov', 'Job', 'Esth', 'DanTh', 'DanOG', '2Esdr', 'JudgB', 'JoshA'}
RENAMED = {'JudgA': 'Judg', 'JoshB': 'Josh'}
# MorphGNT headword -> LXX headword, where the two sources file the same word differently.
HEADWORDS = {'λυτρόομαι': 'λυτρόω', 'ἐκλέγομαι': 'ἐκλέγω', 'σῴζω': 'σώζω', 'Χριστός': 'χριστός', 'οὕτω(ς)': 'οὕτως'}


def lxx_verses(root=ROOT):
    folder = root / 'data/sources/lxx'
    starts = [line.split('\t') for line in (folder / '001_verse_c_modified_KEEP.csv').read_text(encoding='utf-8').splitlines() if line]
    starts = [(int(n), ref) for ref, n in starts]
    verses, at = defaultdict(set), 0
    for line in (folder / 'OSSP_lexemes.csv').read_text(encoding='utf-8').splitlines():
        if not line:
            continue
        cells = line.split('\t')
        while at + 1 < len(starts) and starts[at + 1][0] <= int(cells[0]):
            at += 1
        book, _, place = starts[at][1].partition('.')
        if book in SKIPPED or (book == 'Exod' and 36 <= int(place.split('.')[0]) <= 39):
            continue
        verses[f'{RENAMED.get(book, book)}.{place}'].add(nfc(cells[-1]))
    return verses


def hebrew_verses():
    rows = load_hebrew()
    rows = rows[0] if isinstance(rows, tuple) else rows
    verses = defaultdict(set)
    for row in rows:
        for identity in (*lexical_identities(row['lemmaRaw']), *lexical_numbers(row['lemmaRaw'])):
            if identity:
                verses[row['ref']].add('H' + str(identity).lstrip('H'))
    return verses


def without_aggregates(rows, keep):
    """Drop a whole number (H1254) when one of its lettered words (H1254a) is listed: it is not a second rival."""
    whole = {w[:-1] for _, w, _ in rows if w[-1].isalpha()} - {keep}
    return [row for row in rows if row[1] not in whole]


def ranked(key, source, target, refs):
    """Target words over-represented in the verses holding `key`, strongest first."""
    held = [r for r in refs if key in source[r]]
    n, total = len(held), len(refs)
    out = []
    everywhere = Counter(w for r in refs for w in target[r])
    for word, a in Counter(w for r in held for w in target[r]).items():
        c = everywhere[word]
        if a * total <= n * c:
            continue
        score = 0
        for seen, row, col in ((a, n, c), (n - a, n, total - c), (c - a, total - n, c), (total - n - c + a, total - n, total - c)):
            if seen:
                score += seen * math.log(seen * total / (row * col))
        out.append((score, word, a))
    return n, sorted(out, reverse=True)


def main(names):
    greek, hebrew = lxx_verses(), hebrew_verses()
    refs = [r for r in hebrew if r in greek]
    entries = json.loads((ROOT / 'dict.json').read_text(encoding='utf-8'))['entries']
    unknown = set(names) - {e['id'] for e in entries if any(l['lang'] == 'heb' for l in e['lemmas'])}
    if unknown:
        sys.exit(f'no such entry, or no Hebrew lemma in it: {", ".join(sorted(unknown))}')
    print(f'{len(refs)} verses share a reference')
    for entry in entries:
        lemmas = {l['lang']: l for l in entry['lemmas']}
        if 'heb' not in lemmas or (entry['id'] not in names if names else 'grk' not in lemmas):
            continue
        number = lemmas['heb']['strongs']
        n, rivals = ranked(number, hebrew, greek, refs)
        show = lambda rows, count: ', '.join(f'{w} {a}' for _, w, a in rows[:count])
        print(f"{entry['id']}  {number} in {n} verses, with: {show(rivals, 5)}")
        if 'grk' in lemmas:
            word = nfc(lemmas['grk']['lemma'])
            word = nfc(HEADWORDS.get(word, word))
            m, back = ranked(word, greek, hebrew, refs)
            back = without_aggregates(back, number)
            together = sum(1 for r in refs if number in hebrew[r] and word in greek[r])
            print(f'    {word} in {m} verses, {together} shared, with: {show(back, 5)}')


if __name__ == '__main__':
    main(sys.argv[1:])
