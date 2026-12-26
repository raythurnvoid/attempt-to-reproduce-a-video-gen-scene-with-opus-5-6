# Can Opus 5.6 recreate 12 seconds of animation in Blender?

**We tried. We failed. Development is paused.** The hardest moment was a boy looking up at frame 53. We could build a 3D head, move its eyelids and light its skin. We couldn't make that look feel like the same child in the original. A second head improved his laugh and made parts of the earlier expression worse.

[Watch the six shots side by side](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/v05-early-comparison.mp4) · [Watch the last face test](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/laugh-normal.mp4) · [Download the project files](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/tag/v0.1.0) · [Resume from here](#restore-the-project)

**Frame 53, 2.12 seconds.** From left to right, the original, the shared face model and the new head made for this child. Look at the lower lids, the far eye, the mouth corners and the line from chin to neck. Both attempts failed this shot.

![At frame 53 the child looks up. The original and the two Blender attempts are shown at matching frames.](evidence/2-scene-F053.png)

**Frames 264 and 276.** Same order. The new head finally got the cheeks to lift as the eyes closed. That worked much better in a wide shot. The teeth still look like one white strip.

![Two frames of the laugh, with the original on the left and the new head on the right.](evidence/3-scene-F264-F276.png)

The **videos use a different order**. The silent six-shot preview shows our early rebuild above the reference. The [normal](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/laugh-normal.mp4) and [half-speed](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/laugh-half.mp4) loops show old, new, then original. They repeat the same 26 frames. No complete movie includes the last face test.

## What we tested

A challenge from a friend led us to try rebuilding the animation-only edit of [Kinder Pinguì, Sgobbi per gli addobbi](https://www.youtube.com/watch?v=ytbtS6SnLqc). Dad falls out of view. The family follows the decorations with their eyes. A camera move reveals Dad tangled on the floor. The penguin puts a star on him. The laugh only works if you can see everyone work out what happened.

The [brief](brief/MASTER-PROMPT.md) and its nine guides set a demanding target. Rebuild the cast, set, lighting, cameras and acting as editable 3D. Make new Italian speech, music, reactions and effects. Keep the timing. No tracing, premade characters, source pixels or original sound in the remake. The reference appears in comparison material.

| Shot | Frames at 25 fps | What to check |
| --- | --- | --- |
| 1 | 000–017 | Weight, box grip, release and falling decorations |
| 2 | 018–052 | The suspended ornaments and the wire |
| 3 | 053–084 | Upward gaze and the start of the reaction |
| 4 | 085–205 | Camera pullback, floor contact, penguin steps and pickup |
| 5 | 206–250 | Star placement and lights coming on |
| 6 | 251–301 | Surprise, closed smile, body lift, laugh and claps |

The target was 302 frames at 1920 × 1080, or 12.08 seconds. The source file in the release identifies the exact cut. The frame numbers start at zero.

**What this benchmark can tell you.** This is one project, December 21–26, 2026. Claude Opus 5.6 at xhigh led the build in T3 Code. Opus helpers worked on the set, sound and characters. GPT-6.3 Astra coordinated and reviewed the work. A human set the goal, watched previews, challenged the results and chose to pause. We used the Blender API, Node, FFmpeg and one RTX 4060 with 8 GB of graphics memory. The [study index](REFERENCES.md) lists the examples we collected. We didn't import their assets.

There were many turns, tool runs, corrections and interruptions. We have no reliable total for active hours, tokens or cost. We ran no competing model under the same conditions. This records what this team achieved on one fixed task. It cannot rank models or establish a limit for Blender.

## How we got here

| Stage | What we tried | What happened |
| --- | --- | --- |
| Setup | Render a bouncing ball in Workbench and check the pipeline. Test fibers, knit and warm light separately. | The tools worked. None of those tests asked whether a face looked alive in the film camera. |
| [v03 rough cut](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/v03-rough.mp4) | Get all six shots moving early, with timing sound at 360p. | Useful for cuts. The people looked artificial. The narrator's pitch, tone and synthetic effects distracted from the action. |
| [v04, withdrawn](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/v04-withdrawn-cut6.mp4) | Divide work by specialty. Refine faces, hair, cloth, light, set and sound. Produce a complete 1080p cut. | A later [audit](review/v04-audit.md) found points following source hair, lip and tree outlines. Some fits reached the saved heads. The cut broke the brief. We withdrew it. Keep it for comparison only. |
| v05 rebuild | Build fresh geometry, materials and animation. Keep [17 camera measurements and 36 room values](projects/v05/film/measure.json). Separate the build from the render. | We got an early full-length preview and 12 detailed stills. The faces, contact and sound were still open. The last source changes never went through a complete render and review. |
| Last experiment | Replace one boy's face and compare it with the previous version before changing the other two people. | One expression improved. Both heads failed the open-eyed close shot. We stopped here. |

## Why the faces failed

The first system built three heads from shared rounded forms. It moved the jaw, cheeks, smile and lids with separate controls. A mouth could open while the cheek stayed low and the eyelid pinched beside the nose. A change that helped a grin could spoil a quiet stare. More hair, freckles and softer light did little for that underlying shape.

For the last test we kept [A, the old model](boy/old/v05/film), and wrote [B, a separate mesh](boy/new2/child.py) with rings of edges around the eyes and mouth. The code generated 1,160 vertices. Six poses moved the face as a whole. We kept the old eyes, hair, body, clothes, set and light. The old skull still guides the hair roots and neck. The [first attempt](boy/history/a1) and [revised pose timing](boy/new2/timing.py) are here too.

| Moment | What we learned |
| --- | --- |
| F053 | The reviewer slightly preferred A. B has a pale rim projecting past the far eye, heavy jaw and rigid brows. Neither reads naturally. |
| F251–253 | B shows teeth too soon. The original has a small dark opening. |
| F254–262 | B closes lips and lids together, holds the smile through F257, shows teeth at F258 and opens into a laugh by F262. A grins with the eyes still partly open. |
| F255–258 | In the original the top gold button rises about 26 pixels at 1080p. In both attempts it stays level. The [body code](boy/old/v05/film/play.py#L619) fixes the boy in one place. Changing the mouth cannot fix that. |
| F264 and F276 | B won both stills. A looks older as the face folds. B still has an even band of teeth and a hole behind them in the mesh. |

[Plain heads and color](evidence/1-head-alone.png) · [Body movement](evidence/4-body-rise.png) · [Close details](evidence/5-faults-close.png) · [Builder's verdict](boy/my-verdict.md) · [Reviewer's original-only notes](review/boy-1-original-only.md) · [Blind comparison](review/boy-2-blind.md) · [Checked findings](boy/report.md)

We randomized the labels and saved a [hash](review/boy-2/key.sha256) of the [answer key](boy/key.json). The builder wrote a verdict before reading the review. The reviewer had seen earlier cuts. Both inspected the 26 frames in order and neither watched that test in continuous playback. F264 had been seen during tuning. Several things changed together, including head scale. At F053 A used 48 samples and B used 64. The test isolated a useful direction, but it cannot tell us which change caused the improvement.

The builder also estimated mouth and brow sizes from enlarged reference frames. Under our stricter rule against transferring measurements into the new face, B stays a study. Its timing covers shots 3 and 6. Dropping it into all six shots would lose other expressions.

## What went wrong in our checks

1. **We accepted technical progress too easily.** A valid movie has the right frame count. A working face control moves vertices. Our [pose check](boy/check.py) fails if the largest movement is under 2 mm. All six can pass while the face looks wrong. The human watching preview 2 caught a problem we should have treated as a reason to stop scaling up.
2. **We checked the origin of the geometry too late.** A file can contain only numbers and still trace the source. We should have reviewed where points came from when the first head was built. The [input checker](projects/v05/check/inputs.mjs) can reject known files and copies. It cannot explain how someone chose a number.
3. **We split the work before agreeing on one convincing performance.** Separate people could make progress on the set, voices and hair. They could also spend hours refining parts around a face that needed a new structure. One person needed to own the eyes, mouth, neck and shoulders through the entire motion.
4. **We judged too many stills.** The fixed button exposed a missing body movement. A face crop hid it. We needed a moving comparison at film size, then a close view to find the cause, then the same moving comparison again.
5. **We spent too long on variations of one method.** Low free memory, interrupted jobs and one GPU slowed feedback. They don't explain the jaw shape. In the [12-frame Cycles test](evidence/proof/full-detail-1/memory.txt), frames took roughly 12–48 seconds at 64 samples. Blender reached 8.33 GB of working memory. One GPU reading was 5,272 MiB. Those numbers describe that run only.

## Sound had its own failures

We wrote the score, effects and room sound in JavaScript. We generated Italian takes and reactions locally from descriptions of invented voices using [Qwen3 VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign), a quantized model and CrispASR. We adjusted timing, pitch and level. The [take list](projects/v05/sound/voice/takes.json) records the cuts. We did not clone the speaker.

In the [earlier w3 sync check](evidence/log/sync-w3.txt) the clap markers matched. The boy's laugh was 144 ms late and Dad's was 168 ms late. The detector found no matching picture event for four steps. That leaves four unknowns. The last voice selection uses G07 for several lines. It differs from w3. A successful remix only verifies that the files fit together. Pronunciation, pitch, the final syllable at the cut and the new sync still need a listening pass.

## Why we paused

We wanted a believable match to the original. After several days, we still couldn't show one child looking up and then laughing convincingly in the same design. The builder and the reviewing agent agreed on that failure. Repeating the approach on Mum and Dad or rendering another 302 frames would have left the main question unanswered. The useful result is a reproducible failure and a narrower test for a new approach.

## Restore the project

The [release](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/tag/v0.1.0) keeps large files outside Git. A clone alone contains the source, brief, reviews and selected pictures. No Git LFS client is needed.

| File | What it contains |
| --- | --- |
| [blender-scenes.zip](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/blender-scenes.zip) | Four editable Blender files. Open `scenes/six-shots-fd1.blend` for the earlier full scene. Open `boy-head.blend`, `boy-look.blend` or `boy-laugh.blend` for the separate later studies. |
| [sound.zip](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/sound.zip) | Raw and edited voice files, the older w3 mix and separate voice, reactions, music, effects and room tracks. |
| [evidence.zip](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/evidence.zip) | Twelve full-size renders, a six-shot contact sheet and both sheets of the 26-frame test. |
| [snapshots.zip](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/snapshots.zip) | The pv1 early preview and fd1 detailed render source trees with historical run records. |
| [reference.mp4](https://github.com/raythurnvoid/opus-5-6-blender-benchmark/releases/download/v0.1.0/reference.mp4) | The animation-only input for comparison. Keep it outside the build. |
| Five other MP4s | The linked rough cut, withdrawn cut, early v05 comparison and two laugh loops. |

**Which version to edit?** The [film source](projects/v05/film) is the paused version, h37 plus a later mouth timing edit called e152. The early moving preview used h18 with reduced hair. FD1 is an earlier detailed scene. Its cameras switch at 0, 18, 53, 85, 206 and 251. We removed local machine paths from release copies. The archived reports refer to the original working folders. They record what happened, and some temporary files and commands they name are no longer part of this package.

**To inspect without building**, unzip the scenes and open a copy in Blender 5.2.6 LTS with auto-execution disabled. The render files hide heavy objects in the viewport to save memory. Use the Outliner monitor toggles to enable the objects you need. For a fully visible project use `-edit` below. On the separate boy head, select `boy_head` and inspect Custom Properties. The poses are `up`, `oh`, `shut`, `smile`, `onset` and `laugh`.

### Download and check the files

Use Windows x64, PowerShell, Git, the GitHub CLI, Vite Plus with Node 22 or newer, pnpm, FFmpeg and ffprobe. Use a fresh folder. The commands keep all generated files beside the clone. The render scripts use Windows memory counters and NVIDIA OptiX.

```powershell
git clone https://github.com/raythurnvoid/opus-5-6-blender-benchmark.git
Set-Location opus-5-6-blender-benchmark
$work = "$($PWD.Path)-+personal/+ai/restore-2026-12-26"
New-Item -ItemType Directory -Path $work -ErrorAction Stop | Out-Null
gh release download v0.1.0 --repo raythurnvoid/opus-5-6-blender-benchmark --dir $work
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

### Test the tools and make a new mix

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

### Check the head and build from source

Run one Blender job at a time. The first command checks the three boy files. The second saves two scenes for all six shots. The last renders three small stills from the saved scene. Each frame in the build list selects its entire shot. This is the v05 entry point. The package's older `build` and `smoke` commands serve the original pipeline.

```powershell
$flags = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1')
& $blender @flags --python "$PWD/boy/check.py" -- "$work/scenes/boy-head.blend" "$work/scenes/boy-look.blend" "$work/scenes/boy-laugh.blend"
& $blender @flags --python "$work/projects/v05/tests/film.py" -- "$work/build" '0,18,53,85,206,251' 1080 64 'mum,boy,dad,bird' -build -edit
& $blender @flags --python "$work/projects/v05/tests/open.py" -- "$work/build/film.blend" "$work/stills" '53,85,276' 540 16
```

Open `build/film-edit.blend` to edit. For a quick test use `'53' 540 16 boy -nohair -nothings -build -edit` in place of the six-shot arguments and use a separate output folder. For the isolated face experiment set `$env:HEAD = 'new2'` and run `& $blender @flags --python "$PWD/boy/view.py" -- "$work/heads" new '53,264,276' 640 32`. That test uses the old camera and placement data. Keep it separate from v05.

## If we try again

1. Start with one original head sculpted by a character artist. Decide up front whether human sculpting fits the next benchmark. If the goal is code alone, run that as a separate test. Record who made the mesh and how.
2. Give one person responsibility for the whole performance. Build the eyelids into the face, close the mouth cavity and shape the cheeks, jaw and lips together. Check the front, profile and three-quarter views in plain gray and in the film light.
3. Use F053 and F251–276 for development. Reserve another open-eye angle and a blink for a reviewer who has not seen the work. Match the camera, scale and samples. Show full-body motion at normal and half speed, then the face crops. Require both the look and the laugh to pass before building the other faces.
4. Check the opening grip, the F084–085 cut and pullback, the penguin's feet, the star and the claps. Run [touch](projects/v05/tests/touch.py) and [deform](projects/v05/tests/deform.py) with each intentional fault described in their headers. Confirm each test catches its fault. Recheck the origin of the actual build inputs.
5. Render a cheap complete preview with the new mix. Listen through both edges, the narration and the reactions. Compare all five cuts both ways. Only then render a full export, reopen the editable scene, render one frame per shot, decode the movie and have a fresh reviewer watch and listen to the result.

This is an independent technical study. The original advertisement, characters, marks and soundtrack belong to their respective owners. Their presence here identifies the test material. No affiliation, endorsement or license to reuse those works is implied.
