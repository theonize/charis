---
name: dict-propose
description: Add or revise a candidate entry in the Charis glossary (dict.json) - a new lemma or Hebrew-Greek pair, a rendering, grammatical forms, an alternate, a correspondence, a rationale or a note - or a supply rule for words a draft may add, then regenerate and verify everything derived from it. Use this whenever the task is to propose, add, draft, enter, revise, correct or update a glossary entry, a supply rule or anything inside one, including small note fixes. It writes candidates only and never records an approval.
argument-hint: "[entry id or lemma, and what to propose or change]"
---

# Propose or revise a glossary entry

Write one candidate into `dict.json`, regenerate what is derived from it, and hand it to the author for adjudication. A proposal is never an approval: everything this skill writes stays `candidate` or `unresolved` with a null decision. Recording a decision is the job of `dict-approve` and needs the author's explicit word.

The rules live in `docs/PREMISES.md`, `docs/INVARIANTS.md`, `docs/PROCESSES.md` and `docs/TOOLING.md`, in that order of precedence. Read them if they are not already in context. This file is only a procedure for PR1 steps 4, 7 and 8, PR2, PR6 and PR7 step 4. Where it disagrees with those documents, follow them and tell the author the skill is stale.

Task: $ARGUMENTS

## Before writing

1. **Have the evidence.** Read the lemma's note under `docs/research/lemma/`. If there is none, there or in this conversation, run `dict-research` first. Counts, attestations and LXX references written from memory are how unverified claims reached earlier entries.
2. **Choose the rendering here.** The research note weighs terms; this is where one is proposed (PR1 step 4). One term is the default, a loanword comes before an alternate, and an alternate needs PR2.
3. **Check the terms before writing.** `npm run -s survey -- --term <rendering> --term <each form>` shows who owns each one now. A term that is owned cannot be proposed again.
4. **Work on a branch** from current `master`, in a worktree if another checkout is in use, so that the author can read the proposal before anything lands.
5. **One entry at a time.** Finish, regenerate and verify one entry before starting the next (I6).

## Write the entry

`tool/glossary.schema.json` gives the shape and `validateGlossary` in `tool/glossary.ts` is the gate. Append the entry at the end of `entries`; the generated glossary sorts by id.

Existing entries are models for layout only: `malkut` (a pair), `kyriakos` (Greek only), `yahweh` (resting under a P2 exception), `reshith` (carries an alternate). Many were written before the LXX was vendored and before counts had a fixed convention, so do not copy their "no LXX corpus is vendored" sentences or their counts without a unit.

What the checks cannot tell you, field by field:

- `id`: lowercase letters, digits and hyphens. There is no fixed scheme. Most ids transliterate the lemma, and loanword entries use the loanword. Pick one that a neighbouring lemma will not also want, and add a note when the choice is doubtful. Existing ids are not renamed.
- `rendering`: one English term, or `null` when nothing is proposed yet, in which case `forms` must be empty. Never two terms joined by a slash.
- `mode`: `translation` or `transliteration`. A loanword's reader-facing spelling is itself a proposal (P4), and `npm run translit` prints a consonant skeleton that is not that proposal.
- `status`: `candidate`. `decision`: `null`.
- `forms`: inflections of the rendering only. The keys are `plural`, `possessive`, `past`, `pastParticiple`, `presentParticiple`, `thirdPerson`, `firstPerson`, `presentPlural`, `pastPlural`, `comparative` and `superlative`. The last three before `comparative` exist for a verb whose forms differ by person or number (am, are, were). A different word is an alternate, never a form (I3). Every listed form is an owned term, so each one can collide, and a form that is not listed is not owned.
- `lemmas`: one, or one per language: Hebrew (`heb`), Aramaic (`arc`) and Greek (`grk`). Hebrew and Aramaic take `lemmaKind: "manual-headword"`, a Hebrew-script label and `strongs: "H…"`. Greek takes `lemmaKind: "source-lemma"`, the MorphGNT spelling and `strongs: null`. An Aramaic lemma is attested at a word OSHB tags as Aramaic, and may join the entry of the Hebrew lemma that is the same word.
  - The identity is the number, not the label, so homographs may share a spelling (דבר is a noun, a verb and another noun, under three numbers). Where OSHB splits one number by letter (`2617 a`, `2617 b`) and the words differ, write the letter into `strongs` (`H2617a`) and give each word its own entry; a number is entered either whole or by letter, never both. For a name with several spellings, say which was taken.
  - `attestations`: at least one, and one for each use the rationale leans on. Any line of `npm run -s survey -- --refs <identity>` is an attestation: its reference, with the lemma column as `token`. The lint checks each against the source.
- `correspondence`: the status says what the entry holds, and `decision` is `null` in every case here.
  - One lemma and nothing to suggest: `unresolved`.
  - One lemma, with possible counterparts: `suggested`, each counterpart listed under `suggestions` with its `lang`, `lemma`, `strongs`, a `rationale` naming the witnesses checked, and `attestations`. A suggestion claims nothing, so the same lemma may be suggested by other entries or be held by one. Use this whenever checked witnesses point to more than one counterpart.
  - Lemmas sharing the entry (a pair, or Hebrew with its Aramaic twin): `candidate`. Propose this only when the evidence singles the counterpart out. An entry may still list a suggestion in a language it does not yet hold.
  - The rationale keeps what was checked apart from what is proposed: name each witness with its reference, say plainly what was not checked, and call a passage a quotation or an allusion only as your own reading. If the entry may rest under a P2 exception, say which one and that the ruling is the author's.
