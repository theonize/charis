# Tooling

Charis is in its glossary/research phase. There is no approved translated corpus and no imputation command. The source texts and reference English are research inputs, not a new translation. The Genesis 1 outputs under `docs/translation/` are test drafts of the glossary, not Charis text. The hybrid draft, without its unapproved vocabulary, is published as a draft viewer at <https://theonize.github.io/charis/> (see Published viewer).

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
| Which glossary entry owns an English term, and which supply rules reserve or borrow it | `npm run survey -- --term <word>` |
| Graph of linked Hebrew, Greek and English words (statistical evidence; builds `build/lexical-graph.sqlite`) | `npm run graph -- <entry\|H-number\|Greek lemma\|English word> ...` |
| Lemmas that reference English divides between words | `npm run graph -- --splits [--all]` |
| Read-only SQL over the graph | `npm run graph -- --sql "SELECT ..."` |
| Mechanical transliteration | `npm run translit -- <heb\|grk> <word>` |
| Glossary progress, with the count of supply rules at each state | `npm run stats` |
| Generate Genesis 1:1–5 inventory, occurrence index, evidence, and dossier | `npm run research:genesis` |
| Check Genesis research artifacts are current | `npm run research:check` |
| Regenerate the mechanical test translation of Genesis 1 | `npm run translate` |
| Check the test translation is current | `npm run translate:check` |
| Verify the stored hybrid drafts and regenerate both tracks, pre-reading and final | `npm run translate:hybrid` |
| Check the hybrid drafts verify and both tracks are current | `npm run translate:hybrid:check` |
| Source morphemes, their grammar, allowed terms and the supply rules of a chapter, for drafting | `python3 scripts/hybrid_translate.py --packet Gen 1` |
| Verify one hybrid draft without writing anything | `python3 scripts/hybrid_translate.py --verify data/translation/gen-1.json` |
| Build the viewer and its CSV/JSON downloads into `site/` | `npm run site` |
| Run source research regression tests (Python 3, standard library) | `npm run research:test` |
| Refresh pinned source copies (explicit source-update task only) | `npm run fetch-sources [-- morphgnt\|oshb\|lxx]` |

## Authority and derived artifacts

- `dict.json`: hand-reviewed canonical glossary. No old approvals are inherited: every entry starts as a candidate, and each gate (rendering, correspondence, alternate, supply rule) is decided separately by the author. `npm run stats` reports how many stand at each state; a decided rendering does not decide the entry's correspondence. Its `supply` list holds the supply rules: the only licence for a word a draft supplies (I9).
- `tool/glossary.schema.json`: machine-readable structure. An entry's additional English terms are explicit `alternates` (`rendering`, `status`, `forms`, `rationale`, `decision`); the legacy `senses` field is rejected. A correspondence may list `suggestions`: lemmas of another language recorded as possible counterparts, each with its rationale and attestations, without being claimed. A supply rule has an `id`, a `label`, a prose `trigger`, its `words` (each reserved, or borrowed by naming the `entry` that owns it, with an optional `when` of its own), an optional `agreement: "pronoun"`, a `check` on the OSHB tags of the anchoring source word (or null), and the same `status`, `rationale`, `notes` and `decision` as an entry.
- `docs/GLOSSARY.md`: generated review of the canonical glossary, with the supply rules after the entries. Regenerate after editing the dictionary; do not maintain it by hand.
- `data/sources/`: retained vendored source evidence. Source documentation records upstream provenance and licenses; never edit source texts in place.
- `data/translation/<passage>.json`: a hybrid draft, written by a model or a person against the source packet and kept as data. It is authored input to the verifier, not a generated file, and not glossary authority.
- `docs/translation/`: generated readable drafts (`GENESIS-1.md` mechanical, `GENESIS-1-PREREADING.md` and `GENESIS-1-FINAL.md` from the hybrid draft). Regenerate; do not edit by hand.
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

