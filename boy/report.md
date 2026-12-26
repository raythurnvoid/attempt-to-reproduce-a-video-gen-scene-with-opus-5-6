# Report of the Boy face test

Time: 2026-12-26T19:10:37Z. A in the blind review = old head (h37). B = new head (new2).

**Result: not passed.** The new way works for the laugh. It does not work yet for the open-eyed look in F053 and F251 to F253. No rollout to Mum or Dad.

## Verdicts
| Question | Reviewer (blind) | Builder (written before I read the review: boy/my-verdict.md) |
|---|---|---|
| F053, convincing child | old no, new no | old no, new no |
| F053, closer to the upload | old, small difference | old is closer in freckles, new softer |
| Laugh, convincing child | old no, new yes | old no, new yes |
| F264 and F276, closer | new, large difference | new, clearly |
| Acting F251 to F276 | new, large difference at the start, small after F262 | new from F254, old closer at F251 to F253 (mouth) |
| Use it for the other people | neither yet | not yet |

## What I checked in the review
- Body jump, true for both heads. In the upload the Boy dips at F255 and springs up until F258: his top button rises by about 26 film pixels. In ours it stays in place. Cause: `play.py:620` gives his body one fixed place for the whole shot, only chest and head turn. I had not listed this. Picture: proof/4-body-rise.png.
- From F257 to F262 our head tips up while the upload comes down, true. The head keys go from 8 to 3 degrees.
- Pale raised lid edge in F053, also past the face at the far eye, true. Picture: proof/5-faults-close.png.
- Black shape behind the teeth, true. The last loop of the mouth in child.py has no end wall, so one looks through a hole.
- White teeth strips at F251 to F253, true, also on my list.

## What was played
Nobody saw it move. The reviewer and I looked at stills: all 26 frames F251 to F276, F053, and the enlargements. normal.mp4 has 104 pictures at 25 per second, half.mp4 has 52 at 12.5.

## Limits
- Four looks were used inside the first attempt, then one correction. The correction changed several small things at once (brows, lids, nose, lips, teeth, freckles, head size in the wide view from .98 to .93).
- I had seen F264 and the turned laugh of attempt 1 before the correction, and an enlarged upload F264. So F264 is not a fully untouched check.
- I judged sizes by eye in enlarged upload pictures and typed them as millimetres (width and opening of the mouth, height of the brows). No outline was followed and no script reads upload pixels for the model.
- Reused from h37: hair, eyeballs, body, clothes, room, camera, lamps. The old plain head is still built as a hidden helper for the hair roots and the height of the neck.
- The scene pictures show only the Boy and the room, without motion blur. The new F053 has 64 samples, the old one 48. All other pairs have the same settings.
- The side view has no upload picture beside it.
