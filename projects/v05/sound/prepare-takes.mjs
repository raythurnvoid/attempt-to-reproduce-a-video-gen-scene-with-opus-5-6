// Cuts the raw takes in voice/raw/ into the files the mixer reads. Settings: voice/takes.json. Needs only FFmpeg with rubberband, no voice models.
// node prepare-takes.mjs [name...]
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync, renameSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import * as D from './dsp.mjs';
import { widen } from './melody.mjs';

const voice = join(dirname(fileURLToPath(import.meta.url)), 'voice'), { note, ...takes } = JSON.parse(readFileSync(join(voice, 'takes.json'), 'utf8')), only = process.argv.slice(2);
/** Changes the speed along a line [[second, speed], ...] and keeps the pitch: 30 ms pieces, each one put where it fits the last one best. */
function pace(x, points) {
  const size = 1440, hop = 720, reach = 480, y = new Float32Array(x.length * 2), win = (i) => 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / size); let from = 0, last = -hop, n = 0;
  for (; from + size < x.length; n += hop) {
    let best = Math.round(from), top = -Infinity;
    if (n) for (let k = Math.max(0, Math.round(from) - reach); k <= Math.min(x.length - size, Math.round(from) + reach); k += 2) { let a = 0, e = 1e-9; for (let i = 0; i < size; i += 3) { a += x[k + i] * (x[last + hop + i] ?? 0); e += x[k + i] ** 2; } a /= Math.sqrt(e); if (a > top) { top = a; best = k; } }
    for (let i = 0; i < size; i++) y[n + i] += x[best + i] * (n || i > hop ? win(i) : 1);
    last = best; from += hop * D.line(points, from / D.RATE);
  }
  return y.slice(0, n + hop);
}
const locked = JSON.parse(readFileSync(join(voice, 'takes-sha.json'), 'utf8')), sha = (file) => createHash('sha256').update(readFileSync(file)).digest('hex');
for (const [name, t] of Object.entries(takes)) {
  if (only.length && !only.includes(name)) continue;
  const final = join(voice, name + '.wav'), out = join(voice, name + '-new.wav');
  // The pitch filter of FFmpeg gives one of a few results by chance. So make it again until it is the approved take. A take without a hash is new and is kept as it comes.
  for (let turn = 1; ; turn++) {
    make(t, out);
    if (!locked[name] || sha(out) === locked[name]) break;
    if (turn === 40) throw Error(`${name}: 40 tries and none is the approved take. ${final} is not changed. See takes-sha.json.`);
  }
  renameSync(out, final);
  console.log(name, locked[name] ? 'is the approved take' : 'is new: ' + sha(final));
}
function make(t, out) {
  const  move = (t.tempo ?? 1) !== 1 || (t.pitch ?? 1) !== 1 ? `,rubberband=tempo=${t.tempo ?? 1}:pitch=${t.pitch ?? 1}:formant=${t.formant ?? 'preserved'}:pitchq=quality:window=${t.window ?? 'standard'}` : '';
  const raw = execFileSync('ffmpeg', ['-v', 'error', '-i', join(voice, 'raw', t.raw + '.wav'), '-ac', '1', '-af', `atrim=${t.from}:${t.to},asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.004${move}`, '-f', 'f32le', '-'], { maxBuffer: 2 ** 28 });
  let x = new Float32Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length));
  for (const [a, b] of t.skip ?? []) {  // leaves out raw seconds a to b, with a 6 ms cross-fade. Use it only inside a closed-lip silence.
    const i = Math.round((a - t.from) * D.RATE), j = Math.round((b - t.from) * D.RATE), n = 288, y = new Float32Array(x.length - (j - i));
    for (let k = 0; k < y.length; k++) { const p = D.clamp((k - i + n) / n); y[k] = p < 1 ? x[k] * (1 - p) + (p > 0 ? x[k - i + j] * p : 0) : x[k - i + j]; }
    x = y;
  }
  if (t.paceFirst) x = pace(x, t.paceFirst);  // like pace, but before the pitch change
  if (t.bend) {  // melody: [[second, half tones], ...]. Small steps every 5 ms, formants kept
    const steps = Array.from({ length: Math.ceil(x.length / D.RATE / 0.005) }, (_, i) => `${(i * 0.005).toFixed(3)} rubberband pitch ${(2 ** (D.line(t.bend, i * 0.005) / 12)).toFixed(5)}`).join('; ');
    const b = execFileSync('ffmpeg', ['-v', 'error', '-f', 'f32le', '-ar', '48000', '-ac', '1', '-i', '-', '-af', `asetnsamples=240,asendcmd=c='${steps}',rubberband=pitch=${2 ** (t.bend[0][1] / 12)}:formant=preserved:pitchq=consistency`, '-f', 'f32le', '-'], { input: Buffer.from(x.buffer), maxBuffer: 2 ** 28 });
    const y = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); x = y.slice(0, x.length);
  }
  if (t.level) x = x.map((v, i) => v * D.gain(D.line(t.level, i / D.RATE)));  // a hand on the fader, [[second, dB], ...]
  if (t.widen) x = widen(x.map((v) => v * Math.fround(Math.SQRT2)), t.widen);  // 1.5 = the melody moves 50 percent more. The approved take is also 3 dB louder. That is not heard, the mix sets the level later
  if (t.pace) x = pace(x, t.pace);
  D.writeWav(out, [x, x]);
}
