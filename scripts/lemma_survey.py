"""Source survey of lemma identities: where a lemma occurs and how the sources tag it.

  npm run survey -- H2617 κύριος                 survey Hebrew/Aramaic IDs and Greek lemmas
  npm run survey -- --refs H1697 --book Deut     list every occurrence, optionally in one book
  npm run survey -- --verse Gen.2.4              source tokens of one native verse, with the YLT
  npm run survey -- --xref Ps.16.10              verses of the other testament linked to a verse
  npm run survey -- --xref Isa.40.8 --has ῥῆμα   ... only those that contain a given lemma
  npm run survey -- --term kingdom               which glossary entry owns an English term
  add --json for complete, machine-readable output

Hebrew and Aramaic identities are OSHB numeric lemma IDs written H<number>; Greek identities
are MorphGNT lemma strings. Counts are main-text word tokens at native references. Note
readings (qere and other alternatives) are listed separately and never added in. Counts show
distribution only: they do not establish meaning, equivalence or approval.

An identity that does not occur is a result, not an error, and exits 0. Exit 1 means a
reference could not be found or an English term has more than one owner.
"""
import argparse
import functools
import gc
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
NATIVE_REF = re.compile(r'(.+)\.(\d+)\.(\d+)')

POLICY = ('Main-text word tokens at native references. Note readings are listed separately and are not '
          'counted. Counts show distribution only, not meaning, equivalence or approval.')
LXX_CAVEAT = ('Occurrence of the identical lexeme only: not an alignment, so it does not show which Hebrew '
              'word a Greek word renders. Headword conventions differ from MorphGNT, so zero is not proof '
              'of absence.')
XREF_CAVEAT = ('Cross-references are leads from asset/xref.csv, which uses English versification. They are not '
               'quotations: open both verses with --verse before citing either.')
YLT_LABEL = 'YLT, reference English and not Charis vocabulary'
RARE = 5  # a morphology class with this many tokens or fewer has its references listed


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


def consonants(text):
    """Hebrew letters only: points, accents and punctuation removed."""
    return ''.join(c for c in text if 'א' <= c <= 'ת')


def term_key(word):
    """Same key as termKey in tool/glossary.ts: an English term is its spelling, case-insensitively."""
    return re.sub(r'\s+', ' ', nfc(word).strip()).lower()


def component_numbers(lemma_raw):
    """The number of each component of a raw OSHB lemma attribute, None for a prefix marker."""
    matches = (COMPONENT.fullmatch(component) for component in lemma_raw.split('/'))
    return [match.group(1) if match else None for match in matches]


def lexical_identities(lemma_raw):
    """Every identity a raw OSHB lemma attribute carries: its numbers, and each with its homograph letter."""
    found = set()
    for component in lemma_raw.split('/'):
        match = COMPONENT.fullmatch(component)
        if match:
            found.update({match.group(1), match.group(1) + (match.group(2) or '')})
    return found


