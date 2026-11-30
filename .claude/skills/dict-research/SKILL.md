---
name: dict-research
description: Research a Hebrew, Aramaic or Greek lemma for the Charis glossary before anything is written to dict.json - source identity, token and verse counts, morphology, hapax and proper-name status, neighbouring lemmas, who owns an English term, and the evidence for a cross-language counterpart. Use this whenever the task is to research, survey, look up or gather evidence on a lemma, Strong's number, Greek word or possible rendering, to find or test a Hebrew-Greek pair, or to check whether a lemma or English term is already taken, even when the request does not say research. It never edits dict.json; the only file it writes is the lemma's research note.
argument-hint: "[H-number | Greek lemma | English term] ..."
allowed-tools: Bash(npm run survey *) Bash(npm run -s survey *) Bash(npm run lxx *) Bash(npm run -s lxx *) Bash(npm run glean *) Bash(npm run -s glean *) Bash(npm run concord *) Bash(npm run -s concord *)
---

# Research a lemma

Gather source evidence about one or more lemmas and report it. This skill never edits `dict.json` or a generated file, and makes no commits. Its product is a research note, which `dict-propose` or the author can act on. It weighs English terms but does not choose one: choosing is the proposal.

The rules live in `docs/PREMISES.md`, `docs/INVARIANTS.md`, `docs/PROCESSES.md` and `docs/TOOLING.md`, in that order of precedence. Read them if they are not already in context. This file is only a procedure for PR1 steps 2, 3, 5 and 6 and for PR5. Where it disagrees with those documents, follow them and tell the author the skill is stale.

The `allowed-tools` line above only spares a permission prompt for the commands used most. It is not a limit: read any file, and run any other command that changes nothing.

Target: $ARGUMENTS

## 1. Pin down the identity

A lemma is identified by its source, never by an English word.

- **Hebrew or Aramaic**: the OSHB numeric lemma ID, written `H<number>` (`H2617`). Prefix markers (`b/`, `c/`, `l/` and so on) are not identities. A homograph letter (`2617 a`, `2617 b`) splits one number into distinct words, each of which can be its own lemma: survey them apart (`H2617a`, `H2617b`) and say whether they are one word or two. Aramaic words have numbers of their own and are entered as Aramaic (`arc`), never as Hebrew; the survey shows the language whenever a token is Aramaic.
- **Greek**: the lemma exactly as MorphGNT spells it (`κύριος`). No Greek Strong's numbers are retained, so never supply one.

Four reference notations are in play, and a filter written in the wrong one matches nothing without saying so:

| Where | Looks like | Notes |
|---|---|---|
| OSHB, native | `Gen.2.4`, `1Chr.5.41`, `Ps.51.6` | Hebrew versification |
| MorphGNT, native | `MATT.3.3`, `THES/1.1.1`, `RVEL.1.18` | Charis book codes |
| Reference English (YLT), as `glean` prints it | `GEN/2:4`, `PSLM/51:4`, `ISAH/40:8` | codes from `asset/BOOK.txt`; English versification |
| LXX, upstream-native | `Ps.50.6`, `DanTh.3.24`, `JoshB.11.10` | its own numbering (Psalms run one lower for most of the book) and some book names of its own (`2Esdr` is Ezra and Nehemiah) |

Given an English word or a passage instead of an identity, work back to the source:

```
npm run -s glean -- kingdom             # YLT verses with the word: reference English, never Charis vocabulary
npm run -s survey -- --verse Num.24.7   # the source tokens of one verse, then its YLT verse
```

