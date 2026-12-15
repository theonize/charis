"""Build the static Charis viewer for GitHub Pages.

Reads every hybrid translation registered in hybrid_translate.HYBRID_PASSAGES,
refuses to build unless each passes the verifier (P1 for the sourced words, the
supply rules for the supplied ones), and writes:

  site/index.html   the translation by verse, supplied words marked
  site/charis.json  the same text with its tokens, source links and supply rules
  site/charis.csv   one row per verse: with marks, without marks, and sourced words only

The site shows approved vocabulary only. Where a draft tries a candidate alternate,
the approved term stands here instead, and a passage with a word that has no
approved term is left out until it has one.

The output is a build product; site/ is not tracked. Python standard library only.
"""
import argparse
import csv
import html
import io
import json
import os
import sys
from pathlib import Path

import hybrid_translate as ht

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = 'https://github.com/theonize/charis'

CSS = """
:root { color-scheme: light dark; --fg:#1d1b18; --bg:#fbfaf7; --muted:#6b655c; --rule:#ddd8ce; --accent:#7a3b12; --note:#f1ede4; }
@media (prefers-color-scheme: dark) { :root { --fg:#e8e4dc; --bg:#17161a; --muted:#9a948a; --rule:#34323a; --accent:#e0a878; --note:#211f25; } }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--fg); font:1.125rem/1.7 Georgia, 'Iowan Old Style', 'Times New Roman', serif; }
main { max-width:42rem; margin:0 auto; padding:2.5rem 1.25rem 4rem; }
header h1 { font-size:2.2rem; margin:0; letter-spacing:.01em; }
header p { margin:.3rem 0 0; color:var(--muted); font-style:italic; }
.note { background:var(--note); border-left:3px solid var(--accent); padding:.8rem 1rem; margin:1.5rem 0; font:0.9rem/1.5 system-ui, sans-serif; }
nav, .downloads, footer { font:0.9rem/1.5 system-ui, sans-serif; }
.downloads a, nav a { display:inline-block; margin:0 .9rem .3rem 0; }
a { color:var(--accent); }
h2 { font-size:1.5rem; margin:2.5rem 0 .5rem; padding-top:1rem; border-top:1px solid var(--rule); }
.verse { margin:.55rem 0; }
.verse .n { font:600 0.7rem system-ui, sans-serif; color:var(--muted); vertical-align:.45em; margin-right:.3em; text-decoration:none; }
.s { color:var(--muted); font-style:italic; }
.w[title], .s[title] { cursor:help; }
.w[title]:hover, .s[title]:hover { text-decoration:underline dotted var(--accent); }
body.plain .s { color:inherit; font-style:inherit; }
.first { display:none; }
body.sourced .first { display:inline; }
body.sourced .full { display:none; }
label { font:0.9rem system-ui, sans-serif; color:var(--muted); margin-right:.9rem; white-space:nowrap; }
footer { margin-top:3rem; padding-top:1rem; border-top:1px solid var(--rule); color:var(--muted); }
"""


def load_passages(root=ROOT):
    """Verify and return every registered passage, with source detail per token.

    A supplied word carries the supply rule that licenses it and the source word it is anchored to; the
    rules used are listed on the passage with their status, so a candidate rule is never shown as approved.
    """
    passages = []
    rules = {r['id']: r for r in json.loads((root / 'dict.json').read_text(encoding='utf-8')).get('supply', [])}
    for json_rel in ht.HYBRID_PASSAGES:
        data = json.loads((root / json_rel).read_text(encoding='utf-8'))
        errors, stats = ht.verify_translation(data, root)
        if errors:
            raise SystemExit(f'{json_rel} fails verification:\n' + '\n'.join(errors))
        unapproved = sum(word['undecidedEntry'] for word in stats['unapproved']) + len(stats['missing'])
        if unapproved:
            print(f'{json_rel}: not published, {unapproved} word(s) have no approved term')
            continue
        expected, by_id = ht.extract_chapter_morphemes(data['book'], data['chapter'], root)
        source = {v['ref']: {m['id']: m for m in v['morphemes']} for v in expected}
        verses = []
        for v in data['verses']:
            shown = ht.without_candidate_alternates(v['tokens'], by_id)
            tokens = []
            for tok in shown:
                item = {'text': tok['text'], 'supplied': bool(tok.get('supplied'))}
                for key in ('lead', 'punct'):
                    if tok.get(key):
                        item[key] = tok[key]
                if item['supplied']:
                    anchor = source[v['ref']][tok['anchor']]
                    item.update({
                        'rule': tok['rule'],
                        'ruleStatus': rules[tok['rule']]['status'],
                        'anchor': tok['anchor'],
                        'anchorSurface': anchor['surface'],
                        'anchorWord': anchor['default'],
                    })
                    if tok.get('exception'):
                        item['exception'] = tok['exception']
                else:
                    m = source[v['ref']][tok['source']]
                    # The number OSHB gives this very word, not the entry's first lemma:
                    # an entry may hold both a Hebrew and an Aramaic lemma.
                    component = str(m.get('component') or '').replace(' ', '')
                    item.update({
                        'entry': tok['entry'],
                        'source': tok['source'],
                        'surface': m['surface'],
                        'morphology': m['morphology'],
                        'strongs': f'H{component}' if component[:1].isdigit() else None,
                    })
                    # An alternate is a term of the entry: only a sourced word selects one.
                    if tok.get('alternate'):
                        item['alternate'] = tok['alternate']
                tokens.append(item)
            verses.append({
                'ref': v['ref'],
                'verse': int(v['ref'].split('.')[2]),
                'text': ht.format_verse_tokens(shown),
                'text_plain': ht.format_verse_tokens(shown, brackets=False),
                'text_sourced': ht.format_verse_tokens(ht.sourced_tokens(shown)),
                'tokens': tokens,
            })
        passages.append({
            'title': data.get('title') or f"{data['book']} {data['chapter']}",
            'book': data['book'],
            'chapter': data['chapter'],
            'status': data.get('status', 'draft'),
            'source': data.get('source'),
            'supplyRules': [{'id': rule, 'label': rules[rule]['label'], 'status': used['status'],
                             'trigger': rules[rule]['trigger'], 'supplied': sum(used['words'].values())}
                            for rule, used in sorted(stats['supplyRules'].items())],
            'verses': verses,
        })
    return passages


