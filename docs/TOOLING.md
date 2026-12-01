# Tooling

Charis is in its glossary/research phase. There is no active translated corpus, viewer, imputation command, or deployment pipeline. The source texts and reference English are research inputs, not a new translation.

## Commands

| Task | Command |
|---|---|
| Install pinned dependencies | `npm ci` |
| Full local gate | `npm run verify` |
| Unit tests | `npm test` |
| Type check | `npm run typecheck` |
| Glossary schema and semantic checks | `npm run dict-lint` |
| Generate readable glossary | `npm run glossary` |
| Check readable glossary is current | `npm run glossary:check` |
| Research integrity checks | `npm run check-all` |
| Rebuild derived research data and review | `npm run rebuild` |
| Rebuild source lemma index | `npm run build-lemmas` |
| Find reference English occurrences | `npm run glean -- <term> [--prefix]` |
| Search reference English | `npm run concord -- <word>` |
| Inspect a vendored LXX verse (native reference) | `npm run lxx -- Gen.1.1` |
| LXX occurrences of an exact lexeme, by book | `npm run lxx -- --lemma <lemma>` |
| Source survey of lemma identities: counts, morphology, sample attestations | `npm run survey -- <H-number\|Greek lemma> ...` |
| Every occurrence of an identity, optionally in one book | `npm run survey -- --refs H1697 [--book Deut]` |
| Source tokens of one native verse (OSHB or MorphGNT), with its YLT verse | `npm run survey -- --verse Gen.2.4` |
| Other-testament verses cross-referenced to a native verse | `npm run survey -- --xref Ps.16.10 [--has <identity>]` |
| Which glossary entry owns an English term | `npm run survey -- --term <word>` |
| Mechanical transliteration | `npm run translit -- <heb\|grk> <word>` |
| Glossary progress | `npm run stats` |
| Generate Genesis 1:1–5 inventory, occurrence index, evidence, and dossier | `npm run research:genesis` |
| Check Genesis research artifacts are current | `npm run research:check` |
| Regenerate the mechanical test translation of Genesis 1 | `npm run translate` |
| Check the test translation is current | `npm run translate:check` |
| Run source research regression tests (Python 3, standard library) | `npm run research:test` |
| Refresh pinned source copies (explicit source-update task only) | `npm run fetch-sources [-- morphgnt\|oshb\|lxx]` |

## Authority and derived artifacts

- `dict.json`: hand-reviewed canonical glossary. Every starter entry is a candidate; no old approvals are inherited.
- `tool/glossary.schema.json`: machine-readable structure. An entry's additional English terms are explicit `alternates` (`rendering`, `status`, `forms`, `rationale`, `decision`); the legacy `senses` field is rejected. A correspondence may list `suggestions`: lemmas of another language recorded as possible counterparts, each with its rationale and attestations, without being claimed.
- `docs/GLOSSARY.md`: generated review of the canonical glossary. Regenerate after editing the dictionary; do not maintain it by hand.
- `data/sources/`: retained vendored source evidence. Source documentation records upstream provenance and licenses; never edit source texts in place.
- `data/lemmas.json`: derived occurrence index, regenerated from source texts. Not a replacement for inspecting source morphology or a proof of translation equivalence.
- `data/translit-heb.json` and `data/translit-grk.json`: retained mechanical mappings. Their output is a research spelling, not an automatic approval of a reader-facing loanword.

Reference English helps locate and inspect passages. It must not be reported as the new Charis translation. `glean` and `concord` search English text, not Strong's identifiers; for source-lemma occurrences use `npm run survey`, or inspect the rebuilt lemma index and the vendored source texts. MorphGNT uses Greek lemma strings rather than Strong's numbers; retain that identity instead of inventing identifiers. NT epistle coordinates can include an ordinal segment, such as `THES/1/1:1`.

## Review loop

1. Inspect source attestations and neighboring terms.
2. Edit a candidate in `dict.json`, including evidence, grammatical forms, rationale, and open questions.
3. Run `npm run glossary`.
4. Run `npm run verify`.
5. Review the generated entry with the author. Passing checks do not approve it.

## Passage-led pilot artifacts

`npm run research:genesis` reads retained OSHB XML directly, preserving native coordinates, raw morphology, exact lemma components, and source word IDs. It indexes the eight first-batch numeric identities across all retained OT books, counting main-text words (not alternative note readings). See `docs/research/GENESIS-1-1-5.md` for the complete source inventory, dictionary-derived candidate review, mechanical base-token gloss, and inspected Hebrew/YLT contrast passages. The three JSON artifacts under `data/research/` retain raw occurrence evidence and SHA-256 input manifests.

