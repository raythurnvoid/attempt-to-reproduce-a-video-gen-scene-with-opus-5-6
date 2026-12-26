// All effects of the film, made from physical parts: a push, a ringing body, and many small grains. Each function returns one mono sound.
import * as D from './dsp.mjs';

/** Put parts [sound, seconds, level] together. Every part is first set to the same peak, so the levels here are the real balance. */
const blend = (...parts) => D.join(...parts.map(([x, t = 0, g = 1]) => [x, t, g / (D.peak(x) || 1)]));
const pow = (v, p) => Math.max(0, v) ** p;
/** A soft weight lands: a short push of air and floor whose tone falls. Noise, not a pure tone, so it is no drum. */
const thud = (seed, top, low, { slide = 0.016, fall = 0.03, up = 0.003, q = 2 } = {}) => { const s = fall * 5, f = (t) => low + (top - low) * Math.exp(-t / slide); return D.shape(D.filter(D.filter(D.noise(s + 0.03, seed), 'band', f, q), 'band', f, q), (t) => Math.min(1, t / up) * Math.exp(-t / fall)); };
/** Rubbing cloth, feathers or paper: soft noise that catches and lets go. */
export function rub(seconds, seed, { low = 700, high = 4200, catches = 9, env = (p) => Math.sin(Math.PI * p) } = {}) {
  const r = D.random(seed), knots = Array.from({ length: Math.ceil(seconds * catches) + 3 }, () => r.in(0.25, 1));
  const move = (t) => { const k = t * catches, i = Math.floor(k); return D.mix(knots[i], knots[i + 1], D.smooth(k - i)); };
  const air = D.chain(D.noise(seconds, seed + 1), ['high', low, 0.6], ['low', (t) => high * (0.6 + 0.5 * move(t)), 0.6], ['low', high * 1.5, 0.6]);
  const fine = D.grains(seconds, seed + 2, { density: 420, low, high, size: 0.0016, q: 1.4 });
  return D.make(seconds, (t, p, i) => (air[i] * 0.55 + fine[i] * 0.8) * move(t) * env(p));
}
/** A noise burst with a fixed colour: the dry part of a hit. */
const burst = (seed, f, q, fall, { up = 0.0015, top = 6000 } = {}) => D.shape(D.chain(D.noise(fall * 7 + 0.01, seed), ['band', f, q], ['low', top]), (t) => Math.min(1, t / up) * Math.exp(-t / fall));
/** A heavy soft body lands on a wooden floor: one deep push, the cloth slap 24 ms later, then the legs. Nothing slides in pitch. */
export function bodyFall(seed) {
  const deep = D.modes(seed, 8, 46, 128, { tilt: -0.1, fall: 0.23, damp: 0.4, spread: 0.1 }), boards = D.modes(seed + 1, 30, 135, 1500, { tilt: -0.55, fall: 0.10, damp: 0.45, spread: 0.2 });
  const floor = (contact, s, set) => D.ring(D.push(contact, 0.6, seed + s), set, 0.34);
  return blend([floor(0.012, 2, deep), 0, 1], [burst(seed + 3, 92, 0.7, 0.040, { up: 0.004, top: 280 }), 0, 0.9], [burst(seed + 11, 78, 0.7, 0.045, { up: 0.012, top: 240 }), 0.045, 0.34], [floor(0.005, 4, boards), 0.001, 0.36], [burst(seed + 9, 230, 0.7, 0.026, { up: 0.003, top: 900 }), 0.002, 0.30], [burst(seed + 5, 760, 0.5, 0.013, { top: 3600 }), 0.024, 0.50], [floor(0.004, 6, boards), 0.025, 0.36], [floor(0.014, 7, deep), 0.098, 0.55], [burst(seed + 8, 420, 0.6, 0.015, { up: 0.003, top: 2400 }), 0.099, 0.2]);
}
/** The box and a chair leg: the corner lands and the wooden weight follows at once, with its peak 38 ms later. One attack, no hole in it. Short and dry, with nothing that bounces after it. */
export function boxCrash(seed) {
  const wood = D.modes(seed, 34, 150, 620, { tilt: -0.45, fall: 0.085, damp: 0.5, spread: 0.28 }), edge = D.modes(seed + 1, 26, 520, 3400, { tilt: -0.7, fall: 0.035, damp: 0.35, spread: 0.2 }), deep = D.modes(seed + 2, 6, 58, 132, { tilt: 0, fall: 0.20, damp: 0.3 });
  const on = (contact, s, set) => D.ring(D.push(contact, 0.6, seed + s), set, 0.3);
  const all = blend([on(0.0016, 3, edge), 0, 0.16], [on(0.0028, 4, wood), 0, 0.14], [burst(seed + 5, 900, 0.6, 0.009, { top: 3600 }), 0, 0.18], [burst(seed + 12, 300, 0.8, 0.034, { up: 0.004, top: 1000 }), 0.002, 0.70], [on(0.0050, 13, wood), 0.006, 0.42], [on(0.0052, 6, wood), 0.040, 0.75], [burst(seed + 8, 275, 0.9, 0.036, { up: 0.003, top: 850 }), 0.038, 1.3], [on(0.0026, 9, edge), 0.041, 0.10], [burst(seed + 10, 800, 0.6, 0.009, { top: 3000 }), 0.041, 0.12]);
  return blend([D.chain(all, ['high', 125, 0.8], ['high', 95, 0.7]), 0, 1], [on(0.008, 7, deep), 0.042, 0.24]);  // the deep part belongs to the first hit, this one keeps only a little
}
/** The box shakes and its contents shift: many small dry touches of cardboard, plastic and wood. No two alike, uneven gaps, no note, nothing that bounces. */
export function contents(seconds, seed, touches) {
  const r = D.random(seed), parts = [];
  for (let k = 0; k < touches; k++) {
    const p = (k + 0.9 * r.u()) / touches, f = 380 * 5.5 ** r.u(), hard = r.u() < 0.35;
    parts.push([hard ? D.ring(D.push(r.in(0.0012, 0.0026), 0.7, seed + 9 * k), D.modes(seed + 9 * k + 1, 18, f, f * 3.6, { tilt: -0.5, fall: 0.022, damp: 0.3, spread: 0.35 }), 0.05) : burst(seed + 9 * k, f, 0.5, r.in(0.003, 0.010), { up: r.in(0.0008, 0.003), top: 5200 }), seconds * p, r.in(0.18, 1) ** 1.6]);
  }
  return D.join([blend(...parts), 0, 1], [rub(seconds, seed + 500, { low: 380, high: 2600, catches: 38, env: (p) => Math.sin(Math.PI * p) ** 0.7 }), 0, 0.10]);
}
/** One light Christmas ball or bulb: a thin shell with a short, dry ring. */
export const shell = (f, seed, fall = 0.045, hard = 0.0007) => D.ring(D.push(hard, 0.3, seed), [[f, 1, fall], [f * 1.52, 0.7, fall * 0.8], [f * 2.07, 0.55, fall * 0.6], [f * 2.71, 0.4, fall * 0.45], [f * 3.9, 0.25, fall * 0.3], [f * 0.41, 0.35, fall * 0.9]], fall * 1.6);
/** A light thing that jumps: every jump is shorter and softer than the one before. */
export function bounces(f, seed, { first = 0.11, keep = 0.72, count = 9, fall, hard } = {}) {
  const r = D.random(seed), parts = [];
  for (let k = 0, t = 0, v = 1, gap = first; k < count; k++) { parts.push([shell(f * (1 + 0.03 * r()), seed + k, fall, hard), t, v * r.in(0.75, 1.1)]); t += gap * r.in(0.88, 1.12); gap *= keep; v *= keep; }
  return blend(...parts);
}
/** A ball that rolls away over boards. */
export function roll(seconds, seed, turn = 7) {
  const r = D.random(seed), y = D.chain(D.noise(seconds, seed), ['band', 560, 0.7], ['low', 2300]);
  return D.shape(y, (t, p) => (0.45 + 0.55 * pow(0.5 + 0.5 * Math.sin(2 * Math.PI * turn * (t - 0.32 * t * t) + 1), 2)) * Math.min(1, t / 0.05) * (1 - p) ** 1.3 * (1 + 0.15 * r()));
}
/** One thin bit of metal that chatters: a few touches with uneven gaps. Many close tones that die in 10 to 25 ms, so no note can be heard. */
export function rattle(seed, { touches = 4, low = 2300, high = 9500, gap = 0.022, fall = 0.018 } = {}) {
  const r = D.random(seed), tin = D.modes(seed, 16, low, high, { tilt: -0.15, fall, damp: 0.35, spread: 0.3 }), parts = [];
  for (let k = 0, t = 0; k < touches; k++) { parts.push([D.ring(D.push(r.in(0.00025, 0.0006), 0.5, seed + 3 * k), tin.map(([f, a, d]) => [f, a * r.in(0.2, 1.2), d]), 0.06), t, k === 0 ? 0.7 : r.in(0.25, 1)]); t += gap * r.in(0.35, 1.9); }
  return blend(...parts);
}
/** Tinsel in slow air: dry foil only, very many faint ticks. move(p) is how fast it moves, 0..1. */
export function tinsel(seconds, seed, move) {
  const foil = D.grains(seconds, seed, { density: (p) => 60 + 520 * move(p), low: 4200, high: 12500, size: 0.0011, q: 1.3, level: (p) => 0.3 + 0.7 * move(p) });
  return D.filter(foil, 'high', 3200, 0.7);
}
/** Dry knock of a hard thing against wood. */
export const dryKnock = (seed) => { const body = [...D.modes(seed, 6, 190, 640, { tilt: 0, fall: 0.105, damp: 0.5 }).map(([f, a, t]) => [f, a * 0.6, t]), ...D.modes(seed + 1, 16, 760, 7200, { tilt: -0.08, fall: 0.034, damp: 0.45 })], snap = (s, f) => D.shape(D.chain(D.noise(0.05, seed + s), ["band", f, 0.6]), (t) => Math.min(1, t / 0.0006) * Math.exp(-t / 0.0065)), h = (c, s) => D.ring(D.push(c, 0.4, seed + s), body, 0.16); return blend([h(0.0007, 2), 0, 0.8], [snap(5, 2300), 0, 0.5], [h(0.0012, 3), 0.036, 1], [snap(6, 1500), 0.036, 0.45]); };
/** Very small tick of plastic on wood. */
export const tick = (seed, f = 2100) => blend([shell(f, seed, 0.022, 0.0005)], [D.ring(D.push(0.001, 0.4, seed + 3), D.modes(seed + 4, 5, 700, 2600, { fall: 0.02 }), 0.05), 0, 0.5]);

