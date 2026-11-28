import { defineConfig } from 'vitest/config'

// Source research and glossary tooling; there is no translation viewer.
export default defineConfig({
  test: {
    include: ['tool/**/*.test.ts', 'scripts/**/*.test.ts'],
  },
})
