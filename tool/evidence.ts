import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { oshbBookToCharis, morphGntFileToCharis, parseOshbXml, parseMorphGnt, type SourceVerse } from './sources.js'
import { validateGlossary, type Glossary } from './glossary.js'

const SOURCES = fileURLToPath(new URL('../data/sources/', import.meta.url))

/** Evidence uses native source coordinates, never remapped English coordinates.
 * OSHB token is the exact lemma attribute; MorphGNT token is its lemma column.
 * A Hebrew or Aramaic lemma must be attested at a word OSHB tags with that language.
 * Hebrew-script headword labels receive script validation only, never lexical authentication.
 * Attestation establishes occurrence, NOT cross-language equivalence or approval.
 */
export function validateAttestations(dict: Glossary, sourceRoot = SOURCES): { errors: string[] } {
  const errors = validateGlossary(dict).errors
  if (errors.length) return { errors }
  const cache = new Map<string, SourceVerse[]>()
  // Each identity a lemma claims (number, prefix marker) must be attested by at least one of its attestations.
  const covered = new Map<object, Set<string>>()
  // A suggested counterpart is checked like a lemma: it must occur where it is said to.
  for (const e of dict.entries) for (const l of [...e.lemmas, ...(e.correspondence.suggestions ?? [])]) for (const a of l.attestations) {
    try {
      if ((l.lang === 'grk' ? 'morphgnt' : 'oshb') !== a.source) throw new Error('source/language mismatch')
      const m = /^([1-3]?[A-Za-z]+(?:\/[1-3])?)\.([1-9][0-9]*)\.([0-9]+)$/.exec(a.ref)
      if (!m) throw new Error('invalid native source reference')
      const [, book, ch, vs] = m
      let file: string, code: string
      if (a.source === 'oshb') {
        code = oshbBookToCharis(book!)
        file = path.join(sourceRoot, 'oshb', 'wlc', `${book}.xml`)
      } else {
        code = book!
        const found = fs.readdirSync(path.join(sourceRoot, 'morphgnt')).sort().find(f => /^\d+-.*-morphgnt\.txt$/.test(f) && morphGntFileToCharis(Number(f.slice(0, 2))) === code)
        if (!found) throw new Error('unknown MorphGNT book')
        file = path.join(sourceRoot, 'morphgnt', found)
      }
      if (!cache.has(file)) {
        const text = fs.readFileSync(file, 'utf8')
        cache.set(file, a.source === 'oshb' ? parseOshbXml(text, code) : parseMorphGnt(text, code))
      }
      const verse = cache.get(file)!.find(v => v.coord.chapter === Number(ch) && v.coord.verse === Number(vs))
      const marker = 'prefix' in l ? l.prefix : undefined
      const byNumber = (w: SourceVerse['words'][number]) => !!l.strongs && w.strongs === l.strongs.replace(/[a-z]$/, '') && (!/[a-z]$/.test(l.strongs) || w.homograph === l.strongs.slice(-1))
      const byMarker = (w: SourceVerse['words'][number]) => !!marker && w.lemma.split('/').slice(0, -1).includes(marker)
      const pgn = 'suffix' in l ? l.suffix : undefined
      const bySuffix = (w: SourceVerse['words'][number]) => !!pgn && (w.morph ?? '').split('/').includes(`Sp${pgn}`)
      const words = (verse?.words ?? []).filter(w => w.lemma === a.token && (l.lang === 'grk' ? w.lemma.normalize('NFC') === l.lemma.normalize('NFC') : byNumber(w) || byMarker(w) || bySuffix(w)))
      if (!words.length) throw new Error('lemma token not attested at reference')
      if (!covered.has(l)) covered.set(l, new Set())
      if (words.some(byNumber)) covered.get(l)!.add('number')
      if (words.some(byMarker)) covered.get(l)!.add('prefix')
      if (words.some(bySuffix)) covered.get(l)!.add('suffix')
      if (l.lang !== 'grk' && !words.some(w => w.language === l.lang)) throw new Error(`attested word is not tagged ${l.lang === 'arc' ? 'Aramaic' : 'Hebrew'} by OSHB`)
    } catch (error) { errors.push(`${e.id}: ${a.source} ${a.ref}: ${(error as Error).message}`) }
  }
  for (const e of dict.entries) for (const l of e.lemmas) {
    if (l.lang === 'grk') continue
    const got = covered.get(l) ?? new Set()
    const claims = [l.strongs && 'number', 'prefix' in l && l.prefix && 'prefix', 'suffix' in l && l.suffix && 'suffix'].filter(Boolean) as string[]
    if (claims.length > 1) for (const claim of claims) if (!got.has(claim)) errors.push(`${e.id}: no attestation of the ${claim === 'number' ? 'free-standing form' : claim}`)
  }
  return { errors }
}
