# Premises

Charis is a scholarly, lexically consistent Bible translation. The active project is currently its glossary and research foundation, not a published translated corpus.

## P1 — Lexical equivalence (reversible)

Every English term traces to exactly **one** source term, everywhere it occurs, modulo grammatical inflection: from any English word, its original is recoverable. English → source is a function; this is the invariant that does not bend.

A source term normally owns one stable English rendering or transliterated loanword. It **may** own more than one, provided none of them is owned by any other source term: the English vocabulary is partitioned by source, never shared. Each additional term is an enumerated, separately approved alternate in the glossary.

- **Identity is spelling.** An English term is its spelling, whatever its part of speech. Inflected forms belong to their headword's owner.
- **One term is the default.** Study a word's full range of usage to choose its rendering before proposing a second. If English cannot carry the range, consider transliteration first. An alternate must survive an attempt to collapse it back into the primary rendering.
- **No hidden vocabulary.** Contextual synonyms, paraphrastic substitutions, and renderings not recorded in the glossary are not permitted. Multiplicity is explicit and bounded, or it does not exist.
- **Selection is data.** When translation resumes, which of a source term's renderings stands at each occurrence must be recorded per occurrence, never decided silently verse by verse.
- **Prefixes are source terms.** A Hebrew prefix (ו, ה, ל, ב, מ, כ, interrogative ה, relative ש) is a morpheme of the source and owns its English term like any lemma. A prefix and its free-standing form are one lemma (מ- and מִן; שֶׁ- and שֶׁ). One source word may therefore yield several English words, one per morpheme, in source order: בְּרֵאשִׁית is "in" + the rendering of ראשית. An article heard only in a preposition's vowel (בַּ, לַ, כַּ) is in the source and is rendered.
- **Markers without an English counterpart are not rendered.** The object marker אֵת (H853) has no English word, so it produces none; it is recorded in the glossary with a null rendering and a note, and the translation shows nothing for it. The interrogative ה is rendered by the sentence's question form, not by a word, and is likewise recorded with a null rendering.
- **Pronoun suffixes are pronouns.** A pronominal suffix is the bound form of the personal pronoun of its person, gender and number, and shares that pronoun's entry, as a prefix shares its free form's. Its English case is inflection, read from what it is attached to: possessive on a noun (his), object on a verb, preposition or particle (him); the free pronoun takes the subject form (he). The directional and paragogic ה and נ are not pronouns and are left for their own rule.
- **Pronouns keep Hebrew's person, number and gender distinctions.** Where English has one pronoun for several Hebrew ones, each Hebrew person, number and gender takes its own English term, so that P1 holds: singular "thou, thee, thy" against plural "you, your", and a marked feminine where English has none ("you (f)", "they (f)"). Two lemmas of the same person are distinct words with distinct terms: אֲנִי is "I" (with "me" and "my", which the first-person suffix also takes) and the longer, emphatic אָנֹכִי is "I myself".
- **Supplied words are marked.** When translation resumes, English with no source lexeme (supplied copulas, articles, case prepositions) is outside P1 and must be marked `[like this]`, so that every unmarked word is reversible. Supplied words come only from supply rules recorded in the glossary, each approved by a human like a rendering; a draft that tries a rule not yet approved says so.

(Decided 2026-11-06 and carried into the glossary-first reset 2026-11-28. The reset was drafted from the earlier "one lemma, one rendering; no sense splits" rule, which this replaces. That supplied words come only from rules was decided 2026-12-13.)

## P2 — Singular cross-language correspondence

An adopted Hebrew–Greek correspondence is singular: a lemma does not acquire different counterparts by context. Corresponding lemmas share their rendering. Distinct terms must remain distinguishable; a broad semantic category is not a license to merge them. Unresolved correspondences remain unresolved rather than being forced.

