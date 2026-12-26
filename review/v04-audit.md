# Traced shapes in the film code (audit of 26 Dec 2026, 04:15 UTC)

**Result: traced shapes ARE in the film.** They are in the installed code (merge/try105, projects/v04) and so in c140a, c156b, c161a and c163a. Only the unfinished curl test (`v04-faces/wave/lines_a.py`) is outside the film.

**How it was checked:** the comments in every .py file of try105 were searched, and the stored points of four film files and of the curl test were drawn as dots on the same upload frame (`v04/look/guides/*.png`, script `overlay.mjs`). Opened and looked at: Mum shot 1, Boy shot 3, Mum's lips F130, curl test. The dots follow the locks and the lip edge of the upload.
**Corrected at 04:25 UTC:** the first version of this file said that the saved head meshes were not checked. They are checked now and they are affected, see part C. **Decision of the manager:** no head, face expression, hair, skin tone or tracked head pose of version 04 goes into the delivered film. All six shots are rebuilt in `projects/v05`.

## A. Shapes that follow a line or an edge of the upload: to be replaced
| Shot | File | What |
|---|---|---|
| 1 | hair_mum11.py | Mum's hair lines, F006 (dots seen) |
| 1 | hair_boy1.py, hair_boy11.py | the Boy's hair lines, F006 |
| 2 | toss.py (REAR) | the path of the rear wire, "read from the upload" |
| 3 | hair_three.py | Mum's locks, "lines read in F066". Also used in shots 4 and 6 |
| 3 | hair_boy3.py, hair_boy33.py | the Boy's hair lines, F070 (dots seen) |
| 4 (1, 6) | hair_boy4.py | the Boy's front hair, F112 |
| 4 | hair_boy44.py, boy_tips.py | the Boy's hair lines, hairline and tips, F112 |
| 4 | mum_gasp.py | Mum's lip outline, lid edges and mouth, F130 (dots seen) |
| 5 | hair_five.py | Dad's hair lines, F222 |
| 6 | mum_laugh.py | Mum's mouth and lip lines |
| 4, 6 | setting.py tree_edge | outline of the tree, F120 and F262 |
| 1 to 6 | groom.py line 713 | the Boy: three locks of a fringe, "places read from the upload" |
| 1 to 6 | groom.py DAD_LINES, MUM_LINES | older hair lines, "read from strand lines in the reference" (found 04:13) |
| 1 | hair_mum11.py HUE and BANDS | lighter and darker places of the hair at F006, goes with the lines |

## B. Single places and colours read in the upload: decided (2026-12-26 05:21 UTC)
**Decision for all three points: out.** Version 05 uses none of these files. The only measured numbers it keeps are listed in part D under "What stays".
- Places of furniture, props, cushions, the light patches on the floor, body poses fitted to the outline of legs and shoulders (actors.py, room.py, setting.py, leftedge.py).
- Skin tone patches: up to about 100 soft patches in one list (mum_tones*.json, mum_far.json, tones_boy*.json, near_tones.py, mum_gasp.py), their strength worked out from the colour difference to the upload. No picture of the upload is stored in them.
- The corner mark (props.corner_mark): own strokes, but placed after an enlarged still. Its origin is not clear enough, so it is out. Version 05 gets new editable lettering.

## C. Heads, faces and head movement: also affected (checked 26 Dec, 04:15 to 04:25 UTC)
All paths start in `+ai/film-production-2026-12-21/`.

**1. The Boy's near head was fitted to 22 points of upload frame F053.**
1. `v04-faces/boy/points/near-053.json` (23 Dec 14:57): names of face places with their pixel in the upload and in our picture. The list of names is in `v04-faces/fit/POINTS.md`. It has the outline of the cheek, jaw and chin too.
2. `v04-faces/fit/fitface.py`: a solver. It moves the head form until our points lie on the upload points (`np.linalg.lstsq`).
3. `v04-faces/boy/fit-all.txt`, first line (23 Dec 14:58:27): "FIT boy_near_head F53: 22 points, far off before 9.8 px, with the new shape 4.0". The same file has F064 (28 points), F084 (27) and F262 (29), and the line "SHAPE largest moves (mm)".
4. `v04-faces/boy/edits/01.mjs` (23 Dec 15:03:18, five minutes later): types a new face form into `people.py` (table `BOY`, `loft`: width and depth of the face at 17 heights). This is how the fit got into the build code. The numbers were typed after reading the printed moves, there is no file import.
5. `v04-faces/merge/try105/make_head.py` builds the head from `people.py` and saves it as `heads/boy_near.blend` and `heads/boy_near.npz` (`people.save`). `people.load` puts that file into every film build.

**2. Mum and Dad: the same method.** Points: `v04-faces/mum/points/*.json` (F053, F064, F084, F112, F251) and `v04-faces/dad/points/F85, F206, F220, F245.json`. Results: `v04-faces/mum/fit-a.json` to `fit-d.json`, `v04-faces/dad/fit.json` and `fit-p.json`. Dad's own tests also read `fit/dump` (`dad/form.py`).

