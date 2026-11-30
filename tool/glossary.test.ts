import { expect, test } from 'vitest'
import * as glossary from './glossary.js'
import type { Alternate, Glossary } from './glossary.js'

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

test('Aramaic is a third language beside Hebrew and Greek, one lemma each', () => {
  const aramaic = () => ({ lang: 'arc', lemmaKind: 'manual-headword', lemma: 'מלך', strongs: 'H4430', translit: 'melek', attestations: [{ source: 'oshb', ref: 'Dan.2.4', token: '4430' }] })
  const greek = () => ({ lang: 'grk', lemmaKind: 'source-lemma', lemma: 'βασιλεύς', strongs: null, translit: 'basileus', attestations: [{ source: 'morphgnt', ref: 'MATT.1.6', token: 'βασιλεύς' }] })
  type L = Glossary['entries'][number]['lemmas'][number]
  const triple = () => {
    const d = sample() as unknown as Glossary
    Object.assign(d.entries[0]!.lemmas[0]!, { lemma: 'מלך', strongs: 'H4428', translit: 'melek' })
    d.entries[0]!.lemmas.push(aramaic() as L, greek() as L)
    d.entries[0]!.correspondence.status = 'candidate'
    return d
  }
  // The Hebrew word and its Aramaic twin may carry the same label: the language is part of the identity.
  expect(glossary.validateGlossary(triple()).errors).toEqual([])
  const mutated = (mutate: (d: Glossary) => void) => { const d = triple(); mutate(d); return glossary.validateGlossary(d).errors }
  expect(mutated(d => { d.entries[0]!.lemmas.push(Object.assign(aramaic(), { strongs: 'H4437', lemma: 'מלכו' }) as L) }).length).toBeGreaterThan(0)
  expect(mutated(d => { d.entries[0]!.lemmas = [d.entries[0]!.lemmas[1]!, Object.assign(aramaic(), { strongs: 'H4437', lemma: 'מלכו' }) as L] }).join(' ')).toMatch(/one lemma per language/)
  for (const invalid of [{ strongs: null }, { strongs: 'G935' }, { lemmaKind: 'source-lemma' }, { lemma: 'melek' }])
    expect(mutated(d => { Object.assign(d.entries[0]!.lemmas[1]!, invalid) }).length, JSON.stringify(invalid)).toBeGreaterThan(0)
  // An Aramaic lemma on its own is an entry like any other, with an open gap.
  const alone = sample() as unknown as Glossary
  d0(alone).lemmas = [aramaic() as L]
  expect(glossary.validateGlossary(alone).errors).toEqual([])
  // One number is one identity, whichever language it is entered under.
  const twice = triple()
  const rival = structuredClone(sample().entries[0]!) as unknown as Glossary['entries'][number]
  Object.assign(rival, { id: 'other', rendering: 'different' }); Object.assign(rival.lemmas[0]!, { strongs: 'H4430', lemma: 'מלכא' })
  expect(glossary.validateGlossary({ ...twice, entries: [...twice.entries, rival] }).errors.join(' ')).toMatch(/duplicate lemma H4430/)
})

const d0 = (d: Glossary) => d.entries[0]!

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

test('an entry may own several English terms, but no term has two owners (P1/I2)', () => {
  const alternate = () => ({ rendering: 'sacred', status: 'candidate', forms: { plural: 'sacred ones' }, rationale: 'Collapse to holy loses meaning.', decision: null })
  const other = () => { const e = structuredClone(sample().entries[0]!); e.id = 'other'; e.rendering = 'different'; e.lemmas[0]!.strongs = 'H6944'; e.lemmas[0]!.lemma = 'קדש'; return e }
  const d = sample() as unknown as Glossary
  d.entries[0]!.alternates = [alternate() as Alternate]
  expect(glossary.validateGlossary(d).errors).toEqual([])
  // Another entry may not claim the alternate, or one of its forms, in any role.
  for (const claim of [{ rendering: ' SACRED ' }, { forms: { plural: 'sacred ones' } }, { alternates: [{ ...alternate(), forms: {} }] }, { alternates: [{ ...alternate(), rendering: 'hallowed', forms: { plural: 'Holy' } }] }]) {
    const rival = Object.assign(other(), claim)
    expect(glossary.validateGlossary({ ...d, entries: [...d.entries, rival] }).errors.join(' ')).toMatch(/collision/)
  }
  // Alternates are enumerated terms, never inline lists, repeats, or riders on an unresolved entry.
  for (const mutate of [
    (g: Glossary) => { g.entries[0]!.alternates![0]!.rendering = 'sacred/hallowed' },
    (g: Glossary) => { g.entries[0]!.alternates![0]!.rendering = 'Holy' },
    (g: Glossary) => { g.entries[0]!.alternates!.push(structuredClone(g.entries[0]!.alternates![0]!)) },
    (g: Glossary) => { g.entries[0]!.rendering = null },
    // A spelling already listed as a form of the primary (or of another alternate) cannot be claimed again.
    (g: Glossary) => { g.entries[0]!.forms = { plural: 'Sacred' } },
    (g: Glossary) => { g.entries[0]!.forms = { plural: 'sacred ones' } },
    (g: Glossary) => { g.entries[0]!.alternates!.push({ rendering: 'hallowed', status: 'candidate', forms: { plural: 'sacred ones' }, rationale: 'Second alternate.', decision: null }) },
    (g: Glossary) => { Object.assign(g.entries[0]!.alternates![0]!, { senses: [] }) },
    (g: Glossary) => { Object.assign(g.entries[0]!.alternates![0]!, { rendering: null }) },
  ]) {
    const g = structuredClone(d); mutate(g)
    expect(glossary.validateGlossary(g).errors.length).toBeGreaterThan(0)
  }
})

test('each alternate is separately human-gated', () => {
  const decision = { by: 'Human reviewer', date: '2026-11-28', rationale: 'Human-approved rationale' }
  const d = sample() as unknown as Glossary
  d.entries[0]!.alternates = [{ rendering: 'sacred', status: 'candidate', forms: {}, rationale: 'Collapse to holy loses meaning.', decision: null }]
  const mutated = (mutate: (g: Glossary) => void) => { const g = structuredClone(d); mutate(g); return glossary.validateGlossary(g).errors }
  expect(mutated(g => { g.entries[0]!.alternates![0]!.decision = decision }).length).toBeGreaterThan(0)
  // A decided alternate needs its own decision even when its entry is properly decided.
  expect(mutated(g => { Object.assign(g.entries[0]!, { status: 'decided', decision }); g.entries[0]!.alternates![0]!.status = 'decided' }).join(' ')).toMatch(/decided alternate requires a human decision/)
  // A decided alternate cannot outrun its entry's primary rendering.
  expect(mutated(g => { Object.assign(g.entries[0]!.alternates![0]!, { status: 'decided', decision }) }).join(' ')).toMatch(/cannot be decided before its entry/)
  expect(mutated(g => { Object.assign(g.entries[0]!, { status: 'decided', decision }); Object.assign(g.entries[0]!.alternates![0]!, { status: 'decided', decision }) })).toEqual([])
  // Approving the primary does not approve its alternates.
  expect(mutated(g => { Object.assign(g.entries[0]!, { status: 'decided', decision }) })).toEqual([])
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
