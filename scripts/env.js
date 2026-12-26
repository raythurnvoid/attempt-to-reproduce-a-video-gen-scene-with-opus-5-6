import {execFileSync} from 'node:child_process'
import {mkdirSync} from 'node:fs'
import {join, resolve} from 'node:path'

export const root = resolve(import.meta.dirname, '..')
export const local = root + '-+personal'
export const tools = join(local, 'tools')
export const build = 'blender-5.2.6-windows-x64'
export const blender = join(tools, build, 'blender.exe')
export const scratch = join(local, '+ai', process.env.FILM_TASK || 'smoke-' + new Date().toISOString().slice(0, 10))
if (!/^[\w.-]+-\d{4}-\d{2}-\d{2}$/.test(process.env.FILM_TASK || 'smoke-2000-01-01')) throw Error('Use FILM_TASK=name-YYYY-MM-DD')

export function run(command, args) {
  execFileSync(command, args, {stdio:'inherit', windowsHide:true})
}

export function scene(args) {
  const temp = join(scratch, 'temp')
  mkdirSync(temp, {recursive:true})
  execFileSync(blender, ['--background','--factory-startup','--disable-autoexec','--python-exit-code','1', ...args], {
    stdio:'inherit', windowsHide:true, cwd:scratch, env:{...process.env, TEMP:temp, TMP:temp}
  })
}