def lexical_numbers(lemma_raw):
    """Numeric identities in a raw OSHB lemma attribute: 'c/b/4438' -> ['4438'], '1008+' -> ['1008']."""
    return [number for number in component_numbers(lemma_raw) if number]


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
    collecting = gc.isenabled()
    gc.disable()  # hundreds of thousands of small records: the collector only slows the load
    try:
        for book in books or research.BOOKS:
            xml = (root / 'data/sources/oshb/wlc' / f'{book}.xml').read_text(encoding='utf-8')
            for row in research.parse_tokens(xml, book):
                row['book'] = book
                row['order'] = len(rows)
                row['numbers'] = component_numbers(row['lemmaRaw'])
                rows.append(row)
            notes.extend(note_readings(xml))
    finally:
        if collecting:
            gc.enable()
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
    """Identity -> owning entry; term key -> every entry claiming that term (one, unless they collide);
    identity -> the entries that list it as a suggested counterpart, which claims nothing."""
    dictionary = json.loads((root / 'dict.json').read_text(encoding='utf-8'))
    identities, terms, suggested_by = {}, {}, {}
    key = lambda item: 'grk:' + nfc(item['lemma']) if item['lang'] == 'grk' else item.get('strongs') or ('prefix:' + item['prefix'] if item.get('prefix') else 'suffix:' + item['suffix'])
    for entry in dictionary['entries']:
        summary = dict(entry=entry['id'], rendering=entry['rendering'], status=entry['status'],
                       correspondence=entry['correspondence']['status'],
                       lemmas=[l['lemma'] if l['lang'] == 'grk' else l.get('strongs') or ('prefix:' + l['prefix'] if l.get('prefix') else 'suffix:' + l['suffix']) for l in entry['lemmas']])
        for lemma in entry['lemmas']:
            identities[key(lemma)] = summary
            if lemma.get('prefix'):
                identities['prefix:' + lemma['prefix']] = summary
        for suggestion in entry['correspondence'].get('suggestions', []):
            suggested_by.setdefault(key(suggestion), []).append(entry['id'])
        owned = [(entry['rendering'], 'rendering')] + [(v, f'form ({k})') for k, v in entry['forms'].items()]
        for alternate in entry.get('alternates', []):
            owned.append((alternate['rendering'], f"alternate ({alternate['status']})"))
            owned += [(v, f"form ({k}) of alternate {alternate['rendering']}") for k, v in alternate['forms'].items()]
        for word, role in owned:
            if word is not None:
                terms.setdefault(term_key(word), []).append(dict(summary, term=word, role=role))
    return identities, terms, suggested_by


def load_supply_words(root=ROOT):
    """Term key -> the supply rules listing that word (I9): reserved, or borrowed from the entry named."""
    dictionary = json.loads((root / 'dict.json').read_text(encoding='utf-8'))
    words = {}
    for rule in dictionary.get('supply', []):
        for item in rule['words']:
            words.setdefault(term_key(item['word']), []).append(dict(rule=rule['id'], status=rule['status'], entry=item.get('entry')))
    return words


def reserved_and_owned(result):
    """A word a supply rule reserves may be owned by no entry (I9)."""
    return bool(result['owners']) and any(not use['entry'] for use in result.get('supply', []))


def base_reference(ref):
    """A reference without the part suffix VerseMap gives a divided verse: '1Kgs.22.43!b' -> '1Kgs.22.43'."""
    return ref.split('!')[0]


def coordinates(ref):
    """Book, chapter and verse of a native or OSIS reference."""
    book, chapter, verse = ref.rsplit('.', 2)
    return book, int(chapter), int(verse)


def within(ref, first, last=None):
    """Whether a verse lies in the range first..last, whose ends share a book and may be in different chapters."""
    book, chapter, verse = coordinates(ref)
    start, end = coordinates(first), coordinates(last or first)
    return book == start[0] == end[0] and start[1:] <= (chapter, verse) <= end[1:]


@functools.lru_cache(maxsize=None)
def load_verse_map(root=ROOT):
    """Native WLC verse -> the English verses it answers to, the reverse, and full or partial for each.

    VerseMap writes a divided verse with a part suffix (`!a`, `!b`). Where only one part of a WLC verse is
    listed, its other part keeps its own number, so that number is added as well.
    """
    to_english, to_native, kinds, parts = {}, {}, {}, {}
    text = (root / 'data/sources/oshb/wlc/VerseMap.xml').read_text(encoding='utf-8')
    for wlc, kjv, kind in re.findall(r'<verse wlc="([^"]+)" kjv="([^"]+)" type="([^"]+)"', text):
        native, english = base_reference(wlc), base_reference(kjv)
        if english not in to_english.setdefault(native, []):
            to_english[native].append(english)
        if native not in to_native.setdefault(english, []):
            to_native[english].append(native)
        kinds[native] = 'partial' if 'partial' in (kind, kinds.get(native)) else 'full'
        if '!' in wlc:
            parts.setdefault(native, set()).add(wlc.split('!')[1])
    for native, listed_parts in parts.items():
        if listed_parts != {'a', 'b'} and native not in to_english[native]:
            to_english[native].append(native)
    return to_english, to_native, kinds


