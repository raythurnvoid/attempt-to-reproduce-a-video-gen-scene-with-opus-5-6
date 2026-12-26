// node blind.mjs: makes review/boy-2 from finished pictures. A random draw decides which version is A. The key goes to boy/key.json, not into the review folder
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { createHash, randomBytes, randomInt } from 'node:crypto'
const W = process.argv[2], out = `${W}/review/boy-2`, B = `${W}/boy`
if (existsSync(out) || existsSync(`${B}/key.json`)) throw new Error('made before')
const old = { close: 'oldc', wide: 'oldw', colour: 'o53', plain: 'o53k' }, fresh = { close: 'a2c', wide: 'a2w', colour: 'n53', plain: 'n53k' }
const flip = randomInt(2) === 1, A = flip ? fresh : old, Z = flip ? old : fresh
const key = JSON.stringify({ A: flip ? 'new2 (a2)' : 'old (h37)', B: flip ? 'old (h37)' : 'new2 (a2)', salt: randomBytes(16).toString('hex') })
writeFileSync(`${B}/key.json`, key)
const ff = (...a) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...a])
const one = (src, vf, dst) => ff('-i', src, '-map_metadata', '-1', '-vf', vf, '-frames:v', '1', `${out}/${dst}`)
for (const d of ['film-size', 'close', 'head-alone', 'frames']) mkdirSync(`${out}/${d}`, { recursive: true })
for (const [n, v] of [['A', A], ['B', Z]]) {
  one(`${B}/scene/${v.close}/053.png`, 'null', `film-size/F053-${n}.png`)
  one(`${B}/scene/${v.close}/053.png`, 'crop=430:430:103:163,scale=1290:-1:flags=lanczos', `close/F053-${n}.png`)
  for (const f of [264, 276]) {
    one(`${B}/scene/${v.wide}/${f}.png`, 'scale=310:-1:flags=area', `film-size/F${f}-${n}.png`)
    one(`${B}/scene/${v.wide}/${f}.png`, 'crop=400:400:100:120,scale=1200:-1:flags=lanczos', `close/F${f}-${n}.png`)
  }
  for (const kind of ['plain', 'colour']) for (const [f, t] of [['053', 'F053'], ['264', 'F264'], ['276', 'F276'], ['276_38_4', 'F276-side']]) one(`${B}/out/${v[kind]}/${f}.png`, 'null', `head-alone/${t}-${kind}-${n}.png`)
}
one(`${W}/ref/053.png`, 'crop=640:640:980:180', 'film-size/F053-upload.png')
one(`${W}/ref/053.png`, 'crop=430:430:1083:343,scale=1290:-1:flags=lanczos', 'close/F053-upload.png')
for (const f of [264, 276]) {
  one(`${W}/ref/${f}.png`, 'crop=310:310:415:240', `film-size/F${f}-upload.png`)
  one(`${W}/ref/${f}.png`, 'crop=200:200:465:300,scale=1200:-1:flags=lanczos', `close/F${f}-upload.png`)
}
for (let f = 251; f <= 276; f++) ff('-i', `${B}/scene/${A.wide}/${f}.png`, '-i', `${W}/ref/${f}.png`, '-i', `${B}/scene/${Z.wide}/${f}.png`, '-map_metadata', '-1', '-filter_complex',
  '[0]crop=500:500:50:30[a];[1]crop=250:250:440:255,scale=500:-1:flags=lanczos[u];[2]crop=500:500:50:30[b];[a][u][b]hstack=3', '-frames:v', '1', `${out}/frames/${f}.png`)
const film = (rate, loops, dst) => ff('-stream_loop', `${loops - 1}`, '-framerate', rate, '-start_number', '251', '-i', `${out}/frames/%03d.png`, '-map_metadata', '-1', '-c:v', 'libx264', '-crf', '10', '-preset', 'slow', '-pix_fmt', 'yuv420p', `${out}/${dst}`)
film('25', 4, 'normal.mp4'); film('25/2', 2, 'half.mp4')
writeFileSync(`${out}/key.sha256`, createHash('sha256').update(key).digest('hex') + '\n')