def build_json(passages, commit):
    return json.dumps({
        'name': 'Charis',
        'status': 'draft',
        'notice': 'Draft for review, not approved Charis text. Words with supplied=true have no source '
                  'morpheme and are outside the P1 guarantee: each is added under the supply rule it names, '
                  'for the source word it is anchored to. A rule whose status is candidate is a proposal, '
                  'not an approved rule. text_sourced is the verse without any supplied word.',
        'license': 'CC BY-SA 4.0',
        'repository': REPO_URL,
        'commit': commit,
        'passages': passages,
    }, ensure_ascii=False, indent=1) + '\n'


def build_csv(passages):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(['ref', 'book', 'chapter', 'verse', 'status', 'text', 'text_plain', 'text_sourced'])
    for p in passages:
        for v in p['verses']:
            writer.writerow([v['ref'], p['book'], p['chapter'], v['verse'], p['status'], v['text'], v['text_plain'], v['text_sourced']])
    return buf.getvalue()


def token_html(tok, labels):
    text = html.escape(tok['text'])
    if tok['supplied']:
        status = '' if tok['ruleStatus'] == 'decided' else f" ({tok['ruleStatus']} rule)"
        tip = f"supplied · {labels[tok['rule']]}{status} · for {tok['anchorSurface']} {tok['anchorWord']}"
        word = f'<span class="s" title="{html.escape(tip, quote=True)}">{text}</span>'
    else:
        tip = ' · '.join(x for x in (tok['surface'], tok.get('strongs'), tok['entry']) if x)
        word = f'<span class="w" title="{html.escape(tip, quote=True)}">{text}</span>'
    return f"{html.escape(tok.get('lead', ''))}{word}{html.escape(tok.get('punct', ''))}"


def build_html(passages, commit):
    anchor = lambda p: f"{p['book'].lower()}-{p['chapter']}"
    nav = ''.join(f'<a href="#{anchor(p)}">{html.escape(p["title"])}</a>' for p in passages)
    body = []
    used = {r['id']: r for p in passages for r in p['supplyRules']}
    labels = {rule: r['label'] for rule, r in used.items()}
    candidates = sum(r['status'] != 'decided' for r in used.values())
    gate = (f' {candidates} of the {len(used)} rules in use are proposals that have not been approved.' if candidates else '')
    for p in passages:
        body.append(f'<section id="{anchor(p)}"><h2>{html.escape(p["title"])}</h2>')
        for v in p['verses']:
            vid = f"{anchor(p)}-{v['verse']}"
            words = ' '.join(token_html(t, labels) for t in v['tokens'])
            first = ' '.join(token_html(t, labels) for t in ht.sourced_tokens(v['tokens']))
            body.append(f'<p class="verse" id="{vid}"><a class="n" href="#{vid}">{v["verse"]}</a>'
                        f'<span class="full">{words}</span><span class="first">{first}</span></p>')
        body.append('</section>')
    version = f'<a href="{REPO_URL}/commit/{commit}">{commit[:7]}</a>' if commit else 'a local build'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Charis</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
<h1>Charis</h1>
<p>Every English word traces to one original, throughout the canon.</p>
</header>
<div class="note"><strong>Draft for review, not approved Charis text.</strong> Each plain word is checked
against one source word and the glossary. Words in <span class="s">grey italics</span> are supplied for
English and have no source word; each is added under a supply rule of the glossary.{gate} Hover or tap a
word to see its source, or the rule that supplied it.</div>
<p class="downloads">Download: <a href="charis.json" download>charis.json</a>
<a href="charis.csv" download>charis.csv</a>
<label><input type="checkbox" id="plain"> plain text</label>
<label><input type="checkbox" id="sourced"> sourced words only</label></p>
<nav>{nav}</nav>
{''.join(body)}
<footer>Built from {version}. <a href="{REPO_URL}">Source and glossary</a>. Charis text is licensed CC BY-SA 4.0;
the Hebrew source is the Open Scriptures Hebrew Bible.</footer>
</main>
<script>
['plain', 'sourced'].forEach(function (name) {{
  var box = document.getElementById(name);
  var apply = function () {{ document.body.classList.toggle(name, box.checked); }};
  box.addEventListener('change', apply);
  apply();
}});
</script>
</body>
</html>
"""


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default=str(root / 'site'), help='output directory (default: site/)')
    args = parser.parse_args(argv)
    commit = os.environ.get('GITHUB_SHA', '')
    passages = load_passages(root)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'index.html').write_text(build_html(passages, commit), encoding='utf-8')
    (out / 'charis.json').write_text(build_json(passages, commit), encoding='utf-8')
    (out / 'charis.csv').write_text(build_csv(passages), encoding='utf-8')
    (out / '.nojekyll').write_text('', encoding='utf-8')
    verses = sum(len(p['verses']) for p in passages)
    print(f'site: {len(passages)} passage(s), {verses} verses written to {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
