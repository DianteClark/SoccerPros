# SoccerPros NES3: the "fool-proof" NES style

The players are simple, faceless and chunky, with a solid 1 px outline and flat two-tone colour. The look is based on the NES soccer pack. These rules make every frame clean in all 8 directions without fixing directions one at a time.

## Style rules (and why every angle is safe)
| rule | why |
|---|---|
| Body about 24 px tall: head 9 px wide, torso about 6 px, legs 8 px. Drawn at a whole-number **2x** in game. | Big enough for 3 px legs plus outline, small enough to stay NES-chunky. |
| **Joints snap to whole pixels** before drawing. | No half-pixel wobble between frames. |
| **Fixed brushes**: legs 3x3, arms 2x2, boots 3x2, drawn along straight lines. | Limbs keep the same width at every angle, so there are no 1 px slivers or ragged diagonals. |
| **Head templates**: 9 px heads with hair (short, long, afro, spiky, bald), baked once per facing and pasted on a whole pixel. Faceless, flat skin. | Heads never deform or wobble. |
| Every body part (each leg, each arm, torso, head) gets its **own 1 px outline**, painted from back to front. | Overlapping limbs always have a separating line. |
| **Hero limbs**: the kicking, sliding or touching leg is always drawn over the body (`front` in the keyframe file). | A swing on the far side of the body is never hidden; this fixes the weak side-on and W wind-ups. |
| **Anti-foreshortening**: one-shot actions within 30° of N or S turn the body 35°, toward the side that puts the right leg nearest the camera. The engine still moves the player along the move direction (`body_facing_deg` in the atlas). | Swings never point straight at the camera. |
| The **slide is a flat, wide pose**: lying almost on the back, arms spread, sliding leg long. Smear frame uses ghost legs. | The slide reads as low and wide even when coming toward the camera. |
| **The ball is never hidden** (`ball_on_top`): before contact it is drawn over the body. The crossover ball path also leaves the body's outline on both sides. | Dribbles read in every direction, N included. |
| Shading: base colour plus the shade colour on the right-most column, light from the upper left. Hair is two-tone; heads are flat skin. | Flat and predictable, with no noisy shading clusters. |
| Cleanup: no colour pixel touches empty space (the outline is closed), no lone colour pixels, a 1 px colour speck boxed in by outline becomes outline, shirt patterns have no lone pixels and the collar rows stay plain. | Enforced by the QA script below. |
| No shadow in the sheets. The engine draws `shadow.png` at `atlas.shadow[dir][f]` = `[dx, dy, width]`. | Matches the engine's job. |

## Moves (all 8 directions; right foot; mirror for left-footers)
| move | frames | cell | origin | events | travel |
|---|---|---|---|---|---|
| run | 8 | 22x39 | 11,32 | – | `stride_m` 3.26 (frames advance by distance) |
| tackle | 7 | 36x40 | 18,29 | smear 3, ball_contact 4, recover 6 | `root_m` / `root_px` per frame (2.7 m in total) |
| crossover | 8 | 26x38 | 13,30 | touch_R 0, receive_L 3, touch_L 4, receive_R 7 | `stride_m` 1.21; `ball` in every frame |
| powershot | 8 | 28x38 | 14,29 | plant 1, windup_peak 3, smear 4, contact 5 | `root_m`; `ball` up to contact, then `null` (engine launches it: `launch` speed and elevation) |

Each move folder contains:
* `body.png`: rows are directions E, SE, S, SW, W, NW, N, NE; columns are frames.
* `hair_<short|long|afro|spiky>.png`: hair overlays.
* `headband_<hair>.png`: one headband per hair shape, including bald.
* `patterns/<stripes|hoops|halves|sash>_<hair>.png`: one shirt-pattern overlay per hair shape, because hair outlines change which shirt pixels show.
* `fx.png` (tackle): dust in fixed colours, drawn under the body.
* `atlas.json`: frame size, frames, durations, directions, origin, events, ball, shadow, root motion and stride.

Shared files: `slots.json` (the same slot table as NES2), `ball.png` (5x5, 2 roll frames), `shadow.png`.

**Order to compose a player:** fx → body → hair_h → headband_h → patterns/p_h (only over jersey and jersey shade pixels) → recolour. Then draw the ball at `[dx, dy - h - 2]`. `tools/recolor3.py` does the compose and recolour.

## Workflow
* `moves/<move>.json`: **the keyframe files.** Each frame lists pelvis, lean, twist, roll, squash, foot targets (R/L), arm angles, `front`, ghost legs, ball and dust. Edit these and rebuild.
* `tools/build3.py`: builds every sheet and atlas (about 15 s). `tools/qa3.py` runs the checks and writes `qa_report.txt`; it exits with an error if any hard check fails. `tools/previews3.py` builds the GIFs and the mock.
* `overrides/<move>/<dir>_<frame>.png`: hand-edited body frames in slot colours, the size of one cell. The build uses them in place of the generated frame, and the overlays still apply on top.

## QA: every frame, every direction, 30 hair/headband/pattern combinations
| check | rule | result |
|---|---|---|
| gap | outline closed around every colour pixel | 0 |
| border | nothing touches the cell edge | 0 |
| stray | no lone colour pixels | 0 |
| static | no two frames in a row with the same silhouette | 0 |
| contact | ball centre within 3.6 px of the toe on contact and touch frames | 0 failures |
| slide | planted toe holds still to within 1 px on distance cycles | 0 |
| sliver | 1 px specks boxed in by outline; reported, not a failure | under 0.02 per frame-combination |

## Previews
* `run_8dir.gif`, `tackle_8dir.gif`, `crossover_8dir.gif`, `powershot_8dir.gif`: all 8 directions at 3x. The engine's part is simulated: shadow, root motion, and the ball after contact.
* `moves_showcase.gif`: two contrasting kits doing every move facing SE, at 4x.
* `preview_ingame.png`: an 858x396 view drawn at 2x.
