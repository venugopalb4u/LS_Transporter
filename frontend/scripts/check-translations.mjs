// Lists every text shown to people that has no Telugu or Hindi translation, and stops the build if there is one.
// Looks for t('…'), msg('…'), <Field label="…">, and the error messages the server sends.
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const src = fileURLToPath(new URL('../src', import.meta.url))
const server = fileURLToPath(new URL('../../backend/app', import.meta.url))

const files = (dir, ext) => readdirSync(dir, { recursive: true }).filter((f) => ext.test(f) && !f.includes('translations')).map((f) => join(dir, f))
const quoted = String.raw`(?:'((?:[^'\\\n]|\\.)*)'|"((?:[^"\\\n]|\\.)*)")`
const texts = new Set()
const collect = (paths, patterns) => {
  for (const path of paths) {
    const code = readFileSync(path, 'utf8')
    for (const pattern of patterns) {
      for (const m of code.matchAll(new RegExp(pattern, 'g'))) texts.add((m[1] ?? m[2]).replace(/\\(.)/g, '$1'))
    }
  }
}

collect(files(src, /\.tsx?$/), [String.raw`\b(?:t|msg)\(\s*${quoted}`, String.raw`\blabel=${quoted}`])
collect(files(server, /\.py$/), [
  String.raw`HTTPException\(\d+,\s*${quoted}`,
  String.raw`ValueError\(${quoted}`,
  String.raw`commit\(db,\s*${quoted}`,
  String.raw`"detail":\s*${quoted}`,
])
// texts chosen inside t(…), such as t(done ? 'Saved' : 'Save')
collect(files(src, /\.tsx$/), [String.raw`\bt\([^()]*\s\?\s*'((?:[^'\\]|\\.)*)'`, String.raw`\bt\([^()]*\s\?\s*'(?:[^'\\]|\\.)*'\s*:\s*'((?:[^'\\]|\\.)*)'`])

const dictionary = readFileSync(join(src, 'i18n', 'translations.ts'), 'utf8')
const rows = new Set([...dictionary.matchAll(new RegExp(String.raw`^\s*\[${quoted},`, 'gm'))].map((m) => (m[1] ?? m[2]).replace(/\\(.)/g, '$1')))
const missing = [...texts].filter((text) => !rows.has(text)).sort()
if (missing.length) {
  console.error(`Missing Telugu and Hindi for ${missing.length} text(s):\n${missing.map((m) => `  ${m}`).join('\n')}`)
  process.exit(1)
}
console.log(`Translations complete: ${texts.size} texts.`)
