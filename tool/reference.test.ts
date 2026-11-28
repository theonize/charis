import { expect, test } from 'vitest'
import { loadReference } from './reference.js'
import { glean } from './glean.js'

test('loads YLT, preserving ordinal epistle coordinates and reference text only', () => {
  const verses = loadReference()
  expect(verses.find(v => v.coord.book === 'GEN' && v.coord.chapter === 1 && v.coord.verse === 1)?.text).toBe("In the beginning of God's preparing the heavens and the earth --")
  expect(verses.some(v => v.coord.book === 'THES/1')).toBe(true)
  expect(verses.some(v => v.coord.book === 'EX')).toBe(true)
  expect(verses.every(v => v.text && v.coord.chapter > 0 && v.coord.verse > 0)).toBe(true)
  expect(glean(verses, 'holy').length).toBeGreaterThan(0)
})
