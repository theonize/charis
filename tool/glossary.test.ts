import { expect, test } from 'vitest'
import * as glossary from './glossary.js'
import type { Alternate, Glossary, Suggestion, SupplyRule } from './glossary.js'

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

test('a suggested counterpart is research below a candidate and claims nothing', () => {
  const suggestion = (lemma = 'ἅγιος') => ({ lang: 'grk', lemma, strongs: null, rationale: 'Stands where the Hebrew stands in two passages that were opened.', attestations: [{ source: 'morphgnt', ref: 'MATT.1.18', token: lemma }] }) as Suggestion
  const suggested = () => {
    const d = sample() as unknown as Glossary
    d0(d).correspondence = { status: 'suggested', rationale: 'Two Greek words answer it; neither is chosen.', decision: null, suggestions: [suggestion(), suggestion('ὅσιος')] }
    return d
  }
  expect(glossary.validateGlossary(suggested()).errors).toEqual([])
  const mutated = (mutate: (d: Glossary) => void) => { const d = suggested(); mutate(d); return glossary.validateGlossary(d).errors }
  // The status says what the entry holds: one lemma with suggestions is suggested, and nothing else.
  for (const status of ['unresolved', 'candidate', 'decided'] as const)
    expect(mutated(d => { d0(d).correspondence.status = status }).length, status).toBeGreaterThan(0)
  expect(mutated(d => { delete d0(d).correspondence.suggestions }).join(' ')).toMatch(/suggested when that lemma lists possible counterparts/)
  expect(mutated(d => { d0(d).correspondence.suggestions = [] }).length).toBeGreaterThan(0)
  // A suggestion has no gate: nothing about it can be decided.
  expect(mutated(d => { d0(d).correspondence.decision = { by: 'Reviewer', date: '2026-11-30', rationale: 'reason' } }).join(' ')).toMatch(/decision gate mismatch/)
  // It may not rival a lemma of its own entry, and it is listed once.
  expect(mutated(d => { d0(d).correspondence.suggestions!.push({ lang: 'heb', lemma: 'קדש', strongs: 'H6944', rationale: 'Same language.', attestations: [{ source: 'oshb', ref: 'Exod.3.5', token: '6944' }] }) }).join(' ')).toMatch(/language the entry already holds/)
  expect(mutated(d => { d0(d).correspondence.suggestions!.push(suggestion('ἅγιος'.normalize('NFD'))) }).join(' ')).toMatch(/duplicate suggestion/)
  for (const invalid of [{ strongs: 'G40' }, { lang: 'heb' }, { attestations: [] }, { rationale: ' ' }, { lemmaKind: 'source-lemma' }])
    expect(mutated(d => { Object.assign(d0(d).correspondence.suggestions![0]!, invalid) }).length, JSON.stringify(invalid)).toBeGreaterThan(0)
  // It claims nothing: another entry may hold the suggested lemma, and a third may suggest it as well.
  const d = suggested()
  const holder = structuredClone(d0(sample() as unknown as Glossary)); Object.assign(holder, { id: 'hagios', rendering: 'saintly' })
  holder.lemmas = [{ lang: 'grk', lemmaKind: 'source-lemma', lemma: 'ἅγιος', strongs: null, translit: 'hagios', attestations: [{ source: 'morphgnt', ref: 'MATT.1.18', token: 'ἅγιος' }] }]
  const third = structuredClone(d0(d)); Object.assign(third, { id: 'qodesh', rendering: 'sanctity' }); Object.assign(third.lemmas[0]!, { lemma: 'קדש', strongs: 'H6944' })
  expect(glossary.validateGlossary({ ...d, entries: [d0(d), holder, third] }).errors).toEqual([])
  // Lemmas sharing an entry stay candidate or decided, and may still list a counterpart in a language not yet held.
  const pair = suggested()
  d0(pair).lemmas.push(holder.lemmas[0]!)
  d0(pair).correspondence = { status: 'candidate', rationale: 'Hebrew and Greek proposed; the Aramaic twin is only a lead.', decision: null, suggestions: [{ lang: 'arc', lemma: 'קדיש', strongs: 'H6922', rationale: 'Same word in Daniel.', attestations: [{ source: 'oshb', ref: 'Dan.4.5', token: '6922' }] }] }
  expect(glossary.validateGlossary(pair).errors).toEqual([])
  d0(pair).correspondence.status = 'suggested'
  expect(glossary.validateGlossary(pair).errors.length).toBeGreaterThan(0)
})

