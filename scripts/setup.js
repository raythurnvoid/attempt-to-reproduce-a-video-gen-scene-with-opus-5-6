import {createHash} from 'node:crypto'
import {createReadStream, existsSync, mkdirSync, unlinkSync} from 'node:fs'
import {join} from 'node:path'
import {tools, build, blender, run, scratch, local} from './env.js'

if (process.platform !== 'win32' || process.arch !== 'x64') throw Error('Requires Windows x64')
for (const name of ['tools','inputs','projects','renders']) mkdirSync(join(local,name), {recursive:true})
if (!existsSync(blender)) {
  mkdirSync(scratch, {recursive:true})
  const archive = join(scratch, build + '.zip')
  const base = 'https://download.blender.org/release/Blender5.2/'
  // Pinned from blender-5.2.6.sha256 in the official directory.
  const expected = '005457c5228eb777adadc3587a8d8eef864cac730b92001f6cffd1918c1f033e'
  run('curl.exe',['-fL','--retry','3','--output',archive, base + build + '.zip'])
  const hash = createHash('sha256')
  for await (const chunk of createReadStream(archive)) hash.update(chunk)
  if (hash.digest('hex') !== expected) throw Error('Blender checksum mismatch. Nothing extracted.')
  console.log('Verified SHA256', expected)
  run('tar.exe',['-xf', archive, '-C',tools])
  mkdirSync(join(tools,build,'portable'), {recursive:true})
  unlinkSync(archive)
}
await import('./doctor.js')
