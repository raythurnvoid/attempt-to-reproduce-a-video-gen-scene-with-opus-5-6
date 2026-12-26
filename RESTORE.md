# Restore the Blender project

[Read the story of the failed remake](README.md) · [See the tests and open problems](FINDINGS.md)

The [release](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/tag/v0.1.0) keeps large files outside Git. A clone alone contains the source, brief, reviews and selected pictures. No Git LFS client is needed.

| File | What it contains |
| --- | --- |
| [blender-scenes.zip](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/blender-scenes.zip) | Four editable Blender files. Open `scenes/six-shots-fd1.blend` for the earlier full scene. Open `boy-head.blend`, `boy-look.blend` or `boy-laugh.blend` for the separate later studies. |
| [sound.zip](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/sound.zip) | Raw and edited voice files, the older w3 mix and separate voice, reactions, music, effects and room tracks. |
| [evidence.zip](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/evidence.zip) | Twelve full-size renders, a six-shot contact sheet and both sheets of the 26-frame test. |
| [snapshots.zip](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/snapshots.zip) | The pv1 early preview and fd1 detailed render source trees with historical run records. |
| [reference.mp4](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/reference.mp4) | The animation-only input for comparison. Keep it outside the build. |
| Five other MP4s | The [README](README.md) links to the rough and withdrawn movies, the early comparison and the slow laugh. The [normal-speed laugh](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/laugh-normal.mp4) repeats four times. |

**Which version to edit?** For the newest code use the [film source](projects/v05/film). The last edit changes when the mouths open. The team called this version h37 plus e152. The early video used an older version called h18 with less hair. The full Blender file named FD1 comes from a separate test that produced 12 detailed pictures. Its cameras switch at 0, 18, 53, 85, 206 and 251. We removed local machine paths from release copies. The archived reports refer to the original working folders. They record what happened, and some temporary files and commands they name are no longer part of this package.

**To inspect without building**, unzip the scenes and open a copy in Blender 5.2.6 LTS with auto-execution disabled. The render files hide heavy objects in the viewport to save memory. Use the Outliner monitor toggles to enable the objects you need. For a fully visible project use `-edit` below. On the separate boy head, select `boy_head` and inspect Custom Properties. The poses are `up`, `oh`, `shut`, `smile`, `onset` and `laugh`.

## Download and check the files

Use Windows x64, PowerShell, Git, the GitHub CLI, Vite Plus with Node 22 or newer, pnpm, FFmpeg and ffprobe. Use a fresh folder. The commands keep all generated files beside the clone. The render scripts use Windows memory counters and NVIDIA OptiX.

```powershell
git clone https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6.git
Set-Location attempt-to-reproduce-a-video-gen-scene-with-opus-5-6
$work = "$($PWD.Path)-+personal/+ai/restore-2026-12-26"
New-Item -ItemType Directory -Path $work -ErrorAction Stop | Out-Null
gh release download v0.1.0 --repo raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6 --dir $work
Get-Content ./SHA256SUMS | ForEach-Object {
    $expected, $file = $_ -split '  ', 2
    if ((Get-FileHash -LiteralPath "$work/$file" -Algorithm SHA256).Hash -ne $expected) {
        throw "Missing or changed file $file"
    }
}
foreach ($name in 'blender-scenes','sound','snapshots','evidence') {
    tar.exe -xf "$work/$name.zip" -C $work
    if ($LASTEXITCODE) { throw "Cannot extract $name" }
}
```

## Test the tools and make a new mix

`vp env exec pnpm run setup` downloads the pinned Windows Blender from Blender's site and verifies the archive hash. The existing voice files are enough for a remix. You do not need to download the speech model.

```powershell
vp env exec pnpm run setup
vp env exec pnpm run doctor
vp env exec pnpm run test
$blender = "$($PWD.Path)-+personal/tools/blender-5.2.6-windows-x64/blender.exe"
Copy-Item -Recurse -LiteralPath "$PWD/projects" -Destination "$work/projects"
Copy-Item -Path "$work/sound/voice/*" -Destination "$work/projects/v05/sound/voice" -Recurse
vp env exec node "$work/projects/v05/sound/sound.mjs" "$work/remix/mix.wav"
ffprobe -v error -show_entries stream=channels,sample_rate,duration_ts,duration "$work/remix/mix.wav"
```

Expect stereo, 48,000 Hz and 579,840 samples per channel. The five tracks are under `remix/stems`. Edit [cues.json](projects/v05/sound/cues.json) in the working copy to change the timing.

## Check the head and build from source

Run one Blender job at a time. The first command checks the three boy files. The second saves two scenes for all six shots. The last renders three small stills from the saved scene. Each frame in the build list selects its entire shot. This is the v05 entry point. The package's older `build` and `smoke` commands serve the original pipeline.

```powershell
$flags = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1')
& $blender @flags --python "$PWD/boy/check.py" -- "$work/scenes/boy-head.blend" "$work/scenes/boy-look.blend" "$work/scenes/boy-laugh.blend"
& $blender @flags --python "$work/projects/v05/tests/film.py" -- "$work/build" '0,18,53,85,206,251' 1080 64 'mum,boy,dad,bird' -build -edit
& $blender @flags --python "$work/projects/v05/tests/open.py" -- "$work/build/film.blend" "$work/stills" '53,85,276' 540 16
```

Open `build/film-edit.blend` to edit. For a quick test use `'53' 540 16 boy -nohair -nothings -build -edit` in place of the six-shot arguments and use a separate output folder. For the isolated face experiment set `$env:HEAD = 'new2'` and run `& $blender @flags --python "$PWD/boy/view.py" -- "$work/heads" new '53,264,276' 640 32`. That test uses the old camera and placement data. Keep it separate from v05.
