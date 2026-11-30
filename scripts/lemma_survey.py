"""Source survey of lemma identities: where a lemma occurs and how the sources tag it.

  npm run survey -- H2617 κύριος        survey Hebrew/Aramaic IDs and Greek lemmas
  npm run survey -- --verse Gen.2.4      show the source tokens of one native verse
  npm run survey -- --xref Ps.16.10      verses of the other testament cross-referenced to a verse
  npm run survey -- --term kingdom       which glossary entry owns an English term
  add --json for machine-readable output

Hebrew and Aramaic identities are OSHB numeric lemma IDs written H<number>; Greek identities
are MorphGNT lemma strings. Counts are main-text word tokens at native references. Note
readings (qere and other alternatives) are listed separately and never added in. Counts show
distribution only: they do not establish meaning, equivalence or approval.
"""
import argparse
import importlib.util
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Charis book codes for MorphGNT files 61-87, in the order of tool/sources.ts.
MORPHGNT_BOOKS = ['MATT', 'MARK', 'LUKE', 'JOHN', 'ACTS', 'ROM', '1COR', '2COR', 'GAL', 'EPH', 'PHP', 'COL',
                  'THES/1', 'THES/2', 'TIM/1', 'TIM/2', 'TTUS', 'PHLM', 'HEB', 'JAM', 'PETE/1', 'PETE/2',
                  'JOHN/1', 'JOHN/2', 'JOHN/3', 'JUDE', 'RVEL']

# OSIS names of the same 27 books, as asset/xref.csv writes them.
OSIS_NT = ['Matt', 'Mark', 'Luke', 'John', 'Acts', 'Rom', '1Cor', '2Cor', 'Gal', 'Eph', 'Phil', 'Col',
           '1Thess', '2Thess', '1Tim', '2Tim', 'Titus', 'Phlm', 'Heb', 'Jas', '1Pet', '2Pet',
           '1John', '2John', '3John', 'Jude', 'Rev']

# One lexical component of an OSHB lemma attribute: a number, an optional homograph letter, and an
# optional "+" marking the first word of a multi-word name (e.g. "1008+").
COMPONENT = re.compile(r'(\d+)(?: ([a-z]))?(\+)?')
VERSE = re.compile(r'<verse osisID="([^"]+)">(.*?)</verse>', re.S)
NOTE = re.compile(r'<note\b[^>]*>(.*?)</note>', re.S)
W_LEMMA = re.compile(r'<w\b[^>]*\blemma="([^"]+)"')

POLICY = ('Main-text word tokens at native references. Note readings are listed separately and are not '
          'counted. Counts show distribution only, not meaning, equivalence or approval.')
XREF_CAVEAT = ('Cross-references are leads from asset/xref.csv, which uses English versification. They are not '
               'quotations: open both verses with --verse before citing either.')
LXX_CAVEAT = ('Occurrence of the identical lexeme only: not an alignment, so it does not show which Hebrew '
              'word a Greek word renders. Headword conventions differ from MorphGNT, so zero is not proof '
              'of absence.')


def _passage_research():
    spec = importlib.util.spec_from_file_location('passage_research', Path(__file__).with_name('passage_research.py'))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def nfc(text):
    return unicodedata.normalize('NFC', text)


def fold(text):
    """Accent- and case-insensitive key, used only to suggest spellings."""
    return ''.join(c for c in unicodedata.normalize('NFD', text) if not unicodedata.combining(c)).casefold()


def term_key(word):
    """Same key as termKey in tool/glossary.ts: an English term is its spelling, case-insensitively."""
    return re.sub(r'\s+', ' ', nfc(word).strip()).lower()


def lexical_numbers(lemma_raw):
    """Numeric identities in a raw OSHB lemma attribute: 'c/b/4438' -> ['4438'], '1008+' -> ['1008']."""
    numbers = []
    for component in lemma_raw.split('/'):
        match = COMPONENT.fullmatch(component)
        if match:
            numbers.append(match.group(1))
    return numbers


def note_readings(xml):
    """(native ref, raw lemma attribute) of every word inside a note: qere and other alternative readings."""
    readings = []
    for ref, body in VERSE.findall(xml):
        for note in NOTE.findall(body):
            readings.extend((ref, lemma) for lemma in W_LEMMA.findall(note))
    return readings


