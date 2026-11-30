---
name: dict-research
description: Research a Hebrew, Aramaic or Greek lemma for the Charis glossary before anything is written to dict.json - source identity, token and verse counts, morphology, hapax and proper-name status, neighbouring lemmas, who owns an English term, and the evidence for a cross-language counterpart. Use this whenever the task is to research, survey, look up or gather evidence on a lemma, Strong's number, Greek word or possible rendering, to find or test a Hebrew-Greek pair, or to check whether a lemma or English term is already taken, even when the request does not say research. Read-only.
argument-hint: "[H-number | Greek lemma | English term] ..."
allowed-tools: Bash(npm run survey *) Bash(npm run lxx *) Bash(npm run glean *) Bash(npm run concord *) Bash(npm run translit *) Bash(npm run stats *)
---

# Research a lemma

Gather source evidence about one or more lemmas and report it. This skill changes nothing: no edits to `dict.json`, no generated files, no commits. Its product is a research note in the conversation, which `dict-propose` or the author can act on.

The rules live in `docs/PREMISES.md`, `docs/INVARIANTS.md`, `docs/PROCESSES.md` and `docs/TOOLING.md`, in that order of precedence. Read them if they are not already in context. This file is only a procedure for PR1 steps 2 to 6 and PR5. Where it disagrees with those documents, follow them and tell the author the skill is stale.

Target: $ARGUMENTS

## 1. Pin down the identity

A lemma is identified by its source, never by an English word.

- **Hebrew or Aramaic**: the OSHB numeric lemma ID, written `H<number>` (`H2617`). Prefix markers (`b/`, `c/`, `l/` and so on) are not identities. A homograph letter (`2617 a`, `2617 b`) splits one number into distinct words that an entry may or may not cover, so note which.
- **Greek**: the lemma exactly as MorphGNT spells it (`κύριος`). No Greek Strong's numbers are retained, so never supply one.

Given an English word or a passage instead, work back to the source:

```
npm run glean -- kingdom             # YLT verses with the word: reference English, never Charis vocabulary
npm run survey -- --verse Num.24.7   # the source tokens of one verse: surface, lemma, morphology
```

`glean` prints Charis coordinates (`NUM/24:7`). `--verse` takes native references: `Num.24.7` for OSHB, `MATT.3.3` or `THES/1.1.1` for MorphGNT. English and source versification differ in places, so confirm the word really stands in the verse you opened. Take the identity from the lemma column: an inflected token is not a lemma.

## 2. Survey the sources

```
npm run survey -- H4438 βασιλεία     # any number of identities; add --json to parse the result
```

Keep these from the output, with their labels:

- **Tokens and verses.** Main-text word tokens and distinct native verses. Cite both with their units ("91 tokens in 82 verses"), because a bare number invites the tokens-for-verses mistake.
- **Note readings.** Qere and other alternatives, listed but never counted. Older entries cite totals that include them, so a count there can be a few higher. That is a difference of convention, not an error in the source.
- **Lexical components.** Homograph letters, and `+` on the first word of a multi-word name, where tokens outnumber occurrences.
- **Morphology.** OSHB part of speech, and how many tokens are tagged `Np` (proper noun). MorphGNT has no proper-noun tag, so a capitalised Greek lemma is a hint, not a ruling.
- **Hapax.** One token in its own corpus.
- **Samples.** Occurrences already written as glossary attestations. Use them instead of composing one by hand: an attestation is checked against the exact lemma token at that reference.
- **Glossary entry.** Whether the identity is already owned (I1). If it is, the work is a revision of that entry, not a new one.

## 3. Check what the English would collide with

Every English term has exactly one owner (P1, I2). For each term you would consider, including its inflected forms:

```
npm run survey -- --term kingdom --term kingdoms --term reign
```

An unowned term is not yet free. PR2 asks that it be tested against the lemmas that would naturally claim it, so survey the neighbours as well: the same root, the same semantic field, and the words of the other language usually glossed the same way. List each neighbour with its counts and whether it has an entry. Most later collisions start here.

## 4. Read the hard passages

Counts show where a lemma occurs, not what it means. Pick the passages most likely to break a single rendering (different referents, idioms, legal or cultic uses, poetry) and open each with `--verse`. `npm run concord -- <word>` and `glean` show how the reference English handled them; label it as YLT every time you quote it. Note where one English term would strain. That is the evidence an alternate under PR2 would need, and weighing it is the author's work.

## 5. Look for the counterpart

Every lemma is expected to gain a counterpart in the other language (P2). First check the two standing exceptions, because they change the question:

- **Hapax.** The survey says so.
- **A proper name with no counterpart name in the other testament.** `Np` tagging is the Hebrew evidence. Then look for a name for the same bearer in the other testament, whether transliterated or that language's own name. A title standing where the name would be is not a counterpart.

Whether an exception applies is the author's ruling. Report the evidence and say which exception it would be, without concluding it.

Otherwise gather checked witnesses, and keep each one separate from the pairing it might support:

- **The NT taking up a Hebrew passage.** `npm run survey -- --xref Ps.16.10` lists the verses of the other testament linked to a verse. They are leads, not quotations. Open both sides with `--verse` and say which Greek lemma stands where the Hebrew one does.
- **The LXX.** `npm run lxx -- Gen.1.1` shows a verse and `npm run lxx -- --lemma βασιλεία` counts a lexeme by book. It is Greek only and not an alignment, with its own versification and its own headword spellings, so a zero can be a spelling difference. Cite only references you opened, as "LXX Gen.1.1 (inspected)".
- **Singularity.** A lemma already paired cannot pair again. The survey shows the owning entry and its lemmas. If the natural counterpart is taken, say so and name the entry. That is a finding to report, not an obstacle to work around.

One convenient verse is a lead, not a correspondence (P6). Say how many passages you checked and what you left unchecked.

## 6. Report

Reply with a research note in this shape, one per identity. Keep every heading and write "not checked" under it rather than dropping it, so that the gaps stay visible.

```
### <identity>: <one line on what the lemma is>
**Distribution**: N tokens in M verses (main text); note readings; components; where it concentrates
**Morphology and exceptions**: part of speech; proper-noun tokens; hapax or not; which P2 exception might apply, and the evidence
**Glossary state**: existing entry or none; each term considered and who owns it
**Neighbours**: lemma, counts, entry or none, the term each would claim
**Passages opened**: reference, what the source shows, the YLT wording (labelled)
**Counterpart evidence**: candidate, the witnesses checked with their references, what is still unverified
**Open questions for the author**
```

End by saying plainly what the note does not establish: counts are not meaning, reference English is not Charis vocabulary, and occurring together is not equivalence.
