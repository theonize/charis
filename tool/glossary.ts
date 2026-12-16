import { Ajv } from 'ajv'
import addFormatsModule from 'ajv-formats'
import schema from './glossary.schema.json'

export interface Decision { by: string; date: string; rationale: string }
export interface Attestation { source: 'oshb' | 'morphgnt'; ref: string; token: string }
// Hebrew and Aramaic spellings are manual labels, not headwords authenticated by OSHB.
// MorphGNT supplies lexical spelling but no sourced Strong’s mapping.
export type Lemma = { lemma: string; translit: string; attestations: Attestation[] } & (
  { lang: 'heb' | 'arc'; lemmaKind: 'manual-headword'; strongs: string | null; prefix?: 'b' | 'c' | 'd' | 'i' | 'k' | 'l' | 'm' | 's'; suffix?: string } |
  { lang: 'grk'; lemmaKind: 'source-lemma'; strongs: null }
)
/** A possible counterpart recorded without claiming it (P2): research below a candidate, with no gate. */
export type Suggestion = { lemma: string; rationale: string; attestations: Attestation[] } & (
  { lang: 'heb' | 'arc'; strongs: string } |
  { lang: 'grk'; strongs: null }
)
/** An additional English term owned by the same entry (P1): enumerated, human-gated, never shared. */
export interface Alternate { rendering: string; status: 'candidate' | 'decided'; forms: Record<string, string>; rationale: string; decision: Decision | null }
export interface Entry {
  id: string; rendering: string | null; mode: 'translation' | 'transliteration' | 'unrendered'
  status: 'candidate' | 'decided'; forms: Record<string, string>; lemmas: Lemma[]
  correspondence: { status: 'unresolved' | 'suggested' | 'candidate' | 'decided'; rationale: string; decision: Decision | null; suggestions?: Suggestion[] }
  rationale: string; notes: string[]; decision: Decision | null
  alternates?: Alternate[]
}
/** What the OSHB morphology of an anchoring source word must show; every key given must hold. */
export interface MorphCondition { pos?: string[]; state?: string[]; stem?: string[]; conjugation?: string[]; person?: string[]; number?: string[]; article?: boolean; chainArticle?: boolean }
/** A word a supply rule may add. With no entry it is reserved: no entry may own that spelling. */
export interface SupplyWord { word: string; entry?: string; when?: MorphCondition[] }
/** The only licence for an English word with no source lexeme (P1, I9): human-gated like an alternate. */
export interface SupplyRule {
  id: string; label: string; status: 'candidate' | 'decided'; trigger: string; words: SupplyWord[]
  agreement?: 'pronoun'; check: MorphCondition[] | null; rationale: string; notes: string[]; decision: Decision | null
}
export interface Glossary { version: 2; entries: Entry[]; supply?: SupplyRule[] }

const addFormats = addFormatsModule as unknown as typeof addFormatsModule.default
const ajv = new Ajv({ allErrors: true })
addFormats(ajv)
const validate = ajv.compile<Glossary>(schema)

const termKey = (word: string) => word.normalize('NFC').trim().replace(/\s+/g, ' ').toLowerCase()

