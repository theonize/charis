import { expect, test } from 'vitest'
import { renderGlossary, glossaryStats } from './renderGlossary.js'
import type { Glossary } from './glossary.js'

const d: Glossary = { version: 2, entries: [{ id: 'holy', rendering: 'holy', mode: 'translation', status: 'candidate', forms: { plural: 'holy ones' }, lemmas: [{ lang: 'heb', lemmaKind: 'manual-headword', lemma: 'קדוש', strongs: 'H6918', translit: 'qadosh', attestations: [{ source: 'oshb', ref: 'Exod.19.6', token: '6918' }] }], correspondence: { status: 'unresolved', rationale: 'No LXX evidence.', decision: null }, rationale: 'A <script> | test', notes: ['Research only'], decision: null }] }

test('renders deterministic complete review material without mutating canonical data', () => {
  const before = JSON.stringify(d)
  const output = renderGlossary(d)
  expect(output).toContain('Generated from dict.json')
  expect(output).toContain('Manual Hebrew headword label; not source-verified')
  expect(output).toContain('Source identity: H6918')
  expect(output).toContain('OSHB word text is inflected, not a lexical headword')
  for (const text of ['candidate', 'unresolved', 'H6918', 'קדוש', 'qadosh', 'Exod.19.6', '6918', 'holy ones', 'No LXX evidence.', 'Research only', '&lt;script&gt;']) expect(output).toContain(text)
  expect(output).not.toContain('<script>')
  expect(renderGlossary(d)).toBe(output)
  expect(JSON.stringify(d)).toBe(before)
  const other = structuredClone(d.entries[0]!); other.id = 'aaa'
  expect(renderGlossary({ ...d, entries: [d.entries[0]!, other] })).toBe(renderGlossary({ ...d, entries: [other, d.entries[0]!] }))
  expect(glossaryStats(d)).toEqual({ entries: 1, candidate: 1, decided: 0, lemmas: 1, languages: { heb: 1, arc: 0, grk: 0 }, testamentGaps: { withoutGreek: 1, withoutHebrewOrAramaic: 0 }, alternates: 0, correspondences: { unresolved: 1, suggested: 0, candidate: 0, decided: 0 }, supplyRules: { candidate: 0, decided: 0 } })
})

test('renders an Aramaic lemma as its own language and counts the gap toward Greek', () => {
  const twins = structuredClone(d)
  twins.entries[0]!.lemmas.push({ lang: 'arc', lemmaKind: 'manual-headword', lemma: 'קדיש', strongs: 'H6922', translit: 'qaddish', attestations: [{ source: 'oshb', ref: 'Dan.4.5', token: '6922' }] })
  twins.entries[0]!.correspondence.status = 'candidate'
  const output = renderGlossary(twins)
  expect(output).toContain('### arc: קדיש')
  expect(output).toContain('Manual Aramaic headword label; not source-verified. Source identity: H6922')
  expect(output).toContain('at a word OSHB tags as Aramaic')
  expect(output.indexOf('### arc:')).toBeLessThan(output.indexOf('### heb:'))
  // Hebrew with its Aramaic twin is a pair, yet the entry still lacks its Greek side.
  expect(glossaryStats(twins)).toMatchObject({ lemmas: 2, languages: { heb: 1, arc: 1, grk: 0 }, testamentGaps: { withoutGreek: 1, withoutHebrewOrAramaic: 0 }, correspondences: { unresolved: 0, suggested: 0, candidate: 1, decided: 0 } })
})

