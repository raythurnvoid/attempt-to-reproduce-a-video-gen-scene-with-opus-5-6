// node sync.mjs <events.json> <cues.json>: every sound cue beside the moment in the picture that makes it. The picture moments are measured on the built film (tests/events.py)
import fs from 'node:fs'
const [E,C]=process.argv.slice(2).map(f=>JSON.parse(fs.readFileSync(f,'utf8'))),far=(a,b)=>Math.hypot(...a.slice(0,3).map((v,i)=>v-b[i]))
const range=(a,b)=>Array.from({length:b-a+1},(_,i)=>a+i),out=[]
const add=(what,cue,pic,ok=1.5)=>out.push({what,cue,pic,off:cue===undefined||pic===undefined?undefined:cue-pic,ok})
// steps: the foot moved and is down again
const lands=[];for(const t of 'LR'){const p=E['foot_'+t],rest=Math.min(...p.slice(174,202).map(v=>v[2]));let up=false;for(const f of range(174,201)){const high=p[f][2]>rest+.003;if(up&&!high)lands.push(f);up=high}}
lands.sort((a,b)=>a-b);C.steps.forEach((s,i)=>add('step '+(i+1),s.frame,lands[i]))
const go=range(186,205).find(f=>far(E.star[f],E.star[f-1])>.002);add('star taken',C.grab.frame,go)
const claps=range(272,300).filter(f=>E.tips[f]<=E.tips[f-1]&&E.tips[f]<E.tips[f+1]&&E.tips[f]<.12);C.claps.hits?.forEach?.((c,i)=>add('clap '+(i+1),c.frame??c[0]??c,claps[i]));if(!C.claps.hits)(Array.isArray(C.claps)?C.claps:C.claps.frames??[]).forEach((c,i)=>add('clap '+(i+1),c.frame??c,claps[i]))
const on=range(230,250).find(f=>E.glow[f]>.8);add('lights go on (star chord)',(Array.isArray(C.chord)?C.chord[0]:C.chord).frame,on,4)
const v=range(86,104).map(f=>[f,far(E.camera[f],E.camera[f-1])]).sort((a,b)=>b[1]-a[1])[0][0];add('camera pull, loudest and fastest',C.rush.peak,v,2.5)
const starts=range(85,104).find(f=>far(E.camera[f],E.camera[f-1])>.01);add('camera pull starts',C.rush.frame,starts,2)
const half=(k,a,b)=>{const j=E['jaw_'+k].slice(a,b+1),lo=j[0],hi=Math.max(...j);return a+j.findIndex(x=>x>(lo+hi)/2)}
const cue=n=>C.reactions.find(r=>r.name===n)?.frame
add('Mum breathes in',cue('breath 1'),half('mum',53,74),3);add('Boy breathes in',cue('breath 2'),half('boy',53,74),3)
add('Mum laughs',cue('laugh-mum'),half('mum',256,264),3);add('Boy laughs',cue('laugh-boy'),half('boy',255,265),3);add('Dad laughs',cue('laugh-dad'),half('dad',256,266),4)
add('penguin laughs',cue('bird laugh voice'),range(262,290).find(f=>E.beak[f]>.3),3)
console.log('sound'.padEnd(36),'cue'.padStart(7),'picture'.padStart(8),'cue minus picture, frames (ms)');for(const r of out)console.log(r.what.padEnd(36),String(r.cue).padStart(7),String(r.pic).padStart(8),r.off===undefined?'  NO MOMENT FOUND':`${r.off.toFixed(1).padStart(7)} (${Math.round(r.off*40)} ms) ${Math.abs(r.off)<=r.ok?'ok':'CHECK'}`)
