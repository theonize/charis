import { expect, test } from 'vitest'
import { validateAttestations } from './evidence.js'
import { validateGlossary, type Glossary } from './glossary.js'

const fixture = (): Glossary => ({ version: 2, entries: [{ id: 'holy', rendering: 'holy', mode: 'translation', status: 'candidate', forms: {}, rationale: 'Research', notes: [], decision: null, correspondence: { status: 'candidate', rationale: 'Provisional, not LXX evidence', decision: null }, lemmas: [
  { lang: 'heb', lemmaKind: 'manual-headword', lemma: 'קדוש', strongs: 'H6918', translit: 'qadosh', attestations: [{ source: 'oshb', ref: 'Exod.19.6', token: '6918' }] },
  { lang: 'grk', lemmaKind: 'source-lemma', lemma: 'ἅγιος', strongs: null, translit: 'hagios', attestations: [{ source: 'morphgnt', ref: 'MATT.1.18', token: 'ἅγιος' }] },
] }] })

test('rejects an unsourced Greek Strong’s mapping even when its lemma occurs', () => {
  const d = fixture()
  d.entries[0]!.lemmas[1]!.strongs = 'G9999'
  expect(validateGlossary(d).errors.length).toBeGreaterThan(0)
  expect(validateAttestations(d).errors.length).toBeGreaterThan(0)
})

test('rejects non-Hebrew headword labels without claiming to authenticate Hebrew labels', () => {
  for (const label of ['invented-not-Hebrew', 'קדושLatin', 'קדושu0591', '123', 'ְ']) {
    const d = fixture(); d.entries[0]!.lemmas[0]!.lemma = label
    expect(validateGlossary(d).errors.length, label).toBeGreaterThan(0)
    expect(validateAttestations(d).errors.length, label).toBeGreaterThan(0)
  }
  // Script validity is not lexical authenticity: OSHB verifies the numeric identity only.
  for (const label of ['אבג', 'קָדוֹשׁ']) {
    const d = fixture(); d.entries[0]!.lemmas[0]!.lemma = label
    expect(validateAttestations(d).errors).toEqual([])
  }
})

test('an Aramaic lemma is attested at an Aramaic word, and a Hebrew lemma at a Hebrew one', () => {
  const aramaic = (): Glossary => ({ version: 2, entries: [{ id: 'king', rendering: 'king', mode: 'translation', status: 'candidate', forms: {}, rationale: 'Research', notes: [], decision: null, correspondence: { status: 'candidate', rationale: 'Same word in the two languages; provisional', decision: null }, lemmas: [
    { lang: 'heb', lemmaKind: 'manual-headword', lemma: 'מלך', strongs: 'H4428', translit: 'melek', attestations: [{ source: 'oshb', ref: 'Gen.14.1', token: '4428' }] },
    { lang: 'arc', lemmaKind: 'manual-headword', lemma: 'מלך', strongs: 'H4430', translit: 'melek', attestations: [{ source: 'oshb', ref: 'Dan.2.4', token: '4430' }] },
  ] }] })
  expect(validateAttestations(aramaic()).errors).toEqual([])
  // The same numbers under the wrong language are refused, with the reason.
  const swapped = aramaic(); swapped.entries[0]!.lemmas[0]!.lang = 'arc'; swapped.entries[0]!.lemmas[1]!.lang = 'heb'
  expect(validateAttestations(swapped).errors).toEqual([
    'king: oshb Gen.14.1: attested word is not tagged Aramaic by OSHB',
    'king: oshb Dan.2.4: attested word is not tagged Hebrew by OSHB',
  ])
  const wrongSource = aramaic(); wrongSource.entries[0]!.lemmas[1]!.attestations[0]!.source = 'morphgnt'
  expect(validateAttestations(wrongSource).errors.join(' ')).toMatch(/source\/language mismatch/)
})

test('a suggested counterpart must occur where it is said to, like a lemma', () => {
  const suggested = (): Glossary => {
    const d = fixture()
    d.entries[0]!.lemmas.pop()
    d.entries[0]!.correspondence = { status: 'suggested', rationale: 'One Greek word is a lead; nothing is chosen.', decision: null, suggestions: [
      { lang: 'grk', lemma: 'ἅγιος', strongs: null, rationale: 'Opened at one verse.', attestations: [{ source: 'morphgnt', ref: 'MATT.1.18', token: 'ἅγιος' }] },
      { lang: 'arc', lemma: 'קדיש', strongs: 'H6922', rationale: 'Same word in Daniel.', attestations: [{ source: 'oshb', ref: 'Dan.4.5', token: '6922' }] },
    ] }
    return d
  }
  expect(validateAttestations(suggested()).errors).toEqual([])
  for (const mutate of [
    (d: Glossary) => { d.entries[0]!.correspondence.suggestions![0]!.attestations[0]!.ref = 'MATT.1.1' },
    (d: Glossary) => { d.entries[0]!.correspondence.suggestions![0]!.lemma = 'θεός' },
    (d: Glossary) => { d.entries[0]!.correspondence.suggestions![1]!.lang = 'heb' },
    (d: Glossary) => { d.entries[0]!.correspondence.suggestions![1]!.strongs = 'H6918' },
  ]) { const d = suggested(); mutate(d); expect(validateAttestations(d).errors.length).toBeGreaterThan(0) }
})

