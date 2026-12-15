# LXX recheck of the Hebrew–Greek pairings

**Checked**: 2026-12-15, by Claude. Evidence only: nothing here decides a correspondence (P5).

Entries written before the LXX was vendored said that no LXX corpus was available. This recheck replaced those statements in 53 entries. The verses opened for each are named in its correspondence rationale.

## Method

`python3 scripts/lxx_cooccurrence.py` reproduces the counts. It compares 15,810 verses that carry the same reference in OSHB and in the LXX, and counts the verses, not the words, in which a Hebrew lemma and a Greek lexeme both stand. With each count it names the words most over-represented in those verses, which shows the rivals.

## Limits

- The LXX is not aligned to the Hebrew. A shared verse does not show that one word renders the other.
- The same reference is not always the same verse. Psalms, Jeremiah, Proverbs, Job, Esther, Daniel, Ezra–Nehemiah and Exodus 36–39 were left out because their numbering or order departs from the Hebrew; smaller shifts elsewhere remain. Judges uses the A text and Joshua the B text.
- The two Greek sources file some words differently. The script maps λυτρόομαι, ἐκλέγομαι, σῴζω, Χριστός and οὕτω(ς) to their LXX headwords. It does not map λέγω, whose εἶπον the LXX data files under ἔπω, nor πετεινόν/πετεινός, so those counts are low. It also does not map πρωΐα, whose forms the LXX data files under πρώιος (3 compared verses, all with H1242). ἀρσενικός, which also stands for zakar, is a different word from ἄρσην and not a variant; it does not occur in the NT.
- Deuterocanonical books have no Hebrew here and were not compared. NT usage was not surveyed.

## Pairings with clear evidence (56)

In the assistant's judgement the Greek lemma is the Hebrew lemma's main counterpart, the Hebrew lemma is the Greek lemma's main source, and no rival or open question bears on the pairing itself. Questions about renderings and forms stay open in the entries.

