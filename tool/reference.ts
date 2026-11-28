import fs from 'node:fs'
import { fileURLToPath } from 'node:url'
import type { Verse } from './corpus.js'

/** YLT is a reference corpus, not a Charis draft or source-lemma authority. */
export function loadReference(): Verse[] {
  const root = new URL('../', import.meta.url)
  const books = new Map(fs.readFileSync(new URL('asset/BOOK.txt', root), 'utf8').trim().split(/\r?\n/).map(line => {
    const [n, code] = line.trim().split(/\s+/)
    return [Number(n), code === 'EXO' ? 'EX' : code!] as const
  }))
  const rows = JSON.parse(fs.readFileSync(fileURLToPath(new URL('asset/json/ylt.raw.json', root)), 'utf8')) as { field: [number, number, number, number, string] }[]
  return rows.map(({ field: [, bookNum, chapter, verse, text] }) => {
    const book = books.get(bookNum)
    if (!book || !Number.isInteger(chapter) || chapter < 1 || !Number.isInteger(verse) || verse < 1 || typeof text !== 'string' || !text.trim()) throw new Error('Invalid YLT reference row')
    return { coord: { book, chapter, verse }, bookNum, text }
  })
}
