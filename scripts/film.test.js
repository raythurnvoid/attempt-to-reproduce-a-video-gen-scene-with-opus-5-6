import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import {select, samples, label} from './frames.js'
import {root} from './env.js'

test('shots cover the full film once, with the cut on the next shot',()=>{
  assert.equal(select('shot1').at(-1),17)
  const shots = [1,2,3,4,5,6].map(n=>select('shot'+n))
  assert.deepEqual(shots.map(s=>s[0]),[0,18,53,85,206,251])
  assert.deepEqual(shots.flat(),select('all'))
  assert.equal(shots.at(-1).at(-1),301)
  assert.equal(samples,579840)
})

test('frame lists are inclusive, sorted and unique',()=>{
  assert.deepEqual(select('026,24-26,0,301').map(label),['000','024','025','026','301'])
  for (const bad of [undefined,'','-1','1,','302','42-40','shot7','2.1','all,2']) {
    assert.throws(()=>select(bad),/Expected|Choose/)
  }
})

test('project skills have matching names and a shared guide',()=>{
  for (const name of ['film-build','film-review']) {
    for (const dir of ['.agents','.claude']) {
      const file = readFileSync(join(root,dir,'skills',name,'SKILL.md'),'utf8').replaceAll('\r','')
      const meta = /^---\nname: ([a-z0-9-]{1,64})\ndescription: ([^<>\n]{1,1024})\n---\n/.exec(file)
      assert.equal(meta?.[1],name)
      assert.doesNotMatch(file,/TODO/)
      if (dir === '.claude') assert.ok(file.includes('.agents/skills/'+name+'/SKILL.md'))
    }
  }
})
