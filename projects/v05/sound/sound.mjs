// The whole soundtrack of v05. Every time and level comes from cues.json. Nothing here comes from the reference film.
// node sound.mjs                         writes mix.wav and stems/ next to this file
// node sound.mjs <out.wav>               writes the mix there, and stems/ next to it
// node sound.mjs <out.wav> "<cue name>"  writes one cue alone, at its place and level in the mix (after one full run)
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import * as D from './dsp.mjs';
import * as E from './effects.mjs';
import * as M from './music.mjs';
import * as V from './people.mjs';

const here = dirname(fileURLToPath(import.meta.url)), cues = JSON.parse(readFileSync(join(here, 'cues.json'), 'utf8'));
const [outFile = join(here, 'mix.wav'), solo] = process.argv.slice(2), gainFile = join(here, 'gains.json');
const names = [];
/** Every sound belongs to a named cue. In solo mode only that cue is made. */
const cue = (name, f) => { names.push(name); if (!solo || solo === name) f(); };
/** Set a sound to a level: dBFS of its loud part. */
const level = (x, dB) => { const g = D.gain(dB) / (D.loud(x) || 1); return x.map((v) => v * g); };
/** Hard hits keep their weight but lose the last sharp peak, as in a real recording. */
const tame = (x, most = 3.2) => { const p = D.loud(x) * most; return x.map((v) => Math.tanh(v / p) * p); };
const secs = (a, b) => (b - a) / 25;

// One living room. Close voices get little of it, things on the floor get all of it.
const rooms = { voice: new D.Room(cues.room.voice), reactions: new D.Room(cues.room.people), effects: new D.Room(cues.room.things) };
const fx = (x, frame, dB, { most, ...o } = {}) => rooms.effects.put(level(tame(x, most), dB), frame, 1, o);

// ---------- effects ----------
const [k1, k2] = cues.knocks;
cue(`knock ${k1.frame}`, () => fx(E.bodyFall(11), k1.frame, k1.level, { pan: k1.pan, far: 2.6, height: 0.2, most: 1.9 }));
cue(`knock ${k2.frame}`, () => fx(E.boxCrash(23), k2.frame, k2.level, { pan: k2.pan, far: 2.6, height: 0.3, most: 1.8 }));
cue('contents', () => cues.contents.forEach((c, i) => fx(E.contents(secs(c.frame, c.end), 700 + 60 * i, c.touches), c.frame, c.level, { pan: c.pan, far: 2.6, height: 0.3 })));  // ties the two hits together
cue('rattle', () => cues.rattle.hits.forEach(([frame, dB, pan, o], i) => rooms.effects.put(level(E.rattle(300 + 20 * i, o), dB), frame, 1, { pan, far: 2.6, height: 0.3 })));  // loose metal in the box: a few thin rattles
cue('tinkle', () => {  // tinsel in slow air
  const c = cues.tinkle, move = (p) => D.line(c.move, D.mix(c.frame, c.end, p));
  [-0.5, 0.45].forEach((pan, i) => rooms.effects.put(level(E.tinsel(secs(c.frame, c.end), 52 + i, move), c.level), c.frame, 1, { pan, far: 1.8, height: 1.6 }));
});
cue('reaction', () => fx(E.dryKnock(61), cues.reaction.frame, cues.reaction.level, { pan: cues.reaction.pan, far: 2.8, near: 0.7 }));
cues.ticks.forEach((k, i) => cue(`tick ${k.frame}`, () => fx(E.tick(71 + i, 1900 + 420 * i), k.frame, k.level, { pan: k.pan, far: 3, height: 0.1 })));
cue('rush', () => {
  const c = cues.rush, rise = secs(c.frame, c.peak);
  [-0.16, 0.16].forEach((pan, i) => rooms.effects.put(level(E.rush(rise, secs(c.peak, c.end), 81 + i * 7), c.level - 3), c.frame, 1, { pan, far: 1.5, near: 0.35 }));
  rooms.effects.put(level(E.punch(91), c.punch), c.peak - 0.5, 1, { far: 1.5, near: 0.35 });
});
cues.cloth.forEach((k) => cue(`cloth ${k.frame}`, () => fx(E.rub(secs(k.frame, k.end), 900 + Math.round(k.frame), { low: k.low ?? 500, high: k.high ?? 3200, catches: k.catches ?? 8, env: (p) => Math.sin(Math.PI * p ** (k.lean ?? 1)) ** 1.3 }), k.frame, k.level, { pan: k.pan, far: 2.2, height: 0.5 })));
cues.steps.forEach((k, i) => cue(`step ${k.frame}`, () => { fx(E.peel(140 + i), k.frame - 5.5, k.level - 15, { pan: k.pan, far: 2.3, height: 0.05 }); fx(E.webStep(101 + 13 * i, k.hard ?? 0), k.frame, k.level, { pan: k.pan, far: 2.3, height: 0.05 }); }));
cue('grab', () => fx(E.clunk(111), cues.grab.frame, cues.grab.level, { pan: cues.grab.pan, far: 2.2, near: 0.6, height: 0.2 }));
cue('lift tick', () => fx(E.starTick(171), cues.liftTick.frame, cues.liftTick.level, { pan: cues.liftTick.pan, far: 2.2, height: 0.3 }));
cues.brush.forEach((k, i) => cue(`brush ${k.frame}`, () => fx(E.rub(secs(k.frame, k.end), 180 + 9 * i, { low: k.low, high: k.high, catches: 13, env: (p) => Math.min(1, p / 0.2) * (1 - p) ** 1.1 }), k.frame, k.level, { pan: k.pan, far: 1.9, height: 0.6 })));
cue('ping', () => { const c = cues.ping; rooms.effects.put(level(E.settle(151), c.settle), c.frame + 0.5, 1, { pan: c.pan, far: 1.8, height: 1 }); rooms.effects.put(level(E.chime(D.hz(c.note), 121, c.seconds), c.level), c.frame, 1, { pan: c.pan, far: 1.8, near: 1.2, height: 1.1 }); });
cues.claps.forEach((k, i) => cue(`clap ${k.frame}`, () => fx(E.pat(131 + 17 * i, k.kind), k.frame, k.level, { pan: k.pan, far: 2.2, height: 0.7 })));

