// Reader for the vendored LXX (Rahlfs 1935, CCAT-derived) word tables in
// data/sources/lxx/. Coordinates stay native: verse refs are upstream's own
// ("Gen.1.1", "Esth.1.1a", "Sir.Prolog.1", "DanTh.3.24"), including double
// recensions (JoshB/JoshA, DanOG/DanTh). Nothing is remapped to WLC or KJV
// versification, and co-occurrence in a verse is not Hebrew–Greek alignment.
import { createHash } from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

export const LXX_DIR = fileURLToPath(new URL('../data/sources/lxx/', import.meta.url))

export const LXX_FILES = {
  text: 'text_accented.csv',
  lexemes: 'OSSP_lexemes.csv',
  morph: 'patched_623693.csv',
  verses: '001_verse_c_modified_KEEP.csv',
} as const

export interface LxxWord {
  /** Upstream word number (1-based, OSSP-aligned numbering shared by every table). */
  n: number
  /** Inflected token as printed, punctuation and upstream quirks untouched. */
  text: string
  /**
   * OSSP lexeme: the lemma, bytes as vendored. Not interchangeable with `text`.
   * Upstream lexemes are not NFC-normalized; normalize both sides before comparing.
   */
  lemma: string
  /** CCAT/Packard morphology code, e.g. "V.AAI3S". */
  morph: string
}

export interface LxxVerse {
  /** Native upstream reference, e.g. "Gen.1.1". */
  ref: string
  /** Upstream book code: the ref up to its first dot. */
  book: string
  words: LxxWord[]
}

export interface LxxTables {
  text: string
  lexemes: string
  morph: string
  verses: string
}

/** Last tab-separated column of each row, after checking column 1 counts 1..N. */
function column(name: string, content: string): string[] {
  const out: string[] = []
  for (const line of content.split('\n')) {
    if (line === '') continue
    const cols = line.split('\t')
    if (cols.length < 2) throw new Error(`lxx ${name}: row ${out.length + 1} has no value column`)
    if (Number(cols[0]) !== out.length + 1)
      throw new Error(`lxx ${name}: expected word ${out.length + 1}, found "${cols[0]}"`)
    out.push(cols[cols.length - 1]!)
  }
  return out
}

/**
 * Join the per-word tables on word number and cut them into verses at the
 * verse-start index. Throws rather than guessing when the tables disagree.
 */
export function parseLxx(tables: LxxTables): LxxVerse[] {
  const text = column('text', tables.text)
  const lemma = column('lexemes', tables.lexemes)
  const morph = column('morph', tables.morph)
  if (lemma.length !== text.length || morph.length !== text.length)
    throw new Error(`lxx: table lengths differ (text ${text.length}, lexemes ${lemma.length}, morph ${morph.length})`)

  const starts: Array<{ ref: string; start: number }> = []
  for (const line of tables.verses.split('\n')) {
    if (line === '') continue
    const [ref, n] = line.split('\t')
    const start = Number(n)
    if (!ref || !Number.isInteger(start)) throw new Error(`lxx verses: malformed row "${line}"`)
    const prev = starts[starts.length - 1]
    if (start <= (prev ? prev.start : 0)) throw new Error(`lxx verses: "${ref}" does not start after the previous verse`)
    starts.push({ ref, start })
  }
  if (starts.length === 0 || starts[0]!.start !== 1) throw new Error('lxx verses: first verse must start at word 1')
  if (starts[starts.length - 1]!.start > text.length) throw new Error('lxx verses: index runs past the last word')

  return starts.map(({ ref, start }, i) => {
    const end = i + 1 < starts.length ? starts[i + 1]!.start : text.length + 1
    const words: LxxWord[] = []
    for (let n = start; n < end; n++)
      words.push({ n, text: text[n - 1]!, lemma: lemma[n - 1]!, morph: morph[n - 1]! })
    return { ref, book: ref.slice(0, ref.indexOf('.')), words }
  })
}

export function loadLxx(dir: string = LXX_DIR): LxxVerse[] {
  const read = (f: string) => fs.readFileSync(path.join(dir, f), 'utf8')
  return parseLxx({
    text: read(LXX_FILES.text),
    lexemes: read(LXX_FILES.lexemes),
    morph: read(LXX_FILES.morph),
    verses: read(LXX_FILES.verses),
  })
}

/** Files whose bytes differ from the recorded SHA256SUMS (vendored data is never hand-edited). */
export function lxxChecksumMismatches(dir: string = LXX_DIR): string[] {
  const bad: string[] = []
  for (const line of fs.readFileSync(path.join(dir, 'SHA256SUMS'), 'utf8').split('\n')) {
    if (line === '') continue
    const [sum, file] = line.split(/\s+/)
    const actual = createHash('sha256').update(fs.readFileSync(path.join(dir, file!))).digest('hex')
    if (actual !== sum) bad.push(file!)
  }
  return bad
}