@functools.lru_cache(maxsize=None)
def load_reference(root=ROOT):
    """Book codes of asset/BOOK.txt by number, and YLT verse text by (book number, chapter, verse)."""
    codes = dict(line.split() for line in (root / 'asset/BOOK.txt').read_text(encoding='utf-8').splitlines() if line.strip())
    rows = json.loads((root / 'asset/json/ylt.raw.json').read_text(encoding='utf-8'))
    return codes, {tuple(row['field'][1:4]): row['field'][4] for row in rows}


@functools.lru_cache(maxsize=None)
def load_cross_reference_table(root=ROOT):
    return (root / 'asset/xref.csv').read_text(encoding='utf-8-sig').splitlines()[1:]


def reference_english(ref, root=ROOT):
    """The YLT verses answering a native reference: coordinate, text, and how each was found.

    Usually one verse. A WLC verse that VerseMap divides between two English verses returns both.
    """
    match = NATIVE_REF.fullmatch(ref)
    research = _passage_research()
    if not match:
        return []
    book = match.group(1)
    if book in research.BOOKS:
        to_english, _, kinds = load_verse_map(root)
        targets = to_english.get(ref, [ref])
        mapping = 'same numbering' if targets == [ref] else f'renumbered by VerseMap, {kinds[ref]}'
        number = research.BOOKS.index(book) + 1
    elif book in MORPHGNT_BOOKS:
        targets, mapping, number = [ref], 'same numbering', 40 + MORPHGNT_BOOKS.index(book)
    else:
        return []
    codes, verses = load_reference(root)
    code = codes.get(str(number), book)
    found = []
    for target in targets:
        _, chapter, verse = coordinates(target)
        coordinate = f"{'EX' if code == 'EXO' else code}/{chapter}:{verse}"
        if verse == 0:
            found.append(dict(coordinate=coordinate, text=None, mapping='a title with no English verse of its own'))
        else:
            found.append(dict(coordinate=coordinate, text=verses.get((number, chapter, verse)), mapping=mapping))
    return found


def hebrew_hits(identity, rows):
    """Every main-text word whose lemma attribute carries this identity: a number, or one homograph of it (H2617a)."""
    number, letter, hits = identity[1:].rstrip('abcdefghijklmnopqrstuvwxyz'), identity[-1] if identity[-1].isalpha() and identity[-1] != 'H' else '', []
    for row in rows:
        numbers = row['numbers'] if 'numbers' in row else component_numbers(row['lemmaRaw'])
        if number not in numbers:
            continue
        index = numbers.index(number)
        if letter and COMPONENT.fullmatch(row['lemmaRaw'].split('/')[index]).group(2) != letter:
            continue
        segments = row['morphology'][1:].split('/') if row['morphology'] else []
        pieces = row['surface'].split('/')
        hits.append(dict(
            row, component=row['lemmaRaw'].split('/')[index],
            # A glossary attestation is accepted only where this is the last number in the attribute.
            usable=[n for n in numbers if n][-1] == number,
            pos=segments[index][:2] if index < len(segments) else '?',
            form=consonants(pieces[index] if index < len(pieces) else row['surface']),
            language={'H': 'Hebrew', 'A': 'Aramaic'}.get(row['morphology'][:1], 'unknown')))
    return hits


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