| Entry | Hebrew | Greek (LXX headword) | Hebrew verses | Greek verses | Shared |
|---|---|---|---:|---:|---:|
| erets | H776 | γῆ | 1636 | 1752 | 1494 |
| shamayim | H8064 | οὐρανός | 244 | 257 | 241 |
| ruach | H7307 | πνεῦμα | 232 | 188 | 178 |
| choshek | H2822 | σκότος | 41 | 47 | 36 |
| panim | H6440 | πρόσωπον | 1427 | 692 | 639 |
| tehom | H8415 | ἄβυσσος | 16 | 14 | 13 |
| mayim | H4325 | ὕδωρ | 392 | 391 | 366 |
| amar | H559 | λέγω | 3567 | 1434 | 1237 |
| or | H216 | φῶς | 51 | 64 | 46 |
| raah | H7200 | ὁράω | 933 | 827 | 724 |
| qara | H7121 | καλέω | 522 | 319 | 302 |
| yom | H3117 | ἡμέρα | 1483 | 1326 | 1241 |
| layil | H3915 | νύξ | 153 | 144 | 140 |
| erev | H6153 | ἑσπέρα | 106 | 92 | 85 |
| echad | H259 | εἷς | 641 | 595 | 526 |
| berit | H1285 | διαθήκη | 204 | 224 | 192 |
| chattat | H2403 | ἁμαρτία | 224 | 287 | 203 |
| kavod | H3519 | δόξα | 115 | 159 | 101 |
| shalom | H7965 | εἰρήνη | 143 | 128 | 114 |
| nephesh | H5315 | ψυχή | 382 | 384 | 352 |
| torah | H8451 | νόμος | 123 | 127 | 106 |
| yasha | H3467 | σώζω | 117 | 147 | 87 |
| bachar | H977 | ἐκλέγω | 129 | 102 | 93 |
| ahav | H157 | ἀγαπάω | 114 | 117 | 91 |
| barak | H1288 | εὐλογέω | 196 | 176 | 160 |
| navi | H5030 | προφήτης | 185 | 193 | 174 |
| kohen | H3548 | ἱερεύς | 537 | 541 | 517 |
| kol | H3605 | πᾶς | 3206 | 3109 | 2818 |
| asher | H834a | ὅς | 3302 | 2598 | 2026 |
| ken | H3651c | οὕτως | 512 | 408 | 233 |
| asah | H6213a | ποιέω | 1749 | 1800 | 1607 |
| natan | H5414 | δίδωμι | 1395 | 1134 | 1037 |
| yam | H3220 | θάλασσα | 260 | 246 | 230 |
| tselem | H6754 | εἰκών | 13 | 14 | 8 |
| sheni | H8145 | δεύτερος | 121 | 150 | 105 |
| shelishi | H7992 | τρίτος | 85 | 120 | 75 |
| revii | H7243 | τέταρτος | 39 | 55 | 36 |
| chamishi | H2549 | πέμπτος | 37 | 36 | 28 |
| shishi | H8345 | ἕκτος | 25 | 28 | 25 |
| shenayim | H8147 | δύο | 540 | 424 | 363 |
| tavek | H8432 | μέσος | 325 | 485 | 238 |
| maqom | H4725 | τόπος | 290 | 311 | 272 |
| hinneh | H2009 | ἰδού | 658 | 766 | 518 |
| gadol | H1419a | μέγας | 350 | 383 | 300 |
| shanah | H8141 | ἔτος | 549 | 392 | 383 |
| ot | H226 | σημεῖον | 64 | 76 | 60 |
| zara | H2232 | σπείρω | 41 | 42 | 34 |
| zera | H2233 | σπέρμα | 153 | 163 | 140 |
| peri | H6529 | καρπός | 72 | 62 | 52 |
| oph | H5775 | πετεινόν | 53 | 34 | 33 |
| uph | H5774a | πέτομαι | 20 | 11 | 11 |
| kanaph | H3671 | πτέρυξ | 62 | 41 | 37 |
| behemah | H929 | κτῆνος | 133 | 172 | 113 |
| ravah | H7235a | πληθύνω | 161 | 103 | 90 |
| zakar | H2145 | ἄρσην | 66 | 44 | 36 |
| neqevah | H5347 | θῆλυς | 21 | 26 | 19 |

Four of these have a rival that deserves a second look, pointed out by an independent review (Codex, 2026-12-15) after the author confirmed the list. They were left as decided; reopening one is the author's call.

- **shanah**: ἐνιαυτός stands in 83 compared verses against 383 for ἔτος, and is the word at Gen.1.14.
- **ken**: οὕτως also serves כה (H3541), in 85 compared verses against 233 for ken.
- **tavek**: μέσος also stands in ἀνὰ μέσον for bein. Of the 301 compared μέσος verses without bein, 231 have tavek.
- **zakar**: ἀρσενικός stands in 30 compared verses against 36 for ἄρσην.

## Pairings to discuss (28)

