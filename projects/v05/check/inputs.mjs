// Keeps old material out of the clean film. Allowed files are listed by name and hash. Everything else is refused.
// node inputs.mjs index <old folders...> --to <index.json>     fingerprints of all old work: files, lines of code, small gray pictures
// node inputs.mjs approve <root> <index.json> <allowed.json>   checks every file of the clean build and writes the list. Refuses old files, old code, pictures, sound, scenes and fonts
// node inputs.mjs check <root> <allowed.json>                  the root has exactly the listed files with the same content
// node inputs.mjs pictures <folder> <index.json>               no picture is an old render or a frame of the upload, also when renamed, resized or saved again
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { closeSync, openSync, readdirSync, readFileSync, readSync, statSync, writeFileSync } from 'node:fs'
import { extname, join, relative } from 'node:path'
const [cmd, ...args] = process.argv.slice(2)
const sha = b => createHash('sha256').update(b).digest('hex')
const walk = (d, skip = /^(node_modules|\.git|__pycache__|clean-rebuild-.*|v05)$/) => readdirSync(d, { withFileTypes: true }).flatMap(e => e.isSymbolicLink() ? [] : e.isDirectory() ? skip?.test(e.name) ? [] : walk(join(d, e.name), skip) : [join(d, e.name)])
const print = p => { const s = statSync(p).size, n = Math.min(s, 65536), b = Buffer.alloc(n * 2), f = openSync(p, 'r'); readSync(f, b, 0, n, 0); readSync(f, b, n, n, s - n); closeSync(f); return s + ':' + sha(b).slice(0, 24) } // size, begin and end of a file
const lines = t => [...new Set(t.split(/\r?\n/).map(l => l.replace(/\s+/g, '')).filter(l => l.length >= 30 && !/^(import|from|#|""")/.test(l)))].map(l => sha(l).slice(0, 12))
const W = 64, H = 36, gray = p => { const b = execFileSync('ffmpeg', ['-v', 'error', '-i', p, '-vf', `scale=${W}:${H}:flags=area,format=gray`, '-frames:v', '1', '-f', 'rawvideo', '-'], { maxBuffer: 1e8, stdio: ['ignore', 'pipe', 'ignore'] }); if (b.length !== W * H) throw Error(`no picture: ${p}`); return b }
const kind = p => { const b = Buffer.alloc(16), f = openSync(p, 'r'); readSync(f, b, 0, 16, 0); closeSync(f); const h = b.toString('hex'), a = b.toString('latin1') // what the file really is, whatever its name says
  return h.startsWith('89504e47') || h.startsWith('ffd8ff') || h.startsWith('762f3101') || a.startsWith('GIF8') || a.startsWith('BM') || /^(II\*\0|MM\0\*)/.test(a) ? 'picture' : a.startsWith('RIFF') ? a.slice(8, 12) === 'WEBP' ? 'picture' : 'sound or video' : /^(ID3|OggS|fLaC)/.test(a) || a.slice(4, 8) === 'ftyp' || h.startsWith('1a45dfa3') ? 'sound or video' : a.startsWith('BLENDER') || h.startsWith('28b52ffd') ? 'scene' : /^(OTTO|wOF|\0\x01\0\0)/.test(a) ? 'font' : a.startsWith('PK') ? 'zip' : 'text' }
const fail = (n, why) => { console.log(`REFUSED ${n}: ${why}`); process.exitCode = 1 }

if (cmd === 'index') {
  const to = args[args.indexOf('--to') + 1], roots = args.filter(a => a !== '--to' && a !== to), files = {}, code = {}, pics = {}, broken = []; let n = 0
  for (const p of roots.flatMap(r => walk(r))) {
    const x = extname(p).toLowerCase()
    if (/^\.(py|mjs|npz|npy|f32|tsv|json|csv|blend|wav|ttf|otf|exr|jpg)$/.test(x)) { files[print(p)] ??= p; n++ }
    if (x === '.py') { const t = readFileSync(p, 'utf8'); for (const l of lines(t)) code[l] = 1 }
    if (x === '.png' && /[\\/](full[^\\/]*|ref|draft|cut\d)[\\/]\d{3}\.png$/.test(p)) { files[print(p)] ??= p; n++; if (kind(p) === 'picture') pics[p] = gray(p).toString('base64'); else broken.push(p) }
  }
  writeFileSync(to, JSON.stringify({ made: new Date().toISOString(), roots, files, code: Object.keys(code), pics, broken })); console.log(`index of ${n} old files: ${Object.keys(files).length} different, ${Object.keys(code).length} lines of code, ${Object.keys(pics).length} pictures, ${broken.length} picture files that cannot be read`); for (const p of broken) console.log('  cannot be read: ' + p)
}
if (cmd === 'approve') {
  const [root, index, to] = args, old = JSON.parse(readFileSync(index)), code = new Set(old.code), out = {}
  const known = { 'lib/look.py': 'own shared tools for materials, fibres and render setup, written before the tracing began', 'v05/film/measure.json': '17 cameras with 6 numbers each and 36 single room values' } // the two stated exceptions
  for (const p of walk(root, /^__pycache__$/)) {
    const n = relative(root, p).replaceAll('\\', '/'), k = kind(p)
    if (!/^(lib\/look\.py|v05\/(film\/[\w]+\.(py|json)|tests\/[\w]+\.py|cloth\/[\w]+-[0-9a-f]{12}\.npz))$/.test(n)) { if (/^(code\.sha|command\.txt|v05\/(tests\/off|check)\/.*)$/.test(n)) continue; fail(n, 'this place or kind of file is not part of the build'); continue }
    if (k !== (n.endsWith('.npz') ? 'zip' : 'text')) { fail(n, `it is a ${k}, whatever its name says`); continue }
    const was = old.files[print(p)]; if (was && !known[n]) { fail(n, `the same content as the old file ${was}`); continue }
    const l = n.endsWith('.py') ? lines(readFileSync(p, 'utf8')) : [], same = l.filter(x => code.has(x)).length, share = l.length ? same / l.length : 0
    if (share > .20 && !known[n]) { fail(n, `${Math.round(share * 100)}% of its lines (${same} of ${l.length}) are in the old code`); continue }
    out[n] = { sha256: sha(readFileSync(p)), ...(l.length ? { lines: l.length, alsoInOldCode: same } : {}), ...(known[n] ? { exception: known[n] } : {}) }
  }
  if (!process.exitCode) { writeFileSync(to, JSON.stringify(out, null, 1)); console.log(`APPROVED ${Object.keys(out).length} files -> ${to}`) }
}
if (cmd === 'check') {
  const [root, list] = args, ok = JSON.parse(readFileSync(list)), here = new Set()
  for (const p of walk(root, null)) { const n = relative(root, p).replaceAll('\\', '/'); here.add(n); if (!ok[n]) fail(n, 'not in the list'); else if (sha(readFileSync(p)) !== ok[n].sha256) fail(n, 'its content is not the approved one') }
  for (const n of Object.keys(ok)) if (!here.has(n)) fail(n, 'missing')
  if (!process.exitCode) console.log(`PASS ${here.size} files, all approved`)
}
if (cmd === 'pictures') {
  const [dir, index] = args, old = JSON.parse(readFileSync(index)), sig = Object.entries(old.pics).map(([p, b]) => [p, Buffer.from(b, 'base64')]); let n = 0, low = 99, where = ''
  for (const p of walk(dir, null)) {
    if (kind(p) !== 'picture') continue
    n++; const a = gray(p); let best = 99, at = ''
    for (const [q, b] of sig) { let s = 0; for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]); s /= a.length; if (s < best) { best = s; at = q } }
    if (best < 1.5) fail(p, `it is the old picture ${at} (mean difference ${best.toFixed(2)} of 255)`); if (best < low) { low = best; where = `${p} and ${at}` }
  }
  if (!process.exitCode) console.log(`PASS ${n} pictures. The closest pair differs by ${low.toFixed(2)} of 255: ${where}`)
}
