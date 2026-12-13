import fs from 'node:fs'
import path from 'node:path'
import { validateGlossary, type Glossary } from '../tool/glossary.js'
import { validateAttestations } from '../tool/evidence.js'
import { renderGlossary, glossaryStats } from '../tool/renderGlossary.js'
import { ROOT, DICT_PATH } from './lib.js'

const args = process.argv.slice(2)
let dictPath = DICT_PATH, out = path.join(ROOT, 'docs/GLOSSARY.md')
let check = false, stats = false, lint = false
for (let i = 0; i < args.length; i++) {
  const arg = args[i]
  if (arg === '--check') check = true
  else if (arg === '--stats') stats = true
  else if (arg === '--lint') lint = true
  else if ((arg === '--dict' || arg === '--out') && args[i + 1] && !args[i + 1]!.startsWith('--')) {
    const value = path.resolve(args[++i]!)
    if (arg === '--dict') dictPath = value; else out = value
  } else {
    console.error('usage: npm run glossary -- [--check|--stats|--lint] [--dict path] [--out path]')
    process.exit(2)
  }
}
try {
  const input: unknown = JSON.parse(fs.readFileSync(dictPath, 'utf8'))
  const errors = validateGlossary(input).errors
  if (errors.length) throw new Error(errors.join('\n'))
  const dict = input as Glossary
  const evidence = validateAttestations(dict).errors
  if (evidence.length) throw new Error(evidence.join('\n'))
  if (stats) console.log(JSON.stringify(glossaryStats(dict), null, 2))
  else if (lint) console.log(`dict-lint: ${dict.entries.length} entries, ${dict.supply?.length ?? 0} supply rules; schema, identity, collisions, gates and source attestations PASS`)
  else {
    // Only Markdown outputs are allowed; canonical data and vendored sources are read-only.
    if (path.extname(out) !== '.md' || path.resolve(out) === path.resolve(dictPath) || path.resolve(out).startsWith(path.join(ROOT, 'data') + path.sep) || fs.existsSync(out) && fs.lstatSync(out).isSymbolicLink()) throw new Error('Unsafe glossary output path')
    const text = renderGlossary(dict)
    if (check) {
      if (!fs.existsSync(out) || fs.readFileSync(out, 'utf8') !== text) throw new Error('Glossary missing or stale; run npm run glossary')
      console.log('glossary: up to date')
    } else {
      fs.mkdirSync(path.dirname(out), { recursive: true })
      fs.writeFileSync(out, text)
      console.log(`glossary: wrote ${out}`)
    }
  }
} catch (error) {
  console.error((error as Error).message)
  process.exitCode = 1
}
