"""Graph of Hebrew, Aramaic, Greek and English words, kept in a generated SQLite file.

  npm run graph -- ruach πνεῦμα wind     what a glossary entry, lemma or English word is linked to
  npm run graph -- --splits              glossary lemmas that reference English divides between words
  npm run graph -- --splits --all        ... and every other lemma of the sources
  npm run graph -- --sql "SELECT ..."    any read-only query (tables: node, link, entry, entry_lemma, term)

Two layers. The evidence layer is a word alignment (IBM Model 1, run in both directions) of verses
that answer each other: Hebrew with the LXX, Hebrew with the YLT, New Testament Greek with the YLT. A
link's number estimates in how many verses the one word answers the other. It is a statistical
estimate, not a reading of any verse. The glossary layer is copied from dict.json on every run.

dict.json stays the only authority. A link decides nothing: it is no correspondence, no rendering and
no approval (P2, P5), and YLT words are reference English, not Charis vocabulary. The file can be
deleted at any time. Method and limits: docs/research/LEXICAL-GRAPH.md
"""
import argparse
import hashlib
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from pathlib import Path

import lemma_survey as survey
import lxx_cooccurrence as lxx

ROOT = survey.ROOT
DATABASE = ROOT / 'build/lexical-graph.sqlite'
ROUNDS = 6
NOTHING = ''  # the empty word of Model 1: answers a word that has no counterpart
LEAST_VERSES, LEAST_SHARE = 2, 0.05  # a weaker link is not stored
SPLIT_VERSES, SPLIT_SHARE = 5, 0.1  # each English word of a split must reach both
CORPORA = {'lxx': 'Hebrew–LXX', 'ylt-ot': 'Hebrew–YLT', 'ylt-nt': 'NT Greek–YLT'}

EVIDENCE = '''
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
CREATE TABLE node (id TEXT PRIMARY KEY, lang TEXT NOT NULL CHECK (lang IN ('heb', 'arc', 'grk', 'eng'))) STRICT;
CREATE TABLE link (
  source TEXT NOT NULL REFERENCES node, target TEXT NOT NULL REFERENCES node, corpus TEXT NOT NULL,
  verses REAL NOT NULL, source_verses INTEGER NOT NULL, target_verses INTEGER NOT NULL,
  PRIMARY KEY (source, target, corpus)) STRICT;
CREATE INDEX link_target ON link (target);
'''
GLOSSARY = '''
DROP VIEW IF EXISTS trace;
DROP TABLE IF EXISTS term;
DROP TABLE IF EXISTS entry_lemma;
DROP TABLE IF EXISTS entry;
CREATE TABLE entry (id TEXT PRIMARY KEY, rendering TEXT, mode TEXT NOT NULL, status TEXT NOT NULL, correspondence TEXT NOT NULL) STRICT;
CREATE TABLE entry_lemma (entry TEXT NOT NULL REFERENCES entry, lemma TEXT NOT NULL, lang TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('lemma', 'suggested')), PRIMARY KEY (entry, lemma, role)) STRICT;
CREATE TABLE term (term TEXT PRIMARY KEY, entry TEXT NOT NULL REFERENCES entry, role TEXT NOT NULL, status TEXT NOT NULL) STRICT;
CREATE VIEW trace AS SELECT t.term, t.role, t.status, t.entry, l.lang, l.lemma
  FROM term t JOIN entry_lemma l ON l.entry = t.entry AND l.role = 'lemma';
'''


def align(pairs, rounds=ROUNDS):
    """IBM Model 1: (source word, target word) -> expected number of verses in which the target answers the source."""
    chance = None
    for _ in range(rounds):
        count = defaultdict(float)
        for source, target in pairs:
            source = [*source, NOTHING]
            for word in target:
                weights = [chance.get((s, word), 0.0) for s in source] if chance else [1.0] * len(source)
                whole = sum(weights)
                for s, weight in zip(source, weights):
                    if weight:
                        count[s, word] += weight / whole
        kept = {key: value for key, value in count.items() if value > 1e-4}  # the rest only slows the next round
        total = defaultdict(float)
        for (s, _), value in kept.items():
            total[s] += value
        chance = {key: value / total[key[0]] for key, value in kept.items()}
    return dict(count)