/** The camera flies back: a body of air that gathers, passes and stops. rise and die in seconds. */
export function rush(rise, die, seed) {
  const s = rise + die, r = D.random(seed), wind = Array.from({ length: 40 }, () => r.in(0.72, 1.2)), gust = (t) => { const k = t * 11, i = Math.floor(k); return D.mix(wind[i], wind[i + 1], D.smooth(k - i)); };
  const env = (t) => (t < rise ? 0.02 + 0.98 * pow(t / rise, 3.1) : Math.exp(-(t - rise) / (die * 0.30))) * gust(t) * Math.min(1, (s - t) / 0.05), speed = (t) => (t < rise ? pow(t / rise, 1.8) : Math.exp(-(t - rise) / 0.10));
  const layer = (k, low, high, q) => D.filter(D.filter(D.noise(s, seed + k), 'band', (t) => low + (high - low) * speed(t), q), 'low', (t) => 420 + 3000 * speed(t), 0.6);
  const a = layer(1, 60, 125, 0.9), b = layer(2, 105, 265, 1.5), c = layer(3, 330, 900, 0.7);
  return D.make(s, (t, _, i) => (a[i] * 0.95 + b[i] * 2.1 + c[i] * 0.30) * env(t));
}
/** Soft low push at the end of the flight. */
export const punch = (seed) => { let w = 0; const low = D.make(0.36, (t) => { w += (2 * Math.PI * (54 + 62 * Math.exp(-t / 0.035))) / D.RATE; return Math.sin(w) * Math.min(1, t / 0.009) * Math.exp(-t / 0.075); }); return blend([low], [D.shape(D.chain(D.noise(0.2, seed), ['low', 240, 0.7], ['low', 300]), (t) => Math.min(1, t / 0.008) * Math.exp(-t / 0.045)), 0, 0.7]); };

