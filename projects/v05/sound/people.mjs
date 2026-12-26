// Voices: the polish of the spoken takes, and the penguin, who has no words and is made here from a small beak and a throat.
import { execFileSync } from 'node:child_process';
import * as D from './dsp.mjs';

/** Load a take. speed changes pitch and size of the voice together, as a tape does. */
export function take(file, { from = 0, to, speed = 1, up = 0.004, down = 0.02 } = {}) {
  const b = execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-ac', '1', '-af', `aresample=48000,asetrate=${Math.round(48000 * speed)},aresample=48000`, '-f', 'f32le', '-'], { maxBuffer: 2 ** 28 });
  const x = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
  return D.fades(x.slice(Math.round(from * D.RATE), to ? Math.round(to * D.RATE) : undefined), up, down);
}
/** Gentle evener: quiet parts come up a little, loud parts stay. amount 0..1. Slow enough to keep the accents. */
export function even(x, amount = 0.35, most = 6) {
  const hop = 240, size = 1440, all = D.loud(x), g = [];
  for (let s = 0; s <= x.length + hop; s += hop) { const p = D.power(x.subarray(Math.max(0, s - size / 2), Math.min(x.length, s + size / 2))); g.push(p < all * 0.03 ? 1 : D.clamp((all / p) ** amount, D.gain(-4), D.gain(most))); }
  for (let k = 0; k < 2; k++) for (let i = 1; i < g.length - 1; i++) g[i] = (g[i - 1] + 2 * g[i] + g[i + 1]) / 4;
  return x.map((v, i) => { const k = Math.floor(i / hop); return v * D.mix(g[k], g[k + 1], (i % hop) / hop); });
}
/** Takes the sting out of s sounds only when they are sharp. */
export function deEss(x, limit = 0.5) {
  const high = D.filter(D.filter(x, 'high', 5200, 0.7), 'high', 5200, 0.7), all = D.loud(x); let e = 0;
  return x.map((v, i) => { e = Math.max(Math.abs(high[i]), e * 0.9985); const over = e / (all * limit); return over > 1 ? v - high[i] * (1 - over ** -0.6) : v; });
}
/** Close microphone sound: warm, present, a little air. eq is a list of filters from cues.json. */
export const polish = (x, { eq = [], hold = 0.3 } = {}) => { const y = deEss(even(D.chain(x, ['high', 75, 0.7], ...eq), hold)), p = D.loud(y); return y.map((v) => (Math.tanh((v / p) * 0.36) / 0.36) * p); };

/** One call of the bird. A penguin has two voice organs, so two throats sing a little apart and beat. The beak opens and shuts: the bright spots move. */
function call(seconds, [a, b, c], seed, { breath = 0.10, wobble = 0.03, apart = 1.055, size = 1, rough = 0.25 } = {}) {
  const r = D.random(seed), n = D.len(seconds), f = (p) => (p < 0.3 ? D.mix(a, b, D.smooth(p / 0.3)) : D.mix(b, c, ((p - 0.3) / 0.7) ** 1.2)), w = r.in(24, 32);
  const throat = (k, g) => {  // air pulses with a sharp end, as from a real voice organ; every second pulse is weaker = rough
    const x = new Float32Array(n); let phase = r.u(), odd = 0, j = 0, last = 0;
    for (let i = 0; i < n; i++) { const t = i / D.RATE; if (i % 120 === 0) j = 0.6 * j + 0.012 * r(); phase += (f(i / n) * k * (1 + wobble * Math.sin(2 * Math.PI * w * t) + j)) / D.RATE; if (phase >= 1) { phase -= 1; odd ^= 1; } const flow = phase < 0.5 ? 0.5 - 0.5 * Math.cos((Math.PI * phase) / 0.5) : phase < 0.66 ? Math.cos((Math.PI * (phase - 0.5)) / 0.32) : 0, v = flow * (odd ? 1 - rough : 1); x[i] = (v - last) * 14 * g + breath * r() * (0.25 + flow) * g; last = v; }
    return x;
  };
  const x = D.add(throat(1, 1), throat(apart, 0.6)), open = (t) => Math.sin(Math.PI * D.clamp(t / seconds) ** 0.8), env = (t) => D.smooth(t / 0.006) * D.smooth((seconds - t) / (seconds * 0.5));
  const parts = [[(o) => 480 + 420 * o, 3, 1.0], [(o) => 1150 + 750 * o, 6, 0.85], [(o) => 2500 + 350 * o, 7, 0.42], [() => 3900, 7, 0.16]].map(([m, q, g]) => D.scale(D.filter(x, 'band', (t) => m(open(t)) * size, q), g));
  return D.make(seconds, (t, _, i) => parts.reduce((s, q) => s + q[i], 0) * env(t));
}
const beak = (seed, f = 1500) => D.ring(D.push(0.0007, 0.4, seed), [[f, 1, 0.014], [f * 1.7, 0.7, 0.010], [f * 2.9, 0.4, 0.007], [f * 0.55, 0.5, 0.02]], 0.03);
/** Calls in a row: [seconds, length, start Hz, top Hz, end Hz, level]. Every call begins with a small beak tap. */
export function bird(calls, seed, options = {}) {
  const y = new Float32Array(D.len(Math.max(...calls.map(([t, d]) => t + d)) + 0.05));
  calls.forEach(([t, d, a, b, c, g], i) => { const v = call(d, [a, b, c], seed + 7 * i, options), k = beak(seed + 7 * i + 3, 1350 + 220 * (i % 3)); D.add(y, v, D.len(t), g / D.peak(v)); D.add(y, k, Math.max(0, D.len(t) - 100), (0.4 * g) / D.peak(k)); });
  return y;
}
