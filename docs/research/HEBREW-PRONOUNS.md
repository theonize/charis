# Hebrew pronouns and pronoun suffixes

Research for a rule proposal, 2026-12-02. Counts are main-text tokens in OSHB, from the `npm run survey` loader. Nothing here is glossary authority.

## Why this comes next

After the prefix entries, the Genesis 1 test draft still shows pronoun suffixes in Hebrew (מִינוֹ "its kind", צַלְמֵנוּ "our image", אֹתָם "them"). Across the Hebrew Bible there are 47,422 suffix segments: more than the article.

## Suffixes

OSHB gives a suffix no lemma component. It appears only in the morphology, as `S` + kind + person, gender and number (`Sp3ms`).

| Kind | Segments |
|---|---:|
| `Sp` pronominal | 45,586 |
| `Sd` directional ה ("-ward") | 1,080 |
| `Sh` paragogic ה | 444 |
| `Sn` paragogic נ | 312 |

What the pronominal suffix is attached to decides its English case:

| Host | Segments | English case |
|---|---:|---|
| noun | 25,228 | possessive (his, my) |
| preposition | 11,470 | object (him, me) |
| verb | 7,991 | object |
| particle (e.g. אֵת) | 2,131 | object |
| adjective, adverb, other | 602 | depends |

By person, gender and number: 3ms 13,625; 1cs 8,299; 3mp 7,159; 2ms 6,683; 3fs 3,364; 2mp 2,662; 1cp 1,788; 2fs 1,748; 3fp 232; 2fp 19; a few others; and 1,836 with no person given.

## Free pronouns

| Lemma | Tokens | Forms |
|---|---:|---|
| אֲנִי H589 "I" | 874 | |
| אָנֹכִי H595 "I" | 359 | a second, distinct lemma for the same person |
| אַתָּה / אַתְּ / אַתֶּם / אַתֵּן H859 | 1,092 | one number, split by letter into its forms (a 740, d 283, c 57, b 7, e 5) |
| הוּא / הִיא H1931 | 1,879 | he and she under one number, with no letter; gender is only in the morphology (`Pp3m`, `Pp3f`) |
| הֵם / הֵמָּה H1992 | 563 | they (m) |
| הֵן H2004 | 13 | they (f) |
| אֲנַחְנוּ H587, נַחְנוּ H5168 | 119, 5 | we, two lemmas |

So OSHB treats person, gender and number partly as grammar (he and she share H1931) and partly as separate words (two lemmas for "I", two for "we", two for "they").

## The difficulty

English has fewer pronouns than Hebrew. "you" answers to 2ms, 2fs, 2mp and 2fp; "they" to 3mp and 3fp; "I" to two lemmas. Under P1 one English term has one owner, so a straight mapping collides.
