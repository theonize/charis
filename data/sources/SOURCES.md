# Source corpora (local copies — no API dependence)

Vendored 2026-07-24. These are read-only reference data; never edit in place. Re-vendor by shallow-cloning and copying the same paths.

## oshb/ — Open Scriptures Hebrew Bible (WLC + morphology)

- Upstream: https://github.com/openscriptures/morphhb — commit `3d15126fb1ef74867fc1434be1942e837932691f`
- Copied: `wlc/*.xml` (OSIS, one file per book, Strong's-tagged lemmas), `README.md`
- License: text is WLC (public domain); lemma/morphology data CC BY 4.0 (see README.md)
- Serves: I1 check-mapping left-hand side (Hebrew), I3 source spellings

## morphgnt/ — MorphGNT SBLGNT

- Upstream: https://github.com/morphgnt/sblgnt — commit `aaed91e57c8e4a8dc9a2383e129ca5e75fe6393d`
- Copied: `*-morphgnt.txt` (one per NT book; columns: bcv, pos, parse, text, word, normalized, lemma), `LICENSE.md`, `README.md`
- License: SBLGNT text under SBLGNT EULA (free use); MorphGNT analysis CC BY-SA 3.0
- Serves: I1 check-mapping left-hand side (Greek), I3 source spellings
- Caveat: MorphGNT provides Greek lemma strings, NOT Strong's numbers. Greek-side I1 keys on lemma text; dict.json grk lemmas carry both `strongs` and `lemma` to bridge.

## lxx/ — Septuagint, Rahlfs 1935 (CCAT-derived, lemma + morphology)

Vendored 2026-11-29.

- Upstream: https://github.com/eliranwong/LXX-Rahlfs-1935 — commit `a1b5ff1c739f93cdd18dbab4c9e3fc6b1043141c`
- Copied (flat, upstream names kept): `README.md`; `01_wordlist_unicode/text_accented.csv` (word number, original LXXM word number, accented token); `02_lexemes/OSSP_lexemes.csv` (word number, lexeme); `03a_morphology_with_JTauber_patches/patched_623693.csv` (word number, CCAT/Packard morphology code); `08_versification/001_verse_c_modified_KEEP.csv` (native verse reference, first word number)
- Added here, not upstream: `SHA256SUMS` of the copied files; `tool/lxx.test.ts` fails if a vendored byte changes.
- **License: CC BY-NC-SA 4.0** (Eliran Wong, 2017), a derivative of the CCAT/CATSS morphologically analysed LXX (LXXM; R. Kraft, CATSS; text via TLG, after Rahlfs 1935). Lexemes are from the Open Scriptures Septuagint Project (David Troidl); morphology corrections from James Tauber. **Non-commercial**: this is narrower than the project's CC BY-SA 4.0 and is not replaced by it. Upstream additionally asks every recipient of CCAT-derived data to send the CCAT user declaration (http://ccat.sas.upenn.edu/gopher/text/religion/biblical/lxxmorph/0-user-declaration.txt); see the vendored `README.md`. Anyone reusing this directory inherits both conditions.
- Serves: checked LXX witnesses for P2/I5 — which Greek lexemes stand in which LXX verses.
- Shape: 623,693 words, 30,637 verses, 59 upstream books. All four tables share one word numbering (the OSSP-aligned column 1); eight rows of `text_accented.csv` lack the original-LXXM column because OSSP split those words.
- Caveats:
  - **Not an alignment.** This is the Greek side only, not the CATSS Hebrew–Greek parallel text. A lexeme occurring in the verse that translates a Hebrew word's verse does not show that it renders that word.
  - References are upstream-native and are not remapped: letter-suffixed verses (`Esth.1.1a`), `Sir.Prolog.N`, merged verses (`Jer.7.27/28`, `TobS.9.3-4`), and double recensions as separate books (`JoshB`/`JoshA`, `JudgB`/`JudgA`, `TobBA`/`TobS`, `DanOG`/`DanTh`, `SusOG`/`SusTh`, `BelOG`/`BelTh`). LXX chapter and verse numbers often differ from WLC and KJV (Psalms, Jeremiah); no mapping is vendored.
  - Lexemes are **not NFC-normalized** (MorphGNT lemmas are); normalize before comparing. Headword conventions also differ from MorphGNT, so an exact match can miss: of the 56 Greek lemmas in `dict.json` on the vendoring date, five have no identical LXX lexeme — `λυτρόομαι` (LXX `λυτρόω`), `ἐκλέγομαι` (`ἐκλέγω`), `σῴζω` (`σώζω`), `Χριστός` (`χριστός`), `πρωΐα`. Identifying two spellings as one lemma is a human lexical judgment, not something the reader does.
  - Token text is verbatim, including upstream artefacts (e.g. `λαόσ—`).
  - Upstream's Strong's numbers, glosses, transliterations and NT bridging tables are deliberately not vendored.

## Book-code mapping

OSHB file names (`Gen.xml`, `1Chr.xml`) and MorphGNT book numbers (61=Matt … 87=Rev) differ from Charis codes (BOOK.txt, e.g. `ISAH`, `THES/1`). The ingestion script owns that mapping; nothing here is renamed. LXX references stay in upstream form and have no Charis book-code mapping.
