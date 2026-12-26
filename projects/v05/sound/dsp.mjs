// Sound tools for the v05 soundtrack. Plain Node, no packages. 48 kHz, one picture frame is 1,920 samples.
import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';

export const RATE = 48000, FRAME = 1920, LENGTH = 302 * FRAME;
export const at = (frame) => Math.round(frame * FRAME);
export const len = (seconds) => Math.max(1, Math.round(seconds * RATE));
export const gain = (dB) => 10 ** (dB / 20);
export const hz = (midi) => 440 * 2 ** ((midi - 69) / 12);
export const stereo = (n = LENGTH) => [new Float32Array(n), new Float32Array(n)];
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const smooth = (v) => { const t = clamp(v); return t * t * (3 - 2 * t); };
export const mix = (a, b, p) => a + (b - a) * p;
/** Value of a line through [x, y] points. */
export const line = (points, x) => { let k = 0; while (k < points.length - 2 && x > points[k + 1][0]) k++; const [a, b] = [points[k], points[k + 1]]; return mix(a[1], b[1], clamp((x - a[0]) / (b[0] - a[0]))); };

/** Repeatable random numbers: r() is -1..1, r.u() is 0..1, r.in(a, b), r.g() is bell shaped. */
export function random(seed) {
  let a = (seed * 2654435761) >>> 0;
  const r = () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 2147483648 - 1; };
  r.u = () => (r() + 1) / 2;
  r.in = (p, q) => p + (q - p) * r.u();
  r.g = () => (r() + r() + r()) / 1.0;
  return r;
}
export const make = (seconds, f) => { const n = len(seconds), y = new Float32Array(n); for (let i = 0; i < n; i++) y[i] = f(i / RATE, i / n, i); return y; };
export const noise = (seconds, seed) => { const r = random(seed); return make(seconds, () => r()); };
export const shape = (x, f) => { const y = new Float32Array(x.length); for (let i = 0; i < x.length; i++) y[i] = x[i] * f(i / RATE, i / x.length); return y; };
export const scale = (x, g) => x.map((v) => v * g);
export const peak = (x) => x.reduce((a, v) => Math.max(a, Math.abs(v)), 0);
export const power = (x) => Math.sqrt(x.reduce((s, v) => s + v * v, 0) / Math.max(1, x.length));
/** Loudness of the loud part: mean of the pieces that are within 12 dB of the top. */
export function loud(x, size = 1200) { const e = []; for (let i = 0; i < x.length; i += size) e.push(power(x.subarray(i, i + size)) ** 2); const top = Math.max(...e), keep = e.filter((v) => v > top / 16); return Math.sqrt(keep.reduce((a, v) => a + v, 0) / keep.length); }
export function add(y, x, start = 0, g = 1) { for (let i = Math.max(0, -start); i < x.length && start + i < y.length; i++) y[start + i] += x[i] * g; return y; }
/** Holds the peaks of one sound under a level in dB. Like the limiter of the mix: it looks 3 ms ahead and comes back slowly. */
export function limit(x, dB) { const size = 48, top = gain(dB), n = Math.ceil(x.length / size), want = Array.from({ length: n }, (_, b) => Math.min(1, top / Math.max(1e-6, peak(x.subarray(b * size, (b + 1) * size))))), g = [1]; for (let b = 0; b < n; b++) { const need = Math.min(...want.slice(Math.max(0, b - 1), b + 4)), was = g[b]; g.push(need < was ? need : was + (need - was) * 0.018); } return x.map((v, i) => { const b = Math.floor(i / size); return v * mix(g[b], g[b + 1], (i % size) / size); }); }
/** Put sounds [sound, seconds, gain] into one new sound. */
export function join(...parts) { const y = new Float32Array(Math.max(...parts.map(([x, t = 0]) => len(t) + x.length))); for (const [x, t = 0, g = 1] of parts) add(y, x, t ? len(t) : 0, g); return y; }
export const fades = (x, up = 0.001, down = 0.004) => shape(x, (t) => Math.min(1, t / up, (x.length / RATE - t) / down));