/** A broad webbed foot on a rug: the ball of the foot, then the wet flap of the toes, then the fibers give way. hard 0 = rug, 1 = tile. */
export function webStep(seed, hard = 0) {
  const r = D.random(seed), top = r.in(330, 400);
  const weight = thud(seed + 30, top, 95, { slide: 0.017, fall: 0.028, q: 1.8 });  // the foot spreads and more floor moves along
  const skin = (s, f, fall) => D.shape(D.chain(D.noise(0.06, seed + s), ['band', f, 0.8], ['low', 5200]), (t) => Math.min(1, t / 0.0012) * Math.exp(-t / fall));
  const rug = rub(0.15, seed + 5, { low: 900, high: 3600, catches: 24, env: (p) => Math.min(1, p / 0.08) * (1 - p) ** 2 });
  const boards = D.ring(D.push(0.006, 0.4, seed + 7), D.modes(seed + 8, 8, 120, 900, { tilt: -0.6, fall: 0.09 }), 0.2);
  const clack = D.ring(D.push(0.0012, 0.3, seed + 9), D.modes(seed + 10, 7, 900, 4800, { tilt: -0.5, fall: 0.03 }), 0.07);
  return blend([weight, 0, 0.8], [skin(1, 700, 0.008), 0, 0.62], [skin(2, 1150, 0.010), r.in(0.017, 0.026), 0.55], [rug, 0.004, 0.13], [boards, 0, 0.35], [clack, 0.001, 0.05 + 0.4 * hard]);
}
/** The foot leaves the rug: a short soft peel. */
export const peel = (seed) => rub(0.11, seed, { low: 600, high: 2800, catches: 30, env: (p) => pow(p, 1.3) * Math.min(1, (1 - p) / 0.12) });