def load_hebrew(root=ROOT, books=None):
    """Main-text OSHB words (direct children of each verse) and, separately, note readings."""
    research = _passage_research()
    rows, notes = [], []
    for book in books or research.BOOKS:
        xml = (root / 'data/sources/oshb/wlc' / f'{book}.xml').read_text(encoding='utf-8')
        for row in research.parse_tokens(xml, book):
            row['book'] = book
            row['order'] = len(rows)
            rows.append(row)
        notes.extend(note_readings(xml))
    return rows, notes


def load_greek(root=ROOT):
    rows = []
    for path in sorted((root / 'data/sources/morphgnt').glob('*-morphgnt.txt')):
        book = MORPHGNT_BOOKS[int(path.name[:2]) - 61]
        for line in path.read_text(encoding='utf-8').splitlines():
            cols = line.split()
            if len(cols) < 7:
                continue
            bcv, pos, parse, text = cols[0], cols[1], cols[2], cols[3]
            rows.append(dict(book=book, ref=f'{book}.{int(bcv[2:4])}.{int(bcv[4:6])}', pos=pos, parse=parse,
                             surface=text, lemma=cols[-1], order=len(rows)))
    return rows


def load_lxx(root=ROOT):
    """Lexeme (NFC) -> Counter of upstream book codes, or None when the LXX is not vendored."""
    folder = root / 'data/sources/lxx'
    lexemes, verses = folder / 'OSSP_lexemes.csv', folder / '001_verse_c_modified_KEEP.csv'
    if not lexemes.exists() or not verses.exists():
        return None
    starts = []
    for line in verses.read_text(encoding='utf-8').splitlines():
        if line:
            ref, first_word = line.split('\t')
            starts.append((int(first_word), ref.split('.')[0]))
    counts, pointer = {}, 0
    for line in lexemes.read_text(encoding='utf-8').splitlines():
        if not line:
            continue
        number, lexeme = line.split('\t')[0], line.split('\t')[-1]
        while pointer + 1 < len(starts) and starts[pointer + 1][0] <= int(number):
            pointer += 1
        counts.setdefault(nfc(lexeme), Counter())[starts[pointer][1]] += 1
    return counts


def load_glossary(root=ROOT):
    dictionary = json.loads((root / 'dict.json').read_text(encoding='utf-8'))
    identities, terms = {}, {}
    for entry in dictionary['entries']:
        summary = dict(entry=entry['id'], rendering=entry['rendering'], status=entry['status'],
                       correspondence=entry['correspondence']['status'],
                       lemmas=[l['strongs'] if l['lang'] == 'heb' else l['lemma'] for l in entry['lemmas']])
        for lemma in entry['lemmas']:
            identities[lemma['strongs'] if lemma['lang'] == 'heb' else 'grk:' + nfc(lemma['lemma'])] = summary
        owned = [(entry['rendering'], 'rendering')] + [(v, f'form ({k})') for k, v in entry['forms'].items()]
        for alternate in entry.get('alternates', []):
            owned.append((alternate['rendering'], f"alternate ({alternate['status']})"))
            owned += [(v, f"form ({k}) of alternate {alternate['rendering']}") for k, v in alternate['forms'].items()]
        for word, role in owned:
            if word is not None:
                terms[term_key(word)] = dict(summary, term=word, role=role)
    return identities, terms


def pick_samples(hits, limit=3):
    """Up to `limit` occurrences from different books, preferring unprefixed tokens usable as attestations."""
    usable = [h for h in hits if h.get('usable', True)] or hits
    ordered = [h for h in usable if '/' not in h.get('lemmaRaw', '')] + usable
    chosen, books = [], set()
    for hit in ordered:
        if hit['book'] not in books:
            chosen.append(hit)
            books.add(hit['book'])
        if len(chosen) == limit:
            break
    return sorted(chosen, key=lambda h: h['order'])


