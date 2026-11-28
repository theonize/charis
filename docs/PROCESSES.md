# Processes

## PR1 — Glossary entry

1. Choose a short source passage as a discovery window (the first pilot is Genesis 1:1–5), inventory every source token, then select a small lexical group with important distinctions. A passage-led study is not a batch of verses to rewrite.
2. Identify each source lemma from the vendored texts. Gather occurrences and grammatical forms; distinguish a lemma from an inflected token.
3. Build corpus-wide occurrence counts and retain raw native references, source tokens, lemma attributes, and morphology. Separate numeric lexical IDs from prefix/function markers; preserve homograph annotations rather than silently collapsing their evidence. Inspect difficult contrast passages in the source with explicitly labeled reference English, checking versification. Counts establish distribution, not semantic fit. Difficult contexts test the single rendering; they do not authorize sense splits.
4. Propose one English rendering or a transliterated loanword. Record rationale, forms, occurrence evidence, and unresolved questions.
5. Research any proposed cross-language correspondence. Separate checked textual pairings from an adopted equivalence. If no checked LXX evidence exists, say so.
6. Check neighboring entries for collisions and lost distinctions.
7. Save as `candidate` in `dict.json` with null decisions (and null rendering when unresolved); generate the readable glossary, research dossier, and run verification. Any passage trial must be mechanically generated from dictionary plus source tokens, in source order, with unresolved vocabulary and grammar/prefix gaps visible. Label base token glosses as incomplete research apparatus, never a fluent translation.
8. Ask the human to adjudicate. Only explicit approval permits a decided entry. General approval of tooling does not approve vocabulary.

## PR2 — A rendering does not fit

Reconsider the single rendering against all occurrences. Consider a more precise academic term or transliteration. Record unresolved difficulty honestly. Do not introduce alternate contextual renderings, numbered senses with separate words, or exceptions hidden in grammatical forms.

## PR3 — Transliteration

Use the retained tables to inspect source spellings consistently. Record any proposed reader-facing spelling and its forms in the glossary. An approved convention must be documented; do not silently normalize the author's example spellings or treat them as source lemma identities.

## PR4 — Collision and correspondence review

When two distinct terms would share a rendering, revisit the lexical proposals. A genuine approved cross-language correspondence belongs in one entry; same-language neighbors remain distinct. Uncertainty is a reason to defer approval, not to fabricate equivalence.

## PR5 — Reference research

Rebuild the lemma index from retained sources. Use gleaning and concordance against the reference text, remembering that its English vocabulary is not Charis's approved glossary. Verse mappings and source omissions must remain visible. Source updates use the pinned-source acquisition process, not manual edits to vendored texts.

## PR6 — Review and version control

Regenerate the readable glossary and run `npm run verify`. Review the diff, evidence, and candidate statuses. Commit only when requested. Old translation text and viewer are recoverable from the pre-reset revision documented in `RESET.md`; do not copy them back as active authority.