"""P1-verified hybrid translation loop for Charis.

Splits translation into two layers:
1. Deterministic data & verification (this script):
   - `--packet <Book> <Chapter>` emits the exact OSHB morphemes, their decoded
     grammar, the allowed dict.json renderings/forms/alternates and the supply
     rules for a model to draft against.
   - `--verify <json>` runs two passes. The first mechanically enforces P1
     (reversible lexical equivalence): every unmarked English word traces to
     its exact source morpheme and an approved rendering/alternate/form in
     dict.json; every non-unrendered morpheme is accounted for once; every
     alternate selection is recorded as data. The second checks the supplied
     words, which are outside P1: each is marked, names a supply rule of
     dict.json and the source morpheme that triggers it, is a word that rule
     licenses, and meets the rule's check on that morpheme's OSHB tags unless
     the token records why it is an exception.
   - `--render <json> [--out <md>] [--check]` verifies and renders the readable
     Markdown draft with [supplied] brackets, an alternate-selection log and
     the supply rules used.
2. Model-assisted drafting + human review:
   - A model drafts the structured JSON (English word order, inflections from
     allowed forms, alternate selections), then adds the supplied words each
     rule allows, and this verifier checks both layers before human review.

The checks are mechanical. That a supplied word is licensed by a rule does not
show that the rule's trigger was read correctly, and a candidate rule is a
proposal: both stay human judgments.
"""
import argparse
import importlib.util
import json
import sys
import unicodedata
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


# Every key a token of a draft may carry. A key outside this list is refused, not ignored: a misspelt
# `punct` or `exception` would otherwise change what is printed, or what is checked, without a word.
TOKEN_KEYS = frozenset({'text', 'lead', 'punct', 'supplied', 'source', 'entry', 'alternate', 'rule', 'anchor', 'exception'})


def token_shape_error(tok):
    """What is wrong with a token's shape, apart from its text, or None.

    `lead` and `punct` are printed as they stand and are checked against nothing else, so they may hold
    punctuation marks only: a letter or a digit there would be an English word with no source and no
    mark (P1). The square bracket is kept for the mark of a supplied word.
    """
    unknown = sorted(set(tok) - TOKEN_KEYS)
    if unknown:
        return f"unknown token key(s): {', '.join(unknown)}"
    if 'supplied' in tok and not isinstance(tok['supplied'], bool):
        return f"supplied must be true or false, not {tok['supplied']!r}"
    for key in ('lead', 'punct'):
        if key not in tok:
            continue
        marks = tok[key]
        if not isinstance(marks, str) or any(mark in '[]' or not unicodedata.category(mark).startswith('P') for mark in marks):
            return f'{key} must be punctuation marks only (and no square bracket), not {marks!r}'
    return None


# OSHB morphology codes a supply rule may name (tool/glossary.schema.json, morphCondition). Only the seven
# standard Hebrew stems are named; any other stem, and every Aramaic stem, decodes to None and matches no
# stem condition.
POS = {'A': 'adjective', 'C': 'conjunction', 'D': 'adverb', 'N': 'noun', 'P': 'pronoun', 'R': 'preposition',
       'S': 'suffix', 'T': 'particle', 'V': 'verb'}
STEMS = {'q': 'qal', 'N': 'niphal', 'p': 'piel', 'P': 'pual', 'h': 'hiphil', 'H': 'hophal', 't': 'hithpael'}
CONJUGATIONS = {'p': 'perfect', 'q': 'sequential perfect', 'i': 'imperfect', 'w': 'sequential imperfect',
                'h': 'cohortative', 'j': 'jussive', 'v': 'imperative', 'r': 'participle active',
                's': 'participle passive', 'a': 'infinitive absolute', 'c': 'infinitive construct'}
STATES = {'a': 'absolute', 'c': 'construct', 'd': 'determined'}
NUMBERS = {'s': 'singular', 'p': 'plural', 'd': 'dual'}
FEATURES = ('pos', 'state', 'stem', 'conjugation', 'person', 'gender', 'number')


