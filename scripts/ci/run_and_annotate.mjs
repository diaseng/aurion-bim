#!/usr/bin/env node
// CI observability wrapper: runs the given command unchanged, streams
// its output, preserves its exit code, and on failure also emits the
// tail of the output as a GitHub Actions annotation so the failure is
// readable from check annotations without log access. It never masks
// a failure: the wrapper exits with the child's exact exit code.
import { spawn } from 'node:child_process'

const args = process.argv.slice(2)
const sep = args.indexOf('--')
const cmd = sep >= 0 ? args.slice(sep + 1) : args
if (cmd.length === 0) {
  console.error('usage: run_and_annotate.mjs -- <command> [args...]')
  process.exit(2)
}

let tail = ''
const keep = (chunk) => {
  tail = (tail + chunk.toString()).slice(-8000)
}

const child = spawn(cmd[0], cmd.slice(1), {
  stdio: ['inherit', 'pipe', 'pipe'],
  shell: process.platform === 'win32',
})
child.stdout.on('data', (chunk) => {
  keep(chunk)
  process.stdout.write(chunk)
})
child.stderr.on('data', (chunk) => {
  keep(chunk)
  process.stderr.write(chunk)
})

child.on('error', (err) => {
  console.error(err)
  process.exit(1)
})

child.on('close', (code, signal) => {
  const exitCode = code ?? 1
  if (exitCode !== 0 && process.env.GITHUB_ACTIONS === 'true') {
    const escaped = tail
      .replace(/%/g, '%25')
      .replace(/\r/g, '%0D')
      .replace(/\n/g, '%0A')
    console.log(
      `::error title=${cmd.join(' ')} failed (exit ${exitCode}${signal ? `, signal ${signal}` : ''})::${escaped}`,
    )
  }
  process.exit(exitCode)
})
