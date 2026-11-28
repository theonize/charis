import path from 'node:path'
import { fileURLToPath } from 'node:url'

export const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..')
export const DICT_PATH = path.join(ROOT, 'dict.json')
<<<<<<< HEAD
export const ASSIGN_PATH = path.join(ROOT, 'assign.json')
export const BIBLE_CSV = path.join(ROOT, 'asset', 'bible.csv')
=======

>>>>>>> 6d4949b (planning)
export const XREF_CSV = path.join(ROOT, 'asset', 'xref.csv')

export function report(name: string, errors: string[], warnings: string[]): boolean {
  for (const w of warnings) console.log(`WARN  ${w}`)
  for (const e of errors) console.log(`ERROR ${e}`)
  console.log(`${name}: ${errors.length} errors, ${warnings.length} warnings`)
  return errors.length === 0
}
