import {execFile} from 'node:child_process'
import {existsSync, mkdirSync, readFileSync} from 'node:fs'
import {join} from 'node:path'
import {promisify} from 'node:util'
import {local, root} from './env.js'

const folder = join(local,'references')
const verifyOnly = process.argv.includes('--verify')
const rows = readFileSync(join(root,'REFERENCES.md'),'utf8').split('\n').filter(l=>l.startsWith('| https:'))
const urls = rows.map(row=>row.split(' | ')[0].slice(2))
if (!urls.length || new Set(urls.map(url=>url.toLowerCase())).size !== urls.length) throw Error('Empty or duplicate index')
mkdirSync(folder,{recursive:true})
const exec = promisify(execFile)
const studyFiles = {
  'RezAIT00/agent-demos': [
    'prompts/anima/generations/gpt-6.3-astra-codex/score.json',
    'prompts/pinball-city/generations/gpt-6.3-astra-codex/work/determinism.json',
    'prompts/pinball-city/generations/gpt-6.3-astra-codex/audio_report/sync.json'
  ],
  'KhronosGroup/glTF-Sample-Assets': [
    'Models/Fox/glTF/Fox.gltf'
  ],
  'CharlieDreemur/Anyone3D': [
    'examples/sam/points.json'
  ],
  'shubhu121/kowloon-walled-city': [
    'requirements.txt'
  ]
}
const patterns = ['README*','LICENSE*','COPYING*','*.md','*.rst','*.py','*.js','*.ts','*.mjs','*.cjs','*.tsx','*.jsx',
  '*.cpp','*.cc','*.h','*.hpp','*.c','*.cu','*.rs','*.glsl','*.wgsl','*.html','*.css','*.sh','*.toml','*.yml',
  'package.json','generation.json','!*.min.js','!**/node_modules/**']
async function git(cwd,...args) {
  const {stdout} = await exec('git',['-c','core.hooksPath=NUL','-c','core.longpaths=true','-c','core.symlinks=false',...args],{
    cwd,windowsHide:true,maxBuffer:16*1024*1024,
    env:{...process.env,GIT_LFS_SKIP_SMUDGE:'1',GIT_TERMINAL_PROMPT:'0',GIT_CONFIG_GLOBAL:'NUL',GIT_CONFIG_NOSYSTEM:'1'}
  })
  return stdout.trim()
}

let count = 0
const queue = urls.values()
async function worker() {
  for (const url of queue) {
    try {
      if (!/^https:\/\/github\.com\/[\w-]+\/[\w.-]+$/.test(url)) throw Error('Bad source URL')
      const repo = url.slice('https://github.com/'.length)
      const dir = join(folder,repo.replace('/','--'))
      if (!existsSync(dir) && !verifyOnly) {
        await git(folder,'clone','--filter=blob:none','--depth=1','--no-tags','--no-checkout',url,dir)
        await git(dir,'sparse-checkout','set','--no-cone',...patterns,...(studyFiles[repo] ?? []))
        await git(dir,'checkout','--quiet')
      }
      if (!existsSync(join(dir,'.git')) || await git(dir,'remote','get-url','origin') !== url) throw Error('Missing or wrong origin')
      const hash = await git(dir,'rev-parse','--verify','HEAD')
      const files = await git(dir,'ls-files','-t')
      if (!/^H /m.test(files) || await git(dir,'status','--porcelain')) throw Error('Empty or modified checkout')
      const missing = (studyFiles[repo] ?? []).filter(path=>!existsSync(join(dir,path)))
      if (missing.length && !verifyOnly) await git(dir,'sparse-checkout','add',...missing)
      for (const path of missing) if (!existsSync(join(dir,path))) throw Error('Missing study file '+path)
      console.log(url,hash)
      count++
    } catch (e) {
      console.error(url,e.message)
      process.exitCode = 1
    }
  }
}
await Promise.all([worker(),worker(),worker()])
console.log('Verified',count,'of',urls.length)