- `rationale`: why this term for this lemma across its range, which neighbours were weighed, and what each keeps for itself. Give counts with their unit and convention ("91 tokens in 82 verses, main text") and say that counts establish distribution, not semantic fit. Keep it to what a reviewer has to weigh; the verse-by-verse detail belongs in the research note.
- `notes`: open questions, provenance, and dated rulings of the author's that are not approvals. When a research note exists, one note points to it: `Research: docs/research/lemma/<id>.md`. A note may name a term in order to discuss it, as a comparator or as what the reference English writes, provided it says so. A term is a rendering only when it sits in `rendering`, `forms` or `alternates` (P7).
- `alternates`: only through PR2. The alternate has to survive an honest attempt to fold it back into the primary rendering. Each one is `candidate` with `decision: null`.

Some things have no rule yet. Report them as open questions in the notes instead of working around them: a name the source spells in more than one way; a second lemma of the same language that belongs with the pair.

## Propose or revise a supply rule

A supply rule is the only licence for a word a draft adds without a source lexeme (P1, I9, PR7). It lives in the `supply` list of `dict.json`; `supplyRule` in `tool/glossary.schema.json` gives the shape. Read the existing rules first: a new word usually belongs in one of them.

- **A rule supplies grammar, never a lexeme.** If the word would repeat or replace a source term, or would reach a rendering the glossary has not decided, there is no rule to write. What is missing is a grammatical form or an alternate of an entry, and that is the author's decision.
- `trigger`: what in the source licenses the words, in prose. This is the rule. Say where the supplied word stands and which source word it is anchored to.
- `words`: one word, or one fixed phrase, per item. Check each with `npm run -s survey -- --term <word>`. A word no entry owns is reserved by listing it, and the lint then refuses any entry that claims it, so say in the notes which lemma would naturally want it. A word an entry owns is borrowed by naming that `entry`, and the notes argue why the same spelling may stand marked and unmarked. Borrowing is the exception (I9). Give a word its own `when` where it fits only some anchors (`be` only with passive stems).
- `agreement: "pronoun"`: only for a rule that supplies the pronoun a verb's person, gender and number carry. The verifier then takes the subject or object term of the agreeing pronoun entry.
- `check`: what a machine can confirm of the trigger from the OSHB tags of the anchoring word: part of speech, state, stem, conjugation, person, number, article. `null` when nothing can be confirmed from one word. The check is not the rule: say in a note what it cannot see.
- Keep words and conditions to what a stored draft uses, and list likely extensions in a note instead of adding them untested.
- `rationale`: where the stored drafts use the rule, with counts, and why the source needs no word there. `notes`: the borrowings, the collisions you can foresee, and the open questions. `status` is `candidate` and `decision` is `null`.

After the change run `npm run -s glossary`, `npm run -s research:genesis`, `npm run -s translate`, `npm run -s translate:hybrid` and `npm run -s verify`. A changed rule is checked against every stored draft. If a draft fails, fix the draft or bring the question to the author; do not widen the check to make it pass. One rule per commit: `dict: propose supply rule <id> — <words> (candidate)`, or `dict: supply rule <id> — <what changed>`.

## Regenerate and verify

```
npm run -s glossary            # rewrites docs/GLOSSARY.md from dict.json
npm run -s research:genesis    # refreshes the Genesis pilot, whose manifests hash dict.json
npm run -s verify
```

Run all three, in that order, after every change to `dict.json`. Expect `dict.json`, `docs/GLOSSARY.md` and one hash line in each of the three `data/research/genesis-1-1-5*.json` manifests to change; `docs/research/GENESIS-1-1-5.md` changes only when the entry's Hebrew lemma stands in Genesis 1:1–5. Anything else is a surprise worth reading. Never edit the generated files by hand and never touch `data/sources/`. If `verify` fails, fix the entry rather than the check. `dict-lint` is the gate for a term claimed twice, and `--term` names both claimants.

## Commit, when asked

CLAUDE.md says not to commit or push unless asked. When the author has asked:

- One entry or correspondence per commit, with its regenerated files and its research note in the same commit, so that every commit verifies on its own. Commit each entry before starting the next.
- Subject for a new entry: `dict: propose <id> — <identities> → <rendering> (candidate)`, for example `dict: propose malkut — H4438/βασιλεία → kingdom (candidate)`. Subject for a revision: `dict: <id> — <what changed>`.
- Body (I6): the lemma identities, the old and new rendering, the rationale, a `Correspondence:` paragraph, and the questions that remain.
- Landing on `master`, and pushing it, always need the author's go-ahead.

If several entries were written without commits, say so in the handover: the manifests hold only the last hash, so splitting them into one commit each later means regenerating once per commit.

## Hand over for adjudication

Finish by showing the author the entry as proposed: the rendering and forms, the lemmas, the correspondence with its evidence, and the open questions, each phrased so that it can be answered. Say what was not checked and which choices were guesses at an unstated convention. Passing checks is not approval. Only the author's decision, recorded through `dict-approve`, moves anything to `decided`.

## What this skill never does

- Set `decided`, write a `decision`, or adjust another entry's status in passing.
- Change a decided rendering or its forms. If research suggests one is wrong, report it: reopening a decision is the author's call.
- Claim LXX support for a reference that was not opened.
- Close a pairing gap with a convenient pair. An honest `unresolved` is the right state until evidence and the author say otherwise (P2).
- Put a second rendering in a note, a form or the rationale.
- Change the trigger, words or check of a decided supply rule, or widen any rule's check to make a draft pass.
