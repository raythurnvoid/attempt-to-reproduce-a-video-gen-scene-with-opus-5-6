// Own music. G major. One short round brass note as a joke, then a warm soft chord that opens when the star is lit: horns, slow strings, felt mallets, and a high sparkle on top.
import * as Dsp from './dsp.mjs';
const UP = 2, D = { ...Dsp, hz: (m) => Dsp.hz(m + UP) };  // the whole music stands two half tones higher: A major

/** One bowed player: a smooth saw with its own slow vibrato, bow noise and a wooden body. */
function player(midi, seconds, seed, { attack, release, tone }) {
  const r = D.random(seed), n = D.len(seconds), x = new Float32Array(n), f0 = D.hz(midi) * 2 ** ((r() * 5) / 1200), rate = r.in(4.9, 5.9), depth = r.in(6, 12), late = r.in(0.12, 0.35), lag = r.in(0, 0.035);
  let phase = r.u(), drift = 0;
  for (let i = 0; i < n; i++) {
    const t = i / D.RATE;
    if (i % 480 === 0) drift = drift * 0.96 + r() * 0.5;
    const f = f0 * 2 ** ((depth * D.smooth((t - late) / 0.4) * Math.sin(2 * Math.PI * rate * t) + drift) / 1200), step = f / D.RATE;
    phase += step; if (phase >= 1) phase -= 1;
    let v = 2 * phase - 1;
    if (phase < step) { const q = phase / step; v -= q + q - q * q - 1; } else if (phase > 1 - step) { const q = (phase - 1) / step; v -= q * q + q + q + 1; }
    x[i] = v;
  }
  const bow = D.filter(D.noise(seconds, seed + 1), 'band', 2300, 0.6), env = (t) => D.smooth((t - lag) / attack) * D.smooth((seconds - t) / release);
  const open = (t) => tone * (0.45 + 0.55 * D.smooth((t - lag) / (attack * 1.8)));
  const y = D.chain(x, ['low', open, 0.6], ['low', tone * 2.4, 0.6], ['bell', 285, 1.6, 3.5], ['bell', 520, 1.4, 2.5], ['bell', 1250, 1.2, -3], ['bell', 2700, 1.4, 2], ['high', 90, 0.7]);
  return D.make(seconds, (t, _, i) => (y[i] + bow[i] * 0.05) * env(t));
}
/** A small group of players, spread a little from left to right. Returns left and right. */
export function strings(midi, seconds, { players = 5, attack = 0.12, release = 0.4, tone = 1500, seed = 1, pan = 0, wide = 0.5 } = {}) {
  const out = D.stereo(D.len(seconds));
  for (let k = 0; k < players; k++) { const p = D.clamp(pan + wide * ((k / Math.max(1, players - 1)) * 2 - 1), -1, 1), a = ((p + 1) * Math.PI) / 4, x = player(midi, seconds, seed * 100 + k, { attack, release, tone }); D.add(out[0], x, 0, Math.cos(a) / Math.sqrt(players)); D.add(out[1], x, 0, Math.sin(a) / Math.sqrt(players)); }
  return out;
}
/** Harp string: a soft finger pulls a string at one fifth of its length. The top dies faster than the bottom. */
export function harp(midi, seconds, seed, soft = 2600) {
  const f = D.hz(midi), r = D.random(seed), n = D.len(seconds), b = 0.18 + 0.1 * D.clamp((midi - 50) / 40), period = D.RATE / f - b, size = Math.floor(period), frac = period - size, c = (1 - frac) / (1 + frac);
  const raw = D.chain(D.make((size + 2) / D.RATE, () => r()), ['low', soft, 0.6]), pick = Math.max(1, Math.round(size / 5)), buf = Float32Array.from({ length: size }, (_, i) => raw[i] - raw[(i - pick + size) % size]);
  const mean = buf.reduce((a, v) => a + v, 0) / size, loss = 0.001 ** (1 / (f * D.clamp(3.4 - (midi - 55) * 0.045, 0.7, 3.6))), y = new Float32Array(n);
  let p = 0, last = 0, ax = 0, ay = 0;
  for (let i = 0; i < size; i++) buf[i] -= mean;
  for (let i = 0; i < n; i++) { const v = buf[p]; y[i] = v; const low = (v * (1 - b) + last * b) * loss; last = v; const o = c * low + ax - c * ay; ax = low; ay = o; buf[p] = o; p = (p + 1) % size; }
  const z = D.chain(y, ['bell', 210, 1.2, 3], ['bell', 430, 1.2, 2], ['low', 6500, 0.6]);
  return D.fades(D.scale(z, 1 / D.peak(z)), 0.0012, 0.05);
}
/** Celesta: a small steel bar and a felt hammer over a wooden box. */
export const celesta = (midi, seed, long = 1.1) => { const f = D.hz(midi), r = D.random(seed), d = r.in(0.4, 0.9), y = D.ring(D.push(0.0011, 0.1, seed), [[f - d, 0.6, long], [f + d, 0.4, long * 0.9], [f * 2.0, 0.10, long * 0.5], [f * 2.76, 0.16, long * 0.3], [f * 5.4, 0.06, long * 0.12], [310, 0.05, 0.05]], long * 1.2); return D.scale(y, 1 / D.peak(y)); };
/** A small tree of thin metal bars that is brushed once: a soft bright shimmer, no hit. */
export function shimmer(seconds, seed) {
  const r = D.random(seed), out = D.stereo(D.len(seconds));
  for (let i = 0; i < 70; i++) { const f = D.hz(91 + 12 * r.u()) * (r.u() < 0.6 ? 2 : 3.98) * (1 + 0.004 * r()), t = 0.26 * r.u() ** 1.3, x = D.ring(D.push(0.00035, 0.2, seed + i), [[f, 1, r.in(0.5, 1.3)], [f * 1.0031, 0.6, r.in(0.4, 1.0)]], Math.min(seconds - t, 1.1)), p = r.u(), g = (0.35 + 0.65 * Math.sin(Math.PI * Math.min(1, t / 0.2 + 0.15))) / D.peak(x); D.add(out[0], x, D.len(t), g * Math.cos((p * Math.PI) / 2)); D.add(out[1], x, D.len(t), g * Math.sin((p * Math.PI) / 2)); }
  const top = Math.max(...out.map(D.peak)); return out.map((c) => D.scale(c, 1 / top));
}
/** Soft low bass string, pulled with the flesh of the finger. */
export const bass = (midi, seconds, seed) => { const f = D.hz(midi), y = D.ring(D.push(0.011, 0.1, seed), [[f, 1, 1.5], [f * 2.002, 0.75, 1.0], [f * 3.006, 0.42, 0.6], [f * 4.01, 0.2, 0.4], [f * 5.02, 0.1, 0.25], [110, 0.3, 0.09], [190, 0.2, 0.07]], seconds); return D.scale(y, 1 / D.peak(y)); };
/** Warm horn-like middle voice: its overtones open slowly. */
export function horn(midi, seconds, seed, { attack = 0.14, release = 0.4 } = {}) {
  const f = D.hz(midi), r = D.random(seed), y = new Float32Array(D.len(seconds)), v = r.in(4.6, 5.2);
  let w = r.u() * 6;
  for (let i = 0; i < y.length; i++) { const t = i / D.RATE, e = D.smooth(t / attack) * D.smooth((seconds - t) / release), o = e * (0.75 + 0.25 * Math.exp(-t / 0.5)); w += (2 * Math.PI * f * (1 + 0.0022 * Math.sin(2 * Math.PI * v * t) * D.smooth(t / 0.6))) / D.RATE; let s = 0; for (let k = 1; k <= 7; k++) s += (Math.sin(k * w) * o ** (0.6 + 0.55 * k)) / k ** (1.35 + 0.9 * (1 - o)); y[i] = s * e; }
  return D.scale(y, 1 / D.peak(y));
}
/** The joke: one short round brass note, "bwop". The lips start low and jump up to the note, the bell of the horn opens and shuts at once. Louder means brighter, as in real brass. */
export function brass(midi, seconds, seed) {
  const r = D.random(seed), f = D.hz(midi), n = D.len(seconds), x = new Float32Array(n), hold = 0.10;
  let w = 0, j = 0;
  const blow = (t) => D.smooth(t / 0.030) * (t < hold ? 1 - 0.22 * D.smooth((t - 0.045) / 0.05) : 0.78 * Math.exp(-(t - hold) / 0.070)) * D.smooth((seconds - t) / 0.05);
  for (let i = 0; i < n; i++) {
    const t = i / D.RATE, a = blow(t); if (i % 240 === 0) j = j * 0.7 + r() * 0.003;
    const cents = -210 * Math.exp(-t / 0.014) - 60 * D.smooth((t - hold) / 0.12);
    w += (2 * Math.PI * f * 2 ** (cents / 1200) * (1 + j * Math.exp(-t / 0.05))) / D.RATE;
    let v = 0; for (let k = 1; k <= 14; k++) v += Math.cos(k * w - 0.35 * k * k * 0.1) * a ** (1 + 0.42 * (k - 1)) * [0, 1, 0.78, 0.60, 0.46, 0.38, 0.27, 0.19, 0.14, 0.10, 0.07, 0.05, 0.035, 0.025, 0.018][k];
    x[i] = v + r() * 0.06 * a * Math.exp(-t / 0.03);
  }
  const y = D.chain(x, ['low', (t) => 620 + 1500 * D.smooth(t / 0.04) * Math.exp(-Math.max(0, t - 0.055) / 0.055), 0.9], ['bell', 480, 1.3, 4], ['high', 120, 0.7]);
  return D.scale(y, 1 / D.peak(y));
}

