# Charis — agent instructions

Read `docs/README.md` first. Precedence: PREMISES > INVARIANTS > PROCESSES > TOOLING > this file.

## Hard rules

- Current phase: glossary and source research. The previous translated corpus and viewer are retired; do not recreate them as a shortcut. The current draft viewer (`npm run site`, deployed from `master`) shows only verified hybrid drafts, labelled as drafts.
- English → source is a function (P1/I2, absolute): each English term, by spelling and modulo grammatical inflection, is owned by exactly one glossary entry. An entry normally has one rendering or transliterated loanword with grammatical forms; it may carry enumerated `alternates`, each owned by no other entry and each separately human-gated. No contextual synonyms or hidden renderings: a term not recorded in `dict.json` does not exist.
- A word with no source lexeme is supplied in a draft only under a supply rule recorded in `dict.json` (`supply`; P1, I9), marked, and tagged with its rule and the source word that triggers it. Where no rule licenses a word, leave it out. Never supply a word that repeats or replaces a source term, or one that reaches an undecided rendering by another road (a bracketed `came to` before `be`).
- Every Greek lemma should have a Hebrew pair and every Hebrew lemma a Greek pair (P2); a single-language entry is a gap to close unless a P2 exception applies (true hapax legomenon, or proper name with no counterpart name in the other testament, e.g. Yahweh). Never fabricate a pair to close the gap. Aramaic lemmas are entered as Aramaic (`arc`) and stand where Hebrew stands; one may share an entry with the Hebrew lemma that is the same word.
- Rendering choices, transliteration conventions, singular Hebrew–Greek correspondences, and supply rules are HUMAN-gated. Propose in `dict.json` as `candidate`, or as `suggestions` where the evidence does not single out one counterpart; never promote yourself. Reset approval is not vocabulary approval.
- `dict.json` is the sole glossary authority; generate the readable review rather than editing it independently.
- Ground source identities and attestations in retained source data. Do not invent LXX support or confuse an inflected token with a lemma.
- Preserve source data, provenance, licenses, reference texts, and verse-coordinate metadata. Vendored `data/sources/` changes only through explicit pinned-source updates, not manual edits.
- Run `npm run verify` before declaring changes complete. Do not commit or push unless asked. For requested lexical commits, keep one entry/correspondence per commit and explain the change and rationale.
- Read `docs/TOOLING.md` for current commands. Do not resurrect obsolete imputation, app, or deployment commands from history.

## Research boundaries

Reference English is not approved Charis vocabulary. Mechanical transliteration output is not automatically the approved loanword spelling. Validation can check schema, uniqueness, provenance links, and generated consistency; humans adjudicate semantic fit and grammatical forms.

NT epistle coordinates can embed the ordinal, e.g. `THES/1/1:1`. Source/reference versifications and omissions differ; inspect mapping warnings rather than fabricating coverage.