def survey_hebrew(identity, rows, notes, glossary, suggested_by=None):
    number = identity[1:].rstrip('abcdefghijklmnopqrstuvwxyz')
    hits = hebrew_hits(identity, rows)
    pos = Counter(h['pos'] for h in hits)
    rare = {tag: [h['ref'] for h in hits if h['pos'] == tag] for tag, count in pos.items() if count <= RARE and len(pos) > 1}
    return dict(
        kind='identity', identity=identity, source='oshb', found=bool(hits),
        languages=dict(Counter(h['language'] for h in hits).most_common()),
        tokens=len(hits), verses=len({h['ref'] for h in hits}), hapax=len(hits) == 1,
        noteReadings=[ref for ref, lemma in notes if identity[1:] in lexical_identities(lemma)],
        components=dict(Counter(h['component'] for h in hits).most_common()),
        lemmaAttributes=dict(Counter(h['lemmaRaw'] for h in hits).most_common()),
        forms=dict(Counter(h['form'] for h in hits).most_common()),
        morphology=dict(pos.most_common()), rareMorphology=rare, properNounTokens=pos.get('Np', 0),
        books=dict(Counter(h['book'] for h in hits)),
        samples=[dict(ref=h['ref'], surface=h['surface'], lemma=h['lemmaRaw'], morphology=h['morphology'],
                      attestation=dict(source='oshb', ref=h['ref'], token=h['lemmaRaw']) if h['usable'] else None)
                 for h in pick_samples(hits)],
        glossary=glossary.get(identity) or glossary.get('H' + number), suggestedBy=(suggested_by or {}).get(identity, []))


def survey_greek(lemma, rows, lxx, glossary, suggested_by=None):
    lemma = nfc(lemma)
    hits = [r for r in rows if r['lemma'] == lemma]
    result = dict(
        kind='identity', identity=lemma, source='morphgnt', found=bool(hits),
        tokens=len(hits), verses=len({h['ref'] for h in hits}), hapax=len(hits) == 1,
        capitalized=next((c.isupper() for c in unicodedata.normalize('NFD', lemma) if c.isalpha()), False),
        morphology=dict(Counter(h['pos'] for h in hits).most_common()),
        books=dict(Counter(h['book'] for h in hits)),
        samples=[dict(ref=h['ref'], surface=h['surface'], lemma=h['lemma'], morphology=f"{h['pos']} {h['parse']}",
                      attestation=dict(source='morphgnt', ref=h['ref'], token=h['lemma']))
                 for h in pick_samples(hits)],
        glossary=glossary.get('grk:' + lemma), suggestedBy=(suggested_by or {}).get('grk:' + lemma, []))
    if not hits:
        known = sorted({r['lemma'] for r in rows})
        result['suggestions'] = ([l for l in known if fold(l) == fold(lemma)]
                                 or [l for l in known if fold(l).startswith(fold(lemma))][:8])
    if lxx is not None:
        books = lxx.get(lemma, Counter())
        result['lxx'] = dict(tokens=sum(books.values()), books=len(books), caveat=LXX_CAVEAT)
    return result


def list_occurrences(identity, hebrew_rows, greek_rows, book=None):
    """Every occurrence of an identity, in source order: the raw material for choosing passages and attestations."""
    if re.fullmatch(r'[Hh]\d+[a-z]?', identity):
        identity, source = 'H' + identity[1:], 'oshb'
        hits = [dict(ref=h['ref'], book=h['book'], surface=h['surface'], lemma=h['lemmaRaw'], morphology=h['morphology'],
                     attestation=dict(source='oshb', ref=h['ref'], token=h['lemmaRaw']) if h['usable'] else None)
                for h in hebrew_hits(identity, hebrew_rows)]
    else:
        identity, source = nfc(identity), 'morphgnt'
        hits = [dict(ref=r['ref'], book=r['book'], surface=r['surface'], lemma=r['lemma'], morphology=f"{r['pos']} {r['parse']}",
                     attestation=dict(source='morphgnt', ref=r['ref'], token=r['lemma']))
                for r in greek_rows if r['lemma'] == identity]
    total = len(hits)
    if book:
        hits = [h for h in hits if h['book'] == book]
    return dict(kind='refs', identity=identity, source=source, book=book, found=True, tokens=total,
                occurrences=[{k: v for k, v in h.items() if k != 'book'} for h in hits])