test('a lettered identity is attested only at a word carrying that homograph letter', () => {
  const lettered = (strongs: string, ref: string, token: string): Glossary => {
    const d = fixture(); d.entries[0]!.lemmas.pop(); d.entries[0]!.correspondence.status = 'unresolved'
    Object.assign(d.entries[0]!.lemmas[0]!, { strongs, lemma: 'חסד', attestations: [{ source: 'oshb', ref, token }] }); return d
  }
  expect(validateAttestations(lettered('H2617a', 'Gen.19.19', '2617 a')).errors).toEqual([])
  expect(validateAttestations(lettered('H2617b', 'Lev.20.17', '2617 b')).errors).toEqual([])
  expect(validateAttestations(lettered('H2617', 'Lev.20.17', '2617 b')).errors).toEqual([])
  expect(validateAttestations(lettered('H2617b', 'Gen.19.19', '2617 a')).errors.join(' ')).toMatch(/not attested/)
  expect(validateAttestations(lettered('H2617a', 'Lev.20.17', '2617 b')).errors.join(' ')).toMatch(/not attested/)
})

test('a prefix lemma is attested at a word carrying its marker', () => {
  const prefix = (marker: string, ref: string, token: string, strongs: string | null = null): Glossary => {
    const d = fixture(); d.entries[0]!.lemmas.pop(); d.entries[0]!.correspondence.status = 'unresolved'
    Object.assign(d.entries[0]!.lemmas[0]!, { strongs, prefix: marker, lemma: 'ב', attestations: [{ source: 'oshb', ref, token }] }); return d
  }
  expect(validateAttestations(prefix('b', 'Gen.1.1', 'b/7225')).errors).toEqual([])
  expect(validateAttestations(prefix('c', 'Gen.1.1', 'b/7225')).errors.join(' ')).toMatch(/not attested/)
  // The free form is still attested by its number.
  // A lemma claiming a number and a marker needs an attestation of each.
  expect(validateAttestations(prefix('m', 'Gen.2.17', '4480 a', 'H4480')).errors.join(' ')).toMatch(/no attestation of the prefix/)
  expect(validateAttestations(prefix('b', 'Gen.1.1', 'b/7225', 'H9999')).errors.join(' ')).toMatch(/no attestation of the free-standing form/)
  const both = prefix('m', 'Gen.2.17', '4480 a', 'H4480'); both.entries[0]!.lemmas[0]!.attestations.push({ source: 'oshb', ref: 'Gen.1.7', token: 'm/8478' })
  expect(validateAttestations(both).errors).toEqual([])
})

test('a pronoun is attested by its suffix as well as by its free form', () => {
  const pronoun = (suffix: string, attestations: { ref: string; token: string }[], strongs: string | null = null): Glossary => {
    const d = fixture(); d.entries[0]!.lemmas.pop(); d.entries[0]!.correspondence.status = 'unresolved'
    Object.assign(d.entries[0]!.lemmas[0]!, { strongs, suffix, lemma: 'הוא', attestations: attestations.map(a => ({ source: 'oshb', ...a })) }); return d
  }
  expect(validateAttestations(pronoun('3ms', [{ ref: 'Gen.1.11', token: 'l/4327' }])).errors).toEqual([])
  expect(validateAttestations(pronoun('3fs', [{ ref: 'Gen.1.11', token: 'l/4327' }])).errors.join(' ')).toMatch(/not attested/)
  expect(validateAttestations(pronoun('3mp', [{ ref: 'Gen.3.7', token: '1992' }], 'H1992')).errors.join(' ')).toMatch(/no attestation of the suffix/)
  expect(validateAttestations(pronoun('3mp', [{ ref: 'Gen.3.7', token: '1992' }, { ref: 'Gen.1.17', token: '853' }], 'H1992')).errors).toEqual([])
})

test('checks attestations against actual vendored verse lemma tokens, not English or LXX', () => {
  expect(validateAttestations(fixture()).errors).toEqual([])
  for (const mutate of [
    (d: Glossary) => { d.entries[0]!.lemmas[0]!.attestations[0]!.ref = 'Exod.19.7' },
    (d: Glossary) => { d.entries[0]!.lemmas[0]!.strongs = 'H6944' },
    (d: Glossary) => { d.entries[0]!.lemmas[1]!.lemma = 'θεός' },
    (d: Glossary) => { d.entries[0]!.lemmas[1]!.attestations[0]!.token = 'θεός' },
    (d: Glossary) => { d.entries[0]!.lemmas[1]!.attestations[0]!.source = 'oshb' },
    (d: Glossary) => { d.entries[0]!.lemmas[0]!.attestations[0]!.ref = '../secret.1.1' },
  ]) { const d = fixture(); mutate(d); expect(validateAttestations(d).errors.length).toBeGreaterThan(0) }
  expect(validateAttestations(fixture(), '/nonexistent-sources').errors.length).toBeGreaterThan(0)
})
