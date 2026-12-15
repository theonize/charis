import { expect, test } from 'vitest'
import fs from 'node:fs'
import path from 'node:path'
import { ROOT } from '../scripts/lib.js'
import { validateGlossary, type Glossary } from './glossary.js'
import { validateAttestations } from './evidence.js'

test('glossary preserves explicit human decisions and no active translation/viewer', () => {
  const dict = JSON.parse(fs.readFileSync(path.join(ROOT, 'dict.json'), 'utf8')) as Glossary
  expect(validateGlossary(dict).errors).toEqual([])
  expect(validateAttestations(dict).errors).toEqual([])
  expect(dict.entries.length).toBeGreaterThan(0)
  const bara = dict.entries.find(e => e.id === 'bara')!
  expect(bara).toMatchObject({ rendering: 'bara', mode: 'transliteration', status: 'decided', forms: {}, decision: { by: 'Matt Currier', date: '2026-10-29' } })
  // Decided entries carry an explicit human decision (2026-11-28: renderings approved by Matt Currier); every other entry stays an undecided candidate.
  expect(dict.entries.every(e => e.status === 'decided' ? !!(e.decision && e.decision.by && e.decision.date && e.decision.rationale) : e.status === 'candidate' && e.decision === null)).toBe(true)
  expect(dict.entries.filter(e => e.rendering === null && e.mode !== 'unrendered').every(e => e.status === 'candidate')).toBe(true)
  // Correspondences may be decided since 2026-12-15, on the author's instruction; each decided one joins at least two lemmas and records its decision, and no other carries one.
  expect(dict.entries.every(e => { const c = e.correspondence; return c.status === 'decided' ? e.lemmas.length > 1 && !!(c.decision && c.decision.by && c.decision.date && c.decision.rationale) : c.decision === null })).toBe(true)
  for (const removed of ['asset/bible.csv', 'asset/bible.xlsx', 'asset/work.xlsx', 'asset/DICT.txt', 'asset/json/charis.json', 'scripts/impute.ts', 'scripts/build-app-data.ts', 'src/index.js', 'public/index.html', '.github/workflows/deploy.yml', '.claude/skills/imputation/SKILL.md', '.claude/skills/verse-review/SKILL.md']) expect(fs.existsSync(path.join(ROOT, removed)), removed).toBe(false)
  for (const retained of ['asset/BOOK.txt', 'asset/bhs.json', 'asset/gnt.json', 'NET.json', 'asset/xref.csv', 'asset/json/ylt.json', 'asset/json/ylt.raw.json', 'asset/json/books.json', 'asset/json/referenceCoords.js', 'asset/json/original.json', 'data/sources/SOURCES.md', 'data/sources/oshb/LICENSE.md', 'data/translit-heb.json', 'data/translit-grk.json']) expect(fs.existsSync(path.join(ROOT, retained)), retained).toBe(true)
})
