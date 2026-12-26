# Verify early, correct and verify again

Own the first check yourself. Make the smallest render that can expose the next expensive mistake. Check it while it is still cheap to change. Keep moving through the film without waiting for a human sign-off.

## Check the upload before building

Decode the attachment. Confirm the [format](MASTER-PROMPT.md), the first and last action, all five cut pairs listed below and the sound boundaries. Confirm the F053 eye positions and F120 star against the camera guide. Check the F053 sweater and F240 wall and shoulder samples. A source frame over itself should align exactly. If it does not, fix your import, timing or display conversion.

For a simple resize, compare in master coordinates. For a shifted start or changed frame rate, align by the actual cuts and time. If the uploaded edit or crop differs, map the landmarks and colors again before using them. If required shots are missing, request the complete attachment. Never force a different edit into these numbers.

## Use this loop at every stage

1. Save a version you can go back to. Decode the matching source frames. Line them up with your render by global frame, full picture area and aspect ratio. Use the same display conversion. Never stretch one face or crop away an error to improve a match.
2. Watch once at speed. Then compare side by side, switch back and forth and try a half-transparent overlay for position. Inspect a crop at full size for eyes, contacts, fiber edges and highlights. Keep comparison layers outside the render. Listen with the picture and once without looking. If you can only inspect stills, examine every frame in the risky range in order. Trace the eyes, feet, flipper tips and star for jumps or slides. If you cannot hear the sound, compare waveform timing and levels. Record playback or listening as unchecked until someone with access actually performs it. These partial checks cannot establish feel or sync on their own.
3. Pick the biggest mismatch a viewer would notice. State the likely cause. Change that cause first. For example, fix camera depth before changing head size, or fix a grip before adding blur.
4. Render the **same frames and short moving range** again. Put reference, old and new side by side. Check the frames leading into and out of the fix. Play at normal speed. Recheck every affected shot using the list below. Render a cheap matching view in each one. Replay any range where timing or contact could change. If only a camera changed, check that shot and the adjacent cuts. Keep the improvement only if all affected views still work. A smaller gap under a floating cone still fails.
5. If repeated edits fail, return to the last good version. Change approach or rebuild that part. Don’t spend a full render on top of a known major fault. Continue independent work. If genuinely blocked, name the failed frame, what you tried, the exact limit and what is unfinished.
6. Keep one short record per important correction. Give version, frame or range, mismatch, change and observed result. Keep the comparison image or short playback excerpt that shows it. Label anything untested.

## Cheapest useful checks in production order

