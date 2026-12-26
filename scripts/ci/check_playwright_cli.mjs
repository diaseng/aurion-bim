#!/usr/bin/env node
// Temporary CI diagnostic: 'npx playwright install --with-deps chromium'
// fails in under a second with no readable log access. This postinstall
// probe only reports (as a check annotation) whether the local
// Playwright CLI exists and runs; it always exits 0 and changes
// nothing, so it cannot mask the real install step that follows.
import { spawnSync } from 'node:child_process'
import { existsSync, readdirSync } from 'node:fs'
import path from 'node:path'

if (process.env.GITHUB_ACTIONS !== 'true') {
  process.exit(0)
}

const lines = [`node ${process.version} ${process.platform}/${process.arch}`]
const binDir = path.join(process.cwd(), 'node_modules', '.bin')
try {
  lines.push(
    `.bin: ${readdirSync(binDir).filter((n) => n.includes('playwright') || n === 'tsc').join(', ') || '(none)'}`,
  )
} catch (err) {
  lines.push(`.bin unreadable: ${err.message}`)
}
for (const rel of [
  'node_modules/@playwright/test/package.json',
  'node_modules/playwright/package.json',
  'node_modules/playwright-core/package.json',
  'frontend/node_modules/@playwright/test/package.json',
  'frontend/node_modules/playwright/package.json',
]) {
  lines.push(`${rel}: ${existsSync(path.join(process.cwd(), rel)) ? 'present' : 'absent'}`)
}
for (const cmd of [
  ['npx', ['playwright', '--version']],
  ['npx', ['playwright', 'install', '--dry-run', 'chromium']],
]) {
  const res = spawnSync(cmd[0], cmd[1], { encoding: 'utf8', timeout: 60_000 })
  const out = `${res.stdout ?? ''}${res.stderr ?? ''}`.trim().slice(-1500)
  lines.push(`$ ${cmd[0]} ${cmd[1].join(' ')} -> exit ${res.status}\n${out}`)
}
const escaped = lines
  .join('\n')
  .replace(/%/g, '%25')
  .replace(/\r/g, '%0D')
  .replace(/\n/g, '%0A')
console.log(`::notice title=playwright cli probe::${escaped}`)
process.exit(0)