/** Two flippers close on the hollow gold star: one small hard knock of thin plastic, dull and dry. */
export function clunk(seed) {
  const star = [...D.modes(seed, 14, 330, 980, { tilt: -0.3, fall: 0.24, damp: 0.35, spread: 0.16 }), ...D.modes(seed + 1, 14, 1050, 3300, { tilt: -0.9, fall: 0.060, damp: 0.3, spread: 0.2 })];
  return blend([D.filter(D.ring(D.push(0.0019, 0.4, seed + 2), star, 0.32), 'high', 200, 0.7), 0, 1], [burst(seed + 3, 480, 0.8, 0.016, { up: 0.001, top: 3200 }), 0, 0.55]);
}
/** The star rings once, very shortly, when the flippers let it turn. */
export const starTick = (seed) => blend([D.ring(D.push(0.0005, 0.2, seed), [[1480, 1, 0.13], [2230, 0.5, 0.09], [3410, 0.32, 0.06], [4870, 0.18, 0.04]], 0.2)]);
/** Small real chime: a little cup of metal and glass. Every note is a pair a few hertz apart, so it shimmers. */
export function chime(f, seed, long = 1.5) {
  const r = D.random(seed), pairs = [[0.5, 0.05, 0.5], [1, 1, 1], [2.02, 0.32, 0.62], [2.74, 0.42, 0.48], [3.76, 0.20, 0.32], [5.21, 0.17, 0.22], [6.88, 0.08, 0.14]].flatMap(([k, a, t]) => { const d = r.in(1.1, 2.6); return [[f * k - d, a * 0.58, long * t], [f * k + d, a * 0.42, long * t * 0.86]]; });
  const bell = D.ring(D.push(0.00038, 0.15, seed), pairs, long * 1.25);
  const touch = blend([shell(3300, seed + 2, 0.02, 0.0004), 0, 0.5], [D.shape(D.filter(D.noise(0.012, seed + 3), 'high', 4500), (t) => Math.exp(-t / 0.0016)), 0, 0.35]);
  const cup = D.ring(D.push(0.004, 0.2, seed + 6), [[118, 1, 0.10], [236, 0.6, 0.12], [392, 0.45, 0.16]], 0.5), dust = D.grains(0.5, seed + 7, { density: (p) => 520 * (1 - p) ** 2, low: 6500, high: 14000, size: 0.0009, q: 3 });
  return blend([D.filter(bell, 'highShelf', 5200, 0.7, 6)], [touch, 0, 0.5], [cup, 0.002, 0.42], [dust, 0.004, 0.42]);
}
/** The cone settles on hair: soft, low and short. */
export const settle = (seed) => blend([thud(seed + 5, 230, 85, { fall: 0.03 })], [rub(0.12, seed, { low: 900, high: 3600, env: (p) => (1 - p) ** 2 }), 0, 0.25]);
/** Two soft flippers meet: a small cushion of air, then skin. Slow start, so no crack. kind changes the size, the softness and how evenly they meet. */
export function pat(seed, { body = 330, skin = 900, up = 0.006, apart = 0.014, fall = 0.022, flesh = 0.35 } = {}) {
  const cushion = (s, f) => D.shape(D.chain(D.noise(0.16, seed + s), ['band', f, 0.9], ['band', f * 1.1, 0.7]), (t) => D.smooth(t / up) * Math.exp(-t / fall));
  const touch = (s, f) => D.shape(D.chain(D.noise(0.1, seed + s), ['band', f, 0.7], ['low', 2600]), (t) => D.smooth(t / (up * 0.8)) * Math.exp(-t / (fall * 0.55)));
  return blend([cushion(1, body), 0, 1], [touch(2, skin), 0.002, flesh], [cushion(3, body * 1.25), apart, 0.45], [touch(4, skin * 1.2), apart + 0.002, flesh * 0.55]);
}
