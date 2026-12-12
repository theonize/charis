"""P1-verified hybrid translation loop for Charis.

Splits translation into two layers:
1. Deterministic data & verification (this script):
   - `--packet <Book> <Chapter>` emits the exact OSHB morphemes and allowed
     dict.json renderings/forms/alternates for a model to draft against.
   - `--verify <json>` mechanically enforces P1 (reversible lexical equivalence):
     every unmarked English word traces to its exact source morpheme and an
     approved rendering/alternate/form in dict.json; every non-unrendered
     morpheme is accounted for once; every supplied word is explicitly marked;
     every alternate selection is recorded as data.
   - `--render <json> [--out <md>] [--check]` verifies and renders the readable
     Markdown draft with [supplied] brackets and an alternate-selection log.
2. Model-assisted drafting + human review:
   - A model drafts the structured JSON (English word order, inflections from
     allowed forms, [supplied] tokens, alternate selections) and this verifier
     proves P1 compliance before human review.
"""
import argparse
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HYBRID_PASSAGES = {
    'data/translation/gen-1.json': 'docs/translation/GENESIS-1-HYBRID.md',
}


def _load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _norm(word):
    return ' '.join(word.strip().lower().split())


def entry_allowed_terms(entry):
    """Return (primary_terms, {alt_rendering: alt_terms}) for a dict.json entry.

    Only decided alternates are included; candidate alternates cannot be used.
    """
    primary = []
    if entry.get('rendering'):
        primary.append(entry['rendering'])
        for v in (entry.get('forms') or {}).values():
            if v and v not in primary:
                primary.append(v)
    alternates = {}
    for alt in entry.get('alternates') or []:
        if alt.get('status') != 'decided':
            continue
        terms = [alt['rendering']]
        for v in (alt.get('forms') or {}).values():
            if v and v not in terms:
                terms.append(v)
        alternates[alt['rendering']] = terms
    return primary, alternates


def extract_chapter_morphemes(book, chapter, root=ROOT):
    """Extract ordered non-silent OSHB morphemes for every verse of a chapter."""
    research = _load_module('passage_research', 'passage_research.py')
    pt = _load_module('passage_translation', 'passage_translation.py')
    dictionary = json.loads((root / 'dict.json').read_text(encoding='utf-8'))
    by_id = {e['id']: e for e in dictionary['entries']}
    index = pt.glossary_index(dictionary)

    rows = research.parse_tokens((root / 'data/sources/oshb/wlc' / f'{book}.xml').read_text(encoding='utf-8'), book)
    verses = {}
    for row in rows:
        _, c, v = row['ref'].split('.')
        if int(c) == chapter:
            verses.setdefault(int(v), []).append(row)

    out = []
    for verse_num in sorted(verses):
        ref = f'{book}.{chapter}.{verse_num}'
        morphemes = []
        silent_count = 0
        for w_idx, row in enumerate(verses[verse_num], start=1):
            pieces = pt.render_token(row, index)
            m_idx = 0
            for piece in pieces:
                if piece.get('silent'):
                    silent_count += 1
                    continue
                entry_id = piece.get('entry')
                entry = by_id.get(entry_id) if entry_id else None
                primary, alternates = entry_allowed_terms(entry) if entry else ([], {})
                morphemes.append({
                    'id': f'{w_idx}:{m_idx}',
                    'entry': entry_id,
                    'status': entry['status'] if entry else None,
                    'default': piece['text'],
                    'component': piece.get('component'),
                    'morphology': row['morphology'],
                    'surface': row['surface'],
                    'allowed': primary,
                    'alternates': alternates,
                })
                m_idx += 1
        out.append({
            'ref': ref,
            'verse': verse_num,
            'silentMarkers': silent_count,
            'morphemes': morphemes,
        })
    return out, by_id


