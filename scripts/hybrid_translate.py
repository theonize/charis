"""P1-verified hybrid translation loop for Charis.

Splits translation into two layers:
1. Deterministic data & verification (this script):
   - `--packet <Book> <Chapter>` emits the exact OSHB morphemes, their decoded
     grammar, the allowed dict.json renderings/forms/alternates and the supply
     rules for a model to draft against.
   - `--verify <json>` runs two passes. The first mechanically enforces P1
     (reversible lexical equivalence): every unmarked English word traces to
     its exact source morpheme and a rendering/alternate/form in dict.json;
     every non-unrendered morpheme is accounted for once; every alternate
     selection is recorded as data. A term not yet approved may be tried, and
     is recorded as such. The second checks the supplied
     words, which are outside P1: each is marked, names a supply rule of
     dict.json and the source morpheme that triggers it, is a word that rule
     licenses, and meets the rule's check on that morpheme's OSHB tags unless
     the token records why it is an exception.
   - `--render <json> [--track <track>] [--out <md>]` verifies and renders one
     track of the draft as readable Markdown, with [supplied] brackets.
   One draft gives two tracks. The pre-reading track uses the whole glossary,
   with what is not approved in italics, so that it can be judged in context.
   The final track uses approved terms and rules only. Approving something in
   dict.json moves it into the final track without an edit to the draft.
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
import itertools
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HYBRID_PASSAGES = {
    'data/translation/gen-1.json': 'docs/translation/GENESIS-1',
}
TRACKS = {'pre-reading': '-PREREADING.md', 'final': '-FINAL.md'}


def _load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _norm(word):
    return ' '.join(word.strip().lower().split())


# Every key a token of a draft may carry. A key outside this list is refused, not ignored: a misspelt
# `punct` or `exception` would otherwise change what is printed, or what is checked, without a word.
TOKEN_KEYS = frozenset({'text', 'lead', 'punct', 'supplied', 'source', 'entry', 'alternate', 'rule', 'anchor', 'exception',
                        'approved', 'why'})


def token_shape_error(tok):
    """What is wrong with a token's shape, apart from its text, or None.

    `lead` and `punct` are printed as they stand and are checked against nothing else, so they may hold
    punctuation marks only: a letter or a digit there would be an English word with no source and no
    mark (P1). The square bracket is kept for the mark of a supplied word, and the characters that set or
    escape Markdown emphasis for the mark of an unapproved one.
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
        if not isinstance(marks, str) or any(mark in '[]*_\\' or not unicodedata.category(mark).startswith('P') for mark in marks):
            return f'{key} must be punctuation marks only (and no square bracket, asterisk, underscore or backslash), not {marks!r}'
        if key == 'punct' and '(' in marks:  # `[was](` would open a Markdown link and hide the brackets
            return 'punct cannot hold an opening parenthesis; put it in the lead of the next word'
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


def chain_ends_with_article(morphologies, start):
    """Whether the construct chain that opens at word `start` of a verse ends in a word with the article.

    Hebrew writes the article of a definite chain once, on its last word. The chain runs on while each word
    is in the construct state. A suffix, a preposition or a conjunction closes it. Only a written article
    counts: a name has one in the cave of the Machpelah (Gen.23.9) and none in the land of Egypt.
    """
    for index in range(start, len(morphologies)):
        segments = morphologies[index][1:].split('/')
        if index > start:
            if segments[0][:1] in ('C', 'R'):
                return False
            if 'Td' in segments:
                return True
        if morph_features(morphologies[index], segments[-1])['state'] != 'construct':
            return False
    return False


def condition_holds(condition, features):
    """Every key of a morphCondition must hold; a listed key holds when the word has any of its values."""
    return all(features.get(key, False) == wanted if isinstance(wanted, bool) else features.get(key) in wanted
               for key, wanted in condition.items())


