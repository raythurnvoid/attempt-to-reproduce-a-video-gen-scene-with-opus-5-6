# We asked Claude Opus 5.6 to remake a 12-second Christmas ad

A friend challenged us to take a [Kinder Pinguì commercial](https://www.youtube.com/watch?v=ytbtS6SnLqc) and see how close we could get to the studio's animation using AI. We gave Claude Opus 5.6 the video and asked it to write code for Blender, a 3D animation program. We wanted an editable scene so we could move the camera or change a child's expression and play it again.

**We got a working 3D scene. We stopped because the family still looked unnatural.** Here's the same moment near the end of the ad. Dad has tripped over the Christmas decorations. The penguin in the ad puts the star on Dad's head. Now Dad is the Christmas tree.

| Original commercial | Our Blender remake |
| --- | --- |
| ![The family laughs as Dad sits tangled in lights with a star on his head.](evidence/original-family.png) | ![Our version of the family, penguin and Dad in the same room.](evidence/blender-family.png) |

Start with [the 12-second comparison (MP4 download, 4.8 MB)](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/v05-early-comparison.mp4). Our early animation plays on top and the original plays below. This preview is silent. The picture above comes from a later version with more detail.

## What did the AI actually do?

We supplied the [instructions](brief/MASTER-PROMPT.md), watched previews and pointed out problems. Claude wrote scripts that tell Blender how to build the room and characters, where to put the lights and how to move each character over time. We ran several copies of Claude so each could work on a different part, such as the room or the soundtrack. Another AI model, GPT-6.3 Astra, helped organize the work and compare the results with the ad.

We set two rules. The team had to build the 3D shapes from scratch, without tracing the video or importing ready-made characters. It also had to create new music, Italian narration and sound effects. We wanted viewers to recognize the same family and follow the joke at the same pace.

## How close did we get?

The [first rough movie](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/v03-rough.mp4) got all six shots in order. The faces looked stiff, the narrator's pitch sounded wrong and some effects sounded artificial. We spent days adjusting the characters, clothing, light and sound.

We then made a [full movie with sound](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/v04-withdrawn-cut6.mp4). We withdrew it. When we [checked how the shapes were made](review/v04-audit.md), we found that some scripts placed points along the outlines of the original hair, lips and Christmas tree. Joining those points in 3D still counted as tracing. We should have checked the first character before building the rest of the film.

We started over. We kept measurements for the camera and room, built new characters and made the silent comparison above. The people still looked wrong. We picked the boy for one last test because he has to look surprised in close-up and laugh a few seconds later.

## Why we built the boy's face twice

At first, Claude used the same code to build Mum, Dad and the boy. It changed the proportions for each person. Separate controls moved the eyelids, cheeks and jaw. The boy could open his mouth in a smile while his cheeks barely moved.

For the second attempt, Claude built a face just for the boy. It designed six expressions in which the cheeks, lips and eyelids move together. We compared both faces in the same two shots. We kept the eyes, hair, clothes and body. We also changed the size of the head, so we can't say which change helped most.

### When the decorations fly up

About two seconds into the ad, the boy looks up from his drawing. He's watching the ornaments Dad just threw into the air by accident.

**Left** is the original ad. **Middle** is the boy made with the same code as his parents. **Right** is the face built just for him.

![Three close-ups of the boy looking up at the ornaments.](evidence/2-scene-F053.png)

In the original, the lower eyelids blend into the cheeks. In the middle, the eyes look glassy and the chin ends in a flat edge. On the right, a pale ridge sticks out around the far eye. The jaw is wider and the eyebrows look painted on. The AI reviewer slightly preferred the middle picture. Neither face looked like a convincing child.

### When the family laughs

The original is on the left again. The middle shows the first design. The right shows the boy's new face. The two rows show moments about half a second apart.

![In the middle the boy opens his mouth very wide. On the right his cheeks lift as he smiles.](evidence/3-scene-F264-F276.png)

The second design showed teeth too early, while the boy was still surprised. Then his eyes and lips closed, his cheeks lifted and he opened his mouth to laugh. That looked closer to the original, though his teeth still formed one white strip.

[Watch the laugh in slow motion](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/laugh-half.mp4). In the video, the first design is on the left, the second is in the middle and the original is on the right. **Watch the top gold button on his shirt.** In the ad, the boy dips and springs up as he laughs. In both attempts the button stays level. We checked the [animation code](boy/old/v05/film/play.py#L619) and found that it held his body in one place. We'd been looking so closely at the face that we missed what the rest of his body was doing.

## Why our checks missed it

- We tested whether each expression moved the face. All six passed. To pass the movement check, just one point on the face had to move two millimeters. It couldn't tell us whether the boy looked happy.
- Claude judged its own work. We also asked GPT-6.3 Astra to compare the two faces without telling it which one was new. Astra had seen earlier versions of the film but said it couldn't confidently identify either face. Both examined 26 pictures from the laugh one by one. Neither watched the sequence play. The [reviewer](review/boy-2-blind.md) caught the missing bounce by comparing the shirt button across pictures.
- We checked when sounds started. In [one version of the soundtrack](evidence/log/sync-w3.txt), the claps lined up but the boy's laugh started 144 milliseconds late and Dad's started 168 milliseconds late. We changed some voice recordings after that. We never finished listening to the new soundtrack against the full animation.

## Why we stopped and what we'd try next

The new face improved the laugh and still failed the close-up. Claude had also estimated mouth and eyebrow sizes from enlarged pictures of the boy in the original ad. After the tracing problem, we'd decided to allow measurements for the room and camera only. That ruled out using this face in the film.

We paused before trying the same method on the parents. **There is no finished remake.** The last face test is separate from all the full-length videos.

Next time we'd start with one child and two short scenes. One person would be responsible for how his eyes, mouth, head and shoulders move together. We'd show both scenes at normal speed to someone who hadn't seen the work. We'd ask what the child is looking at, when he starts laughing and whether he looks like the same boy in both shots. We'd wait for convincing answers before building the rest of the family.

We ran this experiment from December 21 to 26, 2026. It took many rounds of human feedback and several AI assistants. We didn't repeat the experiment with another model leading the work, so this one attempt can't tell us how other models would do.

[Download the editable Blender files (832 MB)](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/download/v0.1.0/blender-scenes.zip) · [See the technical findings](FINDINGS.md) · [Restore the project](RESTORE.md) · [Browse all downloads](https://github.com/raythurnvoid/attempt-to-reproduce-a-video-gen-scene-with-opus-5-6/releases/tag/v0.1.0)

This independent experiment has no affiliation with Kinder or the studio. The original commercial and its characters belong to their respective owners.
