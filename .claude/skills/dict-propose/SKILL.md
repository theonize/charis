---
name: dict-propose
description: Add or revise a candidate entry in the Charis glossary (dict.json) - a new lemma or Hebrew-Greek pair, a rendering, grammatical forms, an alternate, a correspondence, a rationale or a note - then regenerate and verify everything derived from it. Use this whenever the task is to propose, add, draft, enter, revise, correct or update a glossary entry or anything inside one, including small note fixes. It writes candidates only and never records an approval.
argument-hint: "[entry id or lemma, and what to propose or change]"
---

# Propose or revise a glossary entry

Write one candidate into `dict.json`, regenerate what is derived from it, and hand it to the author for adjudication. A proposal is never an approval: everything this skill writes stays `candidate` or `unresolved` with a null decision. Recording a decision is the job of `dict-approve` and needs the author's explicit word.

The rules live in `docs/PREMISES.md`, `docs/INVARIANTS.md`, `docs/PROCESSES.md` and `docs/TOOLING.md`, in that order of precedence. Read them if they are not already in context. This file is only a procedure for PR1 steps 4 to 8, PR2 and PR6. Where it disagrees with those documents, follow them and tell the author the skill is stale.

Task: $ARGUMENTS

## Before writing

1. **Have the evidence.** If this conversation holds no research note for the lemma, run `dict-research` first. Counts, attestations and LXX references written from memory are how unverified claims reached earlier entries.
2. **Work on a branch**, in a worktree if another checkout is in use, so that the author can read the proposal before anything lands.
3. **One entry at a time.** Finish, regenerate and verify one entry before starting the next, so that each can be committed on its own (I6).

## Write the entry

`tool/glossary.schema.json` gives the shape and `validateGlossary` in `tool/glossary.ts` is the gate. Copy the layout of an existing entry of the same kind instead of writing from scratch: `malkut` (a pair), `kyriakos` (Greek only), `yahweh` (resting under a P2 exception), `reshith` (carries an alternate).

What the checks cannot tell you, field by field:

- `id`: lowercase transliteration, hyphens only. Existing ids are not renamed.
- `rendering`: one English term, or `null` when nothing is proposed yet, in which case `forms` must be empty. Never two terms joined by a slash.
- `mode`: `translation` or `transliteration`. A loanword's reader-facing spelling is itself a proposal (P4), and `npm run translit` output is a research spelling, not that proposal.
- `status`: `candidate`. `decision`: `null`.
- `forms`: inflections of the rendering only. The keys are `plural`, `possessive`, `past`, `pastParticiple`, `presentParticiple`, `thirdPerson`, `comparative` and `superlative`. A different word is an alternate, never a form (I3). Every form is an owned term, so each one can collide.
- `lemmas`: one, or one per language. Hebrew takes `lemmaKind: "manual-headword"`, a Hebrew-script headword label and `strongs: "H…"`. Greek takes `lemmaKind: "source-lemma"`, the MorphGNT spelling and `strongs: null`. Take `attestations` from the samples `npm run survey` prints, because the lint checks each one against the source token at that reference.
- `correspondence`: `unresolved` for a single lemma and `candidate` for a pair, with `decision: null` either way. The rationale keeps what was checked apart from what is proposed: name each witness with its reference, and say plainly when the LXX was not checked. If the entry may rest under a P2 exception, say which one and that the ruling is the author's.
- `rationale`: why this term for this lemma across its range, which neighbours were weighed, and what each keeps for itself. Give counts with their unit and convention ("91 tokens in 82 verses, main text") and say that counts establish distribution, not semantic fit.
- `notes`: open questions, provenance, and dated rulings of the author's that are not approvals. A note may explain; it may not introduce a rendering (P7).
- `alternates`: only through PR2. The alternate has to survive an honest attempt to fold it back into the primary rendering. Each one is `candidate` with `decision: null`.

Then check every term the entry claims:

```
npm run survey -- --term <rendering> --term <each form> --term <each alternate>
```

## Regenerate and verify

```
npm run glossary            # rewrites docs/GLOSSARY.md from dict.json
npm run research:genesis    # refreshes the Genesis pilot, whose manifest hashes dict.json
npm run verify
```

Run all three, in that order, after every change to `dict.json`. Never edit the generated files by hand and never touch `data/sources/`. If `verify` fails, fix the entry rather than the check.

## Commit, when asked

CLAUDE.md says not to commit or push unless asked. When the author has asked:

- One entry or correspondence per commit, with its regenerated files in the same commit, so that every commit verifies on its own.
- Subject for a new entry: `dict: propose <id> — <identities> → <rendering> (candidate)`, for example `dict: propose malkut — H4438/βασιλεία → kingdom (candidate)`. Subject for a revision: `dict: <id> — <what changed>`.
- Body (I6): the lemma identities, the old and new rendering, the rationale, a `Correspondence:` paragraph, and the questions that remain.
- Landing on `master`, and pushing it, always need the author's go-ahead.

## Hand over for adjudication

Finish by showing the author the entry as proposed: the rendering and forms, the lemmas, the correspondence with its evidence, and the open questions, each phrased so that it can be answered. Say what was not checked. Passing checks is not approval. Only the author's decision, recorded through `dict-approve`, moves anything to `decided`.

## What this skill never does

- Set `decided`, write a `decision`, or adjust another entry's status in passing.
- Change a decided rendering or its forms. If research suggests one is wrong, report it: reopening a decision is the author's call.
- Claim LXX support for a reference that was not opened.
- Close a pairing gap with a convenient pair. An honest `unresolved` is the right state until evidence and the author say otherwise (P2).
- Put a second rendering in a note, a form or the rationale.