/** Second-order filter: low, high, band, bell, lowShelf, highShelf. freq is a number or a function of seconds. */
export function filter(x, type, freq, q = 0.707, dB = 0) {
  const y = new Float32Array(x.length), moving = typeof freq === 'function', A = 10 ** (dB / 40);
  let z1 = 0, z2 = 0, b0 = 0, b1 = 0, b2 = 0, a1 = 0, a2 = 0;
  for (let i = 0; i < x.length; i++) {
    if (i === 0 || (moving && i % 24 === 0)) {
      const w = (2 * Math.PI * clamp(moving ? freq(i / RATE) : freq, 10, RATE * 0.47)) / RATE, s = Math.sin(w) / (2 * q), c = Math.cos(w), r = 2 * Math.sqrt(A) * s;
      const [n0, n1, n2, d0, d1, d2] = {
        low: [(1 - c) / 2, 1 - c, (1 - c) / 2, 1 + s, -2 * c, 1 - s],
        high: [(1 + c) / 2, -1 - c, (1 + c) / 2, 1 + s, -2 * c, 1 - s],
        band: [s, 0, -s, 1 + s, -2 * c, 1 - s],
        bell: [1 + s * A, -2 * c, 1 - s * A, 1 + s / A, -2 * c, 1 - s / A],
        lowShelf: [A * (A + 1 - (A - 1) * c + r), 2 * A * (A - 1 - (A + 1) * c), A * (A + 1 - (A - 1) * c - r), A + 1 + (A - 1) * c + r, -2 * (A - 1 + (A + 1) * c), A + 1 + (A - 1) * c - r],
        highShelf: [A * (A + 1 + (A - 1) * c + r), -2 * A * (A - 1 + (A + 1) * c), A * (A + 1 + (A - 1) * c - r), A + 1 - (A - 1) * c + r, 2 * (A - 1 - (A + 1) * c), A + 1 - (A - 1) * c - r],
      }[type];
      b0 = n0 / d0; b1 = n1 / d0; b2 = n2 / d0; a1 = d1 / d0; a2 = d2 / d0;
    }
    const v = b0 * x[i] + z1;
    z1 = b1 * x[i] - a1 * v + z2; z2 = b2 * x[i] - a2 * v; y[i] = v;
  }
  return y;
}
/** Several filters in a row: chain(x, ['high', 80], ['bell', 3000, 1, 4]). */
export const chain = (x, ...list) => list.reduce((y, f) => filter(y, ...f), x);