Edit `docs/research/GENESIS-1-1-5-NOTES.md` for authored research discussion and `dict.json` for proposals; regenerate the dossier, never hand-edit derived tables. After changing the dictionary, run `npm run glossary`, `npm run research:genesis`, `npm run translate` and `npm run translate:hybrid`, then `npm run verify`. The full gate runs the Python research tests and the stale-artifact check; `rebuild` regenerates the pilot as well. Python 3 is required; no extra Python packages are needed. Counts and passing tests are not semantic or human approval.

## Source survey

`npm run survey` reads the vendored texts directly and changes nothing. For each identity it reports word tokens and distinct native verses, OSHB homograph components, morphology (how many tokens are tagged as proper nouns, and where a rarely used tag stands), the Hebrew or Aramaic split, the consonantal forms the lemma takes, MorphGNT part of speech, whether the lemma is a hapax, the glossary entry that owns it, and sample occurrences already in the form glossary attestations require. For a Greek lemma it adds the count of the identical lexeme in the vendored LXX, which is occurrence evidence only. `--refs` lists every occurrence instead, each one usable as an attestation. The text view shortens long lists and says so; `--json` is complete.

An identity that does not occur is a result, not a failure, and exits 0: absence from the other testament is itself evidence. Exit 1 means that a `--verse` or `--xref` reference could not be found, or that `--term` found two owners for one term or an owner for a word a supply rule reserves. `--term` also names the supply rules that list the word: a reserved word is unowned and no entry may claim it; a borrowed word keeps its owner.

Counting convention: word tokens in the main text, at native references. Readings inside notes (qere and other alternatives) are listed separately and never added in, the same policy as the Genesis pilot. `data/lemmas.json` is built differently: it also counts note readings and uses remapped reference coordinates, so totals taken from it can be higher (H2617: 251 there; 247 main-text tokens plus 4 note readings). Say which convention a cited count follows, and whether it counts tokens or verses. In a multi-word name OSHB tags each word and marks the first with `+`, so tokens outnumber occurrences.

`--verse` prints the YLT verse under the source tokens, found through the retained VerseMap and labelled as reference English. `--xref` lists the verses of the other testament that `asset/xref.csv` links to a native verse, converted to native references the same way; `--has` keeps only those that contain a given identity. They are leads for finding where the NT takes up a Hebrew passage, not quotations: open both verses with `--verse` before citing either.

## Test translation