def survey_hebrew(identity, rows, notes, glossary):
    number = identity[1:]
    hits = []
    for row in rows:
        components = row['lemmaRaw'].split('/')
        for index, component in enumerate(components):
            match = COMPONENT.fullmatch(component)
            if match and match.group(1) == number:
                segments = row['morphology'][1:].split('/') if row['morphology'] else []
                # A glossary attestation is accepted only where this is the last number in the attribute.
                usable = re.findall(r'\d+', row['lemmaRaw'])[-1] == number
                hits.append(dict(row, component=component, usable=usable,
                                 pos=segments[index][:2] if index < len(segments) else '?',
                                 language={'H': 'Hebrew', 'A': 'Aramaic'}.get(row['morphology'][:1], 'unknown')))
                break
    alternates = [ref for ref, lemma in notes if number in lexical_numbers(lemma)]
    pos = Counter(h['pos'] for h in hits)
    attributes = Counter(h['lemmaRaw'] for h in hits)
    return dict(
        identity=identity, source='oshb', found=bool(hits),
        language=' and '.join(sorted({h['language'] for h in hits})) or None,
        tokens=len(hits), verses=len({h['ref'] for h in hits}), hapax=len(hits) == 1,
        noteReadings=dict(count=len(alternates), refs=alternates[:8]),
        components=dict(Counter(h['component'] for h in hits).most_common()),
        lemmaAttributes=dict(attributes.most_common(10)), lemmaAttributeKinds=len(attributes),
        morphology=dict(pos.most_common()), properNounTokens=pos.get('Np', 0),
        books=dict(Counter(h['book'] for h in hits)),
        samples=[dict(ref=h['ref'], surface=h['surface'], lemma=h['lemmaRaw'], morphology=h['morphology'],
                      attestation=dict(source='oshb', ref=h['ref'], token=h['lemmaRaw']) if h['usable'] else None)
                 for h in pick_samples(hits)],
        glossary=glossary.get(identity))


def survey_greek(lemma, rows, lxx, glossary):
    lemma = nfc(lemma)
    hits = [r for r in rows if r['lemma'] == lemma]
    result = dict(
        identity=lemma, source='morphgnt', found=bool(hits),
        tokens=len(hits), verses=len({h['ref'] for h in hits}), hapax=len(hits) == 1,
        capitalized=next((c.isupper() for c in unicodedata.normalize('NFD', lemma) if c.isalpha()), False),
        morphology=dict(Counter(h['pos'] for h in hits).most_common()),
        books=dict(Counter(h['book'] for h in hits)),
        samples=[dict(ref=h['ref'], surface=h['surface'], lemma=h['lemma'], morphology=f"{h['pos']} {h['parse']}",
                      attestation=dict(source='morphgnt', ref=h['ref'], token=h['lemma']))
                 for h in pick_samples(hits)],
        glossary=glossary.get('grk:' + lemma))
    if not hits:
        known = sorted({r['lemma'] for r in rows})
        result['suggestions'] = ([l for l in known if fold(l) == fold(lemma)]
                                 or [l for l in known if fold(l).startswith(fold(lemma))][:8])
    if lxx is not None:
        books = lxx.get(lemma, Counter())
        result['lxx'] = dict(tokens=sum(books.values()), books=len(books), caveat=LXX_CAVEAT)
    return result


def show_verse(ref, root=ROOT):
    match = re.fullmatch(r'(.+)\.(\d+)\.(\d+)', ref)
    research = _passage_research()
    identities, _ = load_glossary(root)
    if match and match.group(1) in research.BOOKS:
        rows, notes = load_hebrew(root, [match.group(1)])
        tokens = [dict(position=r['position'], surface=r['surface'], lemma=r['lemmaRaw'], morphology=r['morphology'],
                       entries=[identities['H' + n]['entry'] for n in lexical_numbers(r['lemmaRaw']) if 'H' + n in identities])
                  for r in rows if r['ref'] == ref]
        return dict(ref=ref, source='oshb', found=bool(tokens), tokens=tokens,
                    noteReadings=[lemma for where, lemma in notes if where == ref])
    if match and match.group(1) in MORPHGNT_BOOKS:
        tokens = [dict(position=i, surface=r['surface'], lemma=r['lemma'], morphology=f"{r['pos']} {r['parse']}",
                       entries=[identities['grk:' + r['lemma']]['entry']] if 'grk:' + r['lemma'] in identities else [])
                  for i, r in enumerate((r for r in load_greek(root) if r['ref'] == ref), 1)]
        return dict(ref=ref, source='morphgnt', found=bool(tokens), tokens=tokens, noteReadings=[])
    return dict(ref=ref, source=None, found=False, tokens=[], noteReadings=[],
                hint='Native references only: OSHB like Gen.2.4 or 1Chr.1.1, MorphGNT like MATT.3.3 or THES/1.1.1. '
                     'For the Septuagint use npm run lxx -- <ref>.')


def plural(count, noun):
    return f"{count} {noun}{'' if count == 1 else 's'}"


