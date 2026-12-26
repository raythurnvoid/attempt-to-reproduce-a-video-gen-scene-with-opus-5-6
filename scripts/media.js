import {execFileSync} from 'node:child_process'
import {existsSync, mkdirSync, readFileSync, readdirSync} from 'node:fs'
import {basename, join, resolve} from 'node:path'
import {run} from './env.js'
import {label, samples, total} from './frames.js'

function ff(...args) {
  run('ffmpeg',['-hide_banner','-v','error','-xerror','-y',...args])
}

function probe(file) {
  return JSON.parse(execFileSync('ffprobe',['-v','error','-show_streams','-of','json',file])).streams
}

export function smokeAudio(project) {
  const folder = join(project,'stems')
  mkdirSync(folder,{recursive:true})
  const t = 'mod(t+1,2)'
  const pulse = '0.34*sin(2*PI*720*t)*exp(-32*'+t+')'
  ff('-f','lavfi','-i',"aevalsrc='"+pulse+"':s=48000:d=12.08",'-ac','2',join(folder,'tap.wav'))
  ff('-f','lavfi','-i','sine=frequency=196:duration=12.08:sample_rate=48000','-af',
    'afade=t=in:d=0.1,afade=t=out:st=11.98:d=0.1','-ac','2',join(folder,'tone.wav'))
}

function audioFormat(track) {
  if (track?.sample_rate !== '48000' || track.channels !== 2 || !Number.isFinite(Number(track.duration)) ||
      Math.round(Number(track.duration)*48000) !== samples)
    throw Error('Expected 12.08s of 48 kHz stereo')
}

export function mix(project,folder) {
  const stems = join(project,'stems')
  const files = readdirSync(stems).filter(f=>f.endsWith('.wav')).map(f=>join(stems,f))
  if (!files.length) throw Error('Missing WAV stems')
  for (const file of files) audioFormat(probe(file)[0])
  mkdirSync(folder,{recursive:true})
  ff(...files.flatMap(f=>['-i',f]),'-filter_complex','amix=inputs='+files.length+':normalize=0',
    '-c:a','pcm_f32le',join(folder,'mix.wav'))
  console.log('Mixed',files)
}

export function encode(folder,version,size,preview,excerpt) {
  const dir = join(folder,size)
  const width = size==='draft'?640:1920
  const start = excerpt?.[0] ?? 0
  const end = excerpt?.at(-1) ?? total-1
  if (excerpt && end-start+1!==excerpt.length) throw Error('Use one continuous frame range')
  for (let n=start; n<=end; n++) {
    const file = join(dir,label(n)+'.png')
    if (!existsSync(file)) throw Error('Missing frame '+label(n))
    const png = readFileSync(file)
    if (png.readUInt32BE(16)!==width || png.readUInt32BE(20)!==width*9/16)
      throw Error('Wrong frame size at '+label(n))
  }
  const wav = join(folder,'mix.wav')
  if (!excerpt) audioFormat(probe(wav)[0])
  const clip = version+'-'+size+'-F'+label(start)+'-F'+label(end)+'.mp4'
  const file = join(folder,excerpt ? clip : preview?'preview.mp4':'final.mp4')
  const font = join(process.env.SystemRoot,'Fonts','arial.ttf').replaceAll('\\','/').replace(':','\\:')
  const draw = "drawtext=fontfile='"+font+"':fontsize=h/24:fontcolor=white:box=1:boxcolor=black@0.8:x=16:y=16:start_number="+start+":text='"+version+" F%{eif\\:n\\:d\\:3}'"
  const filters = ['scale=out_color_matrix=bt709:out_range=tv','format=yuv420p']
  if (preview) filters.push(draw)
  ff('-framerate','25','-start_number',String(start),'-i',join(dir,'%03d.png'),
    ...(excerpt ? ['-an'] : ['-i',wav,'-c:a','aac','-b:a','256k']),
    '-t',String((end-start+1)/25),'-vf',filters.join(','),'-colorspace','bt709','-c:v','libx264','-preset','fast',
    '-crf',preview?'18':'15','-movflags','+faststart',file)
  if (excerpt) console.log('Silent preview',file)
  else validate(file,wav,width)
}

function decode(file) {
  const pcm = execFileSync('ffmpeg',['-v','error','-xerror','-i',file,'-map','0:a:0','-f','f32le','-'],
    {maxBuffer:8*1024*1024})
  return new Float32Array(pcm.buffer,pcm.byteOffset,pcm.length/4)
}

export function validate(file,wav,width=1920) {
  const [video,audio] = probe(file)
  if (video.codec_name!=='h264' || video.width!==width || video.height!==width*9/16 ||
      video.avg_frame_rate!=='25/1' || video.duration!=='12.080000' || audio?.codec_name!=='aac')
    throw Error('Expected H.264 at 25 fps for 12.08s with AAC')
  audioFormat(audio)
  audioFormat(probe(wav)[0])
  const times = JSON.parse(execFileSync('ffprobe',['-v','error','-select_streams','v:0','-show_frames',
    '-show_entries','frame=pts_time','-of','json',file])).frames
  if (times.length!==total || times.some((f,i)=>Number(f.pts_time)!==i/25))
    throw Error('Wrong decoded frame count or timestamps')
  const master = decode(wav)
  const decoded = decode(file)
  if (decoded.length < samples*2 || master.length !== samples*2 || Number(audio.start_time)!==0)
    throw Error('Missing audio samples or delayed audio')
  let peak = 0
  for (const signal of [master,decoded]) {
    for (const v of signal) peak = Math.max(peak,Math.abs(v))
  }
  if (!(peak>0 && peak<1)) throw Error('Silent or clipped mix')
  // Compare decoded AAC with the source in thirds, allowing for lossy compression.
  for (let part=0;part<3;part++) {
    let power = 0, error = 0
    for (let i=part*samples*2/3; i<(part+1)*samples*2/3; i++) {
      power += master[i]**2
      error += (master[i]-decoded[i])**2
    }
    if (error > power*0.1+0.001) throw Error('Audio mismatch in third '+(part+1))
  }
  console.log(file, times.length,'decoded frames at 25 fps.',width,'px wide. Audio aligned to WAV. Sample peak',peak)
}

export function compare(folder,reference,frames,target='final') {
  if (!['draft','full','final'].includes(target)) throw Error('Choose draft, full or final')
  if (!reference) throw Error('Supply a local reference')
  const source = resolve(reference)
  const ref = probe(source).find(s=>s.codec_type==='video')
  if (ref?.avg_frame_rate!=='25/1' || ref.width!==1920 || ref.height!==1080) throw Error('Expected a 1080p25 reference')
  const out = join(folder,'comparison',target)
  mkdirSync(out,{recursive:true})
  for (const n of frames) {
    const filter = "select='eq(n,"+n+")',setpts=PTS-STARTPTS"
    const file = join(out,basename(folder)+'-'+target+'-F'+label(n)+'.png')
    const film = target==='final' ? join(folder,'final.mp4') : join(folder,target,label(n)+'.png')
    const right = target==='final' ? filter : 'scale=1920:1080'
    ff('-i',source,'-i',film,'-filter_complex','[0:v]'+filter+'[a];[1:v]'+right+'[b];[a][b]hstack=shortest=1',
      '-frames:v','1','-update','1','-abort_on','empty_output',file)
    console.log('Reference left, '+target+' right',file)
  }
}