def morph_features(morphology, segment):
    """Decode one OSHB segment into the features a supply rule may name.

    `morphology` is the whole word's tag (language letter, then segments split by `/`); `segment` is the
    piece being described. `article` is a property of the word: it carries the article when it has the
    particle `Td` or a preposition tagged `Rd`, whose vowel holds it.
    """
    features = dict.fromkeys(FEATURES)
    language, segments = morphology[:1], morphology[1:].split('/') if morphology else []
    features['article'] = any(part in ('Td', 'Rd') for part in segments)
    if not segment:
        return features
    features['pos'] = POS.get(segment[0])
    rest = ''
    if segment[0] == 'V':
        features['stem'] = STEMS.get(segment[1:2]) if language == 'H' else None
        features['conjugation'] = CONJUGATIONS.get(segment[2:3])
        if segment[2:3] in ('r', 's'):  # a participle declines like a noun: gender, number, state
            rest = '-' + segment[3:6]
        elif segment[2:3] not in ('a', 'c'):  # a finite verb: person, gender, number
            rest = segment[3:6] + '-'
    elif segment[0] in ('N', 'A'):  # type, then gender, number, state
        rest = '-' + segment[2:5]
    elif segment[0] in ('P', 'S'):  # type, then person, gender, number
        rest = segment[2:5] + '-'
    rest = rest.ljust(4, '-')
    if rest[0] in ('1', '2', '3'):
        features['person'] = rest[0]
    if rest[1] in ('m', 'f', 'c', 'b'):
        features['gender'] = rest[1]
    features['number'] = NUMBERS.get(rest[2])
    features['state'] = STATES.get(rest[3])
    return features


def condition_holds(condition, features):
    """Every key of a morphCondition must hold; a listed key holds when the word has any of its values."""
    return all(features['article'] == wanted if key == 'article' else features.get(key) in wanted
               for key, wanted in condition.items())


def describe_features(features):
    named = [features[key] for key in ('pos', 'stem', 'conjugation', 'state') if features[key]]
    if features['person'] or features['number']:
        named.append(f"{features['person'] or ''}{features['gender'] or ''}{(features['number'] or '')[:1]}")
    named.append('with the article' if features['article'] else 'no article')
    return ', '.join(named)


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


def pronoun_terms(by_id, features):
    """Subject and object terms of the decided pronoun entries agreeing with a finite verb (P1).

    A pronoun entry is one whose lemma carries a suffix person-gender-number. Common gender, on the verb
    or on the pronoun, agrees with either gender. Returns the terms keyed by their normalized spelling.
    """
    if features['pos'] != 'verb' or not features['person']:
        return {}
    terms = {}
    for entry in by_id.values():
        for lemma in entry['lemmas']:
            pgn = lemma.get('suffix') or ''
            if len(pgn) != 3 or pgn[0] != features['person'] or NUMBERS.get(pgn[2]) != features['number']:
                continue
            if pgn[1] != features['gender'] and 'c' not in (pgn[1], features['gender']):
                continue
            if entry['status'] != 'decided':
                continue
            for term in (entry.get('rendering'), (entry.get('forms') or {}).get('object')):
                if term:
                    terms[_norm(term)] = term
    return terms