def verify_translation(data, root=ROOT):
    """Mechanically verify a hybrid translation JSON against OSHB and dict.json.

    Returns (errors, stats).
    """
    errors = []
    book = data.get('book')
    chapter = data.get('chapter')
    if not book or not isinstance(chapter, int):
        return ['Missing or invalid top-level book/chapter'], {}

    expected_verses, by_id = extract_chapter_morphemes(book, chapter, root)
    expected_by_ref = {v['ref']: v for v in expected_verses}
    actual_verses = data.get('verses')
    if not isinstance(actual_verses, list):
        return ['Missing or invalid top-level verses array'], {}

    actual_refs = [v.get('ref') for v in actual_verses]
    expected_refs = [v['ref'] for v in expected_verses]
    if actual_refs != expected_refs:
        missing = [r for r in expected_refs if r not in actual_refs]
        extra = [r for r in actual_refs if r not in expected_refs]
        if missing:
            errors.append(f'Missing verses: {", ".join(missing)}')
        if extra:
            errors.append(f'Unexpected verses: {", ".join(extra)}')
        if not missing and not extra:
            errors.append('Verses are out of canonical order')
        return errors, {}

    stats = {
        'verses': len(actual_verses),
        'sourceMorphemes': 0,
        'silentMarkers': sum(v['silentMarkers'] for v in expected_verses),
        'suppliedTokens': 0,
        'alternateSelections': [],
        'alternateCounts': Counter(),
    }

    for v_obj in actual_verses:
        ref = v_obj['ref']
        exp_map = {m['id']: m for m in expected_by_ref[ref]['morphemes']}
        tokens = v_obj.get('tokens')
        if not isinstance(tokens, list) or not tokens:
            errors.append(f'{ref}: tokens must be a non-empty list')
            continue

        seen_sources = set()
        for t_idx, tok in enumerate(tokens):
            if not isinstance(tok, dict):
                errors.append(f'{ref}[{t_idx}]: token must be an object')
                continue
            text = tok.get('text')
            if not isinstance(text, str) or not text.strip():
                errors.append(f'{ref}[{t_idx}]: token text must be non-empty')
                continue

            if tok.get('supplied'):
                if 'source' in tok and tok['source'] is not None:
                    errors.append(f'{ref}[{t_idx}]: supplied token cannot reference a source morpheme')
                if 'entry' in tok and tok['entry'] is not None:
                    errors.append(f'{ref}[{t_idx}]: supplied token cannot reference a glossary entry')
                stats['suppliedTokens'] += 1
                continue

            src = tok.get('source')
            entry_id = tok.get('entry')
            if src not in exp_map:
                errors.append(f'{ref}[{t_idx}]: unknown or silent source morpheme {src!r}')
                continue
            if src in seen_sources:
                errors.append(f'{ref}[{t_idx}]: duplicate source morpheme {src!r}')
                continue
            seen_sources.add(src)
            stats['sourceMorphemes'] += 1

            exp_m = exp_map[src]
            if exp_m['entry'] is None:
                errors.append(f'{ref}[{t_idx}] ({src}): source morpheme has no dict.json entry')
                continue
            if entry_id != exp_m['entry']:
                errors.append(f'{ref}[{t_idx}] ({src}): entry {entry_id!r} does not match owning entry {exp_m["entry"]!r}')
                continue

            entry = by_id[entry_id]
            if entry['status'] != 'decided':
                errors.append(f'{ref}[{t_idx}] ({src}): entry {entry_id!r} is {entry["status"]!r}, not decided')
                continue

            alt_choice = tok.get('alternate')
            if alt_choice is not None:
                if alt_choice not in exp_m['alternates']:
                    errors.append(f'{ref}[{t_idx}] ({src}): alternate {alt_choice!r} is not a decided alternate of {entry_id!r}')
                    continue
                allowed_norm = {_norm(w) for w in exp_m['alternates'][alt_choice]}
                if _norm(text) not in allowed_norm:
                    errors.append(f'{ref}[{t_idx}] ({src}): text {text!r} is not an allowed form of alternate {alt_choice!r} on {entry_id!r} (allowed: {exp_m["alternates"][alt_choice]})')
                    continue
                stats['alternateSelections'].append((ref, src, entry_id, alt_choice, text))
                stats['alternateCounts'][f'{entry_id} → {alt_choice}'] += 1
            else:
                allowed_norm = {_norm(w) for w in exp_m['allowed']}
                if _norm(text) not in allowed_norm:
                    errors.append(f'{ref}[{t_idx}] ({src}): text {text!r} is not an allowed primary form of {entry_id!r} (allowed: {exp_m["allowed"]})')
                    continue

        missing_src = [mid for mid in exp_map if mid not in seen_sources]
        if missing_src:
            errors.append(f'{ref}: dropped source morpheme(s): {", ".join(missing_src)}')

    return errors, stats


def format_verse_tokens(tokens):
    """Render a verse's token list to readable English with [supplied] brackets."""
    out = []
    for tok in tokens:
        lead = tok.get('lead', '')
        punct = tok.get('punct', '')
        word = f"[{tok['text']}]" if tok.get('supplied') else tok['text']
        out.append(f'{lead}{word}{punct}')
    return ' '.join(out)


