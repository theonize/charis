# Hebrew prefixes, the article and the object marker

Research for a rule proposal, 2026-12-01. Counts are main-text word tokens in OSHB (305,507 words), from `npm run survey` and its loader. Nothing here is glossary authority.

## Why this comes first

In the Genesis 1 test draft (`docs/translation/GENESIS-1.md`) 477 of 690 morphemes are still shown in Hebrew. The largest single groups are prefixes (ו 101, ה 68, ל 38, ב 24), pronoun suffixes (28) and the object marker את (26). Rules for these would do more for readability than any number of new entries.

## The prefixes

OSHB writes a prefix as its own component of a word's lemma attribute (`c/d/776` is ו + ה + ארץ), with a one-letter marker instead of a number.

| Marker | Letter | Tokens | What it is | Free-standing form |
|---|---|---:|---|---|
| `c` | ו | 50,992 | conjunction | none |
| `d` | ה | 23,974 | definite article | none |
| `l` | ל | 20,773 | preposition (to, for) | none |
| `b` | ב | 15,782 | preposition (in, with, by) | none |
| `m` | מ | 6,389 | preposition (from) | מִן H4480, 1,227 tokens |
| `k` | כ | 2,958 | preposition (as, like) | none (כְּמוֹ H3644 is a longer form) |
| `i` | ה | 661 | interrogative particle | none |
| `s` | ש | 139 | relative particle | שֶׁ H7945, 3 tokens |

The article is often not written as its own letter but heard in the vowel of a preposition (בַּ, לַ, כַּ). OSHB marks that with the morphology code `Rd` and no separate `d` component: 3,915 times with ב, 1,910 with ל, 609 with כ.

## The object marker

אֵת H853 (10,978 tokens) marks a definite direct object and has no English counterpart. It is a separate word from אֵת H854 "with" (888 tokens), so the homograph rule (I1) already keeps them apart.

## Pronoun suffixes

47,422 morphology segments are pronoun suffixes (`Sp3ms` and the like). They are not part of this proposal; they need their own, because they raise the question of who owns "his", "him" and "them" alongside the free pronouns (הוּא and others).