def check_supplied(tok, rules, morphemes, by_id):
    """Second pass: is this supplied word licensed by the supply rule it names?

    Returns (error, word, exception): one error message or None; the word as the rule or the lending
    entry spells it; and the recorded exception reason, when the rule's check on the anchor does not hold
    and the token says why the trigger holds all the same.
    """
    rule = rules.get(tok.get('rule')) if isinstance(tok.get('rule'), str) else None
    if rule is None:
        return (f"names no supply rule of dict.json ({tok.get('rule')!r}); a supplied word needs one" if tok.get('rule')
                else 'names no supply rule; a supplied word needs `rule` and `anchor`'), None, None
    anchor = morphemes.get(tok.get('anchor')) if isinstance(tok.get('anchor'), str) else None
    if anchor is None:
        return f"rule {rule['id']}: anchor {tok.get('anchor')!r} is not a rendered source morpheme of this verse", None, None
    features, text = anchor['features'], _norm(tok['text'])
    listed = next((w for w in rule['words'] if _norm(w['word']) == text), None)
    agreeing = pronoun_terms(by_id, features) if rule.get('agreement') == 'pronoun' else {}
    if listed is None and text not in agreeing:
        allowed = [w['word'] for w in rule['words']]
        if rule.get('agreement') == 'pronoun':
            allowed += sorted(agreeing.values()) or ['(no pronoun agrees with this anchor)']
        return f"rule {rule['id']} does not license {tok['text']!r} at {tok['anchor']} (licensed: {', '.join(allowed)})", None, None
    if listed is not None and listed.get('entry'):
        # A borrowed word is an entry's term in English text: only a decided term may stand there.
        lender = by_id.get(listed['entry']) or {}
        if lender.get('status') != 'decided':
            return f"rule {rule['id']}: {tok['text']!r} is borrowed from entry {listed['entry']!r}, which is not decided", None, None
        primary, alternates = entry_allowed_terms(lender)
        if text not in {_norm(term) for terms in (primary, *alternates.values()) for term in terms}:
            return f"rule {rule['id']}: {tok['text']!r} is not a decided term of entry {listed['entry']!r}, which it is borrowed from", None, None
    conditions = [c for c in (rule['check'], (listed or {}).get('when')) if c]
    failed = [c for c in conditions if not any(condition_holds(option, features) for option in c)]
    reason = tok.get('exception')
    if reason is not None and (not isinstance(reason, str) or not reason.strip() or '\n' in reason or '\r' in reason):
        return f"rule {rule['id']}: exception must say why the trigger holds, in one line", None, None
    if failed and not reason:
        return (f"rule {rule['id']}: the check does not hold for {tok['text']!r} at {tok['anchor']} "
                f"({anchor['default']}: {describe_features(features)}); fix the word or anchor, or record an `exception`"), None, None
    if reason and not failed:
        return (f"rule {rule['id']}: stale exception on {tok['text']!r} at {tok['anchor']}; "
                f"{'the check holds' if conditions else 'the rule has no check to except'}"), None, None
    return None, listed['word'] if listed else agreeing[text], reason if failed else None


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
                    'segment': piece.get('segment'),
                    'features': morph_features(row['morphology'], piece.get('segment')),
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

    rules = {r['id']: r for r in json.loads((root / 'dict.json').read_text(encoding='utf-8')).get('supply', [])}
    stats = {
        'verses': len(actual_verses),
        'sourceMorphemes': 0,
        'silentMarkers': sum(v['silentMarkers'] for v in expected_verses),
        'suppliedTokens': 0,
        'alternateSelections': [],
        'alternateCounts': Counter(),
        'supplyRules': {},
        'supplyExceptions': [],
    }

    for v_obj in actual_verses:
        ref = v_obj['ref']
        exp_map = {m['id']: m for m in expected_by_ref[ref]['morphemes']}
        tokens = v_obj.get('tokens')
        if not isinstance(tokens, list) or not tokens:
            errors.append(f'{ref}: tokens must be a non-empty list')
            continue

        seen_sources = set()
        seen_supplied = set()
        for t_idx, tok in enumerate(tokens):
            if not isinstance(tok, dict):
                errors.append(f'{ref}[{t_idx}]: token must be an object')
                continue
            text = tok.get('text')
            if not isinstance(text, str) or not text.strip():
                errors.append(f'{ref}[{t_idx}]: token text must be non-empty')
                continue
            shape = token_shape_error(tok)
            if shape:
                # Reported, and the token is still checked as what it claims to be, so that one fault is one error.
                errors.append(f'{ref}[{t_idx}] {text!r}: {shape}')

            if tok.get('supplied'):
                if 'source' in tok and tok['source'] is not None:
                    errors.append(f'{ref}[{t_idx}]: supplied token cannot reference a source morpheme')
                if 'entry' in tok and tok['entry'] is not None:
                    errors.append(f'{ref}[{t_idx}]: supplied token cannot reference a glossary entry')
                if tok.get('alternate') is not None:
                    errors.append(f'{ref}[{t_idx}]: supplied token cannot select an alternate')
                stats['suppliedTokens'] += 1
                error, word, exception = check_supplied(tok, rules, exp_map, by_id)
                if error:
                    errors.append(f'{ref}[{t_idx}] [{text}]: {error}')
                    continue
                key = (tok['rule'], tok['anchor'], _norm(text))
                if key in seen_supplied:
                    errors.append(f"{ref}[{t_idx}] [{text}]: rule {tok['rule']} already supplies this word at {tok['anchor']}")
                    continue
                seen_supplied.add(key)
                used = stats['supplyRules'].setdefault(tok['rule'], {'status': rules[tok['rule']]['status'], 'words': Counter()})
                used['words'][word] += 1
                if exception:
                    stats['supplyExceptions'].append((ref, text, tok['rule'], tok['anchor'], exp_map[tok['anchor']]['default'], exception))
                continue
            if any(tok.get(key) is not None for key in ('rule', 'anchor', 'exception')):
                errors.append(f'{ref}[{t_idx}]: only a supplied token names a rule, an anchor or an exception')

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


