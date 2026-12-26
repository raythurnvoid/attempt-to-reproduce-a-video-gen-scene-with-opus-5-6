# Light and measured color

Build the daylight first. Match it without brightening the whole picture to imitate the Christmas lights. Use [CAMERAS](CAMERAS.md) for placement. A shifted face gives a false color error.

## Read the light

As a starting approach, try a broad warm key on the right, a softer room fill and a narrow cabinet light. Establish the base shadows first. Then add local light for the bulbs and topper. Tune by the images below. The clip does not reveal light powers or color temperatures.

- **F000 and F120.** A broad warm source comes from screen right near the curtains. Light grazes the tree, chair rail, boy’s cheek and the right planes of Dad’s head. Narrower patches cross the woven rug. Shadows extend left across the floor. Look for tight dark contact at the feet, box and balls, then softer edges farther away. Keep a little light in the sofa recesses.
- **F053 and F085.** Let one side of the face fall into a warm red-brown half shadow. Keep the nose and eyelid shadows soft enough to see the expression. Hair and ears pick up narrow highlights. The kitchen has muted olive and honey tones and a thin warm light under the cabinets. The blue-gray sofa and wall separate the warm skin and red knit. Don’t turn the entire room orange.
- **F035.** The ceiling stays pale and quiet behind the gold. Light and dark triangular faces define depth. Check reflections on the lower edges of the balls. The brightest highlights belong to the moving decorations.
- **F217.** The dark back stays just above black. The bib turns from a warm shadow into a softer pale edge. Read the eye against the cheek and the flipper against foliage. Keep the tree behind Dad softly lit and out of focus.
- **F240 onward.** Use the phase tables below. Add light to nearby surfaces and a soft halo near bright sources. A uniform exposure lift loses the dark room anchors. Keep the settled daylight after the bulbs dim.

## How to read the samples

These are measured final image pixels, including light, texture, blur, grading and video compression. They are **not base paint colors**. Coordinates are zero-based pixel centers measured from the top left at the master size. Each hex value is the median of each RGB channel in an 11 × 11 square, center ±5 inclusive. No scaling, overlay or smoothing was used for sampling.

The reference is limited-range BT.709 YUV 4:2:0. FFmpeg expanded the range and used the BT.709 matrix to make full-range 8-bit RGB. The values still follow the source’s video tone curve. They are neither linear light nor guaranteed to equal a browser’s sRGB screenshot. Convert your export the same way. Chroma sampling, encoding and different decoders can change small highlights. Compare broad areas and trends before individual numbers.

### Daylight and early color pass

Use F000 in the moving opener, F035 overhead, F053 for the reaction, F085 for Dad’s face, F120 for the settled wide and F217 for the unlit reach.

| F | Region | x,y | RGB hex |
|---|---|---|---|
| 000 | box | 1400,105 | `#9F6B49` |
| 000 | paper star | 280,742 | `#D03434` |
| 000 | wood | 790,737 | `#BE875D` |
| 000 | jeans | 1280,610 | `#404249` |
| 035 | ceiling | 478,760 | `#C8BEC1` |
| 035 | red ball | 350,341 | `#89010C` |
| 035 | lit facet | 845,334 | `#F1D7AF` |
| 035 | dark facet | 1031,240 | `#723E1C` |
| 053 | Mum shadow cheek | 498,364 | `#7D4140` |
| 053 | Mum lit forehead | 614,180 | `#DEBBB3` |
| 053 | red wool | 610,970 | `#971622` |
| 053 | cream band | 593,795 | `#BAA29A` |
| 053 | green tree | 540,813 | `#305038` |
| 053 | navy shirt | 1335,942 | `#22253F` |
| 053 | boy cheek | 1240,582 | `#9A574C` |
| 053 | boy near nose | 1316,529 | `#B27365` |
| 053 | sofa | 835,634 | `#596270` |
| 053 | cabinet | 936,185 | `#9E7C5E` |
| 085 | Dad shaded cheek | 1260,610 | `#AD6C62` |
| 085 | Dad lit cheek | 1554,604 | `#EFCABE` |
| 085 | Dad raised hair | 1380,238 | `#33292C` |
| 085 | Dad jacket | 1160,990 | `#751217` |
| 120 | rug shadow | 686,808 | `#70503E` |
| 120 | rug sun | 689,740 | `#EACBAC` |
| 120 | green chair | 1630,406 | `#534A3F` |
| 120 | tinsel | 1424,1035 | `#610E0B` |
| 120 | floor | 915,1045 | `#865648` |
| 120 | sofa arm | 1150,531 | `#707582` |
| 120 | wide bib | 835,615 | `#CFC5C3` |
| 120 | wide cap | 825,370 | `#261F25` |
| 120 | wide flipper | 721,627 | `#1F181B` |
| 217 | dark mantle | 636,625 | `#1E1620` |
| 217 | white bib | 782,815 | `#BBABAA` |
| 217 | cheek | 783,421 | `#CEC0BD` |
| 217 | flipper underside | 958,500 | `#8C7573` |
| 217 | dark flipper | 493,892 | `#1A1721` |
| 217 | cap | 683,336 | `#201A23` |

### Close view, local glow

These are fixed screen patches. The head and star still shift slightly. Compare the color response across the boundary, not a single surface point.

| Region | x,y | F240 before | F241 first glow | F247 strong glow |
|---|---|---|---|---|
| star | 1263,156 | `#CEA15F` | `#FADB96` | `#FDF1C2` |
| tree by star | 1153,118 | `#1E1D14` | `#483319` | `#A16E29` |
| red shoulder | 1065,927 | `#8B2123` | `#FB9B54` | `#FDB166` |
| cheek | 1326,631 | `#E9B5A8` | `#EBB9AC` | `#EABAAA` |
| wall | 84,351 | `#808898` | `#808898` | `#818997` |

The shoulder and star jump from F240 to F241. The shoulder is near its bright level by F244. The halo on the tree continues to grow through F247. Dad’s cheek changes just a little. The far wall barely changes. The tree catches the soft spread around the star. If the shoulder stays dark under a bright bulb, fix the nearby light response. If the wall changes as much as the shoulder, reduce the global lift or spread. If the star becomes a white blob, restore the gold outline and keep the bloom close.

### Wide return

| Region | x,y | F251 bright bulbs | F260 after fade |
|---|---|---|---|
| star | 1387,179 | `#CD9E64` | `#BC864E` |
| chest | 1355,571 | `#FCBF74` | `#83271F` |
| jeans | 1502,853 | `#C1B8B0` | `#2C3642` |
| rug | 1409,962 | `#E7AB7E` | `#694839` |

The star is metallic again at the cut. The bulbs still wash the chest, jeans and rug. The chest stays bright through about F256 and drops quickly over F257–260. Check where the colored reflections and the dark jeans become visible again.

## Correct early

First render small full views of F053, F120 and F217. Compare the shadow side of each face, pale knit or down, and background. Squint or check grayscale. If all shadows crush, inspect the display conversion, fill and exposure. If only Dad is flat, check his angle to the light and the bounce near his face. If only the shirt is wrong, correct that material. Change one cause at a time.

Then render full-size crops at the listed coordinates. If a patch falls off the intended object, correct the framing first. Recheck the same patches, nearby frames and every shot using that light. Play F238–262 with the cut intact. Follow [QUALITY](QUALITY.md) before committing to the full render.