/** A wide felt mallet on a wooden bar with a pipe under it: round, no edge, no string. */
export const mallet = (midi, seconds, seed) => { const f = D.hz(midi), d = 0.35 + 0.2 * D.random(seed).u(), y = D.ring(D.push(0.0075, 0.05, seed), [[f - d, 0.55, 1.5], [f + d, 0.45, 1.35], [f * 3.98, 0.05, 0.28], [f * 0.5, 0.05, 0.2]], seconds); return D.scale(y, 1 / D.peak(y)); };
/** Many tiny metal bells that are shaken softly once: a high sparkle with no single note. */
export function sparkle(seconds, seed) {
  const r = D.random(seed), out = D.stereo(D.len(seconds));
  for (let i = 0; i < 90; i++) { const f = r.in(5200, 12500), t = 0.6 * r.u() ** 1.3, d = r.in(0.3, 0.95), x = D.ring(D.push(0.0002, 0.3, seed + i), [[f, 1, d], [f * 1.137, 0.7, d * 0.8], [f * 1.41, 0.4, d * 0.6]], Math.min(d * 1.2, seconds - t)), p = r.u(), g = (0.3 + 0.7 * r.u()) * D.smooth((t + 0.03) / 0.09) * Math.exp(-t / 0.5) / D.peak(x); D.add(out[0], x, D.len(t), g * Math.cos((p * Math.PI) / 2)); D.add(out[1], x, D.len(t), g * Math.sin((p * Math.PI) / 2)); }
  const top = Math.max(...out.map(D.peak)); return out.map((c) => D.scale(c, 1 / top));
}
/** The soft ring that the joke leaves in the room: high notes over A, no hit. */
export const ring = (seed) => D.join([D.shape(mallet(55 + 12, 0.6, seed), (t) => 0.7 * D.smooth(t / 0.03)), 0], [D.shape(mallet(71, 0.6, seed + 1), (t) => 0.5 * D.smooth(t / 0.04)), 0.01], [D.shape(mallet(74, 0.6, seed + 2), (t) => 0.35 * D.smooth(t / 0.05)), 0.02]);
/** The idea: one breath of a low clarinet that flutters between two notes and rolls down. The notes are connected: the pitch slides, the breath only dips. A soft wooden bar rolls under it. Own notes. */
export function trill(seed) {
  const notes = [[72, 0], [74, 0.050], [72, 0.098], [76, 0.148], [72, 0.202], [67, 0.254], [60, 0.310]], long = 0.60, r = D.random(seed), puff = D.chain(D.noise(long, seed), ['band', 1300, 0.6]);
  let w = 0, f = D.hz(72), dip = 1;
  const reed = D.make(long, (t, _, i) => {
    let k = 0; while (k < notes.length - 1 && t > notes[k + 1][1]) k++;
    f += (D.hz(notes[k][0]) - f) * 0.0030; dip = 0.72 + 0.28 * D.smooth((t - notes[k][1]) / 0.022); w += (2 * Math.PI * f) / D.RATE;
    const e = D.smooth(t / 0.045) * dip * (t < 0.33 ? 1 - 0.35 * D.smooth((t - 0.18) / 0.15) : 0.65 * Math.exp(-(t - 0.33) / 0.07)) * D.smooth((long - t) / 0.05);
    return e * (Math.sin(w) + 0.10 * Math.sin(2 * w) + 0.36 * e * Math.sin(3 * w) + 0.05 * Math.sin(4 * w) + 0.07 * e * Math.sin(5 * w) + 1.1 * puff[i]);
  });
  const bars = notes.map(([m, t], i) => [D.shape(mallet(m, 0.4, seed + 5 + i), (u) => D.smooth(u / 0.012) * Math.exp(-u / 0.09)), t, 0.32 * [0.6, 1, 0.8, 1, 0.8, 0.8, 0.7][i]]);
  return D.chain(D.join([reed, 0], ...bars), ['low', 2300, 0.6], ['bell', 1150, 0.8, 3]);
}
/** A soft bed under the pause and the steps: a far, slow pad on D7 and a few felt notes with long tails. It waits for the G chord of the payoff. */
export function bed(put, seconds) {
  const pad = (notes, t, long, g, seed) => notes.forEach((m, i) => put(strings(m, long, { players: 3, attack: 0.9, release: 1.1, tone: 700 + 60 * i, seed: seed + i, pan: (i - 1.5) * 0.25, wide: 0.4 }), t, g, 0));
  pad([50, 57, 62, 66], 0, 2.6, 0.10, 210); pad([48, 57, 62, 66], 2.2, 2.4, 0.11, 230); pad([50, 57, 60, 66], 4.2, seconds - 4.2, 0.08, 250);
  [[1.95, 69, 0.20], [2.12, 74, 0.15], [2.45, 78, 0.12], [2.95, 72, 0.13], [3.30, 81, 0.09], [3.62, 74, 0.12], [3.95, 69, 0.13], [4.35, 78, 0.08], [4.9, 72, 0.08]].forEach(([t, m, g], i) => put(D.shape(mallet(m, 1.6, 300 + i), (s) => D.smooth(s / 0.03)), t, g, -0.3 + 0.075 * i));
}
/** The payoff. cue(name, make) lets the mixer play one cue alone. put(sound, seconds, level, pan) places it from the chord on. */
export function payoff(put, end) {
  const left = (t) => end - t, beat = 0.58, G = [43, 55, 59, 62, 67], C = [48, 55, 60, 64, 67], fin = [43, 55, 59, 62, 71];
  // Warm chord: horns first, slow strings behind them. They swell in, then step back under the laughs.
  const swell = (x, level) => x.map((c) => D.shape(c, (t) => level * (0.20 + 0.80 * Math.exp(-Math.max(0, t - 0.12) / 0.20))));
  const pad = (notes, t, long, level, seed, attack) => notes.forEach((m, i) => put(swell(strings(m, long, { players: i ? 5 : 3, attack: attack + 0.012 * i, release: 0.34, tone: i ? 1050 + 90 * i : 560, seed: seed + i, pan: (i - 2) * 0.16, wide: i ? 0.42 : 0.1 }), i ? 1 : 1.25), t, level));
  pad(G, 0, beat * 2 + 0.22, 0.20, 10, 0.06);
  pad(C, beat * 2 - 0.05, beat + 0.25, 0.12, 20, 0.17);
  pad(fin, beat * 3 - 0.05, left(beat * 3 - 0.05) + 0.4, 0.14, 30, 0.16);
  [[55, 0, 0.34], [62, 0, 0.27], [59, 0.004, 0.24], [67, 0.004, 0.13]].forEach(([m, t, g], i) => put(D.shape(horn(m, beat * 2, 40 + i, { attack: 0.07, release: 0.5 }), (s) => 0.16 + 0.84 * Math.exp(-Math.max(0, s - 0.12) / 0.18)), t, g, (i - 1.5) * 0.2));
  const bloom = (x) => D.shape(x, (t) => D.smooth(t / 0.06) * (0.45 + 0.55 * Math.exp(-Math.max(0, t - 0.09) / 0.12)));
  put(bloom(bass(43, 1.3, 50)), 0, 0.85, 0); put(bloom(bass(31, 1.3, 51)), 0, 0.45, 0); put(bass(48, 0.8, 52), beat * 2, 0.26, 0); put(bass(43, 0.9, 53), beat * 3, 0.36, 0);
  // A long low breath of the bass carries the laughs.
  put(D.shape(bass(43, 1.1, 54), (t) => D.smooth(t / 0.09)), 0.66, 0.62, 0); put(D.shape(bass(31, 1.1, 55), (t) => D.smooth(t / 0.09)), 0.67, 0.5, 0);
  // Felt mallets give the chord a soft front. All notes start together: a roll would sound like a strum.
  [[55, 0.13], [62, 0.10], [67, 0.08], [71, 0.06], [74, 0.04]].forEach(([m, g], i) => put(D.shape(mallet(m, 1.5, 60 + i), (t) => D.smooth(t / 0.075)), 0.002 * i, g, -0.24 + i * 0.12));
  [[60, 0.07], [64, 0.06], [67, 0.05]].forEach(([m, g], i) => put(D.shape(mallet(m, 1.1, 70 + i), (t) => D.smooth(t / 0.07)), beat * 2, g, -0.12 + i * 0.12));
  [[62, 0.06], [67, 0.06], [71, 0.05], [74, 0.04]].forEach(([m, g], i) => put(D.shape(mallet(m, 1.1, 80 + i), (t) => D.smooth(t / 0.08)), beat * 3, g, -0.2 + i * 0.13));
  put(shimmer(1.6, 700), -0.04, 0.20); put(sparkle(1.6, 740), 0.0, 0.26); put(shimmer(1.1, 760), beat * 3 - 0.04, 0.06); put(sparkle(1.0, 790), beat * 3, 0.07);
  // Small bells on top: D, G, B, up to D, then E and home to D over the last word.
  [[86, 0.07, 0.13], [91, 0.075, 0.08], [91, beat * 0.5, 0.13], [95, beat, 0.12], [98, beat * 1.5, 0.10], [88, beat * 2, 0.10], [91, beat * 2.5, 0.085], [86, beat * 3, 0.10], [95, beat * 3.5, 0.08]].forEach(([m, t, g], i) => put(D.shape(celesta(m, 90 + i, 1.4), (s) => 0.7 * D.smooth(s / 0.035)), t, g, [0.25, -0.2, 0.1, -0.3, 0.35, 0.2, -0.15, 0.25, -0.25][i]));
}