Every lemma should have a counterpart: each Greek lemma a Hebrew pair, and each Hebrew lemma a Greek pair. A single-language entry is a gap to close, not a resting state. There are two standing exceptions, each recorded as the reason in the correspondence rationale: a true hapax legomenon; and a proper name with no counterpart name in the other testament. A name has no synonym: its counterpart can only be a name for the same bearer, whether the other language transliterates it (אברהם, Ἀβραάμ) or uses its own (מצרים, Αἴγυπτος). Names that have one are not exempt and should be paired. A title or description standing where the name would be is a substitution, not a counterpart: the Greek NT never writes יהוה, and κύριος does not pair with it. This expectation directs research; it does not license a fabricated or convenient pair. Until a counterpart is found and approved, the entry stays visibly unresolved.

The Hebrew Bible is written in two languages. Its Aramaic passages (Daniel 2:4–7:28, Ezra 4:8–6:18 and 7:12–26, Jeremiah 10:11, and two words of Genesis 31:47) are sources in their own right, and their lemmas are entered as Aramaic, not as Hebrew. For pairing, Aramaic stands where Hebrew stands: an Aramaic lemma looks for a Greek counterpart, under the same exceptions. A Hebrew lemma and an Aramaic lemma that are the same word may also share one entry and its rendering. That correspondence is singular and human-gated like any other, and it does not close the gap toward Greek.

Between an unresolved correspondence and a candidate there is a suggestion. A suggestion records a lemma of another language as a possible counterpart, with the witnesses that were checked, and claims nothing: the suggested lemma stays free, and several entries may suggest the same one. A correspondence is a candidate only when one counterpart has been chosen and entered. Where checked witnesses point to more than one lemma, as when both ῥῆμα and λόγος answer דבר, each is recorded as a suggestion and the correspondence is not forced. A suggestion never merges two words: the lemma that is not chosen remains a distinct word, takes an English term of its own, and looks for a counterpart of its own.

The LXX can supply evidence, not automatic equivalence. Keep observed translation pairings separate from the project's proposed or approved correspondence. Do not claim LXX support without a checked source and passage.

## P3 — Precision over familiarity

Scholarly and academic vocabulary is welcome. Choose the precise word rather than a familiar approximation. Readability cannot justify erasing lexical distinctions.

## P4 — Transliteration is legitimate

Names and useful technical vocabulary may be loanwords. Record the source spelling, transliteration, grammatical forms, and rationale in the glossary. Existing mechanical transliteration tables are research tools, not blanket approval of every resulting reader-facing spelling. A reader-facing convention or exception needs explicit human approval.

A word stays a loanword when three things hold: it has two real senses, the text draws on both, and no single English word carries them. Dividing such a word between two English terms would keep P1, since each would still trace to one source, but the reader would no longer see that one word stands behind both, and the insight that rests on that is lost. רוח is the model case: spirit and wind, played on together in Ezekiel 37 and, through πνεῦμα, in John 3:8. Two senses are not enough where one English word copes, nor are two English words for one sense. Whether a word qualifies is judged and approved by a human, word by word; the lexical graph (`npm run graph -- --splits`) finds candidates and decides nothing.

(The loanword rule was decided 2026-12-16.)

## P5 — Human lexical authority

Rendering choices, loanword spellings, and cross-language correspondences are human-gated. Assistants propose candidates; they do not approve them. Approval of the reset is not approval of its starter vocabulary or of old dictionary choices.

## P6 — Source-grounded research

Source texts and attested occurrences are evidence. English reference translations are aids, not lexical authorities. Preserve grammatical and lexical distinctions and canonical echoes; do not infer a universal equivalence from one convenient verse. No free-hand translated corpus is produced in this phase.

## P7 — One canonical glossary

`dict.json` is the machine-readable authority. The readable glossary is generated from it. Definitions and research notes may explain usage but may not introduce renderings: every term, including an alternate, is an explicit glossary field. Derived artifacts must have reproducible generators.

## P8 — History rather than active baggage

Retired translation drafts, viewer code, and obsolete decisions belong in git history, not competing active datasets. Record rationale for new lexical decisions. Do not inherit old approval statuses during the reset.

## P9 — Open and attributable

Project-authored material is CC BY-SA 4.0. Retained sources keep their own licenses and provenance. Do not imply that the project license replaces upstream terms.