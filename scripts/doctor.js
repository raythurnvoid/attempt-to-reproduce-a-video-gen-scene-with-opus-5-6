import {execFileSync} from 'node:child_process'
import {join} from 'node:path'
import {local, scene} from './env.js'

console.log('Node', process.version, 'Local files',local)
for (const cmd of ['git','ffmpeg','ffprobe']) {
  console.log(execFileSync(cmd, [cmd==='git'?'--version':'-version'], {encoding:'utf8'}).split('\n')[0])
}
for (const [option, names] of [['-filters',['drawtext','ebur128','hstack']],['-encoders',['libx264','aac']]]) {
  const info = execFileSync('ffmpeg',['-hide_banner',option], {encoding:'utf8'})
  for (const name of names) if (!info.includes(' '+name+' ')) throw Error('FFmpeg needs '+name)
}
try {
  console.log(execFileSync('nvidia-smi',['--query-gpu=name,memory.total,memory.used,memory.free','--format=csv'],{encoding:'utf8'}).trim())
} catch {
  console.log('GPU memory unavailable. Check dedicated memory in Task Manager.')
}
scene(['--python', join(import.meta.dirname,'devices.py')])
