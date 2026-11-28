// concord <english-word> — reverse concordance summary: where it appears, per book (PR4).
import { loadReference } from '../tool/reference.js'
import { glean } from '../tool/glean.js'


const term = process.argv[2]
if (!term) {
  console.error('usage: npm run concord -- <word>')
  process.exit(2)
}

console.log('Reference corpus: YLT (not Charis)')
const hits = glean(loadReference(), term)
const byBook = new Map<string, number>()
for (const h of hits) byBook.set(h.coord.book, (byBook.get(h.coord.book) ?? 0) + h.count)
for (const [book, n] of byBook) console.log(`${book}\t${n}`)
console.log(`\n"${term}": ${hits.reduce((n, h) => n + h.count, 0)} occurrences in ${hits.length} verses across ${byBook.size} books`)