def show_verse(ref, root=ROOT):
    match = NATIVE_REF.fullmatch(ref)
    research = _passage_research()
    identities, _, _ = load_glossary(root)
    result = dict(kind='verse', ref=ref, source=None, found=False, tokens=[], noteReadings=[], reference=[])
    if match and match.group(1) in research.BOOKS:
        rows, notes = load_hebrew(root, [match.group(1)])
        result.update(source='oshb', noteReadings=[lemma for where, lemma in notes if where == ref], tokens=[
            dict(position=r['position'], surface=r['surface'], lemma=r['lemmaRaw'], morphology=r['morphology'],
                 entries=sorted({identities['H' + n]['entry'] for n in lexical_identities(r['lemmaRaw']) if 'H' + n in identities}))
            for r in rows if r['ref'] == ref])
    elif match and match.group(1) in MORPHGNT_BOOKS:
        result.update(source='morphgnt', tokens=[
            dict(position=i, surface=r['surface'], lemma=r['lemma'], morphology=f"{r['pos']} {r['parse']}",
                 entries=[identities['grk:' + r['lemma']]['entry']] if 'grk:' + r['lemma'] in identities else [])
            for i, r in enumerate((r for r in load_greek(root) if r['ref'] == ref), 1)])
    else:
        result['hint'] = ('Native references only: OSHB like Gen.2.4 or 1Chr.1.1, MorphGNT like MATT.3.3 or '
                          'THES/1.1.1. For the Septuagint use npm run lxx -- <ref>.')
        return result
    result['found'] = bool(result['tokens'])
    if result['found']:
        result['reference'] = reference_english(ref, root)
    return result


def cross_references(ref, root=ROOT, has=None, lemmas_at=None):
    """Verses of the other testament that asset/xref.csv links to a native verse, as native references.

    `has` keeps only the links whose verses contain one of the given identities; `lemmas_at` maps a
    native reference of the other testament to the identities found there.
    """
    research = _passage_research()
    match = NATIVE_REF.fullmatch(ref)
    book = match.group(1) if match else None
    result = dict(kind='xref', ref=ref, source=None, found=False, english=None, has=sorted(has or []),
                  otherTestament=[], dropped=0, sameTestament=0)
    if book in research.BOOKS:
        to_english, to_native, _ = load_verse_map(root)
        keys = to_english.get(ref, [ref])
        result.update(source='oshb', english=', '.join(keys))
    elif book in MORPHGNT_BOOKS:
        to_english, to_native, _ = load_verse_map(root)
        keys = [f"{OSIS_NT[MORPHGNT_BOOKS.index(book)]}.{match.group(2)}.{match.group(3)}"]
        result.update(source='morphgnt', english=keys[0])
    else:
        return result
    result['found'] = True
    keys = [key for key in keys if not key.endswith('.0')]  # a psalm title has no English verse of its own
    prefixes = tuple({coordinates(key)[0] + '.' for key in keys})

    def native(english):
        name, chapter, verse = english.rsplit('.', 2)
        if name in OSIS_NT:
            return [f'{MORPHGNT_BOOKS[OSIS_NT.index(name)]}.{chapter}.{verse}']
        natives = list(to_native.get(english, []))
        # The verse keeps its own number unless VerseMap moves all of it elsewhere.
        if (english not in to_english or english in to_english[english]) and english not in natives:
            natives.append(english)
        return natives

    links, seen = [], set()
    for line in load_cross_reference_table(root):
        source, _, target = line.partition(',')
        if source in keys:
            partner = target
        elif target.startswith(prefixes) and any(within(key, *target.split('-')) for key in keys):
            partner = source
        else:
            continue
        if partner in seen:
            continue
        seen.add(partner)
        start, _, end = partner.partition('-')
        if (start.split('.')[0] in OSIS_NT) == (result['source'] == 'morphgnt'):
            result['sameTestament'] += 1
            continue
        last = native(end)[-1:] if end else []
        links += [dict(xref=partner, native=first, through=last[0] if last else None) for first in native(start)]
    # A single verse already inside a listed range is the same lead twice.
    ranges = [link for link in links if link['through']]
    links = [link for link in links
             if link['through'] or not any(within(link['native'], r['native'], r['through']) for r in ranges)]
    if has:
        by_book = {}
        for where, identities in (lemmas_at or {}).items():
            by_book.setdefault(where.rsplit('.', 2)[0], []).append((where, identities))
        kept = []
        for link in links:
            found = sorted({identity for where, identities in by_book.get(coordinates(link['native'])[0], ())
                            if within(where, link['native'], link['through']) for identity in identities if identity in has})
            if found:
                kept.append(dict(link, has=found))
        result['dropped'] = len(links) - len(kept)
        links = kept
    result['otherTestament'] = links
    return result


