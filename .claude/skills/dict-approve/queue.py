"""What in dict.json is waiting for the author's decision, by gate. Read-only.

  python3 queue.py               the queue
  python3 queue.py malkut qahal  full cards for the named entries or supply rules

Reads dict.json from the current directory or the nearest parent that has one, so it reports
on the checkout you are working in, not on wherever this script happens to live.
"""
import json
import sys
from pathlib import Path


def find_dictionary(start=None):
    folder = Path(start or Path.cwd()).resolve()
    for candidate in [folder, *folder.parents]:
        if (candidate / 'dict.json').is_file():
            return candidate / 'dict.json'
    raise SystemExit('no dict.json in this directory or any parent')


def identity(lemma):
    return lemma['lemma'] if lemma['lang'] == 'grk' else lemma.get('strongs') or ('prefix:' + lemma['prefix'] if lemma.get('prefix') else 'suffix:' + lemma['suffix'])


def forms(mapping):
    return ' [' + ', '.join(f'{k} {v}' for k, v in mapping.items()) + ']' if mapping else ''


def open_questions(entry):
    return sum('open question' in note.lower() for note in entry['notes'])


def rule_words(rule):
    words = [w['word'] + (f" (from {w['entry']})" if w.get('entry') else '') for w in rule['words']]
    return ', '.join(words + (['the agreeing pronoun'] if rule.get('agreement') else []))


def queue(entries, rules=()):
    lines = []
    decided = sum(e['status'] == 'decided' for e in entries)
    lines.append(f'dict.json: {len(entries)} entries; {decided} renderings decided, {len(entries) - decided} not')

    renderings = [e for e in entries if e['status'] == 'candidate' and (e['rendering'] is not None or e['mode'] == 'unrendered')]
    lines += ['', f'RENDERINGS awaiting a decision ({len(renderings)})']
    for e in renderings:
        asked = open_questions(e)
        lines.append(f"  {e['id']:<14} {e['rendering'] or '(unrendered: produces no English)'}{forms(e['forms'])}  —  {' + '.join(identity(l) for l in e['lemmas'])}"
                     + (f"  —  {asked} note{'s' if asked != 1 else ''} with an open question" if asked else ''))

    empty = [e for e in entries if e['rendering'] is None and e['mode'] != 'unrendered']
    lines += ['', f'NO RENDERING proposed yet, so nothing to decide ({len(empty)})']
    if empty:
        lines.append('  ' + ', '.join(f"{e['id']} ({' + '.join(identity(l) for l in e['lemmas'])})" for e in empty))

    leads = [e for e in entries if e['correspondence'].get('suggestions')]
    lines += ['', f'SUGGESTED counterparts, none chosen ({len(leads)})']
    for e in leads:
        names = ', '.join(identity(s) for s in e['correspondence']['suggestions'])
        lines.append(f"  {e['id']:<14} {' + '.join(identity(l) for l in e['lemmas'])}  —  suggested: {names}  —  correspondence {e['correspondence']['status']}")

    pairs = [e for e in entries if e['correspondence']['status'] == 'candidate']
    lines += ['', f'CORRESPONDENCES awaiting a decision ({len(pairs)})']
    for e in pairs:
        lines.append(f"  {e['id']:<14} {' ↔ '.join(identity(l) for l in e['lemmas'])}  —  rendering {e['status']}")

    alternates = [(e, a) for e in entries for a in e.get('alternates', []) if a['status'] == 'candidate']
    lines += ['', f'ALTERNATES awaiting a decision ({len(alternates)})']
    for e, a in alternates:
        lines.append(f"  {e['id']:<14} {a['rendering']}{forms(a['forms'])}  —  entry {e['status']}"
                     + ('' if e['status'] == 'decided' else ' (an alternate cannot be decided before its entry)'))

    waiting = [r for r in rules if r['status'] == 'candidate']
    lines += ['', f'SUPPLY RULES awaiting a decision ({len(waiting)} of {len(rules)})']
    for r in waiting:
        lines.append(f"  {r['id']:<14} {r['label']}  —  {rule_words(r)}")

    single = sum(len(e['lemmas']) == 1 for e in entries)
    lines += ['', f'SINGLE-LEMMA entries: {single}. Their correspondence is unresolved or suggested: an open gap, unless '
                  'the rationale records a P2 exception (hapax, or a proper name with no counterpart name).']
    return lines


def card(entry):
    decision = lambda d: f"{d['by']}, {d['date']}: {d['rationale']}" if d else 'none'
    lines = [f"## {entry['id']}",
             f"rendering: {entry['rendering']!r}{forms(entry['forms'])}  ({entry['mode']}; {entry['status']})",
             f"rendering decision: {decision(entry['decision'])}",
             f"rationale: {entry['rationale']}"]
    for lemma in entry['lemmas']:
        refs = ', '.join(a['ref'] for a in lemma['attestations'])
        number = '' if lemma['lang'] == 'grk' else f"  {identity(lemma)}"
        lines.append(f"lemma ({lemma['lang']}): {lemma['lemma']}{number}  translit {lemma['translit']}  attested {refs}")
    lines += [f"correspondence: {entry['correspondence']['status']} — {entry['correspondence']['rationale']}",
              f"correspondence decision: {decision(entry['correspondence']['decision'])}"]
    for suggestion in entry['correspondence'].get('suggestions', []):
        refs = ', '.join(a['ref'] for a in suggestion['attestations'])
        lines.append(f"suggested counterpart, not claimed ({suggestion['lang']}): {identity(suggestion)}  attested {refs} — {suggestion['rationale']}")
    for alternate in entry.get('alternates', []):
        lines += [f"alternate: {alternate['rendering']!r}{forms(alternate['forms'])}  ({alternate['status']}) — {alternate['rationale']}",
                  f"alternate decision: {decision(alternate['decision'])}"]
    lines += [f'note: {note}' for note in entry['notes']]
    return lines


def rule_card(rule):
    decision = lambda d: f"{d['by']}, {d['date']}: {d['rationale']}" if d else 'none'
    lines = [f"## supply rule: {rule['id']}",
             f"label: {rule['label']}  ({rule['status']})",
             f"decision: {decision(rule['decision'])}",
             f"trigger: {rule['trigger']}"]
    for word in rule['words']:
        owner = f"borrowed from {word['entry']}" if word.get('entry') else 'reserved'
        lines.append(f"word: {word['word']!r}  ({owner})" + (f"  only where: {json.dumps(word['when'])}" if word.get('when') else ''))
    if rule.get('agreement'):
        lines.append('word by agreement: the pronoun entry agreeing with the anchoring verb')
    lines += [f"check on the anchor: {json.dumps(rule['check']) if rule['check'] else 'none'}",
              f"rationale: {rule['rationale']}"]
    lines += [f'note: {note}' for note in rule['notes']]
    return lines


def main(argv):
    dictionary = json.loads(find_dictionary().read_text(encoding='utf-8'))
    entries, rules = dictionary['entries'], dictionary.get('supply', [])
    if not argv:
        print('\n'.join(queue(entries, rules)))
        return 0
    by_id = {e['id']: e for e in entries}
    rule_by_id = {r['id']: r for r in rules}
    missing = [name for name in argv if name not in by_id and name not in rule_by_id]
    for name in argv:
        if name in by_id:
            print('\n'.join(card(by_id[name])), end='\n\n')
        elif name in rule_by_id:
            print('\n'.join(rule_card(rule_by_id[name])), end='\n\n')
    if missing:
        print('no such entry or supply rule: ' + ', '.join(missing), file=sys.stderr)
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