// ---------- music ----------
const music = D.stereo(), hall = D.stereo();
const note = (x, frame, g, pan = 0, wet = 0.5) => { const two = Array.isArray(x) ? x : [Math.cos, Math.sin].map((f) => D.scale(x, Math.SQRT2 * f(((pan + 1) * Math.PI) / 4))); two.forEach((c, k) => { D.add(music[k], c, D.at(frame), g); D.add(hall[k], c, D.at(frame), g * wet); }); };
cue('low note', () => { const c = cues.lowNote; note(level(M.brass(c.note - 2, c.seconds, 5), c.level), c.frame, 1, c.pan, 0.8); note(level(M.ring(41), c.level - 12), c.frame + 0.8, 1, c.pan, 1); });
cue('trill', () => note(level(M.trill(61), cues.trill.level), cues.trill.frame, 1, cues.trill.pan, 0.3));
cue('bed', () => { const c = cues.bed; M.bed((x, t, g, pan) => note(x, c.frame + t * 25, g * D.gain(c.level + 20), pan, 0.9), secs(c.frame, c.end)); });
cue('chord', () => M.payoff((x, t, g, pan) => note(x, cues.chord.frame + t * 25, g * D.gain(cues.chord.level), pan, cues.chord.hall), secs(cues.chord.frame, 302)));
const hallTail = solo && !hall.some((c) => c.some((v) => v)) ? D.stereo() : D.tail(hall, { seconds: 1.5, bright: 4200, seed: 3, delay: 0.018, spread: 1.9 });

// ---------- people ----------
const spoken = [], voiceFile = (n) => join(here, 'voice', n + '.wav');
for (const c of cues.speech) cue(c.name, () => {
  if (!existsSync(voiceFile(c.file))) throw Error('Missing take ' + c.file);
  let x = level(V.polish(V.take(voiceFile(c.file), c), { eq: [...(cues.voiceEq ?? []), ...(c.eq ?? [])], hold: c.hold }), c.level);
  if (c.peak) x = D.limit(x, c.peak);  // only this line, so the laughs next to it stay as loud as they are
  rooms.voice.put(x, c.frame, 1, { pan: c.pan, far: 0.8, near: c.near ?? 1, height: 1.35 });
  spoken.push([c.name, c.frame, +(c.frame + x.length / D.FRAME).toFixed(1)]);
});
for (const c of cues.reactions) cue(c.name, () => {
  const x = level(D.chain(V.take(voiceFile(c.file), c), ['high', c.cut ?? 140, 0.7], ...(c.eq ?? [])), c.level);
  rooms.reactions.put(x, c.frame, 1, { pan: c.pan, far: c.far ?? 2.3, height: 1 });
});
for (const c of cues.bird ?? []) cue(c.name, () => rooms.reactions.put(level(V.bird(c.calls, c.seed, c.voice), c.level), c.frame, 1, { pan: c.pan, far: 2.1, height: 0.7 }));