def backward(pairs):
    return [(target, source) for source, target in pairs]


def links(pairs, forward, reverse):
    """Links both directions agree on: the lower estimate stands, and weak ones are dropped."""
    sources = Counter(word for source, _ in pairs for word in source)
    targets = Counter(word for _, target in pairs for word in target)
    for (source, target), value in sorted(forward.items()):
        if source == NOTHING:
            continue
        verses = min(value, reverse.get((target, source), 0.0))
        if verses >= LEAST_VERSES and verses / min(sources[source], targets[target]) >= LEAST_SHARE:
            yield source, target, round(verses, 6), sources[source], targets[target]


def english_words(text, vocabulary=None):
    """Words of a reference verse; with a vocabulary, regular endings are folded into a base found there."""
    words = re.findall(r"[a-z]+", re.sub(r"['’]s\b", '', text.lower()))
    return {base_form(word, vocabulary) if vocabulary else word for word in words}


NOT_INFLECTED = {'evening', 'morning', 'offering', 'wedding', 'bed', 'seed', 'need', 'reed', 'deed', 'feed', 'hundred', 'sacred', 'wicked'}

# Irregular forms the endings below cannot reach: "base form form ...".
IRREGULAR = {form: line.split()[0] for line in '''
know knew known
see saw seen
say said saith
sow sown
give gave given
choose chose chosen
great greater greatest
good better best
come came cometh
go went gone goeth
take took taken
make made
speak spake spoke spoken
eat ate eaten
write wrote written
fall fell fallen
break brake broke broken
smite smote smitten
bring brought
send sent
find found
build built
stand stood
sit sat
hear heard
keep kept
lay laid
lie lain
sell sold
buy bought
seek sought
teach taught
think thought
tell told
hold held
leave left
lose lost
die died dead
bear bare bore born borne
drink drank drunk drunken
rise rose risen
arise arose arisen
shake shook shaken
steal stole stolen
swear sware swore sworn
tear tore torn rent
weep wept
man men
woman women
child children
foot feet
tooth teeth
brother brethren
ox oxen
do did done doth doeth
have had hath has having
be is are was were been art am being
draw drew drawn
drive drove driven
flee fled
fly flew flown
forget forgot forgotten
forsake forsook forsaken
hide hid hidden
ride rode ridden
run ran
sing sang sung
sleep slept
slay slew slain
strike struck stricken
throw threw thrown
wear wore worn
high higher highest
calf calves
loaf loaves
overlay overlaid
withhold withheld
blow blew blown
begin began begun
catch caught
fight fought
strip stripped
blot blotted
'''.strip().splitlines() for form in line.split()[1:] if form not in ('dead', 'rent')}


def base_form(word, vocabulary):
    if IRREGULAR.get(word) in vocabulary:
        return IRREGULAR[word]
    if word in NOT_INFLECTED:
        return word
    for ending, replacements in (('ies', ('y',)), ('ied', ('y',)), ('ieth', ('y',)), ('es', ('e', '')), ('s', ('',)),
                                 ('ed', ('e', '')), ('eth', ('e', '')), ('ing', ('e', ''))):
        if word.endswith(ending) and not word.endswith('ss'):
            for replacement in replacements:
                base = word[:-len(ending)] + replacement
                if len(base) >= 3 and base in vocabulary:
                    return base
    return word