/** The push between two things that hit each other: soft and long, or hard and short. Rough adds grit. */
export function push(contact, rough = 0.2, seed = 1) { const r = random(seed), n = Math.max(3, len(contact)); return Float32Array.from({ length: n }, (_, i) => { const s = Math.sin((Math.PI * (i + 0.5)) / n); return (s * s * (1 + rough * r() * 2)) / Math.sqrt(n); }); }
/** A solid body that rings when it is pushed: modes are [Hz, level, seconds to fall by 60 dB]. */
export function ring(force, modes, seconds) {
  const n = len(seconds), y = new Float32Array(n);
  for (const [f, level, fall] of modes) {
    if (f > RATE * 0.45) continue;
    const w = (2 * Math.PI * f) / RATE, r = 0.001 ** (1 / (fall * RATE)), a = 2 * r * Math.cos(w), b = r * r, g = level * Math.sin(w);
    let y1 = 0, y2 = 0;
    for (let i = 0; i < n; i++) { const v = (i < force.length ? force[i] * g : 0) + a * y1 - b * y2; y2 = y1; y1 = v; y[i] += v; }
  }
  return fades(y, 1 / RATE, Math.min(0.02, seconds / 4));
}
/** A family of modes for a panel or a shell, a little uneven like real things. */
export function modes(seed, count, low, high, { tilt = -0.5, fall = 0.1, damp = 0.8, spread = 0.12 } = {}) {
  const r = random(seed);
  return Array.from({ length: count }, (_, i) => { const f = low * (high / low) ** (i / Math.max(1, count - 1)) * (1 + spread * r()); return [f, (f / low) ** tilt * r.in(0.45, 1) * (r() > 0 ? 1 : -1), Math.max(0.008, fall * (f / low) ** -damp * r.in(0.7, 1.3))]; });
}
/** Very many tiny clicks, as in tinsel or cloth. density(p) is grains per second, size is seconds. */
export function grains(seconds, seed, { density, low, high, size = 0.002, q = 3, level = () => 1 }) {
  const r = random(seed), y = new Float32Array(len(seconds) + len(0.03));
  let t = 0;
  while (t < seconds) {
    const p = t / seconds, d = Math.max(1, typeof density === 'function' ? density(p) : density);
    t += -Math.log(1 - r.u() * 0.9999) / d;
    if (t >= seconds) break;
    const f = low * (high / low) ** r.u(), w = (2 * Math.PI * f) / RATE, s = size * r.in(0.5, 1.8), n = len(s * 5), g = level(t / seconds) * Math.exp(0.9 * r.g()) * 0.2, start = len(t), k = (r.u() * 6.28), bend = 1 + 0.1 * r();
    const wide = 1 / q;
    let z = 0;
    for (let i = 0; i < n && start + i < y.length; i++) { z += (r() - z) * 0.7; const e = Math.exp(-i / (s * RATE)) * Math.min(1, i / 6); y[start + i] += g * e * (Math.sin(k + w * bend * i) * (1 - wide) + z * wide); }
  }
  return y;
}

