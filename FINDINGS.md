# Evidence from the Blender remake

[Read the project story](README.md) · [Download and restore the project](RESTORE.md)

The team tried to make an editable version of a Kinder Christmas ad. We count the first picture as frame 0. The video shows 25 frames every second. In the logs, F053 means frame 53, which appears 2.12 seconds after the start. The original video has 302 frames at 1920 × 1080 and lasts 12.08 seconds.

## The six shots

| Shot | Frames at 25 fps | What to check |
| --- | --- | --- |
| 1 | 000–017 | Weight, box grip, release and falling decorations |
| 2 | 018–052 | The suspended ornaments and the wire |
| 3 | 053–084 | Upward gaze and the start of the reaction |
| 4 | 085–205 | Camera pullback, floor contact, penguin steps and pickup |
| 5 | 206–250 | Star placement and lights coming on |
| 6 | 251–301 | Surprise, closed smile, body lift, laugh and claps |

The [animation guide](brief/ANIMATION.md) describes the action in each shot. The [study index](REFERENCES.md) lists the public examples collected for research. We didn't import their assets.

## Which files belong together?

- **First rough movie (v03).** The team used this low-resolution movie to judge the timing. A bouncing ball had already shown that the software could produce a video. Separate tests of wool, knit and warm light didn't say anything about how the actors would look.
- **Withdrawn movie (v04).** The [audit](review/v04-audit.md) lists the traced shapes. Use this movie only to understand the failure. The [input checker](projects/v05/check/inputs.mjs) can reject known files and copies. It cannot explain how someone chose a number.
- **Rebuild (v05).** This is the source to continue from. The team kept [17 measured camera positions and 36 room values](projects/v05/film/measure.json). The early preview and detailed stills came from different versions of the code. Their source folders in the release are called pv1 and fd1. The team did not finish checking the final code in isolation.
- **Separate face experiment.** The new boy's face appears only in the comparison pictures, short laugh videos and boy study files. The full scene still uses the first design.

## How we compared the boy's faces

The reviewer saw two versions labeled A and B. [A](boy/old/v05/film) used the same system as the adults. [B](boy/new2/child.py) used a surface made of 1,160 connected points, with rings around the eyes and mouth. The code moves the points into six different expressions. We kept the old eyes, hair, body, clothes, set and light. The old skull still guides the hair roots and neck. See the [first attempt](boy/history/a1) and the [later expression timing](boy/new2/timing.py).

| Moment | What we learned |
| --- | --- |
| F053 | The reviewer slightly preferred A. B has a pale rim projecting past the far eye, heavy jaw and rigid brows. Neither reads naturally. |
| F251–253 | B shows teeth too soon. The original has a small dark opening. |
| F254–262 | B closes lips and lids together, holds the smile through F257, shows teeth at F258 and opens into a laugh by F262. A grins with the eyes still partly open. |
| F255–258 | In the original the top gold button rises about 26 pixels at 1080p. In both attempts it stays level. The [body code](boy/old/v05/film/play.py#L619) fixes the boy in one place. Changing the mouth cannot fix that. |
| F264 and F276 | B won both stills. A looks older as the face folds. B still has an even band of teeth and a hole behind them in the mesh. |

[Plain heads and color](evidence/1-head-alone.png) · [Body movement](evidence/4-body-rise.png) · [Close details](evidence/5-faults-close.png) · [Builder's verdict](boy/my-verdict.md) · [Reviewer's original-only notes](review/boy-1-original-only.md) · [Blind comparison](review/boy-2-blind.md) · [Checked findings](boy/report.md)

We randomized the labels and saved a [hash](review/boy-2/key.sha256) of the [answer key](boy/key.json). The builder wrote a verdict before reading the review. The reviewer had seen earlier cuts. Both inspected the 26 frames in order and neither watched that test in continuous playback. F264 had been seen during tuning. Several things changed together, including head scale. At frame 53 Blender used 48 light samples per pixel for A and 64 for B. This can change the amount of visible noise. We cannot tell which change caused the improvement.

The builder also estimated mouth and brow sizes from enlarged reference frames. Under our stricter rule against transferring measurements into the new face, B stays a study. Its timing covers shots 3 and 6. Dropping it into all six shots would lose other expressions.

## Render speed and memory

We used Claude Opus 5.6 at the xhigh effort setting in T3 Code for the main build. The machine had one NVIDIA RTX 4060 with 8 GB of graphics memory. Low free memory and interrupted jobs slowed feedback. They don't explain the jaw shape. In the [12-frame Cycles test](evidence/proof/full-detail-1/memory.txt), Blender calculated 64 light samples per pixel. Each picture took roughly 12–48 seconds. Blender reached 8.33 GB of working memory. One graphics memory reading was 5,272 MiB. Those numbers describe that run only. We have no reliable total for active hours, tokens or cost.

## How we made the soundtrack

We wrote the score, effects and room sound in JavaScript. We generated Italian takes and reactions locally from descriptions of invented voices using [Qwen3 VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign), a smaller copy of the model run with CrispASR. We adjusted timing, pitch and level. The [take list](projects/v05/sound/voice/takes.json) records the cuts. We did not clone the speaker.

In the [timing check for the earlier soundtrack, called w3](evidence/log/sync-w3.txt) the clap markers matched. The boy's laugh was 144 ms late and Dad's was 168 ms late. The detector found no matching picture event for four steps. That leaves four unknowns. The latest code selects a different voice recording called G07 for several lines. It differs from w3. A successful remix only verifies that the files fit together. Pronunciation, pitch, the final syllable at the cut and the new sync still need a listening pass.

## If we try again

1. Start with one original head sculpted by a character artist. Decide up front whether human sculpting fits the next benchmark. If the goal is code alone, run that as a separate test. Record who made the mesh and how.
2. Give one person responsibility for the whole performance. Build the eyelids into the face, close the mouth cavity and shape the cheeks, jaw and lips together. Check the front, profile and three-quarter views in plain gray and in the film light.
3. Use F053 and F251–276 for development. Reserve another open-eye angle and a blink for a reviewer who has not seen the work. Match the camera, scale and samples. Show full-body motion at normal and half speed, then the face crops. Require both the look and the laugh to pass before building the other faces.
4. Check the opening grip, the F084–085 cut and pullback, the penguin's feet, the star and the claps. Run [touch](projects/v05/tests/touch.py) and [deform](projects/v05/tests/deform.py) with each intentional fault described in their headers. Confirm each test catches its fault. Recheck the origin of the actual build inputs.
5. Render a cheap complete preview with the new mix. Listen through both edges, the narration and the reactions. Compare all five cuts both ways. Only then render a full export, reopen the editable scene, render one frame per shot, decode the movie and have a fresh reviewer watch and listen to the result.