test('homographs are distinct lemmas: by number, and by letter where OSHB splits a number', () => {
  const entry = (id: string, rendering: string, strongs: string, lemma = 'חסד') => {
    const e = structuredClone(d0(sample() as unknown as Glossary)); Object.assign(e, { id, rendering }); Object.assign(e.lemmas[0]!, { strongs, lemma }); return e
  }
  const errors = (...entries: Glossary['entries']) => glossary.validateGlossary({ version: 2, entries }).errors
  // Same spelling, different numbers: three words, three entries, three renderings.
  expect(errors(entry('davar', 'word', 'H1697', 'דבר'), entry('dibber', 'speak', 'H1696', 'דבר'), entry('dever', 'pestilence', 'H1698', 'דבר'))).toEqual([])
  // Same spelling and number, different letter: OSHB's two words of 2617.
  expect(errors(entry('chesed', 'steadfast love', 'H2617a'), entry('chesed-reproach', 'reproach', 'H2617b'))).toEqual([])
  expect(errors(entry('chesed', 'steadfast love', 'H2617a'), entry('other', 'different', 'H2617a')).join(' ')).toMatch(/duplicate lemma H2617a/)
  // A bare number covers every homograph of it, so it cannot stand beside a lettered one, in either order.
  expect(errors(entry('chesed', 'steadfast love', 'H2617'), entry('other', 'different', 'H2617b')).join(' ')).toMatch(/H2617 is entered both whole and by homograph letter/)
  expect(errors(entry('other', 'different', 'H2617b'), entry('chesed', 'steadfast love', 'H2617')).join(' ')).toMatch(/entered both whole/)
  for (const invalid of ['H2617A', 'H2617ab', 'H2617 a', 'Ha'])
    expect(errors(entry('chesed', 'steadfast love', invalid)).length, invalid).toBeGreaterThan(0)
})

