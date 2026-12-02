"""Reproducible Genesis pilot; native OSHB coordinates, no translation engine."""
import re
import json
import hashlib
from collections import Counter
from pathlib import Path
from typing import Sequence

TARGETS = ['H7225', 'H1254', 'H430', 'H776', 'H8064', 'H7307', 'H8414', 'H922']
BOOKS: Sequence[str] = 'Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal'.split()
EVIDENCE = [*(f'Gen.1.{v}' for v in range(1, 6)), 'Gen.1.7', 'Gen.1.8', 'Gen.1.10', 'Gen.1.20', 'Gen.2.7', 'Gen.8.1', 'Gen.12.1', 'Exod.14.21', 'Exod.20.3', 'Exod.21.6', 'Num.16.30', 'Num.24.20', 'Deut.10.14', 'Deut.26.2', 'Deut.32.11', 'Josh.17.15', 'Ps.51.12', 'Ps.82.6', 'Prov.1.7', 'Isa.34.11', 'Isa.40.17', 'Isa.45.7', 'Isa.45.18', 'Jer.4.23', 'Ezek.37.9', '1Sam.2.29', 'Ezek.23.47', '1Sam.12.21', 'Isa.49.4']
import xml.etree.ElementTree as ET


def parse_tokens(xml, source):
    root = ET.fromstring(xml)
    tag = lambda node: node.tag.rsplit('}', 1)[-1]
    rows = []
    for verse in root.iter():
        if tag(verse) != 'verse' or 'osisID' not in verse.attrib:
            continue
        # Main-text direct words only: note/qere alternatives are not extra tokens.
        for position, word in enumerate((w for w in verse if tag(w) == 'w'), 1):
            raw = word.get('lemma', '')
            components = raw.split('/') if raw else []
            lexical = [c for c in components if re.fullmatch(r'\d+(?: [a-z])?', c)]
            rows.append(dict(source=source, ref=verse.attrib['osisID'], position=position,
                             id=word.get('id'), surface=''.join(word.itertext()),
                             lemmaRaw=raw, morphology=word.get('morph', ''),
                             lexicalComponents=lexical,
                             lexicalIds=['H' + c.split()[0] for c in lexical],
                             markers=[c for c in components if c not in lexical]))
    return rows


def index_targets(rows, targets):
    from collections import Counter
    result = {}
    for target in targets:
        hits = [r for r in rows if target in r['lexicalIds']]
        components = Counter(c for r in hits for c in r['lexicalComponents']
                             if 'H' + c.split()[0] == target)
        result[target] = dict(tokenCount=len(hits), verseCount=len({r['ref'] for r in hits}),
                              componentCounts=dict(sorted(components.items())), occurrences=hits)
    return result


def token_gloss(row, dictionary):
    entries = {l['strongs']: e for e in dictionary['entries'] for l in e['lemmas']
               if l['lang'] in ('heb', 'arc') and l.get('strongs')}
    chunks = []
    for component in row['lemmaRaw'].split('/'):
        if component in row['lexicalComponents']:
            identity = 'H' + component.split()[0]
            # An entry may hold one homograph of a number (H1254a) or the whole number.
            entry = entries.get('H' + component.replace(' ', '')) or entries.get(identity)
            chunks.append(f"⟦{entry['status']}:{entry['rendering']}⟧" if entry and entry['rendering']
                          else f'⟦unresolved:{identity}⟧')
        else:
            chunks.append(f'⟦marker:{component}?⟧')
    return ' + '.join(chunks) + f" ⟦grammar:{row['morphology']}?⟧"


