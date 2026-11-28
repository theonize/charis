import { expect, test } from 'vitest'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { ROOT } from './lib.js'

const run = (...args: string[]) => spawnSync(process.execPath, ['--import', 'tsx', path.join(ROOT, 'scripts/glossary.ts'), ...args], { cwd: ROOT, encoding: 'utf8', timeout: 10000 })
test('CLI generates, checks without writing, reports missing/stale/invalid data, and never changes dict', () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'charis-glossary-'))
  try {
    const output = path.join(temp, 'glossary.md')
    const dict = fs.readFileSync(path.join(ROOT, 'dict.json'), 'utf8')
    expect(run('--check', '--out', output).status).toBe(1)
    expect(fs.existsSync(output)).toBe(false)
    expect(run('--out', output).status).toBe(0)
    const rendered = fs.readFileSync(output, 'utf8')
    expect(run('--check', '--out', output).status).toBe(0)
    fs.writeFileSync(output, 'stale')
    expect(run('--check', '--out', output).status).toBe(1)
    expect(fs.readFileSync(output, 'utf8')).toBe('stale')
    expect(run('--out', output).status).toBe(0)
    expect(fs.readFileSync(output, 'utf8')).toBe(rendered)
    const invalid = path.join(temp, 'invalid.json'); fs.writeFileSync(invalid, '{')
    expect(run('--dict', invalid, '--out', output).status).toBe(1)
    expect(fs.readFileSync(output, 'utf8')).toBe(rendered)
    expect(run('--unknown').status).toBe(2)
    expect(run('--out').status).toBe(2)
    expect(run('--out', path.join(ROOT, 'dict.json')).status).toBe(1)
    expect(fs.readFileSync(path.join(ROOT, 'dict.json'), 'utf8')).toBe(dict)
  } finally { fs.rmSync(temp, { recursive: true, force: true }) }
// Multiple real CLI startups and source scans need more than a unit-test budget.
}, 30000)