def describe_features(features):
    named = [features[key] for key in ('pos', 'stem', 'conjugation', 'state') if features[key]]
    if features['person'] or features['number']:
        named.append(f"{features['person'] or ''}{features['gender'] or ''}{(features['number'] or '')[:1]}")
    named.append('with the article' if features['article'] else 'no article')
    if features['state'] == 'construct' and 'chainArticle' in features:
        named.append(f"chain ends {'with' if features['chainArticle'] else 'without'} the article")
    return ', '.join(named)


def entry_allowed_terms(entry, status='decided'):
    """Return (primary_terms, {alt_rendering: alt_terms}) for a dict.json entry.

    Only alternates of the given status are included: decided ones, unless the candidates are asked for.
    """
    primary = []
    if entry.get('rendering'):
        primary.append(entry['rendering'])
        for v in (entry.get('forms') or {}).values():
            if v and v not in primary:
                primary.append(v)
    alternates = {}
    for alt in entry.get('alternates') or []:
        if alt.get('status') != status:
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
    if any('chainArticle' in option for c in failed for option in c):
        # Read off the written article, so there is no judgement for an exception to record.
        return (f"rule {rule['id']}: {tok['text']!r} at {tok['anchor']} needs a construct chain that ends with the article "
                f"({anchor['default']}: {describe_features(features)}); no exception is allowed"), None, None
    if failed and not reason:
        return (f"rule {rule['id']}: the check does not hold for {tok['text']!r} at {tok['anchor']} "
                f"({anchor['default']}: {describe_features(features)}); fix the word or anchor, or record an `exception`"), None, None
    if reason and not failed:
        return (f"rule {rule['id']}: stale exception on {tok['text']!r} at {tok['anchor']}; "
                f"{'the check holds' if conditions else 'the rule has no check to except'}"), None, None
    return None, listed['word'] if listed else agreeing[text], reason if failed else None


def token_standing(tok, by_id, rules):
    """'approved', 'candidate' or 'missing': whether the author has decided what this token shows."""
    if tok.get('supplied'):
        return 'approved' if rules[tok['rule']]['status'] == 'decided' else 'candidate'
    entry = by_id.get(tok.get('entry'))
    if not entry or not entry.get('rendering'):
        return 'missing'
    if entry['status'] != 'decided':
        return 'candidate'
    if tok.get('alternate') is None or tok['alternate'] in entry_allowed_terms(entry)[1]:
        return 'approved'
    return 'candidate'


def without_candidate_alternates(tokens, by_id):
    """The tokens with each proposed choice undone: a candidate alternate gives way to the approved term it names."""
    out = []
    for tok in tokens:
        if tok.get('alternate') is not None and tok['alternate'] not in entry_allowed_terms(by_id[tok['entry']])[1]:
            tok = {**{k: v for k, v in tok.items() if k not in ('alternate', 'approved', 'why')}, 'text': tok['approved']}
        out.append(tok)
    return out


