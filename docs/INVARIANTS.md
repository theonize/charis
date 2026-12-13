# Invariants

These rules govern the glossary phase. A passing glossary check is not evidence that a translated Bible exists or that a candidate is linguistically correct.

## I1 — Unique lemma ownership

Each source lemma belongs to one glossary entry. A lemma is identified by its source identity, never by its spelling: words spelled alike are different lemmas when the source distinguishes them, and each may have its own entry and its own rendering. For Hebrew and Aramaic the identity is the OSHB number, with its homograph letter where OSHB splits one number into distinct words (`H2617a`, `H2617b`); a number is entered either whole or by letter, not both. Check source identities, including original Greek lemma strings where Strong's numbers are unavailable. A lemma is never split across entries to give it a second rendering; additional terms are `alternates` of its one entry. An Aramaic lemma is entered as Aramaic (`arc`) under its own OSHB number, never as Hebrew.

## I2 — English-term ownership (absolute) and singular correspondence

Every English term claimed in the glossary — a primary rendering, an alternate, or any listed form of either; compared by spelling, case-insensitively — is owned by exactly one entry. There is no intentional-collision exception. An entry may own several terms; no term may have two owners. A shared rendering across languages belongs to one explicit correspondence entry, with at most one lemma per language. Pairing evidence and uncertainty must be recorded; duplicate entries are not a workaround. An entry with a single lemma carries an `unresolved` correspondence: an open gap to close (P2), unless its correspondence rationale records one of the P2 exceptions: a hapax legomenon, or a proper name with no counterpart name in the other testament. An entry whose lemmas all belong to one testament (a Hebrew lemma with its Aramaic twin, and no Greek) still has that gap. A correspondence is `unresolved` or `suggested` for a single lemma, and `candidate` or `decided` for lemmas that share an entry. A suggested counterpart is not a lemma of the entry: no entry owns it, several may suggest it, and it may at the same time be a lemma of another entry.

**Check:** `dict-lint` inverts every entry's owned terms; any term with two owners is an error. Each alternate carries its own candidate/decided gate and cannot be decided ahead of its entry. An attestation is accepted only at a word OSHB tags with the lemma's language, Hebrew or Aramaic. A suggested counterpart is checked for attestation like a lemma and, by design, not for uniqueness across entries. `npm run stats` reports how many correspondences are still unresolved and how many entries lack a Greek lemma, or lack a Hebrew or Aramaic one; whether a P2 exception actually applies is not checked mechanically.

## I3 — Explicit grammatical forms

Forms express the grammar of the rendering or alternate they belong to, not replacement vocabulary. A different word is an alternate, never a form. Mechanical checks validate structure; human review must establish that forms are inflections rather than synonyms.

## I4 — Human approval

New proposals are candidates. A machine cannot infer approval from a nonempty rendering, a successful test, or an old dictionary status. Decisions require explicit human authorization and recorded rationale.

## I5 — Source evidence and provenance

Source identifiers and occurrence references must be traceable to retained source data. Reference English is labeled as such. LXX evidence is not asserted without a checked witness. Source text licensing and provenance remain intact.

## I6 — Decision history

When a lexical decision is committed, record the lemma identities, old and new rendering, rationale, and remaining questions. Keep lexical changes focused on one entry/correspondence; infrastructure resets may be separate changes. Agents do not commit or push unless asked.

## I7 — Reproducibility

The readable glossary is generated from `dict.json`; stale output fails verification. Derived lemma data is rebuilt from the vendored sources. Research commands must work without the retired translated corpus or viewer.

## I8 — Honest validation boundary

Schema validation, uniqueness checks, tests, and type checking are mechanical gates. Semantic fit, actual equivalence, grammatical adequacy, and approval are human judgments. Do not represent checks as proving those judgments.

## I9 — Supplied words come from rules

A supplied word (P1) is licensed by a supply rule in `dict.json`, never by the drafter's sense of what English needs. A rule states what in the source triggers it, lists the words it may supply, and carries its own candidate/decided gate. A rule supplies grammar that the source expresses without a word of its own. It does not supply a lexeme: a word that repeats or replaces a source term is not supplied, even where the source leaves it unsaid.

A rule's words are kept apart from the source vocabulary. Each is either reserved, and then no entry may own that spelling, or borrowed from one named entry that owns it. Borrowing is the exception and is argued in the rule. Where a rule supplies a pronoun by agreement, the word is the term of the pronoun entry that agrees with the verb in person, number and gender, so that the supplied pronoun keeps the distinctions P1 requires of pronouns.

Each supplied word in a draft names its rule and the source word that triggers it. Supplying is a second pass over a draft: taking every supplied word away leaves the sourced text that P1 verifies.

**Check:** `dict-lint` rejects a reserved word that an entry owns, a borrowed word that its named entry does not own, and a rule decided ahead of an entry or alternate it borrows from; a rule that supplies pronouns by agreement borrows from every pronoun entry. The hybrid verifier rejects a supplied word that names no rule, a word its rule does not license, a borrowed word that is not a decided term of its entry, an anchor that is not a rendered source word of the verse, and a word whose rule's check fails on the anchor's OSHB tags, unless the token records why the trigger holds; a recorded exception that is not needed is an error too. A draft may apply candidate rules so that they can be judged in context; the generated draft and the viewer then say which rules are candidates. The check reads one word's tags. It does not show that the trigger was read rightly, that a chain is definite or a clause verbless, or that a rule is sound: those are human judgments (I8).
