# Charis

Every English word traces to one original, throughout the canon.

Charis is an open-source Bible translation project for readers willing to learn its vocabulary. Precision takes priority over familiarity; scholarly English and transliterated loanwords are welcome. Grammatical inflection is allowed. A source word normally has one rendering; where it has more, each is an enumerated term that belongs to it alone. Contextual synonym-swapping is not allowed.

## Current phase: glossary first

The earlier translated text and viewer have been retired into git history. This repository now develops the lexical foundation before producing a new translated corpus. Existing reference translations are research aids, not Charis text.

- `dict.json` — canonical, machine-readable glossary, with the rules for words English needs and the source lacks; new choices are candidates.
- [docs/GLOSSARY.md](docs/GLOSSARY.md) — generated readable review.
- [docs/README.md](docs/README.md) — governing principles and workflows.
- [docs/translation/](docs/translation/) — generated Genesis 1 test drafts for review of the glossary: a mechanical one, a pre-reading track with proposals marked, and a final track with approved terms only. Not Charis text.
- <https://theonize.github.io/charis/> — the verified draft as a web page, with CSV and JSON downloads; rebuilt from `master` on every push.
- [docs/TOOLING.md](docs/TOOLING.md) — research and validation commands.
- [docs/RESET.md](docs/RESET.md) — reset scope and historical recovery.

Source lemmas receive a stable rendering or loanword, and no English term is shared between two of them. An approved Hebrew–Greek correspondence is singular and shares its renderings. LXX usage may support a proposal, but an observed translation pairing is not automatically an approved equivalence. Distinct words must retain their distinctions.

Rendering, correspondence, loanword, and supply-rule decisions require human approval. A green test suite validates the data and tools, not the correctness of a lexical judgment.

## Development

Install dependencies with `npm ci`, rebuild research data with `npm run rebuild`, and run `npm run verify`. See the tooling document for the glossary review loop.

## License

Project-authored material is licensed under [CC BY-SA 4.0](LICENSE). Retained source texts and analyses retain their upstream terms; see [source provenance](data/sources/SOURCES.md). The draft viewer is built by `npm run site` and deployed to GitHub Pages from `master`.