def build_artifacts(root):
    source_dir = root / 'data/sources/oshb/wlc'
    rows, hashes = [], {}
    for book in BOOKS:
        path = source_dir / f'{book}.xml'
        relative = path.relative_to(root).as_posix()
        hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        rows.extend(parse_tokens(path.read_text(), relative))
    for relative in ['data/sources/oshb/wlc/VerseMap.xml', 'asset/json/ylt.raw.json', 'dict.json']:
        hashes[relative] = hashlib.sha256((root / relative).read_bytes()).hexdigest()
    dictionary = json.loads((root / 'dict.json').read_text())
    passage = [r for r in rows if r['ref'] in {f'Gen.1.{v}' for v in range(1, 6)}]
    targets = index_targets(rows, TARGETS)
    metadata = dict(generator='scripts/passage_research.py', sha256=hashes,
                    policy='Native WLC refs; direct verse w elements only, excluding note readings. Numeric Strong IDs grouped, raw homograph suffixes retained. Counts are tokens, not semantic proofs; markers are not lexical IDs.')
    inventory = dict(metadata=metadata, tokenCount=len(passage),
                     lexicalIdCounts=dict(sorted(Counter(i for r in passage for i in r['lexicalIds']).items())),
                     markerCounts=dict(sorted(Counter(i for r in passage for i in r['markers']).items())), tokens=passage)
    verse_map = {v.get('wlc'): v.attrib for v in ET.parse(source_dir / 'VerseMap.xml').getroot().iter() if v.get('wlc')}
    reference = {tuple(r['field'][1:4]): r['field'][4] for r in json.loads((root / 'asset/json/ylt.raw.json').read_text())}
    by_ref = {}
    for row in rows:
        if row['ref'] in EVIDENCE:
            by_ref.setdefault(row['ref'], []).append(row)
    evidence = []
    for ref in EVIDENCE:
        mapping = verse_map.get(ref)
        ylt_ref = mapping['kjv'] if mapping else ref
        book, chapter, verse = ylt_ref.split('.')
        ylt = reference.get((BOOKS.index(book) + 1, int(chapter), int(verse)))
        if not ylt or not by_ref.get(ref):
            raise ValueError(f'Missing source/reference evidence: {ref} → {ylt_ref}')
        evidence.append(dict(ref=ref, tokens=by_ref[ref], yltRef=ylt_ref, ylt=ylt,
                             mapping=mapping['type'] if mapping else 'identity (no VerseMap exception)'))
    dumps = lambda obj: json.dumps(obj, ensure_ascii=False, indent=2) + '\n'
    artifacts = {
        'data/research/genesis-1-1-5.json': dumps(inventory),
        'data/research/genesis-1-1-5-occurrences.json': dumps(dict(metadata=metadata, corpusBooks=len(BOOKS), corpusTokenCount=len(rows), targets=targets)),
        'data/research/genesis-1-1-5-evidence.json': dumps(dict(metadata=metadata, passages=evidence)),
    }
    lines = ['## Generated source apparatus', '',
             'Generated by `npm run research:genesis`. Do not edit this dossier; edit GENESIS-1-1-5-NOTES.md and dict.json, then regenerate.', '',
             '**Incomplete research apparatus, not a translation.** Dictionary base renderings only, in source token order. No English filler, grammatical inflection, prefix translation, or syntactic reconstruction. Every candidate and unresolved ID is visible; every morphology code remains an explicit grammar gap. Slash boundaries are native source segmentation, not an inferred English alignment. Source punctuation is outside this word-token inventory.', '',
             f"{len(passage)} source word tokens; {len({i for r in passage for i in r['lexicalIds']})} distinct numeric lexical IDs. Marker components: `{json.dumps(inventory['markerCounts'], sort_keys=True)}`. Numeric IDs can themselves be function words (e.g. H853); prefixes b/c/d/l are not Strong IDs.", '',
             '## Corpus distribution (main-text word tokens)', '',
             '| ID | Tokens | Distinct native verses | Raw lexical components |', '|---|---:|---:|---|']
    for target, item in targets.items():
        lines.append(f"| {target} | {item['tokenCount']} | {item['verseCount']} | `{json.dumps(item['componentCounts'], sort_keys=True)}` |")
    lines += ['', '## Full inventory and mechanical provisional gloss', '',
              '| Native ref / position / source word ID | Surface | Raw lemma | Morphology | Base token gloss |', '|---|---|---|---|---|']
    for row in passage:
        lines.append(f"| {row['ref']} / {row['position']} / {row['id']} | {row['surface']} | `{row['lemmaRaw']}` | `{row['morphology']}` | {token_gloss(row, dictionary)} |")
    lines += ['', '## Checked contrast passages — source plus reference English', '',
              'OSHB/WLC Hebrew words are reproduced with raw lemma and morphology. YLT is reference English, not a Charis rendering. Reference mappings below come from the retained VerseMap; partial mappings require contextual inspection. Native references remain authoritative for attestations.', '']
    for item in evidence:
        lines += [f"### {item['ref']}", '',
                  ' '.join(f"{r['surface']} (`{r['lemmaRaw']}`; `{r['morphology']}`)" for r in item['tokens']), '',
                  f"YLT {item['yltRef']} ({item['mapping']}): {item['ylt']}", '']
    lines += ['Source attribution: OSHB morphology/lemma annotations CC BY 4.0; WLC text public domain (see retained source headers). YLT reference and upstream provenance remain in the repository; no source files are modified.', '']
    review = ['## Current dictionary candidates', '']
    for entry in dictionary['entries']:
        if not any(l.get('strongs') in TARGETS for l in entry['lemmas']):
            continue
        review += [f"### {entry['id']} — {entry['lemmas'][0]['strongs']}", '',
                   f"Rendering ({entry['status']}): **{entry['rendering'] or '[unresolved]'}** ({entry['mode']}); forms: `{json.dumps(entry['forms'], ensure_ascii=False)}`. Decision: `{json.dumps(entry['decision'], ensure_ascii=False)}`.", '',
                   entry['rationale'], '', *('- ' + note for note in entry['notes']), '',
                   *(line for a in entry.get('alternates', []) for line in (
                       f"Alternate ({a['status']}): **{a['rendering']}**; forms: `{json.dumps(a['forms'], ensure_ascii=False)}`. Decision: `{json.dumps(a['decision'], ensure_ascii=False)}`. {a['rationale']}", '')),
                   'Greek correspondence: ' + entry['correspondence']['status'] + '. ' + entry['correspondence']['rationale'], '']
    notes = (root / 'docs/research/GENESIS-1-1-5-NOTES.md').read_text()
    artifacts['docs/research/GENESIS-1-1-5.md'] = notes + '\n' + '\n'.join(review + lines)
    return artifacts


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail rather than write if generated artifacts are stale')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    artifacts = build_artifacts(root)
    stale = []
    for relative, content in artifacts.items():
        path = root / relative
        if args.check:
            if not path.exists() or path.read_text() != content:
                stale.append(relative)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    if stale:
        raise SystemExit('Stale research artifacts: ' + ', '.join(stale))
    print(f"Genesis research: {len(artifacts)} artifacts {'checked' if args.check else 'generated'}")
