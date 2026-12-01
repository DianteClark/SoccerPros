# SoccerPros NES2 - simple, faceless NES-style players

This set is closer to the original NES soccer pack. Heads have no face, just a skin-coloured head
with a hair mass. Outlines are a solid 1 px, colours are flat two-tone (base + shade), and
proportions are chibi. The body is about 21-22 px tall at native size. **Draw the sprites and the
pitch at a whole-number 2x zoom** (1 sprite px = 2 view px); see `preview_ingame.png`.

## Animations (every animation has all 8 directions: E, SE, S, SW, W, NW, N, NE)
| anim | frames | frame w x h | origin (feet) | ms | notes |
|---|---|---|---|---|---|
| run | 8 | 18x34 | 9,29 | 65 each | contact squash, flight frames, big arm swing; `stride_m` 2.9, frames advance by distance |
| tackle | 7 | 36x37 | 18,28 | 70 110 60 45 120 120 170 | approach, crouch (anticipation), launch, **smear (f3)**, slide x2, get up; dust in `fx.png`; `move_m` per frame |
| crossover | 8 | 20x33 | 10,27 | 90 80 80 100 90 80 80 100 | ball moves R to L (f0-3) and back L to R (f4-7); `stride_m` 1.08 |
| powershot | 8 | 28x34 | 14,28 | 80 100 120 150 40 70 130 160 | approach, plant (squash), wind-up, hold, **smear (f4)**, **contact (f5)**, follow-through, landing squash |

Each folder contains these files:
* `body.png`: the bald base body with a plain shirt and the blob shadow. Rows are directions, columns are frames.
* `hair_<short|long|afro|spiky>.png`: hair overlays. Bald has no overlay.
* `headband_<shape>.png`: one headband per hair shape, including bald.
* `pattern_<stripes|hoops|halves|sash>.png`: shirt pattern overlays.
* `atlas.json`: frame size, frame count, durations, directions, origin and extras.
* `fx.png` (tackle only): literal-colour dust, drawn **under** the body.
* `ball.png` (crossover and powershot): the ball layer, one 40x40 cell per direction and frame, with its ground point at (20,26). Each cell already holds the ball's shadow and speed streak.
  * `atlas.ball[dir][f] = [dx, dy, h, front]` gives where the ball's ground point sits relative to the player's origin, in px.
  * `h` is the ball's height in px, already drawn into the cell.
  * `front` says whether to draw the ball after the body.

## Slot colours (`slots.json`, the same table as sprites_nes)
| slot | colour | shade (`_s`) |
|---|---|---|
| outline | 20,16,36 | – |
| skin | 255,200,150 | 200,120,80 |
| hair | 255,230,0 | 190,140,0 |
| jersey | 255,0,0 | 150,0,0 |
| jersey2 (pattern) | 0,120,255 | 0,60,150 |
| sleeve | 255,0,200 | 150,0,120 |
| forearm | 255,140,220 | 170,80,140 |
| shorts | 255,255,255 | 170,170,200 |
| socks | 0,255,255 | 0,150,160 |
| boots | 110,70,40 | 60,36,20 |
| headband | 0,255,0 | 0,150,0 |
| shadow | 0,0,0 at alpha 72 | – |

For short sleeves, `forearm` takes the skin colours; for long sleeves, it takes the sleeve colours.

**Order to compose a player:** fx → body → hair → headband → pattern (only over jersey/jersey_s
pixels) → recolour. The ball goes before or after the body, as its `front` flag says.
`tools/recolor2.py` does all of this; for example:
`python3 recolor2.py run out.png --look '{"jersey":"#d8312c","skin":"dark","hair_shape":"afro","hair":"black"}'`.

## Tools
* `tools/anims2.py`: the key poses, written as 3D joint targets with squash and smear ghost legs.
* `tools/puppet.py`: projects the joints with the pitch's 3/4 projection and draws each body part
  as a crisp pixel shape with its own outline, back to front. There is no anti-aliasing.
* `tools/build2.py`: rebuilds all sheets and atlases (about 10 s).
* `tools/previews2.py`: rebuilds the GIFs and the mock.

## Previews
* `run_8dir.gif`, `tackle_8dir.gif`, `crossover_8dir.gif`, `powershot_8dir.gif`: all 8 directions in a 4x2 grid at 3x.
* `moves_showcase.gif`: two contrasting kits and skin tones doing every move facing SE, at 4x.
* `preview_ingame.png`: an 858x396 view with the world at 2x.