def final_tokens(tokens, by_id, rules, originals):
    """The final track: approved terms and rules only.

    A word whose entry is not decided shows as its Hebrew (`originals`, by morpheme id); a word supplied
    under a candidate rule is left out.
    """
    kept = drop_tokens(without_candidate_alternates(tokens, by_id),
                       lambda tok: tok.get('supplied') and token_standing(tok, by_id, rules) != 'approved')
    return [tok if token_standing(tok, by_id, rules) == 'approved' else {**tok, 'text': originals[tok['source']]} for tok in kept]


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
            chain_article = chain_ends_with_article([r['morphology'] for r in verses[verse_num]], w_idx - 1)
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
                    'original': piece['original'],
                    'component': piece.get('component'),
                    'morphology': row['morphology'],
                    'segment': piece.get('segment'),
                    'features': {**morph_features(row['morphology'], piece.get('segment')), 'chainArticle': chain_article},
                    'surface': row['surface'],
                    'allowed': primary,
                    'alternates': alternates,
                    'candidateAlternates': entry_allowed_terms(entry, 'candidate')[1] if entry else {},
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
        'unapproved': [],
        'missing': [],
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
            if text != ' '.join(text.split()):
                errors.append(f'{ref}[{t_idx}] {text!r}: text must have single spaces and none at its ends')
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
                if any(tok.get(key) is not None for key in ('alternate', 'approved', 'why')):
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
            if entry_id != exp_m['entry']:
                errors.append(f'{ref}[{t_idx}] ({src}): entry {entry_id!r} does not match owning entry {exp_m["entry"]!r}')
                continue

            alt_choice = tok.get('alternate')
            if not exp_m['allowed']:
                # No English yet: no entry, or an entry without a rendering. The Hebrew stands in its place.
                if text != exp_m['original'] or any(tok.get(key) is not None for key in ('alternate', 'approved', 'why')):
                    errors.append(f'{ref}[{t_idx}] ({src}): the glossary has no rendering here, so the text must be the Hebrew {exp_m["original"]!r} with no alternate, not {text!r}')
                    continue
                stats['missing'].append((ref, src, entry_id, exp_m['original']))
                continue

            if alt_choice is None and any(tok.get(key) is not None for key in ('approved', 'why')):
                errors.append(f'{ref}[{t_idx}] ({src}): only a token that selects an alternate names an approved term or a reason')
                continue
            if alt_choice is not None:
                tried = alt_choice in exp_m['candidateAlternates']
                terms = exp_m['candidateAlternates' if tried else 'alternates'].get(alt_choice)
                if terms is None:
                    errors.append(f'{ref}[{t_idx}] ({src}): alternate {alt_choice!r} is not an alternate of {entry_id!r}')
                    continue
                if _norm(text) not in {_norm(w) for w in terms}:
                    errors.append(f'{ref}[{t_idx}] ({src}): text {text!r} is not an allowed form of alternate {alt_choice!r} on {entry_id!r} (allowed: {terms})')
                    continue
                # A candidate alternate needs both; once it is decided they may stay, so that approval needs no edit here.
                approved, why = tok.get('approved'), tok.get('why')
                if (tried or approved is not None) and (not isinstance(approved, str) or _norm(approved) not in {_norm(w) for w in exp_m['allowed']}):
                    errors.append(f'{ref}[{t_idx}] ({src}): candidate alternate {alt_choice!r} needs `approved`, the primary term of {entry_id!r} it would replace (allowed: {exp_m["allowed"]})')
                    continue
                if (tried or why is not None) and (not isinstance(why, str) or not why.strip() or '\n' in why or '\r' in why):
                    errors.append(f'{ref}[{t_idx}] ({src}): candidate alternate {alt_choice!r} needs `why`, the reason for trying it here, in one line')
                    continue
                stats['alternateSelections'].append((ref, src, entry_id, alt_choice, text))
                stats['alternateCounts'][f'{entry_id} → {alt_choice}'] += 1
            else:
                allowed_norm = {_norm(w) for w in exp_m['allowed']}
                if _norm(text) not in allowed_norm:
                    errors.append(f'{ref}[{t_idx}] ({src}): text {text!r} is not an allowed primary form of {entry_id!r} (allowed: {exp_m["allowed"]})')
                    continue
            if token_standing(tok, by_id, rules) != 'approved':
                stats['unapproved'].append({'ref': ref, 'source': src, 'entry': entry_id, 'text': text, 'approved': tok.get('approved'),
                                            'why': tok.get('why'), 'original': exp_m['original'], 'undecidedEntry': exp_m['status'] != 'decided',
                                            'others': [a for a in exp_m['candidateAlternates'] if a != alt_choice]})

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


def format_verse_tokens(tokens, brackets=True, italic=lambda tok: False):
    """Render a verse's token list to readable English, with [supplied] brackets unless told otherwise.

    Words for which `italic` holds are set in Markdown italics, neighbours in one bracket pair together.
    """
    out = []
    for group in group_tokens(tokens):
        runs = [(slanted, ' '.join(tok['text'] for tok in run)) for slanted, run in itertools.groupby(group, key=lambda tok: bool(italic(tok)))]
        words = ' '.join(f'*{run}*' if slanted else run for slanted, run in runs)
        if brackets and group[0].get('supplied'):
            words = f'[{words}]'
        out.append(f"{group[0].get('lead', '')}{words}{group[-1].get('punct', '')}")
    return ' '.join(out)


