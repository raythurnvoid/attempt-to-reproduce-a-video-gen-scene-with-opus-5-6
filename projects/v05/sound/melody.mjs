// Makes the melody of a take wider or flatter. The melody comes from the take itself, no other recording is read.
import { RATE, line } from './dsp.mjs';

const median = (a) => [...a].sort((p, q) => p - q)[a.length >> 1];
const rms = (x, a, b) => { let s = 0; a = Math.max(0, a); b = Math.min(b, x.length); for (let i = a; i < b; i++) s += x[i] * x[i]; return Math.sqrt(s / Math.max(1, b - a)); };

/** Pitch every 10 ms at 16 kHz: { t: second, f: Hz or 0, r: loudness }. Best path over several guesses, so a jump of an octave costs. */
function pitch(x, rate = 16000, low = 70, high = 500) {
  const n = rate * 0.04, step = rate * 0.01, min = Math.floor(rate / high), max = Math.ceil(rate / low), frames = [];
  const loudest = Math.max(...Array.from({ length: Math.ceil(x.length / step) }, (_, k) => rms(x, k * step, k * step + n)));
  for (let c = 0; c < x.length; c += step) {
    const a = c - (n >> 1), r = rms(x, a, a + n), cand = [{ f: 0, s: 0.42 }];
    if (r > loudest * 0.02) {
      const like = new Float32Array(max + 2); let e0 = 0;
      for (let i = 0; i < n; i++) e0 += (x[a + i] ?? 0) ** 2;
      for (let lag = min - 1; lag <= max + 1; lag++) { let s = 0, e = 0; for (let i = 0; i < n; i++) { const v = x[a + i + lag] ?? 0; s += (x[a + i] ?? 0) * v; e += v * v; } like[lag] = s / Math.sqrt(e0 * e + 1e-12); }
      for (let lag = min; lag <= max; lag++) if (like[lag] > 0.3 && like[lag] >= like[lag - 1] && like[lag] > like[lag + 1]) { const [p, q, s] = [like[lag - 1], like[lag], like[lag + 1]], d = (p - s) / (2 * (p - 2 * q + s) || 1); cand.push({ f: rate / (lag + d), s: q - 0.02 * Math.log2(lag / min) }); }
      cand.sort((p, q) => q.s - p.s).splice(8);
      if (!cand.some((v) => v.f === 0)) cand.push({ f: 0, s: 0.42 });
    }
    frames.push({ t: c / rate, r, cand });
  }
  let prev = null;
  for (const fr of frames) {
    fr.best = fr.cand.map((c) => {
      if (!prev) return { sum: c.s, from: -1 };
      let top = { sum: -1e9, from: 0 };
      prev.cand.forEach((p, k) => { const cost = !p.f && !c.f ? 0 : !p.f || !c.f ? 0.14 : 0.9 * Math.abs(Math.log2(p.f / c.f)), sum = prev.best[k].sum + c.s - cost; if (sum > top.sum) top = { sum, from: k }; });
      return top;
    });
    prev = fr;
  }
  let k = prev.best.reduce((b, v, i, a) => (v.sum > a[b].sum ? i : b), 0); const out = [];
  for (let i = frames.length - 1; i >= 0; i--) { const fr = frames[i]; out.unshift({ t: fr.t, f: fr.cand[k].f, r: fr.r }); k = fr.best[k].from; }
  // A track that sits one octave too low has no odd harmonics. Then the real pitch is twice as high.
  const size = 1024, odd = out.map((p) => {
    if (!p.f || p.f * 2 > high) return 0;
    const at = (f) => { let a = 0, b = 0; const s = Math.round(p.t * rate) - size / 2; for (let i = 0; i < size; i++) { const v = (x[s + i] ?? 0) * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / size)), w = (2 * Math.PI * f * i) / rate; a += v * Math.cos(w); b += v * Math.sin(w); } return a * a + b * b; };
    return 10 * Math.log10((at(p.f * 2) + at(p.f * 4) + 1e-12) / (at(p.f) + at(p.f * 3) + 1e-12));
  });
  return out.map((p, i) => { const near = odd.slice(Math.max(0, i - 3), i + 4).filter((_, j) => out[Math.max(0, i - 3) + j]?.f); return p.f && median(near) > 9 ? { ...p, f: p.f * 2 } : p; });
}

