export const cuts = [0,18,53,85,206,251,302]
export const total = cuts.at(-1)
export const samples = 1920 * total
export const label = n => String(n).padStart(3,'0')

export function select(spec) {
  if (!spec) throw Error('Choose frames, a shot or all')
  if (spec === 'all') return Array.from({length:total},(_,i)=>i)
  const frames = new Set()
  for (const token of spec.split(',')) {
    const shot = /^shot([1-6])$/.exec(token)
    const range = /^(\d{1,3})(?:-(\d{1,3}))?$/.exec(token)
    if (!range && !shot) throw Error('Expected 25,024-026,shot2 or all')
    const start = shot ? cuts[shot[1]-1] : Number(range[1])
    const end = shot ? cuts[shot[1]]-1 : Number(range[2] ?? range[1])
    if (end < start || end >= total) throw Error('Expected an increasing range in 000-301')
    for (let i=start; i<=end; i++) frames.add(i)
  }
  return [...frames].sort((a,b)=>a-b)
}
