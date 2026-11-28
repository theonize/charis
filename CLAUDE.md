# Charis — agent instructions

Read `docs/README.md` first. Precedence: PREMISES > INVARIANTS > PROCESSES > TOOLING > this file.

## Hard rules

<<<<<<< HEAD
- Rendering decisions (which English word for a lemma) are HUMAN-gated.
  Propose in dict.json as `candidate`; never promote to `decided` yourself.
- The writing pass is dict-driven and near-deterministic: judgment goes into
  dict.json (rendering, `forms`, senses); application goes through
  `npm run impute` and the `imputation` skill. Never free-hand translate.
- An English term (by spelling) belongs to exactly one dict entry (P1/I2,
  absolute — lint errors). An entry may own several terms (`senses[]`
  alternates); within a language each term binds to one lemma (`terms`).
  Which term stands at each occurrence lives in `assign.json`, never in prose.
- Supplied English (no source lexeme) is marked `[like this]`; never impute
  into or out of brackets.
- Never edit bible.csv without lemma justification from `data/lemmas.json`.
- One lemma per commit; commit message per I6 (lemma, old/new rendering,
  rationale, outstanding count).
- `npm run verify` (tests + typecheck + check-all) must pass before commit —
  enforced by `.githooks/pre-commit` (`git config core.hooksPath .githooks`).
- Derived data (`data/lemmas.json`, `embeddings.db`) is gitignored and
  rebuilt by script; vendored sources (`data/sources/`) are committed and only
  changed via `npm run fetch-sources` SHA bumps.
=======
- Current phase: glossary and source research. The previous translated corpus and viewer are retired; do not recreate them as a shortcut.
- One source lemma has one rendering or transliterated loanword, with grammatical forms. No sense splits, contextual synonyms, or hidden alternate renderings.
- Rendering choices, transliteration conventions, and singular Hebrew–Greek correspondences are HUMAN-gated. Propose in `dict.json` as `candidate`; never promote yourself. Reset approval is not vocabulary approval.
- `dict.json` is the sole glossary authority; generate the readable review rather than editing it independently.
- Ground source identities and attestations in retained source data. Do not invent LXX support or confuse an inflected token with a lemma.
- Preserve source data, provenance, licenses, reference texts, and verse-coordinate metadata. Vendored `data/sources/` changes only through explicit pinned-source updates, not manual edits.
- Run `npm run verify` before declaring changes complete. Do not commit or push unless asked. For requested lexical commits, keep one entry/correspondence per commit and explain the change and rationale.
- Read `docs/TOOLING.md` for current commands. Do not resurrect obsolete imputation, app, or deployment commands from history.
>>>>>>> 6d4949b (planning)

## Research boundaries

<<<<<<< HEAD
| Task | Command |
|---|---|
| find occurrences | `npm run glean -- <term> [--prefix]` / `npm run concord -- <word>` |
| apply rendering | `npm run impute -- <id> --replace a,b [--term t] [--ambiguous H###] [--write]` |
| check alternate selection | `npm run check-assign` |
| verify family word-order | `npm run check-alignment -- <id> <id> ...` |
| all invariants | `npm run check-all` (or `npm run verify` for full gate) |
| transliterate | `npm run translit -- <heb|grk> <word>` |
| rebuild derived data | `npm run rebuild` / `npm run build-lemmas` |
| progress | `npm run stats` |
=======
Reference English is not approved Charis vocabulary. Mechanical transliteration output is not automatically the approved loanword spelling. Validation can check schema, uniqueness, provenance links, and generated consistency; humans adjudicate semantic fit and grammatical forms.
>>>>>>> 6d4949b (planning)

NT epistle coordinates can embed the ordinal, e.g. `THES/1/1:1`. Source/reference versifications and omissions differ; inspect mapping warnings rather than fabricating coverage.