def load_verse_map(root=ROOT):
    """Native WLC reference -> English reference, and the reverse, from the retained VerseMap."""
    to_english, to_native = {}, {}
    text = (root / 'data/sources/oshb/wlc/VerseMap.xml').read_text(encoding='utf-8')
    for wlc, kjv in re.findall(r'<verse wlc="([^"]+)" kjv="([^"]+)"', text):
        to_english[wlc] = kjv
        to_native.setdefault(kjv, []).append(wlc)
    return to_english, to_native


def cross_references(ref, root=ROOT):
    """Verses of the other testament that asset/xref.csv links to a native verse, as native references."""
    research = _passage_research()
    match = re.fullmatch(r'(.+)\.(\d+)\.(\d+)', ref)
    book = match.group(1) if match else None
    result = dict(ref=ref, source=None, found=False, english=None, otherTestament=[], sameTestament=0)
    if book in research.BOOKS:
        to_english, to_native = load_verse_map(root)
        result.update(source='oshb', english=to_english.get(ref, ref))
    elif book in MORPHGNT_BOOKS:
        to_english, to_native = load_verse_map(root)
        result.update(source='morphgnt', english=f"{OSIS_NT[MORPHGNT_BOOKS.index(book)]}.{match.group(2)}.{match.group(3)}")
    else:
        return result
    result['found'] = True
    key = result['english']
    if key.endswith('.0'):  # a WLC verse (psalm title) with no English verse of its own
        return result

    def native(english):
        name, chapter, verse = english.rsplit('.', 2)
        if name in OSIS_NT:
            return [f'{MORPHGNT_BOOKS[OSIS_NT.index(name)]}.{chapter}.{verse}']
        return to_native.get(english, [] if english in to_english else [english])

    def contains(target, verse):
        start, _, end = target.partition('-')
        if not end:
            return start == verse
        a, b, v = start.rsplit('.', 1), end.rsplit('.', 1), verse.rsplit('.', 1)
        return a[0] == b[0] == v[0] and int(a[1]) <= int(v[1]) <= int(b[1])

    seen = set()
    for line in (root / 'asset/xref.csv').read_text(encoding='utf-8-sig').splitlines()[1:]:
        source, _, target = line.partition(',')
        partner = target if source == key else source if contains(target, key) else None
        if not partner or partner in seen:
            continue
        seen.add(partner)
        start, _, end = partner.partition('-')
        if (start.split('.')[0] in OSIS_NT) == (result['source'] == 'morphgnt'):
            result['sameTestament'] += 1
            continue
        for first in native(start):
            through = native(end)[-1] if end and native(end) else None
            result['otherTestament'].append(dict(xref=partner, native=first, through=through))
    return result


def counted(mapping):
    return ', '.join(f'{key} ×{count}' for key, count in mapping.items()) or 'none'


def owner_line(owner):
    if not owner:
        return 'no glossary entry'
    return (f"glossary entry {owner['entry']} → {json.dumps(owner['rendering'], ensure_ascii=False)} "
            f"({owner['status']}; correspondence {owner['correspondence']}; lemmas {', '.join(owner['lemmas'])})")


