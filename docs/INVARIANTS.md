# Invariants

These rules govern the glossary phase. A passing glossary check is not evidence that a translated Bible exists or that a candidate is linguistically correct.

## I1 — Unique lemma ownership

Each source lemma belongs to one glossary entry. Check source identities, including original Greek lemma strings where Strong's numbers are unavailable. No sense-based subentries or alternate contextual renderings are permitted.

## I2 — Distinct renderings and singular correspondence

Distinct entries cannot claim the same rendering. A shared rendering across languages belongs to one explicit correspondence entry, with at most one lemma per language. Pairing evidence and uncertainty must be recorded; duplicate entries are not a workaround.

## I3 — Explicit grammatical forms

Forms express the grammar of the chosen rendering, not replacement vocabulary. Mechanical checks validate structure; human review must establish that forms are inflections rather than synonyms.

## I4 — Human approval

New proposals are candidates. A machine cannot infer approval from a nonempty rendering, a successful test, or an old dictionary status. Decisions require explicit human authorization and recorded rationale.

## I5 — Source evidence and provenance

Source identifiers and occurrence references must be traceable to retained source data. Reference English is labeled as such. LXX evidence is not asserted without a checked witness. Source text licensing and provenance remain intact.

## I6 — Decision history

When a lexical decision is committed, record the lemma identities, old and new rendering, rationale, and remaining questions. Keep lexical changes focused on one entry/correspondence; infrastructure resets may be separate changes. Agents do not commit or push unless asked.

## I7 — Reproducibility

The readable glossary is generated from `dict.json`; stale output fails verification. Derived lemma data is rebuilt from the vendored sources. Research commands must work without the retired translated corpus or viewer.

## I8 — Honest validation boundary

Schema validation, uniqueness checks, tests, and type checking are mechanical gates. Semantic fit, actual equivalence, grammatical adequacy, and approval are human judgments. Do not represent checks as proving those judgments.