def verse_pairs(root=ROOT):
    """The three corpora as lists of (source words, target words), and the language of each source word."""
    languages, hebrew, greek = {}, defaultdict(set), defaultdict(set)
    for row in survey.load_hebrew(root)[0]:
        for component in row['lemmaRaw'].split('/'):
            match = survey.COMPONENT.fullmatch(component)
            if match:
                identity = f"H{match.group(1)}{match.group(2) or ''}"
                languages[identity] = 'arc' if row['morphology'].startswith('A') else 'heb'
                hebrew[row['ref']].add(identity)
    for row in survey.load_greek(root):
        greek[row['ref']].add(survey.nfc(row['lemma']))
    spelled = {survey.nfc(theirs): survey.nfc(ours) for ours, theirs in lxx.HEADWORDS.items()}
    septuagint = {ref: {spelled.get(word, word) for word in words} for ref, words in lxx.lxx_verses(root).items()}
    english = {ref: ' '.join(verse['text'] or '' for verse in survey.reference_english(ref, root)) for ref in [*hebrew, *greek]}
    vocabulary = set().union(*(english_words(text) for text in english.values()))
    english = {ref: english_words(text, vocabulary) for ref, text in english.items()}

    def paired(source, target):
        return [(sorted(source[ref]), sorted(target[ref])) for ref in source if target.get(ref)]
    corpora = {'lxx': paired(hebrew, septuagint), 'ylt-ot': paired(hebrew, english), 'ylt-nt': paired(greek, english)}
    for word in set(greek_word for _, words in corpora['lxx'] for greek_word in words) | {w for s, _ in corpora['ylt-nt'] for w in s}:
        languages[word] = 'grk'
    return corpora, languages


