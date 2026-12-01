# SoccerPros - "NES remaster" sprite style test

A style test for a chunky, classic NES-soccer look: bold dark outlines, two tones per colour,
light from the upper left, small blob shadow, 8 directions, smoother cycles. The proportions and
outline approach come from the free NES soccer asset pack. Bodies are bigger: about 18-22 px wide
and 27-30 px tall, versus about 16 px in the pack. Every look is made by palette swaps and overlays;
there is no art drawn for one player only.

## Files
```
style_test.json            frame sizes, counts, durations, origins, stride_m, slot table (summary of all anims)
<anim>/atlas.json          per-anim atlas (same field names as assets/CONTRACT.md)
<anim>/body.png            base body: bald, plain jersey, blob shadow     (rows = dirs, cols = frames)
<anim>/hair_<shape>.png    overlays: short, long, afro, spiky, mohawk     (bald = no overlay)
<anim>/headband_<shape>.png headband overlay that fits each hair shape (incl. bald)
<anim>/pattern_<p>.png     jersey pattern overlay: stripes, hoops, halves, sash   (plain = none)
preview_sheet.png, preview_ingame.png, run_8dir.gif, kick_slide.gif
tools/nes_rig.py           the posed 3D rig + slot quantiser + outliner (numpy + Pillow)
tools/nes_anims.py         key poses / timings
tools/build_sheets.py      rebuilds all source sheets + json (about 3 min on 2 cores)
tools/recolor.py           compose + recolour one look (Pillow only)
tools/previews.py          rebuilds the previews
```
Rebuild: `cd assets/sprites_nes/tools && python3 build_sheets.py && python3 previews.py`

## Animations (every animation has all 8 directions: E, SE, S, SW, W, NW, N, NE)
| anim | frames | frame_w x h | origin (feet) | ms per frame | notes |
|---|---|---|---|---|---|
| idle | 4 | 18 x 38 | 9, 32 | 260 200 260 200 | loop, subtle breathing (1 px bob) |
| run | 8 | 24 x 43 | 12, 35 | 70 x 8 | `stride_m` 2.3, `cycle: distance`, contact/pass/push/flight per step |
| kick | 7 | 26 x 44 | 13, 34 | 90 90 110 60 100 100 130 | approach, plant, back-lift, **contact = frame 3**, follow-through, recover, settle (right foot) |
| slide_tackle | 6 | 34 x 45 | 17, 33 | 90 60 50 140 140 160 | lunge, drop, **smear (frame 2)**, slide x2, get-up; `move_m` per frame |

Each animation uses one origin for all directions. The frames are taller than the body so that
spiky hair, mohawks, afros and the shadow fit. Sprites are made for **1:1 on the 16 px/m (x) /
12 px/m (y) pitch**. The run's planted foot moves 4.6 px per frame, so 8 frames = 36.8 px = 2.3 m.
At 12 px/m deep the vertical rows keep the same no-slide property.

**Scale recommendation:** draw sprites at a whole-number scale. 1 sprite pixel should be 2 device
pixels on phones (`imageSmoothingEnabled = false`). In the comparison in `preview_ingame.png`,
the new players are about the same height as today's.

## Slot table (exact RGB in every source sheet)
| slot | rgb | | slot | rgb |
|---|---|---|---|---|
| outline (also eyes) | 20,16,36 | | | |
| skin | 255,200,150 | | skin_s | 200,120,80 |
| hair | 255,230,0 | | hair_s | 190,140,0 |
| jersey | 255,0,0 | | jersey_s | 150,0,0 |
| jersey2 (pattern) | 0,120,255 | | jersey2_s | 0,60,150 |
| sleeve (upper arm) | 255,0,200 | | sleeve_s | 150,0,120 |
| forearm | 255,140,220 | | forearm_s | 170,80,140 |
| shorts | 255,255,255 | | shorts_s | 170,170,200 |
| socks | 0,255,255 | | socks_s | 0,150,160 |
| boots | 110,70,40 | | boots_s | 60,36,20 |
| headband | 0,255,0 | | headband_s | 0,150,0 |
| shadow (fixed) | 0,0,0 @ alpha 72 | | | |

`*_s` is the shade tone. `recolor.shade()` makes it automatically from any main colour
(x0.62 and slightly cooler; whites get a cool grey). Skins and hair use hand-picked pairs
(`SKINS`: pale, light, tan, brown, dark; `HAIRS`: black, dark, brown, blonde, ginger, grey,
white, blue, pink).

How the options map to slots:
* **Sleeves:** for short sleeves, `forearm` gets the skin tones. For long sleeves, `forearm` gets
  the sleeve tones. `sleeve` is the jersey colour by default; give it `jersey2` for contrast sleeves.
* **Patterns:** draw `pattern_<p>` over the composite, but **only where the pixel is
  jersey/jersey_s**. This lets hair that hangs over the shirt stay on top.
* **Hair:** pick 1 of 6 shapes and any hair colour. The **headband** is optional, comes in any
  colour, and has one overlay per hair shape so it hugs that shape.

Compose order (slot space, then one recolour pass):
`body -> hair_<shape> -> headband_<shape> -> pattern_<p> (jersey pixels only) -> recolour`

## Integration with the current loader (assets/CONTRACT.md)
Each `<anim>/atlas.json` uses the same fields as the current atlases: `frame_w`, `frame_h`,
`frames`, `durations`, `dirs` (same order), `origin[dir]`, `stride_m` + `cycle: "distance"` (run),
`sheets`, `ball_in_sheet: false`, `scale: 1`, plus `contact_frame`, `smear_frame`, `move_m`, and
`compose`.

Differences from the v3 atlases:
* There is no `cells` or head-anchor data, and no UV sheet. Hair and kit are pre-aligned overlay
  sheets on the same grid, so the loader composes once per player look into an offscreen canvas:
  4 small sheets per player.
* Slots are 2 tones (`mid` + `shade`) instead of 4. In the v3 recolour code, map `jersey` to
  `mid` and `jersey_s` to `shade`, and so on for each slot.
* There is no `travel`. The slide keeps the body on the origin, and the engine moves the player
  `move_m[f]` metres per frame (2.4 m in total).
* `scene_tilt` is not used: the projection is oblique (ground x 1, ground y 0.75, height 1).

## How the art is made
`nes_rig.py` builds a capsule/rounded-box body with 2-bone IK legs and poses it in 3D. It renders
in an oblique 3/4 view with 3x3 supersampling. Each pixel is snapped to one slot colour, and tones
come from the surface normal against a single upper-left light. It then adds a 1 px outline
(outside, plus between limbs that overlap at different depths), eyes, and stray-pixel cleanup.
Heads are tipped about 26 deg towards the camera so faces show in every direction. Hair and
headband overlays are pixel diffs between renders, so stacking them always reproduces the full
render exactly.