def render_markdown(data, stats, json_rel):
    title = data.get('title') or f"{data['book']} {data['chapter']}"
    status = data.get('status', 'draft')
    lines = [
        f'# {title} — P1-verified hybrid translation ({status})',
        '',
        f'> Generated from `{json_rel}` and `dict.json` by `npm run translate:hybrid`. Do not edit this file.',
        '',
        '**Draft for human review (not published Charis text).** Every unmarked English word below is '
        'mechanically verified against `dict.json` and OSHB under **P1** (reversible lexical equivalence): '
        'each traces to exactly one source morpheme using only its approved rendering, approved alternate, '
        'or listed grammatical form. Every word supplied for English syntax without a source morpheme is '
        'marked `[like this]`. Per-occurrence alternate selections are recorded as data in '
        f'`{json_rel}`.',
        '',
    ]
    chapter = data['chapter']
    for v_obj in data['verses']:
        _, _, vnum = v_obj['ref'].split('.')
        lines.append(f"**{chapter}:{vnum}** {format_verse_tokens(v_obj['tokens'])}")
        lines.append('')

    lines += [
        '## P1 Verification Summary',
        '',
        f"- **Verses verified**: {stats['verses']}",
        f"- **Source morphemes verified**: {stats['sourceMorphemes']} (100% covered, 0 dropped, 0 unapproved terms)",
        f"- **Unrendered source markers (P1)**: {stats['silentMarkers']} (e.g. `et` H853)",
        f"- **Supplied English tokens (`[bracketed]`)**: {stats['suppliedTokens']}",
        f"- **Recorded alternate selections**: {len(stats['alternateSelections'])}",
        '',
    ]
    if stats['alternateSelections']:
        lines += [
            '### Alternate selections recorded',
            '',
            '| Verse | Morpheme | Entry | Alternate | Surface |',
            '|---|---|---|---|---|',
        ]
        for ref, src, entry_id, alt_choice, text in stats['alternateSelections']:
            lines.append(f'| `{ref}` | `{src}` | `{entry_id}` | `{alt_choice}` | {text} |')
        lines.append('')
    return '\n'.join(lines)


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet', nargs=2, metavar=('BOOK', 'CHAPTER'), help='emit source morpheme packet JSON')
    parser.add_argument('--verify', metavar='JSON', help='verify one hybrid translation JSON file')
    parser.add_argument('--render', metavar='JSON', help='verify and render one hybrid translation JSON to Markdown')
    parser.add_argument('--out', metavar='MD', help='output Markdown path for --render')
    parser.add_argument('--check', action='store_true', help='verify all registered hybrid passages and fail if stale')
    args = parser.parse_args(argv)

    if args.packet:
        book, chapter = args.packet[0], int(args.packet[1])
        verses, _ = extract_chapter_morphemes(book, chapter, root)
        print(json.dumps({'book': book, 'chapter': chapter, 'verses': verses}, ensure_ascii=False, indent=2))
        return 0

    if args.verify:
        path = Path(args.verify)
        data = json.loads(path.read_text(encoding='utf-8'))
        errors, stats = verify_translation(data, root)
        if errors:
            for err in errors:
                print(f'ERROR: {err}', file=sys.stderr)
            print(f'P1 verify FAILED: {len(errors)} error(s)', file=sys.stderr)
            return 1
        print(
            f"P1 verify PASS: {stats['verses']} verses, {stats['sourceMorphemes']} source morphemes, "
            f"{stats['suppliedTokens']} supplied tokens, {len(stats['alternateSelections'])} alternate selections"
        )
        return 0

    if args.render:
        path = Path(args.render)
        data = json.loads(path.read_text(encoding='utf-8'))
        errors, stats = verify_translation(data, root)
        if errors:
            for err in errors:
                print(f'ERROR: {err}', file=sys.stderr)
            return 1
        rel = str(path.relative_to(root)) if path.is_absolute() and path.is_relative_to(root) else str(path)
        md = render_markdown(data, stats, rel)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(md, encoding='utf-8')
            print(f'hybrid translation: wrote {out_path}')
        else:
            print(md)
        return 0

    # Default or --check: process all registered HYBRID_PASSAGES
    stale = []
    for json_rel, md_rel in HYBRID_PASSAGES.items():
        json_path = root / json_rel
        md_path = root / md_rel
        if not json_path.exists():
            print(f'Missing hybrid translation data: {json_rel}', file=sys.stderr)
            return 1
        data = json.loads(json_path.read_text(encoding='utf-8'))
        errors, stats = verify_translation(data, root)
        if errors:
            for err in errors:
                print(f'ERROR ({json_rel}): {err}', file=sys.stderr)
            return 1
        md = render_markdown(data, stats, json_rel)
        if args.check:
            if not md_path.exists() or md_path.read_text(encoding='utf-8') != md:
                stale.append(md_rel)
        else:
            md_path.parent.mkdir(parents=True, exist_ok=True)
            md_path.write_text(md, encoding='utf-8')
    if stale:
        print('Stale hybrid translation: ' + ', '.join(stale) + '; run npm run translate:hybrid', file=sys.stderr)
        return 1
    print(f"hybrid translation: {len(HYBRID_PASSAGES)} passage(s) verified and {'checked' if args.check else 'generated'}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
