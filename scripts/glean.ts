// glean <term> [--prefix] — YLT reference occurrences, not a Charis translation.
import { loadReference } from '../tool/reference.js'
import { formatCoord } from '../tool/coords.js'
import { glean } from '../tool/glean.js'


const args = process.argv.slice(2)
const prefix = args.includes('--prefix')
const term = args.filter(a => !a.startsWith('--'))[0]
if (!term) {
  console.error('usage: npm run glean -- <term> [--prefix]')
  process.exit(2)
}

console.log('Reference corpus: YLT (not Charis)')
const hits = glean(loadReference(), term, { prefix })
for (const h of hits) console.log(`${formatCoord(h.coord)}\t${h.count}\t${h.text}`)
console.log(`\n${hits.length} verses, ${hits.reduce((n, h) => n + h.count, 0)} occurrences of "${term}"${prefix ? ' (prefix)' : ''}`)