// ---------- the room itself ----------
const air = D.stereo();
if (!solo) {  // slow, soft room tone: a low house hum of air, a little outside, and it breathes
  const c = cues.air, one = [0, 1, 2].map((k) => D.noise(D.LENGTH / D.RATE, 400 + k)), low = one.map((x) => D.chain(x, ['high', 45, 0.7], ['low', 170, 0.5], ['low', 420, 0.5])), mid = one.map((x) => D.chain(x, ['high', 170, 0.6], ['low', 380, 0.6], ['low', 1500, 0.4])), top = one.map((x) => D.chain(x, ['high', 2400, 0.5], ['low', 9000, 0.5]));
  const r = D.random(410), knots = Array.from({ length: 40 }, () => r.in(0.8, 1.2)), sway = (t) => { const k = t * 1.9, i = Math.floor(k); return D.mix(knots[i], knots[i + 1], D.smooth(k - i)); };
  const all = [0, 1].map((ch) => D.make(D.LENGTH / D.RATE, (t, _, i) => { const m = (x, w) => x[2][i] * (1 - w) + x[ch][i] * w; return (m(low, 0.08) * 1.75 + m(mid, 0.12) * 1.9 * D.line(c.middle, i / D.FRAME) + m(top, 0.45) * 0.045 * D.line(c.open, i / D.FRAME)) * sway(t); }));
  const wet = D.tail(all, { seconds: 0.5, bright: 3000, seed: 12, low: 45, spread: 0.6 });
  const g = D.gain(c.level) / D.power(all[0]);
  [0, 1].forEach((ch) => { for (let i = 0; i < D.LENGTH; i++) air[ch][i] = (all[ch][i] * 0.8 + wet[ch][i] * 0.5) * g * (D.line(c.ride, i / D.FRAME)); });
}

// ---------- mix ----------
const out = { voice: rooms.voice.finish(cues.room.voice.late), reactions: rooms.reactions.finish(cues.room.people.late), effects: rooms.effects.finish(cues.room.things.late), music: music.map((c, k) => D.add(c, hallTail[k], 0, 0.35)), room: air };
// Riding the faders: laughs and music make room for the last words.
for (const [name, ride] of Object.entries(cues.rides ?? {})) for (const c of out[name]) for (let i = 0; i < c.length; i++) c[i] *= D.gain(D.line(ride, i / D.FRAME));
// How wide each stem is: 1 = as made, 0 = mono. What a mono player hears does not change.
for (const [name, w] of Object.entries(cues.width ?? {})) { const [l, r] = out[name]; for (let i = 0; i < l.length; i++) { const m = (l[i] + r[i]) / 2, s = ((l[i] - r[i]) / 2) * w; l[i] = m + s; r[i] = m - s; } }
// Nothing below hearing: it only eats room. The same filter on every stem.
for (const t of Object.values(out)) t.forEach((c, k) => (t[k] = D.filter(c, 'high', 26, 0.7)));
// One shared gain for all stems, so the stems always add up to the mix. It looks 3 ms ahead and comes back slowly. It acts on true peaks (4 points per sample).
const tracks = Object.values(out), block = 48, count = Math.ceil(D.LENGTH / block), master = D.gain(cues.master.gain), ceiling = D.gain(cues.master.ceiling);
let gains;
if (solo) gains = JSON.parse(readFileSync(gainFile, 'utf8'));
else {
  const sum = [0, 1].map((c) => { const x = new Float32Array(D.LENGTH); for (const t of tracks) for (let i = 0; i < x.length; i++) x[i] += t[c][i]; return x; }), tops = new Float32Array(count);
  const taps = [0.25, 0.5, 0.75].map((q) => Array.from({ length: 16 }, (_, k) => { const d = k - 7 - q, s = d === 0 ? 1 : Math.sin(Math.PI * d) / (Math.PI * d); return s * (0.5 + 0.5 * Math.cos((Math.PI * d) / 8.5)); }));
  for (const x of sum) for (let i = 0; i < x.length; i++) { let p = Math.abs(x[i]); if (p * master > ceiling * 0.5) for (const h of taps) { let s = 0; for (let k = 0; k < 16; k++) s += (x[i + k - 7] ?? 0) * h[k]; p = Math.max(p, Math.abs(s)); } const b = Math.floor(i / block); tops[b] = Math.max(tops[b], p * master); }
  const want = Array.from(tops, (p) => Math.min(1, ceiling / Math.max(p, 1e-6))), need = want.map((_, b) => Math.min(...want.slice(Math.max(0, b - 1), b + 4)));
  gains = [need[0]];
  for (let b = 1; b <= count; b++) { const g = need[Math.min(b, count - 1)], was = gains[b - 1]; gains.push(g < was ? g : was + (g - was) * 0.018); }
  gains = gains.map((g) => +g.toFixed(6));
  writeFileSync(gainFile, JSON.stringify(gains));
}
for (const t of tracks) for (const c of t) for (let i = 0; i < D.LENGTH; i++) { const b = Math.floor(i / block), p = (i % block) / block; c[i] *= master * D.mix(gains[b], gains[b + 1] ?? gains[b], p) * Math.min(1, (i + 1) / 24, (D.LENGTH - i) / 96); }  // sharp edges without a click
const mixed = D.stereo();
for (const t of tracks) t.forEach((c, k) => D.add(mixed[k], c));
if (solo && !names.includes(solo)) throw Error(`No cue named ${solo}. Names: ${names.join(', ')}`);
mkdirSync(dirname(resolve(outFile)), { recursive: true });
D.writeWav(outFile, mixed);
if (!solo) { const stems = join(dirname(resolve(outFile)), 'stems'); mkdirSync(stems, { recursive: true }); for (const [name, t] of Object.entries(out)) D.writeWav(join(stems, name + '.wav'), t); console.log(JSON.stringify({ spoken, lowestGain: Math.min(...gains), cues: names })); }
