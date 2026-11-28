import { expect, test } from 'vitest'
import * as glossary from './glossary.js'
import type { Glossary } from './glossary.js'

export const sample = () => ({ version: 2, entries: [{
  id: 'holy', rendering: 'holy', mode: 'translation', status: 'candidate', forms: {},
  lemmas: [{ lang: 'heb', lemmaKind: 'manual-headword', lemma: 'קדוש', strongs: 'H6918', translit: 'qadosh', attestations: [{ source: 'oshb', ref: 'Exod.19.6', token: '6918' }] }],
  correspondence: { status: 'unresolved', rationale: 'Greek correspondence requires research.', decision: null },
  rationale: 'Provisional research only.', notes: [], decision: null,
}] })

test('requires an explicit manual Hebrew headword label role', () => {
  const d = sample()
  Object.assign(d.entries[0]!.lemmas[0]!, { lemmaKind: 'manual-headword' })
  expect(glossary.validateGlossary(d).errors).toEqual([])
  Object.assign(d.entries[0]!.lemmas[0]!, { lemmaKind: 'source-lemma' })
  expect(glossary.validateGlossary(d).errors.length).toBeGreaterThan(0)
})

test('validates a fresh candidate and rejects all legacy sense/status fields', () => {
  expect(glossary.validateGlossary(sample()).errors).toEqual([])
  for (const extra of [{ senses: [] }, { status: 'applied' }, { decision: { by: 'bot', date: '2026-10-29', rationale: 'auto' } }]) {
    const d = sample(); Object.assign(d.entries[0]!, extra)
    expect(glossary.validateGlossary(d).errors.length).toBeGreaterThan(0)
  }
  for (const malformed of [null, {}, [], { version: 2, entries: [null] }])
    expect(glossary.validateGlossary(malformed).errors.length).toBeGreaterThan(0)
})

test('enforces lemma identity, one per language, and rendering/form collisions', () => {
  const base = sample()
  const duplicate = structuredClone(base.entries[0]!); duplicate.id = 'other'; duplicate.rendering = 'different'
  expect(glossary.validateGlossary({ ...base, entries: [...base.entries, duplicate] }).errors.join(' ')).toMatch(/duplicate lemma/)
  const greek = { lang: 'grk', lemmaKind: 'source-lemma', lemma: 'ἅγιος', strongs: null, translit: 'hagios', attestations: [{ source: 'morphgnt', ref: 'MATT.1.18', token: 'ἅγιος' }] }
  const d = sample() as unknown as Glossary
  d.entries[0]!.lemmas = [greek as Glossary['entries'][number]['lemmas'][number]]
  const copy = structuredClone(d.entries[0]!); copy.id = 'other'; copy.rendering = 'different'; copy.lemmas[0]!.lemma = 'ἅγιος'.normalize('NFD')
  expect(glossary.validateGlossary({ ...d, entries: [...d.entries, copy] }).errors.join(' ')).toMatch(/duplicate lemma/)
  d.entries[0]!.lemmas.push(structuredClone(d.entries[0]!.lemmas[0]!))
  expect(glossary.validateGlossary(d).errors.join(' ')).toMatch(/one lemma per language/)
  duplicate.lemmas[0]!.strongs = 'H6944'; duplicate.lemmas[0]!.lemma = 'קדש'; duplicate.rendering = ' HOLY '
  expect(glossary.validateGlossary({ ...base, entries: [...base.entries, duplicate] }).errors.join(' ')).toMatch(/collision/)
  duplicate.rendering = 'different'; duplicate.forms = { plural: 'holy' }
  expect(glossary.validateGlossary({ ...base, entries: [...base.entries, duplicate] }).errors.join(' ')).toMatch(/collision/)
})

test('requires explicit human gates and rejects invalid language identities', () => {
  for (const mutate of [
    (d: Glossary) => { d.entries[0]!.status = 'decided' },
    (d: Glossary) => { d.entries[0]!.correspondence.status = 'candidate' },
    (d: Glossary) => { d.entries[0]!.lemmas[0]!.strongs = 'G7' },
    (d: Glossary) => { d.entries[0]!.lemmas[0]!.strongs = null },
    (d: Glossary) => { d.entries[0]!.correspondence.decision = { by: 'Reviewer', date: '2026-10-29', rationale: 'reason' } },
  ]) {
    const d = sample() as unknown as Glossary; mutate(d)
    expect(glossary.validateGlossary(d).errors.length).toBeGreaterThan(0)
  }
  const d = sample() as unknown as Glossary
  d.entries[0]!.status = 'decided'; d.entries[0]!.decision = { by: 'Human reviewer', date: '2026-10-29', rationale: 'Human-approved rationale' }
  expect(glossary.validateGlossary(d).errors).toEqual([])
})

test('does not allow unresolved renderings with forms or synonym alternatives', () => {
  for (const rendering of ['holy/sacred', 'holy | sacred', 'holy; sacred']) {
    const d = sample(); d.entries[0]!.rendering = rendering
    expect(glossary.validateGlossary(d).errors.length).toBeGreaterThan(0)
  }
  const d = sample() as unknown as Glossary
  d.entries[0]!.rendering = null; d.entries[0]!.forms = { plural: 'holy ones' }
  expect(glossary.validateGlossary(d).errors.length).toBeGreaterThan(0)
})
