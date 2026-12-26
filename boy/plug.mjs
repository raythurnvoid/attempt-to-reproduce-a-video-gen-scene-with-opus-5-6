// node plug.mjs <v05 folder> <new head folder>: puts the Boy's new head into a COPY of the film code. Exact text changes only; stops when a text is not found once
import { readFileSync, writeFileSync, copyFileSync } from 'node:fs'
const [, , v, head] = process.argv
if (!/boy\/run\//.test(v.replaceAll('\\', '/'))) throw new Error('only a copy in boy/run may be changed')
const edit = (file, pairs) => {
  let t = readFileSync(`${v}/film/${file}`, 'utf8')
  for (const [a, b] of pairs) { if (t.split(a).length !== 2) throw new Error(`${file}: found ${t.split(a).length - 1} times: ${a}`); t = t.replace(a, () => b) }
  writeFileSync(`${v}/film/${file}`, t)
}
edit('film.py', [['        q = person.Person(name, cast.PEOPLE[name], cast.LOOK[name], self.mats)\n', `        if name == 'boy':
            import childhead
            q = childhead.in_film(self.mats)
        else: q = person.Person(name, cast.PEOPLE[name], cast.LOOK[name], self.mats)
`]])
edit('play.py', [['    for q in (\'smile\', \'wide\'):\n        if lean and q in kw:', `    if hasattr(p, 'whole'): return p.whole(shot, kw)
    for q in ('smile', 'wide'):
        if lean and q in kw:`], ["('boy', .90)", `('boy', ${process.env.WIDE ?? .93})`]])
for (const f of ['child.py', 'childhead.py', 'timing.py']) copyFileSync(`${head}/${f}`, `${v}/film/${f}`)