test('a prefix is a lemma; a marker with no English counterpart is unrendered (P1)', () => {
  type E = Glossary['entries'][number]
  const prefix = (id: string, marker: string, extra: object = {}) => { const e = structuredClone(d0(sample() as unknown as Glossary)) as E; Object.assign(e, { id, rendering: id }); Object.assign(e.lemmas[0]!, { strongs: null, prefix: marker, lemma: 'ו' }, extra); return e }
  const errors = (...entries: E[]) => glossary.validateGlossary({ version: 2, entries }).errors
  expect(errors(prefix('and', 'c'), prefix('the', 'd', { lemma: 'ה' }))).toEqual([])
  // A prefix shares a lemma with its free-standing form: one entry, number and marker together.
  expect(errors(prefix('from', 'm', { strongs: 'H4480', lemma: 'מן' }))).toEqual([])
  expect(errors(prefix('and', 'c'), prefix('also', 'c', { lemma: 'וו' })).join(' ')).toMatch(/duplicate lemma prefix:c/)
  expect(errors(prefix('x', 'q')).length).toBeGreaterThan(0)
  expect(errors(prefix('none', 'c', { prefix: undefined })).join(' ')).toMatch(/needs an OSHB number, a prefix marker or a suffix/)
  const marker = Object.assign(prefix('et', 'c', { strongs: 'H853', prefix: undefined, lemma: 'את' }), { rendering: null, mode: 'unrendered' }) as E
  expect(errors(marker)).toEqual([])
  expect(errors(Object.assign(structuredClone(marker), { status: 'decided', decision: { by: 'A', date: '2026-12-02', rationale: 'r' } }))).toEqual([])
  expect(errors(Object.assign(structuredClone(marker), { rendering: 'et' })).join(' ')).toMatch(/unrendered marker has no rendering/)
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

test('supply rules license supplied words: reserved or borrowed, and separately gated', () => {
  const decision = { by: 'Human reviewer', date: '2026-12-13', rationale: 'Human-approved rule' }
  const rule = (): SupplyRule => ({ id: 'construct', label: 'Construct chain', status: 'candidate', trigger: 'A noun in the construct state.', words: [{ word: 'of' }, { word: 'holy', entry: 'holy' }], check: [{ pos: ['noun'], state: ['construct'] }], rationale: 'Evidence.', notes: [], decision: null })
  const withRule = (mutate: (r: SupplyRule, g: Glossary) => void = () => {}) => { const g = sample() as unknown as Glossary; g.supply = [rule()]; mutate(g.supply[0]!, g); return glossary.validateGlossary(g).errors }
  expect(withRule()).toEqual([])
  // A glossary with no rules is still a glossary.
  expect(glossary.validateGlossary({ ...sample(), supply: [] }).errors).toEqual([])
  // A reserved word cannot be a term any entry owns, as a rendering or as a form.
  expect(withRule(r => { r.words = [{ word: 'Holy' }] }).join(' ')).toMatch(/reserved word Holy is owned by entry holy/)
  expect(withRule((_, g) => { g.entries[0]!.forms = { plural: 'of' } }).join(' ')).toMatch(/reserved word of is owned by entry holy/)
  // A borrowed word must be a term of the entry named.
  expect(withRule(r => { r.words = [{ word: 'sacred', entry: 'holy' }] }).join(' ')).toMatch(/not a term of entry holy/)
  expect(withRule(r => { r.words = [{ word: 'holy', entry: 'missing' }] }).join(' ')).toMatch(/does not exist/)
  // Gated like an alternate, and never ahead of an entry it borrows from.
  expect(withRule(r => { r.decision = decision }).join(' ')).toMatch(/candidate cannot carry approval/)
  expect(withRule(r => { r.status = 'decided' }).join(' ')).toMatch(/decided requires a human decision/)
  expect(withRule(r => { Object.assign(r, { status: 'decided', decision }) }).join(' ')).toMatch(/cannot be decided before the entry it borrows from/)
  expect(withRule((r, g) => { Object.assign(r, { status: 'decided', decision }); Object.assign(g.entries[0]!, { status: 'decided', decision }) })).toEqual([])
  // A term of an alternate is gated by that alternate: a rule may propose to borrow it, and cannot be decided first.
  const sacred = (status: 'candidate' | 'decided'): Alternate => ({ rendering: 'sacred', status, forms: {}, rationale: 'Collapse to holy loses meaning.', decision: status === 'decided' ? decision : null })
  const borrowsSacred = (ruleDecided: boolean, alternate: 'candidate' | 'decided') => withRule((r, g) => {
    r.words = [{ word: 'sacred', entry: 'holy' }]
    if (ruleDecided) Object.assign(r, { status: 'decided', decision })
    Object.assign(g.entries[0]!, { status: 'decided', decision, alternates: [sacred(alternate)] })
  })
  expect(borrowsSacred(false, 'candidate')).toEqual([])
  expect(borrowsSacred(true, 'candidate').join(' ')).toMatch(/cannot be decided before the alternate it borrows from: holy sacred/)
  expect(borrowsSacred(true, 'decided')).toEqual([])
  // A rule that supplies pronouns by agreement borrows from every pronoun entry, and waits for each of them.
  const agreeing = (ruleDecided: boolean, pronoun: 'candidate' | 'decided') => withRule((r, g) => {
    r.words = []; r.agreement = 'pronoun'
    if (ruleDecided) Object.assign(r, { status: 'decided', decision })
    Object.assign(g.entries[0]!, { id: 'hu', rendering: 'he', forms: { object: 'him', possessive: 'his' }, status: pronoun, decision: pronoun === 'decided' ? decision : null })
    Object.assign(g.entries[0]!.lemmas[0]!, { strongs: null, suffix: '3ms', lemma: 'הוא' })
  })
  expect(agreeing(false, 'candidate')).toEqual([])
  expect(agreeing(true, 'candidate').join(' ')).toMatch(/cannot be decided before the pronoun entry it borrows from: hu/)
  expect(agreeing(true, 'decided')).toEqual([])
  // An entry that is no pronoun does not hold such a rule back.
  expect(withRule(r => { r.words = []; r.agreement = 'pronoun'; Object.assign(r, { status: 'decided', decision }) })).toEqual([])
  // Structure.
  expect(withRule((_, g) => { g.supply!.push(rule()) }).join(' ')).toMatch(/duplicate id/)
  expect(withRule(r => { r.id = 'holy' }).join(' ')).toMatch(/also an entry id/)
  expect(withRule(r => { r.words = [] }).join(' ')).toMatch(/licenses no word/)
  expect(withRule(r => { r.words = []; r.agreement = 'pronoun' })).toEqual([])
  expect(withRule(r => { r.words = [{ word: 'of' }, { word: ' OF ' }] }).join(' ')).toMatch(/listed twice/)
  for (const invalid of [{ words: [{ word: 'of/from' }] }, { words: [{ word: '[of]' }] }, { check: [] }, { check: [{}] }, { check: [{ stem: ['pilpel'] }] }, { words: [{ word: 'of', when: [] }] }, { agreement: 'noun' }, { status: 'approved' }, { senses: [] }, { label: ' ' }])
    expect(withRule(r => { Object.assign(r, invalid) }).length, JSON.stringify(invalid)).toBeGreaterThan(0)
})
