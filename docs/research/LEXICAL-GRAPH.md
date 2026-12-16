# Lexical graph

**Built**: 2026-12-16, by Claude, at the author's request. Evidence only: nothing here decides a correspondence or a rendering (P2, P5).

`npm run graph` links Hebrew, Aramaic, Greek and English words as a graph, so that a word with several counterparts can be seen whole. `dict.json` keeps one pair per entry; the graph shows what that pair leaves out. P1 is untouched: the glossary's own terms are copied in with the term as a unique key, so a term with two owners cannot load.

## Method

Three sets of verses that answer each other are aligned word by word: Hebrew with the LXX, Hebrew with the YLT, and the Greek New Testament with the YLT. The method is IBM Model 1, six rounds, run in both directions over the distinct lemmas of each verse; a link keeps the lower of the two estimates. A link is stored when it reaches 2 verses and 5% of the rarer word. "~10 verses" means that the method expects the one word to answer the other in about ten verses.

The result is `build/lexical-graph.sqlite`. It is not committed: it is rebuilt, in about a minute, whenever the sources or the scripts change, and its glossary layer is copied again from `dict.json` on every run. SQLite was chosen for queries; text was kept for decisions, because an approval has to be readable in a diff.

## Limits

- It is statistics over verses, not a reading of any. Open the verses before citing a link.
- The LXX side leaves out the books named in `LXX-RECHECK.md`, among them Psalms, Job, Proverbs and Jeremiah. The YLT side covers every book.
- Verses are native references of the source text. Where numbering differs, several English verses can answer one reference, and their words are then counted once.
- A lesser link is underestimated beside a strong one. Words that occur once get no link, words that occur twice seldom do, and fixed phrases can be credited to the wrong word.
- YLT words are reference English, one translator's choices. Endings are folded by simple rules, so some inflected forms still stand apart.
- Prefixes and suffixes are not aligned.

## What it shows for ruach

| Link | Verses (estimate) | Share of ruach |
|---|---:|---:|
| πνεῦμα (LXX) | 176 of 232 | 76% |
| ἄνεμος (LXX) | 10 of 232 | 4% |
| spirit (YLT) | 231 of 348 | 66% |
| wind (YLT) | 71 of 348 | 20% |

The two columns of verses differ, so the rows cannot be compared with each other. Counted directly instead, in the 232 verses with H7307 that the LXX side covers: the YLT has "wind" in 44, and there the LXX has πνεῦμα in 22 (Ezek.37.9, 1Kgs.19.11), ἄνεμος in 18 (Exod.14.21) and neither in 4. So the LXX divides ruach too, but keeps πνεῦμα for about half of the winds. These are words standing in the same verse, not inspected translations.

The same count shows that the estimate is low for a lesser link: ἄνεμος stands in 20 of these verses and is credited with 10.

## Words the reference English divides

`npm run graph -- --splits` lists lemmas that the YLT divides between words which each come mostly from that lemma; `--all` adds lemmas with no entry. The list measures the author's suggestion of 2026-12-16 that words with two valid English senses might stay loanwords. It finds candidates and cannot apply the rule, because three different things look alike to it:

- **two senses**: ruach (spirit, wind), erets (land, earth), ets (tree, wood), kanaph (wing, skirt), H5162 (comfort, repent), H802 (woman, wife), H3701 (silver, money);
- **two words for one sense**: bachar (choose, fix), meod (very, greatly, exceedingly), H4421 (battle, war);
- **one word in two grammatical roles**: gaal (redeem, redeemer), yasha (save, saviour).

This sorting is the assistant's reading, not the author's.
