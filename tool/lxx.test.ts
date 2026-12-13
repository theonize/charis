import { describe, expect, test } from 'vitest'
import { loadLxx, lxxChecksumMismatches, parseLxx } from './lxx.js'

const rows = (...values: string[]) => values.map((v, i) => `${i + 1}\t${v}`).join('\n') + '\n'

const SAMPLE = {
  // The text table carries an extra original-LXXM number column on most rows.
  text: '1\t1\tἐν\n2\t2\tἀρχῇ\n3\tἐποίησεν\n4\t3\tἡ\n',
  lexemes: rows('ἐν', 'ἀρχή', 'ποιέω', 'ὁ'),
  morph: rows('P', 'N.DSF', 'V.AAI3S', 'RA.NSF'),
  verses: 'Gen.1.1\t1\nGen.1.2\t4\n',
}

describe('parseLxx', () => {
  test('joins tables on word number and cuts verses at the index', () => {
    expect(parseLxx(SAMPLE)).toEqual([
      {
        ref: 'Gen.1.1',
        book: 'Gen',
        words: [
          { n: 1, text: 'ἐν', lemma: 'ἐν', morph: 'P' },
          { n: 2, text: 'ἀρχῇ', lemma: 'ἀρχή', morph: 'N.DSF' },
          { n: 3, text: 'ἐποίησεν', lemma: 'ποιέω', morph: 'V.AAI3S' },
        ],
      },
      { ref: 'Gen.1.2', book: 'Gen', words: [{ n: 4, text: 'ἡ', lemma: 'ὁ', morph: 'RA.NSF' }] },
    ])
  })

  test('rejects tables of different lengths', () => {
    expect(() => parseLxx({ ...SAMPLE, morph: rows('P') })).toThrow(/lengths differ/)
  })

  test('rejects a gap in word numbering', () => {
    expect(() => parseLxx({ ...SAMPLE, lexemes: '1\tἐν\n3\tποιέω\n' })).toThrow(/expected word 2/)
  })

  test('rejects a verse index that goes backwards', () => {
    expect(() => parseLxx({ ...SAMPLE, verses: 'Gen.1.1\t1\nGen.1.2\t1\n' })).toThrow(/does not start after/)
  })
})

describe('vendored LXX', () => {
  test('files match the recorded checksums', () => {
    expect(lxxChecksumMismatches()).toEqual([])
  })

  // Reading 623,693 words takes seconds; the default five-second limit fails when the machine is busy.
  test('loads every word and verse in native coordinates', { timeout: 60_000 }, () => {
    const verses = loadLxx()
    expect(verses).toHaveLength(30637)
    expect(verses.reduce((n, v) => n + v.words.length, 0)).toBe(623693)
    expect(verses.every(v => v.words.length > 0)).toBe(true)
    expect(verses[0]!.ref).toBe('Gen.1.1')
    // Upstream lexemes are not NFC (oxia code points); bytes are retained, comparison normalizes.
    expect(verses[0]!.words.map(w => w.lemma.normalize('NFC'))).toEqual(['ἐν', 'ἀρχή', 'ποιέω', 'ὁ', 'θεός', 'ὁ', 'οὐρανός', 'καί', 'ὁ', 'γῆ'])
    expect(verses[0]!.words[2]).toMatchObject({ n: 3, text: 'ἐποίησεν', morph: 'V.AAI3S' })
    expect(verses.some(v => v.words.some(w => w.lemma !== w.lemma.normalize('NFC')))).toBe(true)
    expect(new Set(verses.map(v => v.book)).size).toBe(59)
  })
})
