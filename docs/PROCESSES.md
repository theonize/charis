# Processes

## PR1 — Glossary entry

1. Choose a short source passage as a discovery window (the first pilot is Genesis 1:1–5), inventory every source token, then select a small lexical group with important distinctions.  A passage-led study is not a batch of verses to rewrite.
2. Identify each source lemma from the vendored texts, and its language: OSHB tags every word Hebrew or Aramaic, and an Aramaic lemma has a number of its own.  Gather occurrences and grammatical forms; distinguish a lemma from an inflected token.
3. Build corpus-wide occurrence counts and retain raw native references, source tokens, lemma attributes, and morphology.  Separate numeric lexical IDs from prefix/function markers; preserve homograph annotations rather than silently collapsing their evidence.  Inspect difficult contrast passages in the source with explicitly labeled reference English, checking versification.  Counts establish distribution, not semantic fit.  Difficult contexts test the primary rendering first; an alternate is proposed only through PR2.
4. Propose one primary English rendering or a transliterated loanword.  Record rationale, forms, occurrence evidence, and unresolved questions.
5. Research the cross-language correspondence: every lemma is expected to gain a counterpart in the other language (P2), unless a P2 exception applies (a true hapax legomenon, or a proper name with no counterpart name in the other testament) — then say which in the correspondence rationale.  An Aramaic lemma stands with Hebrew here: look for its Greek counterpart, and note any Hebrew lemma that is the same word, since the two may share an entry.  Where checked witnesses point to more than one counterpart, record each as a suggestion and leave the correspondence unforced.  Separate checked textual pairings from an adopted equivalence.  If no checked LXX evidence exists, say so.
6. Check neighboring entries for collisions and lost distinctions.
7. Save as `candidate` in `dict.json` with null decisions (and null rendering when unresolved); generate the readable glossary, research dossier, and run verification.  Any passage trial must be mechanically generated from dictionary plus source tokens, in source order, with unresolved vocabulary and grammar/prefix gaps visible.  Label base token glosses as incomplete research apparatus, never a fluent translation.  A readable draft in English order may be kept beside the mechanical trial only as a verified hybrid draft (`docs/TOOLING.md`, Hybrid translation draft): every unbracketed word is checked against its source morpheme and the glossary, every term not yet decided is marked in the pre-reading track and kept out of the final track, every word without a source morpheme is bracketed and licensed by a supply rule (PR7), and the result is labeled a draft for review, not Charis text.
8. Ask the human to adjudicate.  Only explicit approval permits a decided entry.  General approval of tooling does not approve vocabulary.

## PR2 — A rendering does not fit

Reconsider the primary rendering against all occurrences.  Consider a more precise academic term or transliteration.  Record unresolved difficulty honestly.

When one source term still resists a single English term, P1 permits several, each owned by it alone:
1. Group the occurrences by usage and draft the proposed alternate: its term, rationale, defining passages, and grammatical forms.
2. Check ownership.  The proposed term must be unowned (I2) — test it against the terms other lemmas would naturally claim, not only against current entries.
3. Adversarial pass: try to collapse back to the primary rendering.  An alternate survives only if collapse demonstrably loses meaning.  Note where the choice between terms is itself interpretive; the alternate then imports interpretation at those passages.
4. Record it under the entry's `alternates` as `candidate` with a null decision.  The human adjudicates each alternate separately; approving a primary rendering does not approve its alternates.

Do not introduce contextual renderings outside `alternates`, or exceptions hidden in grammatical forms or notes.

## PR3 — Transliteration

Use the retained tables to inspect source spellings consistently.  Record any proposed reader-facing spelling and its forms in the glossary.  An approved convention must be documented; do not silently normalize the author's example spellings or treat them as source lemma identities.

## PR4 — Collision and correspondence review

When two distinct terms would share a rendering, revisit the lexical proposals.  A genuine approved cross-language correspondence belongs in one entry; same-language neighbors remain distinct.  Uncertainty is a reason to defer approval, not to fabricate equivalence.

## PR5 — Reference research

Rebuild the lemma index from retained sources.  Use gleaning and concordance against the reference text, remembering that its English vocabulary is not Charis's approved glossary.  Verse mappings and source omissions must remain visible.  Keep research on a lemma as a note under `docs/research/lemma/`, as `docs/research/README.md` describes: a note is evidence, never glossary authority.  Source updates use the pinned-source acquisition process, not manual edits to vendored texts.

## PR6 — Review and version control

Regenerate the readable glossary and the other derived artifacts (`npm run rebuild` does all of them) and run `npm run verify`.  Review the diff, evidence, and candidate statuses.  Commit only when requested.  Old translation text and viewer are recoverable from the pre-reset revision documented in `RESET.md`; do not copy them back as active authority.

## PR7 — Supplied words

A draft is written in two passes.  The first sets down the sourced words alone, in English order, each checked against its source morpheme and the decided glossary (P1).  The second adds the words English needs and the source does not have, and adds them only by rule (I9).

1. For each word to be supplied, name the supply rule in `dict.json` that licenses it and the source word that triggers it.  If no rule licenses the word, do not supply it: leave the sourced words standing, however bare, and propose a rule or a grammatical form instead.
2. Never supply a word that repeats or replaces a source term, even where the source leaves it unsaid.  Never use a supplied word to reach a rendering the glossary has not decided: a bracketed `came to` before `be` is the undecided `become`.
3. Where a rule's check fails on the source word's tags but its trigger holds, record the reason on the token as an exception.  The generated draft lists every exception for review.
4. To propose or change a rule, state the trigger in the source, list each word, and say for each whether an entry owns it or would naturally claim it.  A word an entry owns is borrowed by naming that entry, and the rule's notes argue the borrowing.  Record the rule as `candidate` with a null decision and the passages that use it.  The human adjudicates each rule separately; approving a draft's vocabulary does not approve its rules.
5. A changed rule is checked against every stored draft: `npm run verify` fails where a supplied word is no longer licensed.  Fix the draft, or bring the question to the author.  Do not loosen a rule's check to make a draft pass.