| Stage | Render and inspect now | Visible or audible failure | Correct and repeat |
|---|---|---|---|
| First views | Flat shapes at F000, 017, 035, 053, 085, 093, 120, 206, 230, 251. Put all six shots on one sheet. Compare the F120 box edges with the bird in [ENVIRONMENT](ENVIRONMENT.md). | A head is the wrong size, the star is hidden or the pullback loses Dad. | Check framing, distance and depth against [CAMERAS](CAMERAS.md). Fix one camera or prop layer. Compare the same sheet and the moving pullback. |
| Cast | Plain heads at F000, 053, 070, 085, 120, 217, 240, 260 and 276. Turn off fine fibers. Check solid outlines, then eye targets and mouth corners. | Two faces look alike, the bird looks too round, the gaze misses, or the mouth appears to speak. | Check silhouette, proportions, lids and timing in [CHARACTERS](CHARACTERS.md). Replay F053–070, F214–240 and F251–270. Recheck the wide views. |
| Whole rough | Low-cost moving cut from first to last frame, with rough voice and cue track. Play muted and with sound. Inspect both frames around every cut. | Dad lands on screen, the idea reads late, the laugh starts early or a shot feels missing. | Restore the intended cut and holds in [ANIMATION](ANIMATION.md). Correct the gesture or sound underneath. Replay the entire cut. |
| Hands and props | Watch the box grip and snag at F000–013. Check the scissors, paper and pencil at F017 and F120, then as the hands lower at F251–260. Check the pencil grip up close at F053. | The box slips before it leaves view, a blade cuts through a finger or the pencil floats. | Check from the side. Fix the hand pose and keep the prop with its support. Replay the same ranges in the shot camera. |
| Weight and grip | Use the actual scene for F173–242. Step through the walk, pickup, cut, cone contact and release. Check all claps at F271–301. | Sliding foot, unsupported star or intersecting flippers. | Inspect a side view. Fix the planted support, the carrying surface and when it changes. Check again in the shot camera with final hair and down. Preserve the skipped lift at 205/206. |
| Materials | Full-size crops at F035, 053, 085, 120, 217 and 240. Add short strips F053–063, 215–224 and 273–285. | Plastic skin, fuzzy eye, drifting knit, disappearing cord, crawling feathers or star without planes. | Use [MATERIALS](MATERIALS.md). Change the broad shape or highlight first, then fiber detail and filtering. Check close and wide at speed. |
| Lighting | Compare the actual patches in [LIGHTING](LIGHTING.md). Use F240, 241, 247, 251 and 260 for the change. | The entire wall flashes, the sweater stays dark or the star remains lit in the wide. | Check color conversion first, then local spill, reflections and glow. Render the same crops. Play F238–262 with the cut. |
| Sound | Play the new timed rough mix against the whole cut before full rendering. Inspect the first impact, pause, lift, ping and final words on [AUDIO](AUDIO.md). | Effects mask the narrator, a cue feels too large or the ending clicks. | Adjust the sound, level, timing or edge. Compare old and new at the same volume. Listen through both boundaries again. |
| Finish | Inspect representative final-quality frames in every shot, then the whole film. Compare motion and reading order with [STYLE](STYLE.md). | Soft faces, noisy edges, stiff pauses, or small changes to a shared asset hurt another view. | Fix the most visible cause. Recheck its neighboring frames and every affected shot before the final export. |

## Decide when to move on

These are your own checks. Keep working on independent parts while fixing a fault.

- Before detailed modeling, confirm the upload and all six rough views. Keep the table, star, face sizes and empty space in the right places. Play F000–017, F018–052, F085–100 and F172–205 at the master rate. Check the snag, changing star size, camera retreat and planted toes. Fix the path, support or timing before polishing that part. Replay the same ranges against the upload.
- Before fine animation, make sure the joke reads muted and with the rough sound. Before skin and hair, confirm the plain heads work at rest, in shock and in laughter.
- Before detailed feathers and cloth, check the whole walk and all four claps. The star must stay supported from rug to head. The toe stays still relative to the rug during each plant. Only the cut skips the middle of the lift.
- Before the full render, inspect a finished still from each shot plus the light changes in [LIGHTING](LIGHTING.md). Check short strips at final settings, especially F215–224, F240–247 and F273–285. Look for flicker from noise removal, crawling fibers, sliding folds and shifting contacts. Only move on when the main differences are fixed and stay fixed in motion.

## Recheck shared work

Use S1–S6 from [ANIMATION](ANIMATION.md). Check the affected frames and their neighbors in every shot where the change can be seen. For example, after changing the topper compare F035, 120, 197, 206, 222, 230, 241 and 251.

| Change | Check |
|---|---|
| Dad’s body or top, or the penguin | S1, S4, S5, S6 |
| Dad’s face and hair | S4, S5, S6 |
| Jeans, slippers, box, table, rug and toy car | S1, S4, S6 where visible |
| Red and gold balls, caps and loops | S2, S4, S6 |
| Silver balls and green garland | S4, S6 |
| Mum, boy and their hand props | S1, S3, S4, S6 where visible |
| Gold topper | S2, S4, S5, S6 |
| Red tinsel, colored bulbs and cord | S1, S2, S4, S5, S6 |
| Sofa, tree and other furniture | S1, S3, S4, S5, S6 where visible |
| Room surfaces | All views where visible, including the ceiling and wall edge in S2 |
| Shared light, color handling, logo, sound or edit | Entire film |

