# Premises

Charis is a scholarly, lexically consistent Bible translation. The active project is currently its glossary and research foundation, not a published translated corpus.

<<<<<<< HEAD
## P1 — Lexical equivalence (reversible)

Every English term in the text traces to exactly **one** source term, everywhere it occurs, modulo grammatical conjugation: from any English word, its original is recoverable. English → source is a function; this is the invariant that does not bend.

A *source term* is a Hebrew/Aramaic lemma together with the Greek lemma(s) that share its definition (P2) — e.g. `elohim` + `θεός`, `ruach` + `πνεῦμα`, `qadosh` + `hagios`. Every Greek lemma should have such a Hebrew pair; a Greek-only entry is a gap to close, not a resting state. A source term normally owns one English term (or one transliterated loanword). It **may** own more than one, provided none of them is owned by any other source term: the English vocabulary is partitioned by source, never shared. Each additional term is an enumerated alternate in the dictionary (DICT).

- **Identity is spelling.** An English term is its spelling, whatever its part of speech: *sin* has one original, noun or verb. Inflected forms belong to their headword's owner.
- **Binding.** Within one language, each English term is carried by at most one lemma, so reversibility holds per language. A source term may therefore group several lemmas of one language only if their terms differ: `hayah` owns *be* and *become*; εἰμί carries *be*, γίνομαι *become*.
- **Selection is data.** Which of a lemma's terms stands at each occurrence is recorded per occurrence in `assign.json`, never decided silently verse-by-verse.
- **Supplied words are marked.** English with no source lexeme (supplied copulas, articles, case prepositions) is outside P1 and must be marked `[like this]` — the machine analogue of italics — so that every unmarked word is reversible.

(Amended 2026-11-06: previously "one lemma ↔ one English lemma" with a sense-split exception. The revision keeps reversibility absolute and makes multiplicity on the source side explicit and bounded.)
=======
## P1 — One lemma, one rendering

Each original-language lemma has one stable English rendering or transliterated loanword wherever it occurs. Grammatical inflection is permitted; contextual synonyms, paraphrastic substitutions, and sense splits are not. Study a word's full range of usage to choose its rendering, not to create exceptions. If English cannot carry the range, consider transliteration.
>>>>>>> 6d4949b (planning)

## P2 — Singular cross-language correspondence

An adopted Hebrew–Greek correspondence is singular: a lemma does not acquire different counterparts by context. Corresponding lemmas share their rendering. Distinct terms must remain distinguishable; a broad semantic category is not a license to merge them. Unresolved correspondences remain unresolved rather than being forced.

The LXX can supply evidence, not automatic equivalence. Keep observed translation pairings separate from the project's proposed or approved correspondence. Do not claim LXX support without a checked source and passage.

## P3 — Precision over familiarity

Scholarly and academic vocabulary is welcome. Choose the precise word rather than a familiar approximation. Readability cannot justify erasing lexical distinctions.

## P4 — Transliteration is legitimate

Names and useful technical vocabulary may be loanwords. Record the source spelling, transliteration, grammatical forms, and rationale in the glossary. Existing mechanical transliteration tables are research tools, not blanket approval of every resulting reader-facing spelling. A reader-facing convention or exception needs explicit human approval.

## P5 — Human lexical authority

Rendering choices, loanword spellings, and cross-language correspondences are human-gated. Assistants propose candidates; they do not approve them. Approval of the reset is not approval of its starter vocabulary or of old dictionary choices.

## P6 — Source-grounded research

Source texts and attested occurrences are evidence. English reference translations are aids, not lexical authorities. Preserve grammatical and lexical distinctions and canonical echoes; do not infer a universal equivalence from one convenient verse. No free-hand translated corpus is produced in this phase.

## P7 — One canonical glossary

`dict.json` is the machine-readable authority. The readable glossary is generated from it. Definitions and research notes may explain usage but may not introduce alternate renderings. Derived artifacts must have reproducible generators.

## P8 — History rather than active baggage

Retired translation drafts, viewer code, and obsolete decisions belong in git history, not competing active datasets. Record rationale for new lexical decisions. Do not inherit old approval statuses during the reset.

## P9 — Open and attributable

Project-authored material is CC BY-SA 4.0. Retained sources keep their own licenses and provenance. Do not imply that the project license replaces upstream terms.