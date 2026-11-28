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
| Mechanical transliteration | `npm run translit -- <heb\|grk> <word>` |
| Glossary progress | `npm run stats` |
| Generate Genesis 1:1–5 inventory, occurrence index, evidence, and dossier | `npm run research:genesis` |
| Check Genesis research artifacts are current | `npm run research:check` |
| Run source research regression tests (Python 3, standard library) | `npm run research:test` |
| Refresh pinned source copies (explicit source-update task only) | `npm run fetch-sources` |

<<<<<<< HEAD
| Script | Purpose | Serves |
|---|---|---|
| `glean <lemma\|strongs>` | List every occurrence: coordinates, current rendering, form, context line | PR1.2 |
| `impute <entry> --replace … [--term t]` | Apply one headword across the occurrences that expect it (assign.json / defaults); mixed verses → ambiguous queue; never touches `[supplied]` text; emits diff, never auto-commits | PR1.6 |
| `check-mapping` | Verify DICT lemma→English is applied 1:1 corpus-wide | I1 |
| `check-assign` | Validate `assign.json` (entry → verse → term per occurrence) against dict bindings and lemma occurrence counts | I1 |
| `check-collisions` | Invert DICT owned terms (rendering + forms + sense renderings); any term with >1 owning entry is an error | I2 |
| `check-translit` | Regenerate transliterals from source spellings; diff against corpus | I3 |
| `check-structure` | Versification + schema validation | I4 |
| `check-xref` | Quotation-pair rendering consistency via xref.csv | I5 |
| `check-all` | Run every check; CI entry point | all |
| `dict-lint` | DICT format validation + commit-message provenance check | I6 |
| `translit <heb\|grk> <word>` | One-off transliteration via mapping tables | PR2 |
| `concord <english-word>` | Reverse concordance: where does this English word appear, from which lemmas | PR4 |
| `build` | Regenerate CSV/JSON/graph outputs from canonical data | PR7 |
| `stats` | Progress dashboard: lemmas decided/applied, books passed, invariant status | — |
| `embed-db` | Build/refresh libsql verse-embedding DB (see below) | PR1.2–3, PR5 |

Selection data: `assign.json` (root, canonical, hand-maintained, human-gated like dict.json) holds the per-occurrence choice among an entry's terms; unlisted occurrences take their default. Shape: `{ version, assignments: { <entry-id>: { <verse-id>: [term, …] } } }`, validated by `check-assign`.

Prerequisite data work: **done** — DICT.txt migrated by hand to `dict.json` (2026-07-24; 30 entries: lemma, Strong's, transliteral, rendering, senses[], status, rationale). `scripts/dict-lint.js` guards it. DICT.txt retained as historical source; new decisions go in dict.json only. Source quirks preserved as entry notes rather than silently fixed (H210→H120, H3405→H3045 per their own URLs; bare G5281; duplicate Neighbor; theos double-claim).
=======
## Authority and derived artifacts

- `dict.json`: hand-reviewed canonical glossary. Every starter entry is a candidate; no old approvals are inherited.
- `tool/glossary.schema.json`: machine-readable structure, including rejection of sense-split fields.
- `docs/GLOSSARY.md`: generated review of the canonical glossary. Regenerate after editing the dictionary; do not maintain it by hand.
- `data/sources/`: retained vendored source evidence. Source documentation records upstream provenance and licenses; never edit source texts in place.
- `data/lemmas.json`: derived occurrence index, regenerated from source texts. Not a replacement for inspecting source morphology or a proof of translation equivalence.
- `data/translit-heb.json` and `data/translit-grk.json`: retained mechanical mappings. Their output is a research spelling, not an automatic approval of a reader-facing loanword.
>>>>>>> 6d4949b (planning)

Reference English helps locate and inspect passages. It must not be reported as the new Charis translation. `glean` and `concord` search English text, not Strong's identifiers; inspect the rebuilt lemma index and vendored source texts for source-lemma occurrences. MorphGNT uses Greek lemma strings rather than Strong's numbers; retain that identity instead of inventing identifiers. NT epistle coordinates can include an ordinal segment, such as `THES/1/1:1`.

## Review loop

1. Inspect source attestations and neighboring terms.
2. Edit a candidate in `dict.json`, including evidence, grammatical forms, rationale, and open questions.
3. Run `npm run glossary`.
4. Run `npm run verify`.
5. Review the generated entry with the author. Passing checks do not approve it.

## Passage-led pilot artifacts

`npm run research:genesis` reads retained OSHB XML directly, preserving native coordinates, raw morphology, exact lemma components, and source word IDs. It indexes the eight first-batch numeric identities across all retained OT books, counting main-text words (not alternative note readings). See `docs/research/GENESIS-1-1-5.md` for the complete source inventory, dictionary-derived candidate review, mechanical base-token gloss, and inspected Hebrew/YLT contrast passages. The three JSON artifacts under `data/research/` retain raw occurrence evidence and SHA-256 input manifests.

Edit `docs/research/GENESIS-1-1-5-NOTES.md` for authored research discussion and `dict.json` for proposals; regenerate the dossier, never hand-edit derived tables. After changing the dictionary, run both `npm run glossary` and `npm run research:genesis`, then `npm run verify`. The full gate runs the Python research tests and the stale-artifact check; `rebuild` regenerates the pilot as well. Python 3 is required; no extra Python packages are needed. Counts and passing tests are not semantic or human approval.

## Validation limits

Hebrew `lemmaKind: "manual-headword"` marks `lemma` as a manually supplied Hebrew-script label, not a source-verified lexical headword. OSHB supplies numeric lemma attributes (checked against `strongs` and the attestation token); its word text is inflected. Script validation cannot authenticate a Hebrew headword or its association with that identity; human lexical review remains necessary. Greek `lemmaKind: "source-lemma"` marks the spelling checked against MorphGNT. Greek `strongs` must be null because no sourced mapping is retained.

Mechanical validation enforces data shape, identity ownership, singular correspondence structure, rendering collisions, and reproducible review output. It cannot determine that a candidate fits every context, that two lemmas are equivalent, or that a listed form is linguistically appropriate. Those remain human judgments.

No LXX alignment corpus is claimed by this reset. Record actual checked witnesses before citing LXX support. Future translation application must be built against the approved glossary, not revived from obsolete scripts with different rules.