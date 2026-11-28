import { Ajv } from 'ajv'
import addFormatsModule from 'ajv-formats'
import schema from './glossary.schema.json'

export interface Decision { by: string; date: string; rationale: string }
export interface Attestation { source: 'oshb' | 'morphgnt'; ref: string; token: string }
// Hebrew spelling is a manual label, not a headword authenticated by OSHB.
// MorphGNT supplies lexical spelling but no sourced Strong’s mapping.
export type Lemma = { lemma: string; translit: string; attestations: Attestation[] } & (
  { lang: 'heb'; lemmaKind: 'manual-headword'; strongs: string } |
  { lang: 'grk'; lemmaKind: 'source-lemma'; strongs: null }
)
export interface Entry {
  id: string; rendering: string | null; mode: 'translation' | 'transliteration'
  status: 'candidate' | 'decided'; forms: Record<string, string>; lemmas: Lemma[]
  correspondence: { status: 'unresolved' | 'candidate' | 'decided'; rationale: string; decision: Decision | null }
  rationale: string; notes: string[]; decision: Decision | null
}
export interface Glossary { version: 2; entries: Entry[] }

const addFormats = addFormatsModule as unknown as typeof addFormatsModule.default
const ajv = new Ajv({ allErrors: true })
addFormats(ajv)
const validate = ajv.compile<Glossary>(schema)

export function validateGlossary(input: unknown): { errors: string[] } {
  if (!validate(input)) return { errors: (validate.errors ?? []).map(e => `schema ${e.instancePath}: ${e.message}`) }
  const dict = input as Glossary
  const errors: string[] = []
  const ids = new Set<string>()
  const identities = new Set<string>()
  const renderings = new Map<string, string>()
  for (const e of dict.entries) {
    if (ids.has(e.id)) errors.push(`${e.id}: duplicate id`)
    ids.add(e.id)
    if (e.rendering === null && Object.keys(e.forms).length) errors.push(`${e.id}: grammatical forms require a rendering`)
    if (e.status === 'candidate' && e.decision !== null) errors.push(`${e.id}: candidate cannot carry approval`)
    if (e.status === 'decided' && (!e.decision || !e.rendering)) errors.push(`${e.id}: decided requires rendering and human decision`)
    const c = e.correspondence
    if (c.status === 'decided' ? !c.decision : c.decision !== null) errors.push(`${e.id}: correspondence decision gate mismatch`)
    if ((e.lemmas.length === 1) !== (c.status === 'unresolved')) errors.push(`${e.id}: correspondence must be unresolved for one lemma, candidate/decided for a pair`)
    const languages = new Set<string>()
    for (const l of e.lemmas) {
      if (languages.has(l.lang)) errors.push(`${e.id}: at most one lemma per language`)
      languages.add(l.lang)
      const keys = [`${l.lang}:${l.lemma.normalize('NFC').trim().toLowerCase()}`]
      if (l.strongs) keys.push(l.strongs)
      for (const key of keys) {
        if (identities.has(key)) errors.push(`${e.id}: duplicate lemma ${key}`)
        identities.add(key)
      }
    }
    for (const word of [e.rendering, ...Object.values(e.forms)]) {
      if (word === null) continue
      if (/[\/|;\r\n]/.test(word)) errors.push(`${e.id}: one rendering/form only, not alternatives`)
      const key = word.normalize('NFC').trim().replace(/\s+/g, ' ').toLowerCase()
      const owner = renderings.get(key)
      if (owner && owner !== e.id) errors.push(`${e.id}: rendering/form collision with ${owner}: ${word}`)
      renderings.set(key, e.id)
    }
  }
  return { errors }
}
