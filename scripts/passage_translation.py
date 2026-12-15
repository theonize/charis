"""Mechanical test translation of a Hebrew passage from dict.json. Not Charis text.

  npm run translate            regenerate docs/translation/GENESIS-1.md
  npm run translate -- --check fail if it is stale

Rules for this draft, as the author set them on 2026-12-01:
- Source order, one output per source morpheme (prefix, word, suffix).
- A morpheme with a glossary rendering is shown in English; anything else is shown in the original.
- No English is supplied for what the source does not have.
Per-occurrence selection is not recorded yet: an entry with alternates shows its primary rendering,
and the page lists where that happened.
"""
import argparse
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PASSAGES = {'docs/translation/GENESIS-1.md': ('Gen', 1, 'Genesis 1')}
COMPONENT = re.compile(r'(\d+)(?: ([a-z]))?(\+)?')
ACCENTS = re.compile('[֑-ֽ֯]')  # cantillation and meteg; vowel points are kept


def _research():
    spec = importlib.util.spec_from_file_location('passage_research', Path(__file__).with_name('passage_research.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def glossary_index(dictionary):
    """OSHB identity (H2617 or H2617a), or prefix:<marker>, -> entry."""
    index = {}
    for e in dictionary['entries']:
        for l in e['lemmas']:
            if l['lang'] in ('heb', 'arc'):
                if l.get('strongs'):
                    index[l['strongs']] = e
                if l.get('prefix'):
                    index['prefix:' + l['prefix']] = e
                if l.get('suffix'):
                    index['suffix:' + l['suffix']] = e
    return index


def render_morpheme(component, segment, surface, index):
    """English for one lexical component, or None when the glossary has nothing for it."""
    match = COMPONENT.fullmatch(component)
    if match:
        number, letter = match.group(1), match.group(2) or ''
        entry = index.get(f'H{number}{letter}') or index.get(f'H{number}')
    else:
        entry = index.get('prefix:' + component)
    if not entry or not entry['rendering']:
        return None, entry
    word = entry['rendering']
    # The only inflection applied: a plural noun takes the entry's listed plural, when it has one.
    if segment[:1] == 'N' and len(segment) > 3 and segment[3] == 'p' and entry['forms'].get('plural'):
        word = entry['forms']['plural']
    return word, entry


def render_token(row, index):
    """Output pieces for one source word, plus notes on how each was produced.

    Each piece carries its Hebrew (`original`) and the OSHB morphology segment it stands for (`segment`); the article heard only
    in a preposition's vowel is its own piece and takes the article's tag, Td.
    """
    components = row['lemmaRaw'].split('/') if row['lemmaRaw'] else []
    segments = row['morphology'][1:].split('/') if row['morphology'] else []
    surfaces = row['surface'].split('/')
    pieces = []
    for position, surface in enumerate(surfaces):
        original = ACCENTS.sub('', surface)
        if position < len(components):
            segment = segments[position] if position < len(segments) else ''
            word, entry = render_morpheme(components[position], segment, surface, index)
            if entry and entry.get('mode') == 'unrendered':  # a marker with no English counterpart produces nothing (P1)
                pieces.append(dict(text='', original=original, english=False, component=components[position], entry=entry['id'],
                                   status=None, alternates=False, silent=True, segment=segment))
                continue
            pieces.append(dict(text=word or original, original=original, english=bool(word), component=components[position],
                               entry=entry['id'] if entry else None,
                               status=entry['status'] if entry and word else None,
                               alternates=bool(entry and word and entry.get('alternates')), segment=segment))
            # A preposition whose vowel carries the article (OSHB "Rd"): the article is in the source (P1).
            article = index.get('prefix:d')
            if segment == 'Rd' and word and article and article['rendering']:
                pieces.append(dict(text=article['rendering'], original=original, english=True, component='d', entry=article['id'],
                                   status=article['status'], alternates=False, segment='Td'))
        else:  # a suffix: morphology without a lemma component
            segment = segments[position] if position < len(segments) else ''
            entry = index.get('suffix:' + segment[2:]) if segment.startswith('Sp') else None
            word = None
            if entry and entry['rendering']:
                # P1: the case is read from the host: possessive on a noun, object on anything else.
                host = segments[position - 1][:1] if position else ''
                word = entry['forms'].get('possessive' if host == 'N' else 'object') or entry['rendering']
            pieces.append(dict(text=word or original, original=original, english=bool(word), component=None, entry=entry['id'] if entry else None,
                               status=entry['status'] if word else None, alternates=False, segment=segment))
    return pieces


def build(root=ROOT):
    research = _research()
    dictionary = json.loads((root / 'dict.json').read_text(encoding='utf-8'))
    index = glossary_index(dictionary)
    artifacts = {}
    for path, (book, chapter, title) in PASSAGES.items():
        rows = research.parse_tokens((root / 'data/sources/oshb/wlc' / f'{book}.xml').read_text(encoding='utf-8'), book)
        verses = {}
        for row in rows:
            _, c, v = row['ref'].split('.')
            if int(c) == chapter:
                verses.setdefault(int(v), []).append(row)
        counts, missing, alternates, candidates = Counter(), Counter(), Counter(), Counter()
        lines = [f'# {title} — mechanical test draft', '',
                 '> Generated from dict.json by `npm run translate`. Do not edit this file.', '',
                 '**Not Charis text.** A test of the translation pipeline. Each source morpheme (prefix, word or suffix) '
                 'is shown in English where the glossary has a rendering for it, and in Hebrew where it does not. No English '
                 'is supplied for anything the source lacks, so the lines are not meant to read as English sentences. '
                 'Renderings marked with * are candidates, not decided. Only one inflection is applied: a plural noun takes '
                 "its entry's listed plural. Verb inflection, prefixes and suffixes have no rules yet.", '']
        for verse in sorted(verses):
            out = []
            for row in verses[verse]:
                pieces = render_token(row, index)
                for piece in pieces:
                    counts['silent' if piece.get('silent') else 'english' if piece['english'] else 'original'] += 1
                    if not piece['english'] and not piece.get('silent'):
                        missing[piece['component'] or 'suffix'] += 1
                    if piece['alternates']:
                        alternates[piece['entry']] += 1
                    if piece['status'] == 'candidate':
                        candidates[piece['entry']] += 1
                out.append(' '.join(p['text'] + ('*' if p['status'] == 'candidate' else '') for p in pieces if p['text']))
            lines += [f'**{chapter}:{verse}** ' + ' '.join(w for w in out if w), '']
        total = sum(counts.values())
        lines += ['## Coverage', '',
                  f"{total} morphemes: {counts['english']} in English, {counts['original']} in Hebrew, {counts['silent']} markers with no English counterpart.", '',
                  '| Shown in Hebrew | Morphemes |', '|---|---:|']
        for component, n in missing.most_common():
            name = 'suffix (no lemma)' if component == 'suffix' else f'`{component}`' + (' (prefix)' if not COMPONENT.fullmatch(component) else '')
            lines.append(f'| {name} | {n} |')
        lines += ['', '## Primary rendering used where an entry has alternates', '',
                  'Per-occurrence selection is not recorded yet (P1), so these occurrences show the primary rendering.', '']
        lines += [f'- {entry}: {n}' for entry, n in sorted(alternates.items())] or ['- None.']
        lines += ['', '## Candidate renderings used', '']
        lines += [f'- {entry}: {n}' for entry, n in sorted(candidates.items())] or ['- None.']
        lines.append('')
        artifacts[path] = '\n'.join(lines)
    return artifacts


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail rather than write if the draft is stale')
    args = parser.parse_args(argv)
    stale = []
    for relative, content in build(root).items():
        path = root / relative
        if args.check:
            if not path.exists() or path.read_text(encoding='utf-8') != content:
                stale.append(relative)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8')
    if stale:
        print('Stale translation draft: ' + ', '.join(stale) + '; run npm run translate', file=sys.stderr)
        return 1
    print(f"translation draft: {len(PASSAGES)} passage(s) {'checked' if args.check else 'generated'}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