Edit `docs/research/GENESIS-1-1-5-NOTES.md` for authored research discussion and `dict.json` for proposals; regenerate the dossier, never hand-edit derived tables. After changing the dictionary, run both `npm run glossary` and `npm run research:genesis`, then `npm run verify`. The full gate runs the Python research tests and the stale-artifact check; `rebuild` regenerates the pilot as well. Python 3 is required; no extra Python packages are needed. Counts and passing tests are not semantic or human approval.

## Source survey

`npm run survey` reads the vendored texts directly and changes nothing. For each identity it reports word tokens and distinct native verses, OSHB homograph components, morphology (how many tokens are tagged as proper nouns, and where a rarely used tag stands), the Hebrew or Aramaic split, the consonantal forms the lemma takes, MorphGNT part of speech, whether the lemma is a hapax, the glossary entry that owns it, and sample occurrences already in the form glossary attestations require. For a Greek lemma it adds the count of the identical lexeme in the vendored LXX, which is occurrence evidence only. `--refs` lists every occurrence instead, each one usable as an attestation. The text view shortens long lists and says so; `--json` is complete.

An identity that does not occur is a result, not a failure, and exits 0: absence from the other testament is itself evidence. Exit 1 means that a `--verse` or `--xref` reference could not be found, or that `--term` found two owners for one term.

Counting convention: word tokens in the main text, at native references. Readings inside notes (qere and other alternatives) are listed separately and never added in, the same policy as the Genesis pilot. `data/lemmas.json` is built differently: it also counts note readings and uses remapped reference coordinates, so totals taken from it can be higher (H2617: 251 there; 247 main-text tokens plus 4 note readings). Say which convention a cited count follows, and whether it counts tokens or verses. In a multi-word name OSHB tags each word and marks the first with `+`, so tokens outnumber occurrences.

`--verse` prints the YLT verse under the source tokens, found through the retained VerseMap and labelled as reference English. `--xref` lists the verses of the other testament that `asset/xref.csv` links to a native verse, converted to native references the same way; `--has` keeps only those that contain a given identity. They are leads for finding where the NT takes up a Hebrew passage, not quotations: open both verses with `--verse` before citing either.

## Test translation

`npm run translate` writes `docs/translation/GENESIS-1.md`, a mechanical test of the translation pipeline and not Charis text. It renders the source in order, one output per morpheme: a glossary rendering where one exists, and the original Hebrew where none does. No English is supplied for what the source lacks. Only one inflection is applied (a plural noun takes its entry's plural form); verb inflection, prefixes and suffixes have no rules yet, and per-occurrence selection between alternates is not recorded, so the primary rendering is used. Regenerate it after every change to `dict.json`; `npm run verify` fails when it is stale.

## Validation limits

A lemma's `lang` is `heb`, `arc` (Aramaic) or `grk`. OSHB tags every word Hebrew or Aramaic, and an attestation is accepted only at a word tagged with the lemma's language. Hebrew and Aramaic `lemmaKind: "manual-headword"` marks `lemma` as a manually supplied Hebrew-script label, not a source-verified lexical headword. OSHB supplies numeric lemma attributes (checked against `strongs` and the attestation token); its word text is inflected. `strongs` may end in OSHB's homograph letter (`H2617a`), and is then attested only at a word carrying that letter. The label is not an identity, so homographs may share a spelling. Script validation cannot authenticate a Hebrew headword or its association with that identity; human lexical review remains necessary. Greek `lemmaKind: "source-lemma"` marks the spelling checked against MorphGNT. Greek `strongs` must be null because no sourced mapping is retained.

Mechanical validation enforces data shape, identity ownership, singular correspondence structure, single ownership of every English term (renderings, alternates, and forms), and reproducible review output. It cannot determine that a candidate fits every context, that two lemmas are equivalent, or that a listed form is linguistically appropriate. Those remain human judgments.

`data/sources/lxx/` retains the Rahlfs 1935 LXX with lexemes and morphology (CC BY-NC-SA 4.0, CCAT-derived; terms and caveats in `data/sources/SOURCES.md`). It is a Greek-only witness, not a Hebrew–Greek alignment: `npm run lxx` shows that a lexeme occurs in an LXX verse, never which Hebrew word it renders. References are upstream-native and LXX versification differs from WLC and KJV, so check the verse rather than assuming the same number. Lexeme spelling conventions differ from MorphGNT (unnormalized Unicode, active headwords such as `λυτρόω`), so a zero-hit lookup is not proof of absence. Cite LXX support only with the reference actually inspected; glossary attestations still accept only OSHB and MorphGNT sources, and entry notes saying no LXX corpus is vendored predate this source and have not been rechecked. Future translation application must be built against the approved glossary, not revived from obsolete scripts with different rules.