**3. Dad's head movement in shot 5 was solved from four tracked points** (nose, ear, hair, chin).
1. `v04/look/tracks5.json` (23 Dec 03:38:03): the path of the four points in the upload, frame by frame.
2. `v04/solvehead5.py` (03:40:02): solves turn and place of the head for F218 to F250.
3. `v04/look/head5rows.json` (03:40:06): the result, one row per frame.
4. `v04/edit182.mjs` (03:41:23): puts the movement into `shots.py`. Notes: `opus-production-notes.md` line 278.

**4. Head movement of all three people in shots 3 and 6** was solved the same way: `v04/solvehead.py`, `v04/edit187.mjs`, `v04/edit188.mjs`, stored frame by frame in `acting.json` (notes lines 287, 288, 340).

**5. Outline of Mum's hair:** `v04/crownfit.mjs` compares the top, left and right edge of her hair with the upload, `v04/edit403.mjs` put the result into `people.py` (function `crown`).

**What this means:** the files in every `heads/` folder, `people.py`, `mum_form.py`, `face_one.py`, all `hair_*.py`, all skin tone lists and `acting.json` are out.

## D. Per shot: what is out, what stays, and why (written 26 Dec 05:17 UTC, corrected 2026-12-26 05:21 UTC)
**Clean project:** `projects/v05`. It imports only `projects/lib/look.py` (general tools for shaders, lights and meshes, written before the upload arrived on 22 Dec 00:48) and its own files. It loads no picture, no .blend and no .npz of v01 to v04. **One exception for data:** `v05/film/measure.json` holds measured numbers that were first worked out for v01 (next line).
**What stays from the old work:** one table of single numbers: 17 cameras (6 numbers each: place x, y, z, tilt, turn, focal length) and 36 single room values. A room value is one coordinate, not a full corner: for example `sofaz` is the height of the sofa top, `army` the distance of the front of the sofa arm. The first version of this report said "39 corners", that was wrong. The table was copied by `clean-rebuild-2026-12-26/measure.mjs` from `v01/plan/cameras.json`. `v01/plan/solve_cameras.py` worked them out from one point per named corner. The brief allows camera and placement. No line, outline or patch is in this table.

| Shot | Out (old file and what it held) | New in v05 |
|---|---|---|
| 1 to 6, people | `heads/*.blend`, `heads/*.npz`, `people.py`, `make_head.py`, all `hair_*.py`, `groom.py`, `face_*.py`, `mum_*`, `dad_*`, `boy_*`, `tones_*`. See parts A to C. The shape keys of the old heads go out with them. | One head per person for all shots: `head.py` (named masses such as skull, cheek, chin, and 41 shape keys worked out from the jaw joint, lids and lips), `cast.py` (sizes), `hair.py` (grown on the scalp by direction and gravity), `person.py` (skin by place on the face: cheeks, nose, ears, lids, lips) |
| 1 to 6, clothes | `cloth_set.py`, `wear.py`, `make_clothes.py`, `cloth/` cache. No upload data was found in them. They still go out, because their bodies come from `actors.py`. | `wear.py`, `dress.py`, `hands.py`, `slipper.py`: bodies from joints, clothes from a real cloth run |
| 1 to 6, poses | `acting.json` (head places read frame by frame), `actors.py` lines 283, 288, 310 (legs and shoulders fitted to the outline in F112 and F120), `poses.py`, `ik.py`, `touch.py` | Joint tables in `wear.py` (POSE, LEGS). Few pose keys from the timing table of the brief |
| 1 to 6, penguin | `bird.py` lines 89 onward (border of black and white "measured on this body in the reference"), `shots.py` step table "read from the reference by feet and height", squash "read from the head height" | `bird.py` new: own body, own border rule, bones, feet that stay planted. Steps from the footwork table of the brief |
| 1 to 6, light | `light.py` lines 109 to 112 (sun stripes read in F120, F285), `setting.py` lines 200, 304, 524, 755 (shadows and tones painted as colour factors), `leftedge.py` line 42 (lamp power fitted to picture areas) | `light.py` new: lamps, one sun and a real plate with openings in front of it. No painted light |
| 1 to 6, camera | Nothing out in v01 to v03. In v04 the small path keys between the solved frames are not used. | The 17 measured cameras, soft curves between them |
| 2 | `toss.py` of all versions: paths "follow the reference by position and size", rear wire read from the upload | Will be thrown again by simple motion with own spin, checked against the timing table |
| 1, 3 to 6, room | `room.py`, `setting.py`: tree outline (room.py 456, setting.py 102), curtain colours by picture row (setting.py 144), pillow and chair corner fits (room.py 263 and 829, setting.py 1293) | `room.py` new: same named corners, own forms. The tree grows by rule |
| 1 to 6, corner mark | `corner-mark.png`: a picture drawn by `props.corner_mark` with own strokes, placed after an enlarged still. Its origin is not clear enough. | New editable text objects. Only place and size are measured |
| 1 to 6, sound | No upload sound was found in the stems. This is checked again before the new mix. | To be decided after that check |

**v01 to v03:** checked too. They load only `plan/cameras.json` and `corner-mark.png`. Their heads were typed by hand after looking at the upload, with no point file. They are not clean enough for this order either: the penguin's steps, the toss and the legs were read from the picture (`v01/shots.py` line 307, `v01/toss.py` line 1). Nothing from them is used.
**Limits of this list:** it comes from the files, their imports, their data and the work history. It is not proof by itself. The final proof is a build and a reopen that can read only the approved v05 files. That test is still to do.