def plural(count, noun):
    return f"{count} {noun}{'' if count == 1 else 's'}"


def counted(mapping, limit=None, what='more'):
    items = list(mapping.items())
    shown = ', '.join(f'{key} ×{count}' for key, count in items[:limit]) or 'none'
    return shown + (f' (+{len(items) - limit} {what})' if limit and len(items) > limit else '')


def listed(refs, limit=8):
    return ', '.join(refs[:limit]) + (f' … and {len(refs) - limit} more' if len(refs) > limit else '')


def owner_line(owner):
    if not owner:
        return 'no glossary entry'
    return (f"glossary entry {owner['entry']} → {json.dumps(owner['rendering'], ensure_ascii=False)} "
            f"({owner['status']}; correspondence {owner['correspondence']}; lemmas {', '.join(owner['lemmas'])})")


def render_identity(result):
    corpus = 'the OSHB main text' if result['source'] == 'oshb' else 'MorphGNT, the Greek New Testament'
    if not result['found']:
        lines = [f"{result['identity']} — not in {corpus} — {owner_line(result['glossary'])}"]
        if result.get('suggestions'):
            lines.append('  MorphGNT spellings that match without accents: ' + ', '.join(result['suggestions']))
    else:
        lines = [f"{result['identity']}  ({'OSHB' if result['source'] == 'oshb' else 'MorphGNT'}) — {owner_line(result['glossary'])}",
                 f"  {plural(result['tokens'], 'token')} in {plural(result['verses'], 'verse')}" + ('; HAPAX (one token)' if result['hapax'] else '')]
        if result['source'] == 'oshb':
            if list(result['languages']) != ['Hebrew']:
                lines.append(f"  language: {counted(result['languages'])}")
            lines.append(f"  note readings, not counted: {len(result['noteReadings'])}"
                         + (f" ({listed(result['noteReadings'])})" if result['noteReadings'] else ''))
            lines.append(f"  morphology: {counted(result['morphology'])}; proper-noun (Np) tokens: {result['properNounTokens']} of {result['tokens']}")
            for tag, refs in result['rareMorphology'].items():
                lines.append(f"    {tag} at {listed(refs)}")
            lines.append(f"  lexical components: {counted(result['components'])}")
            first_words = sum(n for component, n in result['components'].items() if component.endswith('+'))
            if first_words:
                lines.append(f"  multi-word lemma: each word is a token; {first_words} are first words (marked +), so occurrences are fewer than tokens")
            lines.append(f"  lemma attributes: {counted(result['lemmaAttributes'], 10, 'more kinds')}")
            lines.append(f"  consonantal forms: {counted(result['forms'], 12, 'more forms')}")
        else:
            lines.append(f"  part of speech: {counted(result['morphology'])}; capitalized lemma: {'yes' if result['capitalized'] else 'no'}")
        lines.append(f"  books: {counted(result['books'])}")
        for sample in result['samples']:
            attestation = json.dumps(sample['attestation'], ensure_ascii=False) if sample['attestation'] else 'not usable as an attestation (another number follows in the attribute)'
            lines.append(f"  sample {sample['ref']}  {sample['surface']}  [{sample['morphology']}]  {attestation}")
    if result['suggestedBy']:
        lines.append('  suggested as a counterpart, not claimed, by: ' + ', '.join(result['suggestedBy']))
    if 'lxx' in result:
        lines.append(f"  LXX (Rahlfs, identical lexeme): {plural(result['lxx']['tokens'], 'word')} in {plural(result['lxx']['books'], 'book')}")
    return lines


