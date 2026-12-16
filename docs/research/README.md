# Research

Research kept here is evidence for glossary decisions. It is never the glossary: `dict.json` is the only authority (P7), and a term is a rendering only when it stands in a glossary field.

## What lives here

| Kind | Files | How it is made |
|---|---|---|
| Lemma notes | `lemma/<entry id>.md` | written by hand, by the author or an assistant |
| Lexical graph | `LEXICAL-GRAPH.md` | by hand, with estimates from `npm run graph` |
| LXX recheck | `LXX-RECHECK.md` | by hand, with counts from `python3 scripts/lxx_cooccurrence.py` |
| Passage studies | `GENESIS-1-1-5.md` and `GENESIS-1-1-5-NOTES.md` | the first by `npm run research:genesis`, the second by hand |

Generated files are never edited by hand. Authored files are not checked mechanically, so their accuracy rests on the rules below.

## Lemma notes

One note per glossary entry, named for the entry id: `lemma/davar.md`. Research usually comes before the entry, so the note takes the id the entry would have. If nothing ends up proposed the note stays, and says so in its state line. A note covers every lemma of its entry and the counterparts considered for it. Research on a lemma that belongs to another entry goes in that entry's note, with a link from this one.

A note begins with three lines:

- **Identities**: the lemmas it covers, and the counterparts considered (`H1697`; considered: `ῥῆμα`, `λόγος`).
- **Checked**: the date it was last checked against the sources, and by whom.
- **State**: no entry yet, entry proposed, or entry decided.

Then these headings, in this order, with "not checked" under any that is empty so that the gaps stay visible:

1. Distribution
2. Morphology and exceptions
3. Glossary state
4. Terms weighed
5. Neighbours
6. Passages opened
7. Counterpart evidence
8. Open questions for the author

## Rules for anything written here

- Counts carry their unit and convention ("91 tokens in 82 verses, main text"). `npm run survey` sets the convention; say so when a figure comes from anywhere else.
- A reference is cited only if the verse was opened. An LXX reference says "(inspected)".
- Reference English is labelled every time it is quoted (YLT, NET) and is never Charis vocabulary.
- A note may weigh English terms. It does not choose one: the proposal is the `dict.json` entry, and approval is the author's.
- Calling a New Testament passage a quotation or an allusion is the writer's judgement, and is labelled as that.
- Say what was not checked. A note that lists its gaps is worth more than one that looks finished.

## Notes and entries

- The entry's `rationale` stays short and says what a reviewer has to weigh. The verse-by-verse evidence lives in the note, and the entry carries one note pointing to it: `Research: docs/research/lemma/<id>.md`.
- When a note and its entry disagree, the entry is what the glossary says and the note is out of date. Correct the note, or raise the question with the author.
- A note changes in the same commit as the entry change it supports. Research with no entry change is committed as `research: <id> — <what was added>`.