`npm run translate` writes `docs/translation/GENESIS-1.md`, a mechanical test of the translation pipeline and not Charis text. It renders the source in order, one output per morpheme: a glossary rendering where one exists, and the original Hebrew where none does. No English is supplied for what the source lacks. Only one inflection is applied (a plural noun takes its entry's plural form); verb inflection, prefixes and suffixes have no rules yet, and per-occurrence selection between alternates is not recorded, so the primary rendering is used. Regenerate it after every change to `dict.json`; `npm run verify` fails when it is stale.

## Hybrid translation draft

`npm run translate:hybrid` covers what the mechanical test cannot: English word order, verb inflection, and the words English needs that the source lacks. The drafting is done by a model or a person; the script only supplies the source and checks the result (`scripts/hybrid_translate.py`).

1. `--packet <Book> <Chapter>` prints the supply rules and, for each verse, the OSHB morphemes in source order with the owning entry, its status, and the terms that entry allows: the rendering, its listed forms, and each alternate with its forms, the decided ones (`alternates`) apart from the candidates (`candidateAlternates`). `original` is the morpheme's Hebrew. Each morpheme also carries its OSHB `segment` and the `features` decoded from it (part of speech, stem, conjugation, person, gender, number, state, whether the word has the article, and whether the construct chain it opens ends in a word with the article, `chainArticle`), which are what a supply rule's check reads. Unrendered markers (such as `et`, H853) are counted and left out.
2. The draft is written to `data/translation/<passage>.json`: per verse, a list of tokens in English order. A source token names its morpheme (`source`, as `word:piece`), the owning `entry`, its `text`, and an `alternate` when one is chosen. Where the alternate is still a candidate, the token also names the `approved` term it would replace and says `why` it is tried there, in one line. A source word the glossary has no English for keeps its Hebrew as `text`, with `entry` null when no entry owns it. A supplied token carries `supplied: true`, the `rule` that licenses it and its `anchor`, the morpheme of the same verse that triggers the rule; it has no source or entry. One supplied token holds one word of its rule (`it` and `was` are two tokens). `lead` and `punct` hold the punctuation marks before and after the word, and nothing else.
3. `--verify` runs two passes. The first is P1: it fails unless every verse of the chapter is present in order; every rendered morpheme is used exactly once; each token names the entry that owns its morpheme; and the text is one of the entry's terms, compared without regard to case, or the Hebrew where there is none. A candidate term passes and is counted as not approved. `lead` and `punct` are printed as they stand, so the verifier refuses a letter, a digit, a space, a square bracket or a Markdown emphasis mark in them, and an opening parenthesis after a word: a word there would have no source and no mark. It also refuses a token key it does not know, so that a misspelt key cannot be passed over.
4. The second pass checks the supplied words against the supply rules of `dict.json` (I9). It fails unless each names a rule and an anchor; the word is one the rule lists, or, where the rule has `agreement: "pronoun"`, the subject or object term of the decided pronoun entry that agrees with the anchoring verb in person, gender and number; a borrowed word is a decided term of the entry it names (the rendering or a form of a decided entry, or a term of a decided alternate); and the rule's `check`, and the word's own `when`, hold for the anchor's features. Where the check fails but the trigger holds, the token records why in `exception`, in one line; an exception on a word whose check holds is an error. No rule may supply the same word twice at one anchor.
5. With no arguments the script verifies each registered passage and writes its two tracks (below), with supplied words in `[brackets]`, neighbouring ones in one pair. `--check` does the same without writing and fails if either is stale. `--render <json> --track final` prints one track. A new passage is registered in `HYBRID_PASSAGES` in the script.

### Two tracks

One draft file gives both tracks, so they cannot drift apart.

| | Pre-reading (`-PREREADING.md`) | Final (`-FINAL.md`) |
|---|---|---|
| For | judging proposals in the context of a passage | seeing what the approved glossary yields by itself |
| Renderings and alternates | approved and candidate | approved only |
| Supplied words | under approved and candidate rules | under approved rules only; the others are left out |
| Not approved yet | shown in *italics*; proposed words are listed, a tried alternate with its reason, and candidate rules with what they supply | the approved term named by the draft, or the Hebrew when the entry is not decided |
| No English in the glossary | Hebrew | Hebrew |

Deciding a term or a rule in `dict.json` moves it into the final track at the next `npm run translate:hybrid`; the draft is not edited. That includes an alternate: once it is decided, it stands in the final track wherever the draft chose it, so review those choices when deciding it. "Final" names the gate, not the finish: word order and the choice of forms are still the drafter's.

Only Genesis 1 is registered. `check-all` (and so `npm run verify`) runs the check, and `rebuild` regenerates the draft. Because the verifier requires the glossary's terms, the exact listed forms and the supply rules as they stand, a change to `dict.json` can make a stored draft fail; fix the draft, not the check.

A draft may apply candidate rules so that the author can judge them in context; the pre-reading track and the viewer say which rules are candidates, and `npm run stats` counts them. Where no rule licenses a word, the draft goes without it: Genesis 1 reads `flutter` bare, because rachaph has no listed forms and no rule supplies `did`.

What the verifier does not establish:

- **A rule's trigger is not checked, only its tags.** The check reads the OSHB tags of one source word, and for `chainArticle` those of the construct chain it opens. It cannot tell a volitive imperfect from a future, a chain made definite by a suffix or an unarticled name from an indefinite one, or whether a clause is verbless; the copula rule has no check at all. A supplied word that passes is licensed, not shown to be right.
- **Candidate rules are proposals.** That a draft verifies under a candidate rule says nothing about whether the rule will be approved.
- **Form choice is not checked against morphology.** Any listed form of the owning entry passes, whether or not it suits the token's tense, number or person.
- **Word order, sense and punctuation are the drafter's.** A passing draft is P1-consistent in its unbracketed words and rule-licensed in its bracketed ones, and nothing more. It is a draft for the author's review, not approved text.

## Published viewer

`npm run site` (`scripts/build_site.py`) builds the static viewer into `site/`, which is not tracked. It reads every passage registered in `HYBRID_PASSAGES`, stops with an error if one fails either pass of the verifier, and writes the files below. Its vocabulary is approved only: where a draft tries a candidate alternate the approved term stands instead, and a passage with a word that has no approved term is left out, with a message. Words supplied under candidate rules are shown and labelled, as they were before the tracks existed.

- `index.html`: the text by verse. Supplied words are shown in grey italics; each sourced word carries its Hebrew surface form, Strong's number and owning entry as a tooltip, and each supplied word the rule that added it, that rule's status when it is not decided, and the source word it is anchored to. A checkbox shows the sourced words alone. The page states that it is a draft for review, not approved Charis text, and how many of the rules in use are unapproved proposals.
- `charis.json`: every passage with the supply rules it uses (`id`, `label`, `status`, `trigger`, and `supplied`, the number of words it added) and its verses and tokens. A sourced token has its text, entry, source morpheme, surface, morphology and chosen alternate; a supplied token has its text, `rule`, `ruleStatus`, `anchor`, the anchor's surface and word, and any `exception`. Each verse has `text`, `text_plain` and `text_sourced`.
- `charis.csv`: one row per verse (`ref`, `book`, `chapter`, `verse`, `status`, `text` with supplied words in brackets, `text_plain` with the same words unmarked, `text_sourced` with no supplied word at all).

`.github/workflows/pages.yml` runs the build on every push to `master` and deploys it to GitHub Pages; it can also be started by hand from the Actions tab. Nothing else publishes. A draft that no longer verifies fails the workflow and leaves the previous deployment in place, so the site updates only when `master` holds a verifying draft. A passage appears on the site once it is registered in `HYBRID_PASSAGES` and every word in it has an approved term.

This viewer was built new for the glossary-first project at the author's request (2026-12-13) and replaced the pre-reset site. It shares no code or text with the retired viewer; do not restore that one from history.

## Validation limits

A lemma's `lang` is `heb`, `arc` (Aramaic) or `grk`. OSHB tags every word Hebrew or Aramaic, and an attestation is accepted only at a word tagged with the lemma's language. Hebrew and Aramaic `lemmaKind: "manual-headword"` marks `lemma` as a manually supplied Hebrew-script label, not a source-verified lexical headword. OSHB supplies numeric lemma attributes (checked against `strongs` and the attestation token); its word text is inflected. `strongs` may end in OSHB's homograph letter (`H2617a`), and is then attested only at a word carrying that letter. The label is not an identity, so homographs may share a spelling. Script validation cannot authenticate a Hebrew headword or its association with that identity; human lexical review remains necessary. Greek `lemmaKind: "source-lemma"` marks the spelling checked against MorphGNT. Greek `strongs` must be null because no sourced mapping is retained.

Mechanical validation enforces data shape, identity ownership, singular correspondence structure, single ownership of every English term (renderings, alternates, and forms), the separation of supply-rule words from that vocabulary (reserved, or borrowed from the entry that owns them), and reproducible review output. It cannot determine that a candidate fits every context, that two lemmas are equivalent, that a listed form is linguistically appropriate, or that a supply rule's trigger is sound. Those remain human judgments.

`data/sources/lxx/` retains the Rahlfs 1935 LXX with lexemes and morphology (CC BY-NC-SA 4.0, CCAT-derived; terms and caveats in `data/sources/SOURCES.md`). It is a Greek-only witness, not a Hebrew–Greek alignment: `npm run lxx` shows that a lexeme occurs in an LXX verse, never which Hebrew word it renders. References are upstream-native and LXX versification differs from WLC and KJV, so check the verse rather than assuming the same number. Lexeme spelling conventions differ from MorphGNT (unnormalized Unicode, active headwords such as `λυτρόω`), so a zero-hit lookup is not proof of absence. Cite LXX support only with the reference actually inspected; glossary attestations still accept only OSHB and MorphGNT sources. `python3 scripts/lxx_cooccurrence.py` counts same-verse co-occurrence for the glossary's pairs and names the rivals; its limits are in `docs/research/LXX-RECHECK.md`. Future translation application must be built against the approved glossary, not revived from obsolete scripts with different rules.