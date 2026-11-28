# Invariants

These rules govern the glossary phase. A passing glossary check is not evidence that a translated Bible exists or that a candidate is linguistically correct.

<<<<<<< HEAD
## I1 — Source-side mapping

For every source term S with decided terms R₁…Rₙ in DICT (primary `rendering` + `senses[]` alternates): every occurrence of S renders as a conjugation of the term expected there — its `assign.json` assignment, else the default (the lemma's first bound term, else the primary). No occurrence of S renders as anything else. Supplied `[..]` text never satisfies a lemma.

**Check:** `check-assign` (every assignment names a real entry, verse, occurrence count and allowed term) + `check-mapping` (each verse contains every term expected at its occurrences). Not yet checked: absence of a wrong term alongside the right one.

## I2 — English-term ownership (absolute)

Every English term claimed in DICT — primary rendering, listed `forms`, every sense rendering and its `forms`; compared by spelling, case-insensitively — is owned by exactly one entry. There is no intentional-collision exception: genuine Hebrew↔Greek correspondence is expressed by pairing the lemmas in one entry (P1), not by two entries sharing English. Within an entry, each term is bound to at most one lemma per language (lemmas of a language that has several declare their `terms`). Supplied `[..]` words are outside DICT and outside I2.

**Check:** `dict-lint` / `check-collisions` — invert every entry's owned terms; any term with two owners is an error.
=======
## I1 — Unique lemma ownership

Each source lemma belongs to one glossary entry. Check source identities, including original Greek lemma strings where Strong's numbers are unavailable. No sense-based subentries or alternate contextual renderings are permitted.

## I2 — Distinct renderings and singular correspondence

Distinct entries cannot claim the same rendering. A shared rendering across languages belongs to one explicit correspondence entry, with at most one lemma per language. Pairing evidence and uncertainty must be recorded; duplicate entries are not a workaround.

## I3 — Explicit grammatical forms

Forms express the grammar of the chosen rendering, not replacement vocabulary. Mechanical checks validate structure; human review must establish that forms are inflections rather than synonyms.
>>>>>>> 6d4949b (planning)

## I4 — Human approval

New proposals are candidates. A machine cannot infer approval from a nonempty rendering, a successful test, or an old dictionary status. Decisions require explicit human authorization and recorded rationale.

## I5 — Source evidence and provenance

Source identifiers and occurrence references must be traceable to retained source data. Reference English is labeled as such. LXX evidence is not asserted without a checked witness. Source text licensing and provenance remain intact.

<<<<<<< HEAD
- Every verse present exactly once; book/chapter/verse coordinates continuous and matching the canonical versification chosen (document the versification scheme once, in DICT or here).
- Record format valid (CSV column count / JSON schema) for every record.
- No empty verses without an explicit marker (`[]`).
- Supplied-word markers `[..]` pair and do not nest.
=======
## I6 — Decision history
>>>>>>> 6d4949b (planning)

When a lexical decision is committed, record the lemma identities, old and new rendering, rationale, and remaining questions. Keep lexical changes focused on one entry/correspondence; infrastructure resets may be separate changes. Agents do not commit or push unless asked.

## I7 — Reproducibility

The readable glossary is generated from `dict.json`; stale output fails verification. Derived lemma data is rebuilt from the vendored sources. Research commands must work without the retired translated corpus or viewer.

## I8 — Honest validation boundary

<<<<<<< HEAD
## I6 — Decision provenance

Every change to a rendering in DICT is a commit whose message (or linked doc) states: lemma, old rendering, new rendering, rationale, occurrence count affected. No silent DICT edits.

**Check:** commit-lint on diffs touching DICT.

## I7 — Base-text traceability

Every verse diffable back to its YLT source (`json/ylt.json`). Deviations from YLT are the translation work; they must be reachable by diff, never by regeneration that erases history.

## I8 — Canonical data purity

Canonical files contain text + coordinates + lemma tags only. No presentation markup, no commentary inline. The supplied-word marker `[..]` is data (it records that a word has no source lexeme), not presentation. Commentary/apparatus live in parallel files keyed by coordinate.
=======
Schema validation, uniqueness checks, tests, and type checking are mechanical gates. Semantic fit, actual equivalence, grammatical adequacy, and approval are human judgments. Do not represent checks as proving those judgments.
>>>>>>> 6d4949b (planning)