def render(result):
    kind = result['kind']
    if kind == 'identity':
        return render_identity(result)
    if kind == 'term':
        # One entry may list a spelling in several slots (said: past and past participle). That is one owner.
        by_entry = {}
        for owner in result['owners']:
            by_entry.setdefault(owner['entry'], []).append(owner)
        owners = [f"{name} as {' and '.join(o['role'] for o in owned)} (entry {owned[0]['status']}, "
                  f"primary rendering {json.dumps(owned[0]['rendering'], ensure_ascii=False)})" for name, owned in by_entry.items()]
        if len(owners) > 1:
            return [f"{result['term']!r}: COLLISION, claimed by {'; and by '.join(owners)}"]
        line = f"{result['term']!r}: " + (f'owned by {owners[0]}' if owners else 'unowned in dict.json')
        # A supply rule's words are kept apart from the vocabulary: reserved, or borrowed from their owner.
        named = lambda uses: ', '.join(f"{use['rule']} ({use['status']})" for use in uses)
        reserved = [use for use in result.get('supply', []) if not use['entry']]
        borrowed = [use for use in result.get('supply', []) if use['entry']]
        if reserved:
            line += (f'; COLLISION: reserved by supply rule {named(reserved)}' if owners
                     else f'; reserved by supply rule {named(reserved)}: no entry may claim it')
        if borrowed:
            line += f'; borrowed by supply rule {named(borrowed)}'
        return [line]
    if kind == 'refs':
        scope = f" in {result['book']} (of {result['tokens']} in all)" if result['book'] else ''
        lines = [f"{result['identity']} ({result['source']}): {plural(len(result['occurrences']), 'occurrence')}{scope}"]
        for item in result['occurrences']:
            usable = '' if item['attestation'] else '  (not usable as an attestation)'
            lines.append(f"  {item['ref']}\t{item['surface']}\t{item['lemma']}\t{item['morphology']}{usable}")
        return lines
    if kind == 'xref':
        lines = [f"{result['ref']} ({result['source'] or 'unknown source'}) — cross-references to the other testament"
                 + (f", containing {' or '.join(result['has'])}" if result['has'] else '')]
        if not result['found']:
            return lines + ['  not a native OSHB or MorphGNT reference.']
        lines.append(f"  English reference used by the table: {result['english']}")
        for item in result['otherTestament']:
            lines.append(f"  {item['native']}" + (f" (through {item['through']})" if item['through'] else '')
                         + f"   [{item['xref']}]" + (f"   has {', '.join(item['has'])}" if item.get('has') else ''))
        if not result['otherTestament']:
            lines.append('  none')
        if result['has']:
            lines.append(f"  other-testament links without those lemmas, not listed: {result['dropped']}")
        lines.append(f"  same testament, not listed: {result['sameTestament']}")
        return lines
    lines = [f"{result['ref']} ({result['source'] or 'unknown source'})"]
    if not result['found']:
        return lines + ['  not found. ' + result.get('hint', 'Check the native reference.')]
    for token in result['tokens']:
        entries = f"  [{', '.join(token['entries'])}]" if token['entries'] else ''
        lines.append(f"  {token['position']:>2}  {token['surface']}\t{token['lemma']}\t{token['morphology']}{entries}")
    if result['noteReadings']:
        lines.append(f"  note readings, not counted: {', '.join(result['noteReadings'])}")
    for reference in result['reference']:
        lines.append(f"  {reference['coordinate']} ({YLT_LABEL}; {reference['mapping']}): {reference['text'] or 'no such verse in the YLT asset'}")
    return lines


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('identities', nargs='*', help='H<number> for OSHB, or a Greek lemma as MorphGNT spells it')
    parser.add_argument('--refs', action='store_true', help='list every occurrence of the identities instead of the summary')
    parser.add_argument('--book', metavar='BOOK', help='with --refs, only this book (Deut for OSHB, ROM for MorphGNT)')
    parser.add_argument('--verse', action='append', default=[], metavar='REF', help='show the source tokens of a native verse')
    parser.add_argument('--xref', action='append', default=[], metavar='REF', help='list other-testament verses cross-referenced to a native verse')
    parser.add_argument('--has', action='append', default=[], metavar='IDENTITY', help='with --xref, keep only verses containing this identity')
    parser.add_argument('--term', action='append', default=[], metavar='WORD', help='show which entry owns an English term, and which supply rules reserve or borrow it')
    parser.add_argument('--json', action='store_true', help='complete machine-readable output')
    args = parser.parse_args(argv)
    if not (args.identities or args.verse or args.xref or args.term):
        parser.error('give at least one identity, --verse, --xref or --term')
    if (args.refs or args.book) and not args.identities:
        parser.error('--refs and --book need at least one identity')
    if args.has and not args.xref:
        parser.error('--has filters --xref and needs one')
    for identity in args.identities + args.has:
        if re.fullmatch(r'[Gg]\d+', identity):
            parser.error(f'{identity}: no Greek Strong\'s numbers are retained; give the MorphGNT lemma itself')
        if re.fullmatch(r'\d+', identity):
            parser.error(f'{identity}: write Hebrew and Aramaic identities as H{identity}')

    def is_hebrew(identity):
        return re.fullmatch(r'[Hh]\d+[a-z]?', identity) is not None

    research = _passage_research()
    xref_books = {NATIVE_REF.fullmatch(ref).group(1) for ref in args.xref if NATIVE_REF.fullmatch(ref)}
    # --has looks inside the other testament: Greek for a Hebrew verse, Hebrew for a Greek one.
    need_hebrew = any(map(is_hebrew, args.identities)) or bool(args.has and xref_books & set(MORPHGNT_BOOKS))
    need_greek = any(not is_hebrew(i) for i in args.identities) or bool(args.has and xref_books & set(research.BOOKS))
    hebrew_rows, hebrew_notes = load_hebrew(root) if need_hebrew else ([], [])
    greek_rows = load_greek(root) if need_greek else []
    identities, terms, suggested_by = load_glossary(root)

    results = []
    if args.refs or args.book:
        results += [list_occurrences(i, hebrew_rows, greek_rows, args.book) for i in args.identities]
    else:
        lxx = load_lxx(root) if any(not is_hebrew(i) for i in args.identities) else None
        for identity in args.identities:
            results.append(survey_hebrew('H' + identity[1:], hebrew_rows, hebrew_notes, identities, suggested_by) if is_hebrew(identity)
                           else survey_greek(identity, greek_rows, lxx, identities, suggested_by))
    results += [show_verse(ref, root) for ref in args.verse]
    if args.xref:
        wanted = {('H' + i[1:]) if is_hebrew(i) else nfc(i) for i in args.has}
        lemmas_at = {}
        if args.has:
            for row in greek_rows:
                lemmas_at.setdefault(row['ref'], set()).add(row['lemma'])
            for row in hebrew_rows:
                lemmas_at.setdefault(row['ref'], set()).update('H' + n for n in lexical_identities(row['lemmaRaw']))
        results += [cross_references(ref, root, wanted, lemmas_at) for ref in args.xref]
    supply = load_supply_words(root) if args.term else {}
    results += [dict(kind='term', term=word, found=True, owners=terms.get(term_key(word), []), supply=supply.get(term_key(word), [])) for word in args.term]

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
    # An identity that does not occur is a result. A reference that cannot be found, a term with two owners,
    # or an owned term that a supply rule reserves, is not.
    failed = any((r['kind'] in ('verse', 'xref') and not r['found'])
                 or (r['kind'] == 'term' and (len({owner['entry'] for owner in r['owners']}) > 1 or reserved_and_owned(r))) for r in results)
    return 1 if failed else 0


if __name__ == '__main__':
    import signal
    if hasattr(signal, 'SIGPIPE'):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # let `| head` end a long listing quietly
    sys.exit(main())
