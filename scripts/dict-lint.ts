// Preserve the historical positional dictionary path; share the full validation gate.
const args = process.argv.slice(2)
process.argv.splice(2, process.argv.length - 2, '--lint', ...(args.length === 1 && !args[0]!.startsWith('--') ? ['--dict', args[0]!] : args))
import('./glossary.js')