// ---------- the living room ----------
/** One room for all near sounds: sound straight to the ear, first reflections from six surfaces, then a short soft tail. */
export class Room {
  constructor({ size = [6.4, 5.4, 2.7], ear = [3.1, 1.1, 1.35], tail = 0.45, bright = 5200, wet = 1, width = 0.75, seed = 7 } = {}) {
    Object.assign(this, { size, ear, tail, bright, wet, width, seed });
    this.out = stereo(); this.send = stereo(LENGTH);
  }
  /** pan -1 left, 1 right. far in metres. near lowers the room for a close microphone. */
  put(sound, frame, level = 1, { pan = 0, far = 2.6, near = 1, height = 0.6 } = {}) {
    this.used = true;
    const start = at(frame), angle = pan * 0.62, [X, Y, Z] = this.size, e = this.ear;
    const src = [clamp(e[0] + Math.sin(angle) * far, 0.2, X - 0.2), clamp(e[1] + Math.cos(angle) * far, 0.2, Y - 0.2), height];
    const place = (x, delay, g, p) => { const a = ((clamp(p, -1, 1) + 1) * Math.PI) / 4; add(this.out[0], x, start + delay, g * Math.cos(a) * Math.SQRT2); add(this.out[1], x, start + delay, g * Math.sin(a) * Math.SQRT2); };
    place(sound, 0, level, pan);
    const by = [null, filter(sound, 'low', 7500, 0.6), filter(sound, 'low', 4200, 0.6)], own = Math.hypot(...src.map((v, i) => v - e[i]));
    for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) for (let k = -1; k <= 1; k++) {
      const order = Math.abs(i) + Math.abs(j) + Math.abs(k);
      if (!order || order > 2) continue;
      const im = [i % 2 ? (i + (i > 0 ? 1 : 1)) * X - src[0] : i * X + src[0], j % 2 ? (j + 1) * Y - src[1] : j * Y + src[1], k ? (k > 0 ? 2 * Z - src[2] : -src[2]) : src[2]];
      const d = im.map((v, q) => v - e[q]), dist = Math.hypot(...d), rug = k < 0 ? 0.45 : 1;
      place(by[order], Math.round(((dist - own) / 343) * RATE), level * near * this.wet * (own / dist) * [0, 0.62, 0.36][order] * rug, clamp((d[0] / dist) * 1.1) * this.width * Math.sign(d[0] || 1) || 0);
    }
    const g = level * near * this.wet, a = ((pan * 0.5 + 1) * Math.PI) / 4;
    add(this.send[0], sound, start, g * Math.cos(a)); add(this.send[1], sound, start, g * Math.sin(a));
  }
  /** Put a stereo or mono bed in without any room. */
  dry(channels, frame = 0, level = 1) { channels.forEach((x, c) => add(this.out[c], x, at(frame), level)); }
  finish(level = 0.32) { if (!this.used) return this.out; const t = tail(this.send, { seconds: this.tail, bright: this.bright, seed: this.seed }); for (const c of [0, 1]) add(this.out[c], t[c], 0, level * this.wet); return this.out; }
}
/** Late part of a room: eight delay lines that feed each other, high tones die first. */
export function tail([left, right], { seconds = 0.45, bright = 5200, seed = 7, delay = 0.011, spread = 1, low = 110 } = {}) {
  const n = left.length, y = stereo(n), r = random(seed), sizes = [1087, 1283, 1481, 1693, 1907, 2131, 2371, 2617].map((v) => Math.round(v * spread * (1 + 0.02 * r())));
  const lines = sizes.map((s) => new Float32Array(s)), pos = sizes.map(() => 0), lp = new Float64Array(8), loss = sizes.map((s) => 0.001 ** (s / RATE / seconds)), k = 1 - Math.exp((-2 * Math.PI * bright) / RATE), pre = Math.round(delay * RATE), v = new Float64Array(8);
  // Four small all-pass steps smear each sound before it enters the lines.
  const ap = [[113, 337, 241, 433], [131, 311, 263, 409]].map((c) => c.map((s) => ({ b: new Float32Array(s), i: 0 })));
  const smear = (x, c) => { for (const a of ap[c]) { const d = a.b[a.i], w = x - 0.62 * d; x = d + 0.62 * w; a.b[a.i] = w; a.i = (a.i + 1) % a.b.length; } return x; };
  for (let i = 0; i < n; i++) {
    const L = smear(i >= pre ? left[i - pre] : 0, 0), R = smear(i >= pre ? right[i - pre] : 0, 1);
    let sum = 0;
    for (let q = 0; q < 8; q++) { const o = lines[q][pos[q]]; lp[q] += (o - lp[q]) * k; v[q] = lp[q] * loss[q]; sum += v[q]; }
    sum /= 4;
    for (let q = 0; q < 8; q++) { lines[q][pos[q]] = v[q] - sum + (q % 2 ? R : L) * 0.5; if (++pos[q] === sizes[q]) pos[q] = 0; }
    y[0][i] = v[0] - v[2] + v[4] - v[6] + 0.4 * (v[1] - v[5]); y[1][i] = v[1] - v[3] + v[5] - v[7] + 0.4 * (v[2] - v[4]);
  }
  return y.map((c) => filter(c, 'high', low, 0.6));
}

// ---------- files ----------
export function readWav(file, rate = RATE) {
  const b = execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-ac', '1', '-ar', String(rate), '-f', 'f32le', '-'], { maxBuffer: 2 ** 28 });
  return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
}
export function writeWav(file, channels, rate = RATE) {
  const c = channels.length, n = channels[0].length, b = Buffer.alloc(44 + n * c * 4);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * c * 4, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(3, 20); b.writeUInt16LE(c, 22);
  b.writeUInt32LE(rate, 24); b.writeUInt32LE(rate * c * 4, 28); b.writeUInt16LE(c * 4, 32); b.writeUInt16LE(32, 34); b.write('data', 36); b.writeUInt32LE(n * c * 4, 40);
  for (let i = 0; i < n; i++) for (let k = 0; k < c; k++) b.writeFloatLE(channels[k][i], 44 + (i * c + k) * 4);
  writeFileSync(file, b);
}
