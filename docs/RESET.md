# Glossary-first reset

## Approved boundary

The project restarts from its glossary rather than revising the previous translated text. The author approved retiring the old translation and viewer, obsolete translation-only tooling, old dictionary decisions, and redundant generated output. Source evidence and useful research tooling remain.

No previous rendering approval carries forward. The initial glossary is a small candidate set for review, not a claim of full vocabulary coverage. Each source lemma gets one stable primary rendering or loanword with grammatical forms. It may additionally own enumerated alternates, provided no English term has two owners (P1, decided 2026-11-06). The reset was first drafted with a "no sense splits" rule, before that decision was merged into it; the starter glossary proposes no alternates.

## Historical recovery

The pre-reset revision is `4ecd56aa9990ba160ccf44160f822c6e9ad0d8f5`. The reset does not rewrite history. To inspect a retired file without changing the working tree:

```sh
git show 4ecd56aa9990ba160ccf44160f822c6e9ad0d8f5:dict.json
git show 4ecd56aa9990ba160ccf44160f822c6e9ad0d8f5:asset/bible.csv
```

The reset was written from that revision and so predates the 2026-11-05 work on reversible mapping. Its Genesis 1:1–5 starter candidates (old schema, including the proposed `earth`/`land`, `be`/`become`, and `spirit`/`wind` alternates) and its `assign.json` selection format were not carried into the reset; they remain at `710dad40a1835a7b356a901b4b31cf7efa497db5`:

```sh
git show 710dad40a1835a7b356a901b4b31cf7efa497db5:dict.json
```

Use `git ls-tree -r --name-only` with that revision to locate other old files. Historical files are evidence of earlier work, not active lexical authority. Do not restore an entire old tree over new work merely to consult it.

## Retained foundation

- Vendored Hebrew and Greek source texts, analyses, provenance, and licenses.
- Reference texts and book/verse-coordinate metadata.
- Transliteration mapping tables and research tools.
- Reproducible source ingestion, tests, and glossary validation.

The LXX is a desired research witness, not an already verified alignment dataset. A proposed correspondence must disclose when LXX evidence has not yet been checked.

## Publication boundary

Removing the local viewer and deployment workflow stops this repository's active viewer build path. It does not unpublish a previously deployed website or delete remote hosting resources. No remote publication or unpublication is part of this reset.

Later, on 2026-12-13, the author approved replacing that deployed site with a new draft viewer built from the current glossary and verified drafts (`docs/TOOLING.md`, Published viewer). The old viewer remains retired.

## Next lexical work

Review the starter group, test proposed renderings against difficult occurrences, and examine neighboring terms before expanding. Keep proposed forms and correspondences explicit. Approval of this reset authorizes infrastructure and cleanup, not candidate vocabulary.