/** widen(x, 1.5): every slow step away from the middle pitch gets 50 percent bigger. Middle pitch, words and mouth sound stay.
 *  Single voice periods are put a little closer together or wider apart. Sounds without a pitch (s, p, k) are copied. */
export function widen(x, amount) {
  const x16 = Float32Array.from({ length: Math.floor(x.length / 3) }, (_, i) => (x[3 * i] + (x[3 * i - 1] ?? 0) + (x[3 * i + 1] ?? 0)) / 3), track = pitch(x16), top = Math.max(...track.map((p) => p.r));
  const ok = track.map((p) => p.f > 110 && p.f < 260 && p.r > top * 0.04), mid = median(track.filter((_, i) => ok[i]).map((p) => p.f));
  // The melody in half tones from the middle: doubtful readings out, holes filled, then smoothed over about 80 ms, so no warble is made bigger.
  const known = track.map((p, i) => [i, 12 * Math.log2(p.f / mid)]).filter((_, i) => ok[i]), filled = track.map((_, i) => line(known, i));
  const slow = filled.map((_, i) => { let s = 0, w = 0; for (let k = -12; k <= 12; k++) { const g = Math.exp(-((k / 3.5) ** 2) / 2), v = filled[Math.min(filled.length - 1, Math.max(0, i + k))]; s += g * v; w += g; } return [i * 0.01, s / w]; });
  const hzAt = (i) => mid * 2 ** (line(known, i / 480) / 12), extra = (i) => (amount - 1) * line(slow, i / RATE);
  /** The place near a guess that looks most like the period at from. */
  const near = (from, guess, T) => { let best = guess, s = -9; const h = Math.round(T * 0.6), w = Math.round(T * 0.16); for (let c = Math.round(guess) - w; c <= Math.round(guess) + w; c++) { let p = 0, q = 1e-9, r = 1e-9; for (let i = -h; i <= h; i += 2) { const u = x[from + i] ?? 0, v = x[c + i] ?? 0; p += u * v; q += u * u; r += v * v; } const n = p / Math.sqrt(q * r) - (0.02 * Math.abs(c - guess)) / w; if (n > s) { s = n; best = c; } } return best; };
  const runs = []; let a = -1;
  ok.concat(false).forEach((v, i) => { if (v && a < 0) a = i; if (!v && a >= 0) { if (i - a >= 5) runs.push([a * 480, Math.min(x.length - 1, i * 480)]); a = -1; } });
  const y = Float32Array.from(x);
  for (const [from, to] of runs) {
    let m0 = from, p = 0; for (let i = from; i < to; i++) if (Math.abs(x[i]) > p) { p = Math.abs(x[i]); m0 = i; }
    const marks = [m0];  // one mark per voice period, from the loudest place to both sides
    for (let m = m0; ; ) { const T = RATE / hzAt(m), n = near(m, m + T, T); if (n + T > to || n <= m) break; marks.push(n); m = n; }
    for (let m = m0; ; ) { const T = RATE / hzAt(m), n = near(m, m - T, T); if (n - T < from || n >= m) break; marks.unshift(n); m = n; }
    if (marks.length < 4) continue;
    const sum = new Float64Array(to - from + 4800), w = new Float64Array(sum.length), o = from - 2400, s = marks[0], end = marks.at(-1); let at = s, j = 0;
    while (at <= end + 1) {
      while (j < marks.length - 1 && Math.abs(marks[j + 1] - at) <= Math.abs(marks[j] - at)) j++;
      const m = marks[j], L = m - (marks[j - 1] ?? m - RATE / hzAt(m)), N = (marks[j + 1] ?? m + RATE / hzAt(m)) - m, c = Math.round(at);
      for (let i = -Math.ceil(L); i <= N; i++) { const g = 0.5 + 0.5 * Math.cos((Math.PI * i) / (i < 0 ? L : N)), q = c + i - o; if (q >= 0 && q < sum.length) { sum[q] += (x[m + i] ?? 0) * g; w[q] += g; } }
      at += RATE / hzAt(at) / 2 ** (extra(at) / 12);
    }
    const up = RATE / hzAt(s), down = RATE / hzAt(end);
    for (let i = s; i <= end; i++) { const q = i - o, v = w[q] > 0.15 ? sum[q] / w[q] : x[i], g = Math.min(1, (i - s) / up, (end - i) / down); y[i] = x[i] * (1 - g) + v * g; }
  }
  return y;
}