def fingerprint(root=ROOT):
    digest = hashlib.sha256()
    files = [Path(__file__), Path(lxx.__file__), Path(survey.__file__), Path(__file__).with_name('passage_research.py'), root / 'asset/BOOK.txt', root / 'asset/json/ylt.raw.json']
    for folder in ('oshb', 'morphgnt', 'lxx'):
        files += sorted(path for path in (root / 'data/sources' / folder).rglob('*') if path.is_file())
    for path in files:
        digest.update(path.name.encode() + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def write_evidence(connection, corpora, languages, estimates):
    connection.executescript(EVIDENCE)
    rows = [(*link, corpus) for corpus, pairs in corpora.items() for link in links(pairs, *estimates[corpus])]
    english = {row[1] for row in rows if row[5] != 'lxx'}
    # An English word is prefixed, so that its id can never be mistaken for a lemma's.
    connection.executemany('INSERT INTO node VALUES (?, ?)', sorted(
        [(word, lang) for word, lang in languages.items()] + [('en:' + word, 'eng') for word in english]))
    connection.executemany('INSERT INTO link VALUES (?, ?, ?, ?, ?, ?)', [
        (source, target if corpus == 'lxx' else 'en:' + target, corpus, verses, a, b) for source, target, verses, a, b, corpus in rows])


def write_glossary(connection, dictionary):
    """Copy dict.json. Two owners for one English term break P1, so they stop the copy.

    Statement by statement, inside the caller's transaction: another run never sees the tables half made.
    """
    for statement in GLOSSARY.split(';'):
        connection.execute(statement)

    def identity(lemma):
        if lemma['lang'] == 'grk':
            return survey.nfc(lemma['lemma'])
        return lemma.get('strongs') or ('prefix:' + lemma['prefix'] if lemma.get('prefix') else 'suffix:' + lemma['suffix'])
    owner = {}
    for entry in dictionary['entries']:
        connection.execute('INSERT INTO entry VALUES (?, ?, ?, ?, ?)', (
            entry['id'], entry['rendering'], entry['mode'], entry['status'], entry['correspondence']['status']))
        for role, lemmas in (('lemma', entry['lemmas']), ('suggested', entry['correspondence'].get('suggestions', []))):
            connection.executemany('INSERT INTO entry_lemma VALUES (?, ?, ?, ?)', [(entry['id'], identity(l), l['lang'], role) for l in lemmas])
        owned = [(entry['rendering'], 'rendering', entry['status']), *((v, k, entry['status']) for k, v in entry['forms'].items())]
        for alternate in entry.get('alternates', []):
            owned += [(alternate['rendering'], 'alternate', alternate['status']), *((v, 'alternate ' + k, alternate['status']) for k, v in alternate['forms'].items())]
        for word, role, status in owned:
            if word is None:
                continue
            key = survey.term_key(word)
            if owner.setdefault(key, entry['id']) != entry['id']:
                raise ValueError(f'P1: the English term {key!r} is owned by both {owner[key]} and {entry["id"]}')
            connection.execute('INSERT OR IGNORE INTO term VALUES (?, ?, ?, ?)', (key, entry['id'], role, status))


def build(database=DATABASE, root=ROOT):
    sources = fingerprint(root)  # taken first: a source that changes meanwhile must leave the result out of date
    corpora, languages = verse_pairs(root)
    jobs = [(corpus, pairs) for name, forward in corpora.items() for corpus, pairs in ((name, forward), (name, backward(forward)))]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        results = list(pool.map(align, [pairs for _, pairs in jobs]))
    estimates = {corpus: (results[2 * i], results[2 * i + 1]) for i, corpus in enumerate(corpora)}
    database.parent.mkdir(parents=True, exist_ok=True)
    fresh = database.with_suffix(f'.{os.getpid()}.partial')
    fresh.unlink(missing_ok=True)
    with closing(sqlite3.connect(fresh)) as connection, connection:
        write_evidence(connection, corpora, languages, estimates)
        connection.execute("INSERT INTO meta VALUES ('fingerprint', ?)", (sources,))
    fresh.replace(database)


def current(database, root=ROOT):
    if not database.exists():
        return False
    try:
        with closing(sqlite3.connect(database)) as connection:
            return connection.execute("SELECT value FROM meta WHERE key = 'fingerprint'").fetchone() == (fingerprint(root),)
    except sqlite3.DatabaseError:
        return False


def entry_of(connection, node):
    """The entry owning a lemma. A number entered without a letter covers its lettered words."""
    keys = [node] + ([node[:-1]] if re.fullmatch(r'H\d+[a-z]', node) else [])
    for key in keys:
        row = connection.execute("SELECT e.id, e.rendering, e.status FROM entry e JOIN entry_lemma l ON l.entry = e.id WHERE l.role = 'lemma' AND l.lemma = ?", (key,)).fetchone()
        if row:
            return row
    return None


def resolve(connection, word):
    """Nodes meant by an entry id, an H number, a Greek lemma or an English word."""
    word = survey.nfc(word)
    found = [lemma for lemma, in connection.execute("SELECT lemma FROM entry_lemma WHERE entry = ? AND role = 'lemma' ORDER BY lang DESC", (word,))]
    nodes = []
    for key in found or [word, 'en:' + word.lower()]:
        nodes += [node for node, in connection.execute('SELECT id FROM node WHERE id = ? OR (? GLOB ? AND id GLOB ?) ORDER BY id', (key, key, 'H[0-9]*', key + '[a-z]'))]
    return nodes


def describe(connection, node):
    lang, = connection.execute('SELECT lang FROM node WHERE id = ?', (node,)).fetchone()
    if lang == 'eng':
        term = connection.execute('SELECT entry, role, status FROM term WHERE term = ?', (node[3:],)).fetchone()
        head = f'{node[3:]}  (reference English)' + (f' — as a Charis term: owned by {term[0]}, {term[1]}, {term[2]}' if term else ' — no glossary entry owns this term')
    else:
        owner = entry_of(connection, node)
        head = f'{node}  ({lang})' + (f' — {owner[0]} → {owner[1]!r} ({owner[2]})' if owner else ' — no glossary entry')
    lines = [head]
    for corpus, title in CORPORA.items():
        for here, there in (('source', 'target'), ('target', 'source')):
            rows = connection.execute(f'SELECT {there}, verses, {here}_verses, {there}_verses FROM link WHERE corpus = ? AND {here} = ? ORDER BY verses DESC, {there} LIMIT 8', (corpus, node)).fetchall()
            if rows:
                lines.append(f'  {title}, {rows[0][2]} verses compared')
            for other, verses, mine, theirs in rows:
                owner = None if other.startswith('en:') else entry_of(connection, other)
                lines.append(f"    {other.removeprefix('en:')}{f' [{owner[0]}]' if owner else ''}  ~{verses:.0f} verses: {verses / mine:.0%} of this word, {verses / theirs:.0%} of that one")
    return '\n'.join(lines)


def splits(connection, everything=False):
    """Lemmas that the YLT divides between two or more words, each of which comes mostly from that lemma.

    The second condition sets aside an English word the lemma merely shares with others. Strongest second word first.
    """
    found = defaultdict(list)
    for lemma, word, verses, mine, theirs in connection.execute(
            "SELECT source, target, verses, source_verses, target_verses FROM link WHERE corpus != 'lxx' AND verses >= ? AND verses >= ? * source_verses AND verses >= 0.5 * target_verses ORDER BY verses DESC, target", (SPLIT_VERSES, SPLIT_SHARE)):
        found[lemma].append((word[3:], verses, verses / mine))
    rows = []
    for lemma, words in found.items():
        owner = entry_of(connection, lemma)
        if len(words) > 1 and (owner or everything):
            mode = connection.execute('SELECT mode FROM entry WHERE id = ?', (owner[0],)).fetchone()[0] if owner else None
            rows.append((lemma, owner, mode, words))
    return sorted(rows, key=lambda row: (-row[3][1][2], row[0]))


def main(argv=None, root=ROOT, database=DATABASE):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('words', nargs='*', help='glossary entry ids, H numbers, Greek lemmas or English words')
    parser.add_argument('--splits', action='store_true', help='lemmas that reference English divides between words')
    parser.add_argument('--all', action='store_true', help='with --splits, lemmas without a glossary entry too')
    parser.add_argument('--sql', help='run one read-only query')
    parser.add_argument('--rebuild', action='store_true', help='rebuild the evidence even if the sources have not changed')
    args = parser.parse_args(argv)
    if args.rebuild or not current(database, root):
        print('building the evidence layer (about a minute) ...', file=sys.stderr)
        build(database, root)
    with closing(sqlite3.connect(database)) as connection:
        with connection:
            connection.execute('BEGIN IMMEDIATE')
            write_glossary(connection, survey.json.loads((root / 'dict.json').read_text(encoding='utf-8')))
        connection.execute('PRAGMA query_only = ON')
        if args.sql:
            try:
                for row in connection.execute(args.sql):
                    print('\t'.join('' if value is None else str(value) for value in row))
            except sqlite3.Error as error:
                print(f'SQL: {error}', file=sys.stderr)
                return 1
            return 0
        if args.splits:
            for lemma, owner, mode, words in splits(connection, args.all):
                print(f"{lemma}  {f'{owner[0]} → {owner[1]!r} ({mode})' if owner else 'no entry'}:  " + ', '.join(f'{word} {share:.0%} (~{verses:.0f})' for word, verses, share in words))
            print('\nYLT words, reference English only. A split may be two senses, or two words for one sense: a reader has to judge.')
            return 0
        if not args.words:
            for table in ('node', 'link', 'entry', 'term'):
                print(f"{table}: {connection.execute(f'SELECT count(*) FROM {table}').fetchone()[0]}")
            return 0
        missing = 0
        for word in args.words:
            nodes = resolve(connection, word)
            print('\n\n'.join(describe(connection, node) for node in nodes) or f'{word}: not in the graph', end='\n\n')
            missing += not nodes
        print('Statistical estimates over verses, not readings of them. They establish neither meaning nor approval.')
        return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