Take the identity from the lemma column: an inflected token is not a lemma. (`-s` only drops npm's banner lines.)

## 2. Survey the sources

```
npm run -s survey -- H4438 βασιλεία     # any number of identities; --json is complete where the text view shortens
```

Keep these from the output, with their labels:

- **Tokens and verses.** Main-text word tokens and distinct native verses. Cite both with their units ("91 tokens in 82 verses"), because a bare number invites the tokens-for-verses mistake.
- **Note readings.** Qere and other alternatives, listed but never counted. Older entries cite totals that include them, so a count there can be a few higher. That is a difference of convention, not an error in the source.
- **Lexical components.** Homograph letters, and `+` on the first word of a multi-word name, where tokens outnumber occurrences.
- **Morphology.** OSHB part of speech and how many tokens are tagged `Np` (proper noun); a tag carried by only a few tokens is listed with its references. MorphGNT has no proper-noun tag, so a capitalised Greek lemma is a hint, not a ruling.
- **Language.** Shown when any token is Aramaic.
- **Consonantal forms.** The spellings the lemma takes. For a name they are the main fact. For any number they are how you confirm it is the word you meant, since the sources carry no headword.
- **Hapax.** One token in its own corpus.
- **Glossary entry.** Whether the identity is already owned (I1). If it is, the work is a revision of that entry, not a new one.

An identity that is absent is reported as absent and the command still succeeds. Absence from the other testament is evidence, so record it.

## 3. Check what the English would collide with

Every English term has exactly one owner (P1, I2). For each term you would consider, including its inflected forms:

```
npm run -s survey -- --term kingdom --term kingdoms --term reign
```

An unowned term is not yet free. PR2 asks that it be tested against the lemmas that would naturally claim it, so survey the neighbours as well: the same root, the same semantic field, and the words of the other language usually glossed the same way. Their numbers may come from what you know of the languages, but confirm each from its consonantal forms and one opened verse before listing it, because a wrong number returns an equally tidy block. Read the notes of neighbouring entries too: several reserve a term for a lemma not yet entered. Most later collisions start here.

## 4. Read the hard passages

Counts show where a lemma occurs, not what it means.

```
npm run -s survey -- --refs H1697 --book Deut   # every occurrence in one book: reference, surface, lemma, morphology
npm run -s survey -- --verse Deut.19.15         # one verse in full, with its YLT verse beneath
```

Use `--refs` to find the passages most likely to break a single rendering (different referents, idioms, legal or cultic uses, poetry) and open each with `--verse`. Say whether the passages were chosen or sampled, since chosen passages prove nothing about proportions. The YLT line is reference English, labelled as such every time it is quoted. Read it against the tokens above it: the YLT asset is misaligned in places (Genesis 18:10 to 14 is one verse off). Note where one English term would strain. That is the evidence an alternate under PR2 would need, and weighing it is the author's work.

## 5. Look for the counterpart

Every lemma is expected to gain a counterpart in the other language (P2). First check the two standing exceptions, because they change the question:

- **Hapax.** The survey says so.
- **A proper name with no counterpart name in the other testament.** `Np` tagging is the Hebrew evidence. Then look for a name for the same bearer in the other testament, whether transliterated or that language's own name. A title standing where the name would be is not a counterpart.

Whether an exception applies is the author's ruling. Report the evidence and say which exception it would be, without concluding it.

Otherwise gather checked witnesses, and keep each one separate from the pairing it might support:

- **The NT taking up a Hebrew passage.** `npm run -s survey -- --xref Isa.40.8` lists the verses of the other testament linked to a verse, and `--has ῥῆμα --has λόγος` keeps only those containing a candidate. They are leads, not quotations. Open both sides with `--verse` and say which Greek lemma stands where the Hebrew one does. Calling a passage a quotation or an allusion is your judgement, so label it as that.
- **The LXX.** `npm run -s lxx -- Gen.1.1` shows a verse and `npm run -s lxx -- --lemma βασιλεία` counts a lexeme by book. It is Greek only and not an alignment, so which Greek word answers the Hebrew is your reading of the verse. It has its own versification, lacks some verses, and spells headwords its own way, so a zero can be a spelling difference. Cite only references you opened, as "LXX Gen.1.1 (inspected)".
- **Singularity.** A lemma already paired cannot pair again. The survey shows the owning entry and its lemmas. If the natural counterpart is taken, say so and name the entry. That is a finding to report, not an obstacle to work around.

When checked witnesses point to more than one counterpart, do not pick one. Report each with its witnesses: they belong in the entry as suggestions, which claim nothing, and choosing between them is the author's. `npm run -s survey -- <identity>` says which entries already suggest a lemma.

An Aramaic word that is the same word as a Hebrew one (`H4430` beside `H4428`) can share that lemma's entry and rendering, one lemma per language. Survey both and report the twin. That pairing is a correspondence for the author to gate, and it does not answer the question of a Greek counterpart.

A name the source spells in more than one way has no rule yet. Report the spellings and their counts instead of settling it.

One convenient verse is a lead, not a correspondence (P6). Say how many passages you checked and what you left unchecked.

## 6. Report

For a quick lookup (who owns a term, how often a lemma occurs) answer in the conversation. For research meant to support a proposal, or to be kept, write the note to `docs/research/lemma/<entry id>.md`, using the id the entry has or would take, and reply with a short summary and the path. `docs/research/README.md` has the rules for these notes; update an existing note rather than starting a second one.

The note has this shape. Keep every heading and write "not checked" under it rather than dropping it, so that the gaps stay visible. Use a table under a heading that has more than a handful of rows.

```
# <entry id>

- **Identities**: <lemmas covered>; considered: <counterparts considered>
- **Checked**: <date>, by <whom>
- **State**: no entry yet | entry proposed | entry decided

## Distribution
N tokens in M verses (main text); note readings; components; forms; where it concentrates
## Morphology and exceptions
part of speech; proper-noun tokens; hapax or not; which P2 exception might apply, and the evidence
## Glossary state
existing entry or none
## Terms weighed
each English term considered, who owns it, where it fits and where it strains
## Neighbours
lemma, counts, entry or none, the term each would claim
## Passages opened
reference, what the source shows, the YLT wording (labelled); chosen or sampled
## Counterpart evidence
each candidate, the witnesses checked with their references, what is still unverified
## Open questions for the author
```

End the note by saying plainly what it does not establish: counts are not meaning, reference English is not Charis vocabulary, and occurring together is not equivalence.
