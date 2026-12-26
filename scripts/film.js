import {existsSync, mkdirSync} from 'node:fs'
import {join} from 'node:path'
import {local, scratch, scene} from './env.js'
import {select} from './frames.js'
import {smokeAudio, mix, encode, validate, compare} from './media.js'

const [command, version, spec, option, target] = process.argv.slice(2)
const size = target ?? 'full'
const script = name => join(import.meta.dirname,name+'.py')

function render(source, output, frames, engine, size) {
  if (!existsSync(source)) throw Error('Missing local scene '+source)
  if (!['draft','full'].includes(size)) throw Error('Choose draft or full')
  if (!['workbench','eevee','cpu','optix'].includes(engine)) throw Error('Unknown renderer')
  mkdirSync(output,{recursive:true})
  scene([source,'--python',script('render'),'--',output,engine,size,frames.join(',')])
}

const smoke = command === 'smoke' || version === 'smoke'
if (!smoke && !/^v[0-9]+$/.test(version ?? '')) throw Error('Use a version like v01')
const project = smoke ? join(scratch,'smoke') : join(local,'projects',version)
const folder = smoke ? project : join(local,'renders',version)
const source = join(project,'film.blend')

switch (command) {
  case 'build': {
    const builder = join(project,'build.py')
    if (existsSync(source)) throw Error('Use a new version to protect the saved scene')
    if (!existsSync(builder)) throw Error('Missing local builder '+builder)
    scene(['--python',builder,'--',source])
    if (!existsSync(source)) throw Error('Builder did not save '+source)
    break
  }
  case 'smoke':
    mkdirSync(folder,{recursive:true})
    scene(['--python',script('smoke'),'--',source])
    render(source,join(folder,'full'),select('all'),'workbench','full')
    smokeAudio(project)
    mix(project,folder)
    encode(folder,'smoke','full',true)
    encode(folder,'smoke','full',false)
    break
  case 'render':
    render(source,join(folder,size),select(spec),option ?? 'eevee',size)
    break
  case 'mix':
    mix(project,folder)
    break
  case 'preview':
    if (spec && !['full','draft'].includes(spec)) throw Error('Choose draft or full')
    encode(folder,version,spec ?? 'full',true,option ? select(option) : undefined)
    break
  case 'export':
    encode(folder,version,'full',false)
    break
  case 'validate':
    validate(join(folder,'final.mp4'),join(folder,'mix.wav'))
    break
  case 'compare':
    compare(folder,spec,select(option),target)
    break
  default:
    throw Error('Unknown command')
}
