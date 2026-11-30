// Inspect the vendored LXX (Rahlfs 1935, CCAT-derived; see data/sources/SOURCES.md).
// Usage: npm run lxx -- <ref>             e.g. Gen.1.1  (native upstream reference)
//        npm run lxx -- --lemma <lemma>   occurrences of an exact lexeme, by book
// Output is occurrence evidence only: a Greek word standing in a verse does not
// show which Hebrew word it renders.
import { loadLxx } from '../tool/lxx.js'

const args = process.argv.slice(2)
const usage = () => {
  console.error('usage: npm run lxx -- <ref> | --lemma <lemma>')
  process.exit(2)
}
if (args.length === 0) usage()

const verses = loadLxx()

if (args[0] === '--lemma') {
  const lemma = args[1]?.normalize('NFC')
  if (!lemma) usage()
  const byBook = new Map<string, { count: number; refs: string[] }>()
  let total = 0
  for (const v of verses) {
    const hits = v.words.filter(w => w.lemma.normalize('NFC') === lemma).length
    if (!hits) continue
    total += hits
    const b = byBook.get(v.book) ?? { count: 0, refs: [] }
    b.count += hits
    b.refs.push(v.ref)
    byBook.set(v.book, b)
  }
  console.log(`${lemma}: ${total} words in ${byBook.size} books (LXX Rahlfs, exact lexeme match)`)
  for (const [book, b] of byBook)
    console.log(`  ${book.padEnd(7)}${String(b.count).padStart(5)}  ${b.refs.slice(0, 5).join(' ')}${b.refs.length > 5 ? ' …' : ''}`)
  if (total === 0) process.exit(1)
} else {
  const hits = verses.filter(v => v.ref === args[0])
  if (hits.length === 0) {
    console.error(`no LXX verse "${args[0]}" — refs are upstream-native, e.g. Gen.1.1, Ps.22.1, DanTh.3.24, Esth.1.1a`)
    process.exit(1)
  }
  for (const v of hits) {
    console.log(`${v.ref}  ${v.words.map(w => w.text).join(' ')}`)
    for (const w of v.words) console.log(`  ${String(w.n).padStart(6)}  ${w.text}\t${w.lemma}\t${w.morph}`)
  }
}