test('renders suggested counterparts as unclaimed leads and counts the level', () => {
  expect(renderGlossary(d)).not.toContain('Suggested counterpart')
  const suggested = structuredClone(d)
  suggested.entries[0]!.correspondence = { status: 'suggested', rationale: 'Two leads.', decision: null, suggestions: [
    { lang: 'grk', lemma: 'ἅγιος', strongs: null, rationale: 'Opened at <one> verse.', attestations: [{ source: 'morphgnt', ref: 'MATT.1.18', token: 'ἅγιος' }] },
    { lang: 'arc', lemma: 'קדיש', strongs: 'H6922', rationale: 'Same word in Daniel.', attestations: [{ source: 'oshb', ref: 'Dan.4.5', token: '6922' }] },
  ] }
  const output = renderGlossary(suggested)
  expect(output).toContain('- Correspondence: **suggested** — Two leads.')
  expect(output).toContain('- Suggested counterpart, not claimed: **ἅγιος** (grk; attested MATT.1.18) — Opened at &lt;one&gt; verse.')
  expect(output).toContain('- Suggested counterpart, not claimed: **קדיש** (arc, H6922; attested Dan.4.5) — Same word in Daniel.')
  expect(output).toContain('a suggested counterpart is a research lead that claims nothing')
  expect(glossaryStats(suggested).correspondences).toEqual({ unresolved: 0, suggested: 1, candidate: 0, decided: 0 })
  expect(glossaryStats(suggested).lemmas).toBe(1)
})

test('renders enumerated alternates with their own gate, and only when present', () => {
  expect(renderGlossary(d)).not.toContain('Alternate rendering')
  const withAlternate = structuredClone(d)
  withAlternate.entries[0]!.alternates = [{ rendering: 'sacred', status: 'candidate', forms: { plural: 'sacred ones' }, rationale: 'Collapse loses <meaning>.', decision: null }]
  const output = renderGlossary(withAlternate)
  for (const text of ['Alternate rendering: **sacred** (candidate)', 'sacred ones', 'Collapse loses &lt;meaning&gt;.']) expect(output).toContain(text)
  const block = (text: string) => text.slice(text.indexOf('Alternate rendering:'), text.indexOf('Research notes:'))
  expect(block(output)).toContain('- Decision: None (human review required)')
  Object.assign(withAlternate.entries[0]!.alternates![0]!, { status: 'decided', decision: { by: 'Alternate Approver', date: '2026-11-28', rationale: 'Distinct alternate approval' } })
  expect(block(renderGlossary(withAlternate))).toContain('- Decision: Alternate Approver — 2026-11-28: Distinct alternate approval')
  expect(glossaryStats(withAlternate).alternates).toBe(1)
})

test('renders supply rules after the entries, with their words, owners, check and gate', () => {
  expect(renderGlossary(d)).not.toContain('Supply rule')
  const withRules = structuredClone(d)
  withRules.supply = [{ id: 'construct', label: 'Construct <chain>', status: 'candidate', trigger: 'A noun in the construct state.', words: [{ word: 'of' }, { word: 'holy', entry: 'holy', when: [{ stem: ['niphal', 'pual'] }, { conjugation: ['participle passive'] }, { chainArticle: true }] }], agreement: 'pronoun', check: [{ pos: ['noun', 'adjective'], state: ['construct'], article: false }], rationale: 'Evidence.', notes: ['Open question.'], decision: null }]
  const output = renderGlossary(withRules)
  for (const text of ['# Supply rules', '## Supply rule: construct', '- Label: **Construct &lt;chain&gt;** (candidate)', '- Decision: None (human review required)', '- Word: **of** (reserved)', '- Word: **holy** (borrowed from holy; only where the anchor is stem niphal or pual; or conjugation participle passive; or opening a chain that ends with the article)', '- Word by agreement: the subject or object term of the pronoun entry', '- Check on the anchor: noun or adjective, construct state, without the article', '- Open question.']) expect(output).toContain(text)
  expect(output.indexOf('# Supply rules')).toBeGreaterThan(output.indexOf('## holy'))
  expect(glossaryStats(withRules).supplyRules).toEqual({ candidate: 1, decided: 0 })
  Object.assign(withRules.supply[0]!, { check: null, status: 'decided', decision: { by: 'Rule Approver', date: '2026-12-13', rationale: 'Approved rule' } })
  const decided = renderGlossary(withRules)
  expect(decided).toContain('- Check on the anchor: none')
  expect(decided).toContain('- Decision: Rule Approver — 2026-12-13: Approved rule')
  expect(renderGlossary(withRules)).toBe(decided)
})