def sourced_tokens(tokens):
    """The first layer alone: the tokens that have a source, in English order, without any supplied word."""
    return drop_tokens(tokens, lambda tok: tok.get('supplied'))


def drop_tokens(tokens, drop):
    """The tokens for which `drop` does not hold.

    Punctuation that sat on a dropped word moves to its neighbour, so the text keeps its
    sentence marks: opening marks go to the next word kept, closing marks to the one before.
    """
    kept, lead = [], ''
    for tok in tokens:
        if drop(tok):
            if tok.get('punct') and kept:
                kept[-1]['punct'] = kept[-1].get('punct', '') + tok['punct']
            lead += tok.get('lead', '')
            continue
        tok = dict(tok)
        if lead:
            tok['lead'], lead = lead + tok.get('lead', ''), ''
        kept.append(tok)
    return kept


def render_markdown(data, stats, json_rel, track='pre-reading', root=ROOT):
    """One track of a verified draft as Markdown."""
    title = data.get('title') or f"{data['book']} {data['chapter']}"
    dictionary = json.loads((root / 'dict.json').read_text(encoding='utf-8'))
    by_id = {e['id']: e for e in dictionary['entries']}
    rules = {r['id']: r for r in dictionary.get('supply', [])}
    if track == 'final':
        return render_final(data, stats, json_rel, title, by_id, rules, root)
    lines = [
        f'# {title} — pre-reading track (draft)',
        '',
        f'> Generated from `{json_rel}` and `dict.json` by `npm run translate:hybrid`. Do not edit this file.',
        '',
        '**For the author\'s review: not approved, and not Charis text.** This track uses the whole glossary, '
        'approved or not, so that proposals can be judged in context.',
        '',
        '- *Italics* mark what is **not approved yet**: a proposed rendering or alternate, or a word supplied under a proposed rule.',
        '- `[Brackets]` mark a word the source does not have, supplied under a rule of `dict.json`.',
        '- Hebrew stands where the glossary has no English yet.',
        '- Every other word traces to one source morpheme through an approved term of `dict.json` (P1).',
        '',
        'The verifier checks words against `dict.json` and supplied words against the OSHB tags of the source word '
        'that triggers them. It does not check that a choice is right. The approved words alone are in the final track.',
        '',
    ]
    chapter = data['chapter']
    for v_obj in data['verses']:
        text = format_verse_tokens(v_obj['tokens'], italic=lambda tok: token_standing(tok, by_id, rules) == 'candidate')
        lines += [f"**{chapter}:{v_obj['ref'].split('.')[2]}** {text}", '']
    cell = lambda text: text.replace('|', '\\|')  # free text: a bar in it would end the table cell
    if stats['unapproved']:
        lines += [
            '## Proposed words to judge',
            '',
            'Each is a candidate in `dict.json`. The final track shows the approved term instead, or the Hebrew where there is none.',
            '',
            '| Verse | Source | Entry | Shown here | Approved term | Other candidates | Why it is tried here |',
            '|---|---|---|---|---|---|---|',
        ]
        for word in stats['unapproved']:
            lines.append(f"| `{word['ref']}` | {word['original']} | `{word['entry']}` | *{word['text']}* | "
                         f"{'none' if word['undecidedEntry'] else word['approved']} | {', '.join(word['others']) or '—'} | {cell(word['why'] or '—')} |")
        lines.append('')
    if stats['missing']:
        words = Counter(original for *_, original in stats['missing'])
        lines += ['## Words with no English yet', '', ', '.join(f'{word} {count}' for word, count in words.most_common()), '']
    proposed = len(stats['unapproved'])
    lines += [
        '## Verification summary',
        '',
        f"- **Verses verified**: {stats['verses']}",
        f"- **Source morphemes**: {stats['sourceMorphemes']}, each used once: {stats['sourceMorphemes'] - proposed - len(stats['missing'])} "
        f"with an approved term, {proposed} with a proposed one, {len(stats['missing'])} with no English yet",
        f"- **Unrendered source markers (P1)**: {stats['silentMarkers']} (e.g. `et` H853)",
        f"- **Supplied English terms (`[bracketed]`)**: {stats['suppliedTokens']}, each licensed by a supply rule "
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
            lines.append(f'| `{ref}` | [{text}] | `{rule}` | `{anchor}` {word} | {cell(reason)} |')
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


def render_final(data, stats, json_rel, title, by_id, rules, root=ROOT):
    expected, _ = extract_chapter_morphemes(data['book'], data['chapter'], root)
    originals = {v['ref']: {m['id']: m['original'] for m in v['morphemes']} for v in expected}
    held = {rule: sum(used['words'].values()) for rule, used in stats['supplyRules'].items() if used['status'] != 'decided'}
    undecided = [word for word in stats['unapproved'] if word['undecidedEntry']]
    lines = [
        f'# {title} — final track (approved only)',
        '',
        f'> Generated from `{json_rel}` and `dict.json` by `npm run translate:hybrid`. Do not edit this file.',
        '',
        '**Approved vocabulary and rules only, but still a draft: the word order and the choice of forms have not been approved, '
        'and this is not published Charis text.** Words supplied under an approved rule are in `[brackets]`. Hebrew stands where '
        'no approved English exists. It fills in as `dict.json` is approved; the pre-reading track shows the proposals.',
        '',
    ]
    for v_obj in data['verses']:
        tokens = final_tokens(v_obj['tokens'], by_id, rules, originals[v_obj['ref']])
        lines += [f"**{data['chapter']}:{v_obj['ref'].split('.')[2]}** {format_verse_tokens(tokens)}", '']
    lines += [
        '## Held back from this track',
        '',
        f"- **Supplied terms left out**: {sum(held.values())} of {stats['suppliedTokens']}, under {len(held)} rules not approved"
        + (f" ({', '.join(f'`{rule}` {count}' for rule, count in sorted(held.items()))})" if held else ''),
        f"- **Proposed alternates replaced by the approved term**: {len(stats['unapproved']) - len(undecided)}",
        f"- **Words shown in Hebrew**: {len(undecided)} with a proposed rendering, {len(stats['missing'])} with none",
        '',
    ]
    return '\n'.join(lines)


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet', nargs=2, metavar=('BOOK', 'CHAPTER'), help='emit source morpheme packet JSON')
    parser.add_argument('--verify', metavar='JSON', help='verify one hybrid translation JSON file')
    parser.add_argument('--render', metavar='JSON', help='verify and render one hybrid translation JSON to Markdown')
    parser.add_argument('--track', choices=list(TRACKS), default='pre-reading', help='which track --render writes')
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
            f"words under {len(stats['supplyRules'])} rules, {len(stats['supplyExceptions'])} exceptions; "
            f"not approved: {len(stats['unapproved'])} proposed words, {len(stats['missing'])} without English"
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
        md = render_markdown(data, stats, rel, args.track, root)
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
    for json_rel, stem in HYBRID_PASSAGES.items():
        json_path = root / json_rel
        if not json_path.exists():
            print(f'Missing hybrid translation data: {json_rel}', file=sys.stderr)
            return 1
        data = json.loads(json_path.read_text(encoding='utf-8'))
        errors, stats = verify_translation(data, root)
        if errors:
            for err in errors:
                print(f'ERROR ({json_rel}): {err}', file=sys.stderr)
            return 1
        for track, suffix in TRACKS.items():
            md, md_path = render_markdown(data, stats, json_rel, track, root), root / (stem + suffix)
            if args.check:
                if not md_path.exists() or md_path.read_text(encoding='utf-8') != md:
                    stale.append(stem + suffix)
            else:
                md_path.parent.mkdir(parents=True, exist_ok=True)
                md_path.write_text(md, encoding='utf-8')
    if stale:
        print('Stale hybrid translation: ' + ', '.join(stale) + '; run npm run translate:hybrid', file=sys.stderr)
        return 1
    print(f"hybrid translation: {len(HYBRID_PASSAGES)} passage(s) verified, {len(TRACKS)} tracks {'checked' if args.check else 'generated'}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