export function validateGlossary(input: unknown): { errors: string[] } {
  if (!validate(input)) return { errors: (validate.errors ?? []).map(e => `schema ${e.instancePath}: ${e.message}`) }
  const dict = input as Glossary
  const errors: string[] = []
  const ids = new Set<string>()
  const identities = new Set<string>()
  const wholeNumbers = new Set<string>(), splitNumbers = new Set<string>()
  const renderings = new Map<string, string>()
  for (const e of dict.entries) {
    if (ids.has(e.id)) errors.push(`${e.id}: duplicate id`)
    ids.add(e.id)
    if (e.rendering === null && Object.keys(e.forms).length) errors.push(`${e.id}: grammatical forms require a rendering`)
    if (e.status === 'candidate' && e.decision !== null) errors.push(`${e.id}: candidate cannot carry approval`)
    if (e.status === 'decided' && (!e.decision || (!e.rendering && e.mode !== 'unrendered'))) errors.push(`${e.id}: decided requires rendering and human decision`)
    if (e.mode === 'unrendered' && (e.rendering !== null || Object.keys(e.forms).length || e.alternates?.length)) errors.push(`${e.id}: an unrendered marker has no rendering, forms or alternates`)
    const c = e.correspondence
    if (c.status === 'decided' ? !c.decision : c.decision !== null) errors.push(`${e.id}: correspondence decision gate mismatch`)
    const suggestions = c.suggestions ?? []
    const allowed = e.lemmas.length > 1 ? ['candidate', 'decided'] : suggestions.length ? ['suggested'] : ['unresolved']
    if (!allowed.includes(c.status)) errors.push(`${e.id}: correspondence must be unresolved for one lemma, suggested when that lemma lists possible counterparts, candidate/decided for lemmas sharing the entry`)
    const languages = new Set<string>()
    for (const l of e.lemmas) {
      if (languages.has(l.lang)) errors.push(`${e.id}: at most one lemma per language`)
      languages.add(l.lang)
      // A Greek lemma is its MorphGNT spelling. A Hebrew or Aramaic lemma is its OSHB number, with the
      // homograph letter when OSHB splits the number into distinct words; its label is not an identity,
      // so words spelled alike may each have an entry.
      if (l.lang !== 'grk' && !l.strongs && !l.prefix && !l.suffix) errors.push(`${e.id}: a Hebrew or Aramaic lemma needs an OSHB number, a prefix marker or a suffix`)
      const keys = l.lang === 'grk' ? [`grk:${l.lemma.normalize('NFC').trim().toLowerCase()}`] : [l.strongs, l.prefix && `prefix:${l.prefix}`, l.suffix && `suffix:${l.suffix}`].filter((k): k is string => !!k)
      for (const key of keys) {
        if (identities.has(key)) errors.push(`${e.id}: duplicate lemma ${key}`)
        identities.add(key)
      }
      if (l.strongs) {
        // A bare number covers every homograph of it, so it cannot stand beside a lettered one.
        const base = l.strongs.replace(/[a-z]$/, ''), lettered = base !== l.strongs
        if (lettered ? wholeNumbers.has(base) : splitNumbers.has(base)) errors.push(`${e.id}: ${base} is entered both whole and by homograph letter`)
        ;(lettered ? splitNumbers : wholeNumbers).add(base)
      }
    }
    // A suggestion claims nothing: it may name a lemma another entry holds or also suggests. It may not
    // rival a lemma of its own entry, and it is listed once.
    const suggested = new Set<string>()
    for (const s of suggestions) {
      if (languages.has(s.lang)) errors.push(`${e.id}: suggestion in a language the entry already holds: ${s.lemma}`)
      const key = s.strongs ?? `${s.lang}:${s.lemma.normalize('NFC').trim().toLowerCase()}`
      if (suggested.has(key)) errors.push(`${e.id}: duplicate suggestion ${key}`)
      suggested.add(key)
    }
    const alternates = e.alternates ?? []
    if (alternates.length && e.rendering === null) errors.push(`${e.id}: alternates require a primary rendering`)
    // Within an entry each spelling belongs to one headword (the primary or one alternate), so it has one gate.
    const claimed = new Set([e.rendering, ...Object.values(e.forms)].filter(w => w !== null).map(termKey))
    for (const a of alternates) {
      if (a.status === 'candidate' && a.decision !== null) errors.push(`${e.id}: candidate alternate cannot carry approval: ${a.rendering}`)
      if (a.status === 'decided' && !a.decision) errors.push(`${e.id}: decided alternate requires a human decision: ${a.rendering}`)
      if (a.status === 'decided' && e.status !== 'decided') errors.push(`${e.id}: alternate cannot be decided before its entry: ${a.rendering}`)
      const own = new Set([a.rendering, ...Object.values(a.forms)].map(termKey))
      for (const key of own) if (claimed.has(key)) errors.push(`${e.id}: alternate ${a.rendering} repeats a term of its own entry: ${key}`)
      for (const key of own) claimed.add(key)
    }
    // English → source is a function: every term (rendering, alternate, or listed form) has one owning entry.
    for (const word of [e.rendering, ...Object.values(e.forms), ...alternates.flatMap(a => [a.rendering, ...Object.values(a.forms)])]) {
      if (word === null) continue
      if (/[\/|;\r\n]/.test(word)) errors.push(`${e.id}: one term per rendering/form/alternate, not inline alternatives`)
      const key = termKey(word)
      const owner = renderings.get(key)
      if (owner && owner !== e.id) errors.push(`${e.id}: rendering/form collision with ${owner}: ${word}`)
      renderings.set(key, e.id)
    }
  }
  // Supplied words are outside P1, so they come only from rules, and a rule's words are kept apart from
  // the source vocabulary: reserved (no entry may own the spelling) or borrowed from the entry named.
  const entries = new Map(dict.entries.map(e => [e.id, e]))
  const rules = new Set<string>()
  for (const r of dict.supply ?? []) {
    const name = `supply rule ${r.id}`
    if (rules.has(r.id)) errors.push(`${name}: duplicate id`)
    rules.add(r.id)
    if (ids.has(r.id)) errors.push(`${name}: id is also an entry id`)
    if (r.status === 'candidate' && r.decision !== null) errors.push(`${name}: candidate cannot carry approval`)
    if (r.status === 'decided' && !r.decision) errors.push(`${name}: decided requires a human decision`)
    if (!r.words.length && !r.agreement) errors.push(`${name}: licenses no word`)
    const listed = new Set<string>()
    for (const w of r.words) {
      if (/[\/|;\r\n\[\]]/.test(w.word)) errors.push(`${name}: one plain word per item: ${w.word}`)
      const key = termKey(w.word)
      if (listed.has(key)) errors.push(`${name}: word listed twice: ${w.word}`)
      listed.add(key)
      const owner = renderings.get(key)
      if (w.entry === undefined) {
        if (owner) errors.push(`${name}: reserved word ${w.word} is owned by entry ${owner}; borrow it by naming that entry, or free it`)
        continue
      }
      const lender = entries.get(w.entry)
      if (!lender) errors.push(`${name}: ${w.word} borrows from an entry that does not exist: ${w.entry}`)
      else if (owner !== w.entry) errors.push(`${name}: ${w.word} is not a term of entry ${w.entry}`)
      else if (r.status === 'decided' && lender.status !== 'decided') errors.push(`${name}: cannot be decided before the entry it borrows from: ${w.entry}`)
      else if (r.status === 'decided') {
        // A term of an alternate is gated by that alternate, not by its entry's rendering.
        const alternate = (lender.alternates ?? []).find(a => [a.rendering, ...Object.values(a.forms)].some(term => termKey(term) === key))
        if (alternate && alternate.status !== 'decided') errors.push(`${name}: cannot be decided before the alternate it borrows from: ${w.entry} ${alternate.rendering}`)
      }
    }
    // A rule that supplies pronouns by agreement borrows the subject and object term of every pronoun entry,
    // so it waits for each of them as it would for an entry it names.
    if (r.agreement === 'pronoun' && r.status === 'decided')
      for (const e of dict.entries)
        if (e.status !== 'decided' && e.lemmas.some(l => 'suffix' in l && l.suffix)) errors.push(`${name}: cannot be decided before the pronoun entry it borrows from: ${e.id}`)
  }
  return { errors }
}