Keep one base asset. If a change repairs one shot but spoils another, undo it. Match a documented change at a cut with a local pose or placement for that shot. Never use that to hide drift within a take.

## Measure only what helps

- Use the master’s coordinate system. If the preview is half size, multiply coordinates by two before comparing. Record a point’s horizontal and vertical difference. Compare visible widths as a fraction of the source width. Keep landmarks on the same anatomical feature.
- Suggested warning signs for clear, stationary views are a shift of about 1% of the picture width or height, or a size difference around 5%. These are review prompts, not source facts or a passing score. Use the actual frames for precise alignment. For faces, also inspect shifts over 5% of the visible head width. A smaller gap under the star or a one-frame blink can still ruin the shot. Use paths and edge envelopes on blurred movement.
- Match the actual frame and patch area before comparing color. Try flagging a difference over 10 levels in one 8-bit channel on a broad quiet patch. Inspect nearby pixels and the same surface elsewhere. A tiny glint, changing fabric or moving silhouette can cross that threshold for a good reason. Don’t optimize a whole-image similarity score.
- For planted feet and supported props, track the contact against its support, allowing for camera movement. Look for a widening gap, penetration, a sudden speed jump or a drifting shadow. For a held pose, step through nearby frames and look at hair tips, tinsel and knit. Distinguish intentional stillness from accidental repeated frames.
- In the edit, check F017/018, 052/053, 084/085, 205/206 and 250/251 separately. The grip and tinsel change at the fourth cut. The face, glow and low tinsel reset at the fifth. Compare each side to its own reference. Never smooth those changes across the cut.

**Hypothetical example.** In v02 at F093, Dad’s eyes are 65 pixels too far left. F085 and F120 already match. Moving the head would spoil both. Change the middle of the camera path. Render F085–120 again. In this example v03 brings the eyes within 8 pixels at F093, the bird still crosses at the right moment and the move plays smoothly. Save that before-and-after strip. These are example results only.

## Fresh eyes and full delivery

When the film first looks finished, give the whole draft and attached reference to a fresh independent GPT 6.3 Astra High critic. Let the critic form a view before reading your notes. Ask where the acting, framing, light, weight or sound first breaks the match. Ask for the worst visible mismatch, exact frames, evidence and a practical correction. Have the critic state what they actually viewed and heard.

Check the criticism against the clip. Fix valid issues in order of impact. Rebuild weak parts where needed. Repeat the loop on every affected shot and play the full corrected film. An expert opinion does not replace your own checks.

- **Clean master.** Export the [requested format](MASTER-PROMPT.md) at full resolution. Reopen and decode the actual MP4. Check dimensions, constant frame spacing, count, duration and the five cuts. Use the decoded MP4 for the final matched sheet. Compare both sides of each cut with the upload. Replay each corrected range. Check the glow and dark clothes again after encoding. Check for broken frames, unintended duplicates, missing frames, color shifts, compression damage and new flicker. Play it from beginning to end with audio. Listen for sync, clipping, channel changes and both edges. Fix and recheck the new export.
- **Editable project.** Include all scenes, assets, controls, animation, lighting and sound tracks. Reopen the project and render a named frame from each shot. Check that no media is missing and a frame can be revised independently. Include the full mix and aligned separate tracks.
- **Feedback copy.** Give the user a separate preview with version and global frame visible, a usable seek bar in a normal player and the same edit and audio. Keep labels clear of faces, props and logo. A note such as “v04 F229, cone floats above the hair” must lead directly to that frame. Keep the clean master free of review labels.
- **Evidence.** Include a small comparison sheet covering all shots, a short moving sample of the hardest correction with its version and frame range, the biggest before-and-after fixes, actual export readings and remaining differences. State exactly what was played, inspected as stills, measured and heard. A set of stills cannot verify playback. Audio levels cannot verify the listening experience. If playback or listening is unavailable, obtain a real check before claiming it passed.
