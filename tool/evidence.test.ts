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