| Entry | Hebrew | Greek (LXX headword) | Hebrew verses | Greek verses | Shared |
|---|---|---|---:|---:|---:|
| holy | H6918 | ἅγιος | 81 | 404 | 74 |
| elohim | H430 | θεός | 1637 | 1887 | 1493 |
| badal | H914 | ἀφορίζω | 31 | 61 | 4 |
| bein | H996 | μεταξύ | 214 | 1 | 1 |
| boqer | H1242 | πρωΐα | 154 | 0 | 0 |
| chesed | H2617 | ἔλεος | 81 | 80 | 65 |
| tsedaqah | H6666 | δικαιοσύνη | 84 | 117 | 75 |
| emunah | H530 | πίστις | 19 | 15 | 12 |
| kaphar | H3722 | ἱλάσκομαι | 86 | 6 | 1 |
| qahal | H6951 | ἐκκλησία | 88 | 49 | 45 |
| gaal | H1350 | λυτρόω | 68 | 52 | 29 |
| shuv | H7725 | ἐπιστρέφω | 678 | 294 | 225 |
| zevach | H2077 | θυσία | 129 | 253 | 111 |
| mashiach | H4899 | χριστός | 26 | 29 | 24 |
| malkut | H4438 | βασιλεία | 32 | 137 | 31 |
| kyrios | H113 | κύριος | 253 | 4527 | 248 |
| min-kind | H4327 | γένος | 18 | 32 | 7 |
| demut | H1823 | ὁμοίωσις | 20 | 4 | 3 |
| qaton | H6996b | μικρός | 48 | 103 | 27 |
| kokav | H3556 | ἀστήρ | 23 | 12 | 12 |
| mashal | H4910 | ἄρχω | 42 | 108 | 11 |
| yabbashah | H3004 | ξηρός | 12 | 26 | 10 |
| kavash | H3533 | κατακυριεύω | 9 | 5 | 3 |
| male | H4390 | πληρόω | 166 | 46 | 36 |
| dasha | H1876 | βλαστάνω | 2 | 5 | 2 |
| yereq | H3418 | χλωρός | 5 | 12 | 4 |
| oklah | H402 | βρῶσις | 17 | 24 | 3 |
| remes | H7431 | ἑρπετόν | 15 | 38 | 14 |

Why each is held:

- **holy**: ἅγιος serves both qadosh and qodesh, more often the latter.
- **elohim**: the NT uses θεός for El and Eloah too; a pairing puts "elohim" wherever the NT has θεός.
- **badal**: ἀφορίζω is rare for badal; διαστέλλω and διαχωρίζω are commoner.
- **bein**: the LXX has the phrase ἀνὰ μέσον; μεταξύ is hardly attested.
- **boqer**: the LXX usually has the adverb πρωΐ; the noun πρωΐα is rare.
- **chesed**: evidence is strong; the open question is whether "steadfast love" suits NT ἔλεος.
- **tsedaqah**: δικαιοσύνη also serves tsedeq (H6664), which has no entry.
- **emunah**: evidence is good; the open question is faithfulness against faith for NT πίστις.
- **kaphar**: the LXX verb is ἐξιλάσκομαι, not in the NT; ἱλάσκομαι is hardly attested for kaphar.
- **qahal**: συναγωγή is a real rival, and is suggested for miqveh.
- **gaal**: λυτρόω also serves padah (H6299), which has no entry.
- **shuv**: ἀποστρέφω is nearly as frequent as ἐπιστρέφω.
- **zevach**: θυσία stands more often beside minchah (H4503), which has no entry.
- **mashiach**: evidence is strong; the open question is "anointed" in NT titles (Jesus Christ).
- **malkut**: βασιλεία stands more often beside mamlakah (H4467), which has no entry.
- **kyrios**: most LXX κύριος stands where the Hebrew has the divine name.
- **min-kind**: ὅμοιος is as common as γένος.
- **demut**: ὁμοίωμα is much commoner than ὁμοίωσις.
- **qaton**: the split of H6996 by letter is open, and νέος is a rival.
- **kokav**: ἄστρον is nearly as common as ἀστήρ.
- **mashal**: κυριεύω is as strong as ἄρχω, and is held by kyrieuo.
- **yabbashah**: ξηρός is an adjective; "dry land" does not suit every NT use, such as the withered hand (Matt.12.10).
- **kavash**: three shared verses of nine.
- **male**: πλήθω is commoner than πληρόω, and ἐμπίπλημι close to it.
- **dasha**: two Hebrew verses only.
- **yereq**: five Hebrew verses; χλωρός is an adjective.
- **oklah**: βρῶσις stands more often beside H398 and is a minority choice for oklah.
- **remes**: ἑρπετόν also serves sherets, which is unpaired.