def render(result):
    if 'term' in result:
        owner = result['owner']
        return [f"{result['term']!r}: " + (f"owned by {owner['entry']} as {owner['role']} "
                                           f"(entry {owner['status']}, primary rendering {json.dumps(owner['rendering'], ensure_ascii=False)})"
                                           if owner else 'unowned in dict.json')]
    if 'otherTestament' in result:
        lines = [f"{result['ref']} ({result['source'] or 'unknown source'}) — cross-references to the other testament"]
        if not result['found']:
            return lines + ['  not a native OSHB or MorphGNT reference.']
        lines.append(f"  English reference used by the table: {result['english']}")
        for item in result['otherTestament']:
            lines.append(f"  {item['native']}" + (f" (through {item['through']})" if item['through'] else '') + f"   [{item['xref']}]")
        if not result['otherTestament']:
            lines.append('  none')
        lines.append(f"  same testament, not listed: {result['sameTestament']}")
        return lines
    if 'tokens' in result and isinstance(result['tokens'], list):
        lines = [f"{result['ref']} ({result['source'] or 'unknown source'})"]
        if not result['found']:
            return lines + ['  not found. ' + result.get('hint', 'Check the native reference.')]
        for token in result['tokens']:
            entries = f"  [{', '.join(token['entries'])}]" if token['entries'] else ''
            lines.append(f"  {token['position']:>2}  {token['surface']}\t{token['lemma']}\t{token['morphology']}{entries}")
        if result['noteReadings']:
            lines.append(f"  note readings, not counted: {', '.join(result['noteReadings'])}")
        return lines
    lines = [f"{result['identity']}  ({'OSHB' if result['source'] == 'oshb' else 'MorphGNT'}"
             + (f", {result['language']}" if result.get('language') else '') + f") — {owner_line(result['glossary'])}"]
    if not result['found']:
        lines.append('  not found in the main text.')
        if result.get('suggestions'):
            lines.append('  MorphGNT spellings that match without accents: ' + ', '.join(result['suggestions']))
    else:
        lines.append(f"  {plural(result['tokens'], 'token')} in {plural(result['verses'], 'verse')}" + ('; HAPAX (one token)' if result['hapax'] else ''))
        if result['source'] == 'oshb':
            lines.append(f"  note readings, not counted: {result['noteReadings']['count']}"
                         + (f" ({', '.join(result['noteReadings']['refs'])})" if result['noteReadings']['refs'] else ''))
            lines.append(f"  morphology: {counted(result['morphology'])}; proper-noun (Np) tokens: {result['properNounTokens']} of {result['tokens']}")
            lines.append(f"  lexical components: {counted(result['components'])}")
            first_words = sum(n for component, n in result['components'].items() if component.endswith('+'))
            if first_words:
                lines.append(f"  multi-word lemma: each word is a token; {first_words} are first words (marked +), so occurrences are fewer than tokens")
            more = result['lemmaAttributeKinds'] - len(result['lemmaAttributes'])
            lines.append(f"  lemma attributes: {counted(result['lemmaAttributes'])}" + (f"; {more} more" if more > 0 else ''))
        else:
            lines.append(f"  part of speech: {counted(result['morphology'])}; capitalized lemma: {'yes' if result['capitalized'] else 'no'}")
        lines.append(f"  books: {counted(result['books'])}")
        for sample in result['samples']:
            attestation = json.dumps(sample['attestation'], ensure_ascii=False) if sample['attestation'] else 'not usable as an attestation (another number follows in the attribute)'
            lines.append(f"  sample {sample['ref']}  {sample['surface']}  [{sample['morphology']}]  {attestation}")
    if 'lxx' in result:
        lines.append(f"  LXX (Rahlfs, identical lexeme): {plural(result['lxx']['tokens'], 'word')} in {plural(result['lxx']['books'], 'book')}")
    return lines


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('identities', nargs='*', help='H<number> for OSHB, or a Greek lemma as MorphGNT spells it')
    parser.add_argument('--verse', action='append', default=[], metavar='REF', help='show the source tokens of a native verse')
    parser.add_argument('--xref', action='append', default=[], metavar='REF', help='list other-testament verses cross-referenced to a native verse')
    parser.add_argument('--term', action='append', default=[], metavar='WORD', help='show which entry owns an English term')
    parser.add_argument('--json', action='store_true', help='machine-readable output')
    args = parser.parse_args(argv)
    if not (args.identities or args.verse or args.xref or args.term):
        parser.error('give at least one identity, --verse, --xref or --term')
    for identity in args.identities:
        if re.fullmatch(r'[Gg]\d+', identity):
            parser.error(f'{identity}: no Greek Strong\'s numbers are retained; give the MorphGNT lemma itself')
        if re.fullmatch(r'\d+', identity):
            parser.error(f'{identity}: write Hebrew and Aramaic identities as H{identity}')

    identities, terms = load_glossary(root)
    results = []
    hebrew = [i for i in args.identities if re.fullmatch(r'[Hh]\d+', i)]
    greek = [i for i in args.identities if i not in hebrew]
    if hebrew:
        rows, notes = load_hebrew(root)
        results += [survey_hebrew('H' + i[1:], rows, notes, identities) for i in hebrew]
    if greek:
        rows, lxx = load_greek(root), load_lxx(root)
        results += [survey_greek(i, rows, lxx, identities) for i in greek]
    results += [show_verse(ref, root) for ref in args.verse]
    results += [cross_references(ref, root) for ref in args.xref]
    results += [dict(term=word, found=True, owner=terms.get(term_key(word))) for word in args.term]

    if args.json:
        print(json.dumps(dict(policy=POLICY, results=results), ensure_ascii=False, indent=2))
    else:
        for result in results:
            print('\n'.join(render(result)))
        if any('lxx' in r for r in results):
            print('\nLXX: ' + LXX_CAVEAT)
        if args.xref:
            print('\n' + XREF_CAVEAT)
        if args.identities:
            print('\n' + POLICY)
    return 0 if all(r['found'] for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