def group_tokens(tokens):
    """Group a verse's tokens for display: neighbouring supplied words share one bracket pair.

    Supplied neighbours are joined unless punctuation falls between them. Each group is a list of tokens;
    a sourced token is a group of one.
    """
    groups = []
    for tok in tokens:
        last = groups[-1] if groups else None
        if (tok.get('supplied') and last and last[-1].get('supplied')
                and not last[-1].get('punct') and not tok.get('lead')):
            last.append(tok)
        else:
            groups.append([tok])
    return groups


def format_verse_tokens(tokens, brackets=True):
    """Render a verse's token list to readable English, with [supplied] brackets unless told otherwise."""
    out = []
    for group in group_tokens(tokens):
        words = ' '.join(tok['text'] for tok in group)
        if brackets and group[0].get('supplied'):
            words = f'[{words}]'
        out.append(f"{group[0].get('lead', '')}{words}{group[-1].get('punct', '')}")
    return ' '.join(out)


def sourced_tokens(tokens):
    """The first layer alone: the tokens that have a source, in English order, without any supplied word.

    Punctuation that sat on a supplied word moves to its sourced neighbour, so the text keeps its
    sentence marks: opening marks go to the next sourced word, closing marks to the one before.
    """
    kept, lead = [], ''
    for tok in tokens:
        if tok.get('supplied'):
            if tok.get('punct') and kept:
                kept[-1]['punct'] = kept[-1].get('punct', '') + tok['punct']
            lead += tok.get('lead', '')
            continue
        tok = dict(tok)
        if lead:
            tok['lead'], lead = lead + tok.get('lead', ''), ''
        kept.append(tok)
    return kept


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
        'marked `[like this]` and is licensed by a supply rule of `dict.json`, checked against the OSHB '
        'tags of the source word that triggers it. Per-occurrence alternate selections, and the rule and '
        f'source word of each supplied word, are recorded as data in `{json_rel}`.',
        '',
    ]
    candidates = sorted(rule for rule, used in stats['supplyRules'].items() if used['status'] != 'decided')
    if candidates:
        lines += [
            f"**{len(candidates)} of the {len(stats['supplyRules'])} supply rules used here are candidates, not "
            f"approved:** {', '.join(f'`{rule}`' for rule in candidates)}. The words they supply are proposals.",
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
        f"- **Supplied English words (`[bracketed]`)**: {stats['suppliedTokens']}, each licensed by a supply rule "
        f"({len(stats['supplyExceptions'])} by a recorded exception to the rule's check)",
        f"- **Recorded alternate selections**: {len(stats['alternateSelections'])}",
        '',
    ]
    if stats['supplyRules']:
        lines += [
            '### Supply rules used',
            '',
            'The second pass: what each rule supplied. A rule\'s wording, check and open questions are in '
            '`docs/GLOSSARY.md`; that a word passes the check does not show the rule was read rightly.',
            '',
            '| Rule | Status | Words supplied |',
            '|---|---|---|',
        ]
        for rule in sorted(stats['supplyRules']):
            used = stats['supplyRules'][rule]
            words = ', '.join(f'{word} {count}' for word, count in sorted(used['words'].items(), key=lambda item: (-item[1], item[0])))
            lines.append(f"| `{rule}` | {used['status']} | {sum(used['words'].values())}: {words} |")
        lines.append('')
    if stats['supplyExceptions']:
        lines += [
            '### Exceptions to a rule\'s check',
            '',
            'Each of these supplied words fails its rule\'s check on the OSHB tags and records why the trigger '
            'holds all the same. They need a human eye.',
            '',
            '| Verse | Word | Rule | Anchor | Reason |',
            '|---|---|---|---|---|',
        ]
        for ref, text, rule, anchor, word, reason in stats['supplyExceptions']:
            # The reason is free text: a bar in it would end the table cell.
            cell = reason.replace('|', '\\|')
            lines.append(f'| `{ref}` | [{text}] | `{rule}` | `{anchor}` {word} | {cell} |')
        lines.append('')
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
        rules = json.loads((root / 'dict.json').read_text(encoding='utf-8')).get('supply', [])
        print(json.dumps({'book': book, 'chapter': chapter, 'supplyRules': rules, 'verses': verses}, ensure_ascii=False, indent=2))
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
            f"{len(stats['alternateSelections'])} alternate selections; supply pass: {stats['suppliedTokens']} supplied "
            f"words under {len(stats['supplyRules'])} rules, {len(stats['supplyExceptions'])} exceptions"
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
