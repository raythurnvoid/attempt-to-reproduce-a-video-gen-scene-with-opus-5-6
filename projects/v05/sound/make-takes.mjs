// Makes voice takes with local open models. Not needed to build the mix: the chosen takes are saved in voice/.
// A take that does not end is stopped after 8 minutes.
// node make-takes.mjs <recipes.json> <out folder> [how many at once]
// A recipe: { name, model: "design" | "dia" | "bark" | "supertonic", text, seed, heat, voice }
//   design: voice is a written description of an invented speaker. No recording of any person goes in.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const tools = resolve(dirname(fileURLToPath(import.meta.url)), '../../../tools/speech'), crisp = tools + '/crispasr/crispasr-windows-x86_64-cpu/crispasr.exe', st = tools + '/sherpa-onnx-supertonic-3-tts-int8-2026-05-11';
const [file, out, many = 4] = process.argv.slice(2), { voices = {}, takes } = JSON.parse(readFileSync(file, 'utf8')), threads = Math.max(2, Math.floor(24 / many));
const common = (r, wav) => ['--seed', r.seed, '-tp', r.heat ?? 0.9, '-t', threads, '-ng', '--tts', r.text, '--tts-output', wav];
const how = {
  design: (r, wav) => [crisp, ['--backend', 'qwen3-tts-1.7b-voicedesign', '-m', tools + '/qwen3-tts-voicedesign/qwen3-tts-12hz-1.7b-voicedesign-q8_0.gguf', '--codec-model', tools + '/qwen3-tts-voicedesign/qwen3-tts-tokenizer-12hz.gguf', '--instruct', voices[r.voice] ?? r.voice, '-l', r.lang ?? 'it', ...common(r, wav)]],
  dia: (r, wav) => [crisp, ['--backend', 'dia', '-m', tools + '/dia-1.6b/dia-1.6b-q8_0.gguf', '--codec-model', tools + '/dia-1.6b/dac-44khz.gguf', ...common(r, wav)]],
  bark: (r, wav) => [crisp, ['--backend', 'bark', '-m', tools + '/bark-small/bark-small-q8_0.gguf', ...common(r, wav)]],
  supertonic: (r, wav) => [tools + '/sherpa-onnx-v2.0.4-win-x64-shared-MT-Release/bin/sherpa-onnx-offline-tts.exe', [...Object.entries({ 'duration-predictor': 'duration_predictor.int8.onnx', 'text-encoder': 'text_encoder.int8.onnx', 'vector-estimator': 'vector_estimator.int8.onnx', vocoder: 'vocoder.int8.onnx', 'tts-json': 'tts.json', 'unicode-indexer': 'unicode_indexer.bin', 'voice-style': 'voice.bin' }).map(([a, b]) => `--supertonic-${a}=${st}/${b}`), '--lang=it', '--num-steps=16', `--speed=${r.speed ?? 1.05}`, `--sid=${r.voice}`, `--num-threads=${threads}`, `--output-filename=${wav}`, r.text]],
};
mkdirSync(out, { recursive: true });
const todo = takes.filter((r) => !existsSync(join(out, r.name + '.wav')));
const work = async () => { for (let r; (r = todo.shift()); ) await new Promise((done) => { const [exe, args] = how[r.model](r, resolve(out, r.name + '.wav')), t = Date.now(), c = spawn(exe, args.map(String), { cwd: dirname(exe) }); const limit = setTimeout(() => c.kill(), 8 * 60000); let log = ''; c.stderr.on('data', (d) => (log += d)); c.stdout.on('data', (d) => (log += d)); c.on('close', (k) => { clearTimeout(limit); console.log(k ? `FAILED ${r.name}: ${log.trim().split("\n").at(-1).slice(0, 160)}` : `${r.name} ${((Date.now() - t) / 1000).toFixed(0)} s`); done(); }); }); };
await Promise.all(Array.from({ length: +many }, work));
