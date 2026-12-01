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

## Batch A: core locomotion and reactions
| move | frames | type | notes |
|---|---|---|---|
| idle | 8 | loop | athletic stance, breathing plus weight shift |
| walk | 10 | distance loop | `stride_m` 1.06 |
| jog | 10 | distance loop | `stride_m` 2.13 |
| sprint | 10 | distance loop | `stride_m` 3.5, lean 24°, speed lines in `fx.png` (for speed dashes) |
| backpedal | 10 | distance loop | travels backwards; `stride_m` from \|travel\| |
| jockey_R / jockey_L | 8 | distance loop | sideways shuffle (`travel_axis` y); row = direction to the ball |
| turn_R / turn_L | 8 | one-shot | 90° cut with planted feet fixed to the ground; `end_turn` ±2; `root_local_m` |
| first_touch | 10 | one-shot | ball arrives from ahead; inside-foot cushion on f5 (`contact`); control on f7 |
| crossed_stumble | 12 | one-shot | defender commits the wrong way (f2), slips (f5), flails, recovers hunched; `stun_until` 11; dust |
| stunned | 4 | loop | dazed sway with circling stars (`fx_over.png`, drawn **over** the body) |
| fall | 10 | one-shot | forward trip, face-down impact (f4) with dust; ends lying down; turned 35° on N/S rows |
| get_up | 10 | one-shot | from fall's last frame back to standing; turned 35° on N/S rows |
| beaten_spin | 12 | one-shot | defender spun 180°; `end_turn` 4; `stun_until` 9 |

## Authoring tools (added in Batch A)
* `tools/keys.py` provides:
  * `pose()`: base pose.
  * `interpolate()`: in-betweens from key poses, with easing (linear, in, out, inout, snap, hold).
  * `gait()`: distance-driven cycles where planted feet move exactly the body travel, so feet never slide.
  * `mirror()`: left/right mirror of a pose.
* `tools/author_a.py` writes the Batch A `moves/*.json`. Move JSON can also contain:
  * `root_local_px`: 2D root motion per frame.
  * `mirror_rows`: rows that use the mirrored pose, so the ball stays on the camera side.
  * `holds`: intentional still frames.
  * `cheat`: the 35° N/S body turn.
  * `travel_axis`: the axis a distance cycle moves along.
  * `atlas`: extra fields copied into the atlas (`end_turn`, `note`, ...).
* Pose keys added: `yaw` (body turn during a move), `stars` (fx_over), `speed` (speed lines).
* **Ball depth (owner's rule):** the ball is drawn at its true depth, with a 1 px dark outline. The QA `ball_hidden` check fails any move where the ball is fully hidden for 2 or more frames in a row. `crossover` and `powershot` still use the old `ball_on_top` cheat until they are reworked in Batches B and C.
* Build: `python3 tools/author_a.py && python3 tools/build3.py && python3 tools/qa3.py && python3 tools/previews3.py batchA`

### Batch A tweaks
* `jockey_R` / `jockey_L`: the body leans into the shuffle. On the E and W rows the move file has `row_mods` that roughly double the tilt and add lean.
* `crossed_stumble`: larger sideways weight shift (moved by the engine through `root_local_m`), with extra tilt on the E and W rows.
* `sprint`: on the S and N rows the speed lines are short streaks beside the hips and legs on both sides. Other rows keep the trailing streaks.

## Batch B: ball skills (ball at true depth)
| move | frames | type | events / notes |
|---|---|---|---|
| dribble | 10 | distance loop, `stride_m` 2.0 | `touch_R` 9; ball rolls ahead in the right lane |
| crossover | 12 | distance loop, `stride_m` 0.75 | push f0, ball crosses between the feet in **one frame** (f1/f7), receive f2/f8, cushion and set, push back f6 |
| stepover | 12 | one-shot | right leg circles over the ball (`fake` 4), plants outside (6), weight sells right, left foot takes it away (`touch_L` 8) |
| drag_back | 10 | one-shot, `end_turn` 4 | sole on the ball (`sole` 2), rolls it back past the right foot, hop, 180° turn |
| cruyff | 12 | one-shot, `end_turn` 4 | plant (1), fake shot (3), inside drag behind the standing leg (`touch_R` 4), 180° turn left |
| nutmeg | 12 | one-shot, 2 actors | feint (2), toe-poke (`touch_R` 4), `through_legs` 8; the attacker skips round. See `atlas.defender` below. |
| elastico | 12 | one-shot | outside push (`touch_R` 2), snap round the ball (5), inside drag back (`touch_R` 6), explode left |
| burst_cut | 10 | one-shot, `end_turn` -1 | inside touch (1), hard plant with dust (2), 45° burst left with speed lines (3) |
| shield | 8 | loop | side-on hold-up; left arm toward the opponent (the row direction); right sole rolls the ball |

`atlas.defender` (nutmeg) = `{anim: crossed_stumble, offset_local_m: [1.25, 0], facing: opposite, start_on_attacker_frame: 2}`.

**Ball choreography solver** (`ball_solve` in the move file): for each row, `build3.py` tries the smallest body turn (never more than 50° from the move direction) and/or the left-foot mirror of the move. It picks the first one that keeps the ball from being hidden 2+ frames in a row. The result is in `atlas.body_facing_deg` and `atlas.mirrored_rows`. Ball lanes sit just outside the feet (y ≈ ±4.5 to ±5.5) and cross the centre in a single frame.

**Known exceptions** (in the move file as `ball_hidden_allow`, which QA respects): on the **N row** only, the ball is behind the body for up to 2 frames in crossover and up to 3 frames in stepover, cruyff, nutmeg and elastico. Fixing that would need either a turn of more than 50° or an engine "x-ray" ball outline.

Build: `python3 tools/author_b.py && python3 tools/build3.py <moves> && python3 tools/qa3.py && python3 tools/previews3.py batchB`

## Batch C: passing and shooting (ball at true depth; the engine owns the ball after `release`)
| move | frames | contact = release | notes |
|---|---|---|---|
| short_pass | 8 | 3 | inside foot, small backswing; no N/S body turn |
| driven_pass | 9 | 4 | laces, body over the ball, low follow-through |
| through_ball | 9 | 3 | compact backswing, inside-laces, follow-through toward the target |
| lofted_pass | 10 | 5 | wide plant, lean back, foot under the ball, high finish |
| cross | 10 | 5 | open hips, inside-foot wrap, leg swings across the body |
| chip | 9 | 4 | lean back, toe stabs under the ball, almost no follow-through |
| powershot | 10 | 6 | plant squash (2), big backswing (3-4), smear (5), hop follow-through, landing squash. **Reworked: ball at true depth** |
| placed_shot | 9 | 4 | side-foot finesse, follow-through across the body |
| volley | 10 | 6 | side-on lean away; the dropping incoming ball is in `ball[0..6]` |
| header | 10 | `head_contact` 5 | crouch (1), spring, arch (4), neck snap (5), land squash (7) |
| throw_in | 10 | `release` 6 | ball over the head with both hands, arch (4), whip, both feet stay down |

* The ball rests exactly where the striking toe (or head) is on the contact frame; `author_c.py` computes it from the rig.
* `launch` gives a hint for the engine's ball after release: `speed_mps`, `elev_deg`, and sometimes `curl` / `spin`.
* New atlas field for every move with a ball: `ball_hidden[dir][f]` is true when the ball is fully covered by the body on that frame. The engine draws the ball's dark outline over the body ("x-ray").
* QA checks header contact against the head centre (within 7 px).

## Batch D: defending
| move | frames | events | notes |
|---|---|---|---|
| poke_steal | 10 | lunge 2, contact 4, steal_window [2,5], control 8 | jockey, load, lunge, toe-poke; the ball squirts back and **ends at the defender's feet**. Partner: `tackled` 1.0 m ahead, facing opposite, starts on f4 |
| tackle (slide, **updated**) | 10 | launch 2, smear 3, contact 4, release 5, steal_window [3,6], recover 8 | ball is fixed to the ground until the studs meet it (f4), knocked out to the side; dust; get up. `root_m` per frame. Partner: `tackled` at 2.5 m |
| intercept | 10 | read 1, spring 2, contact 5, control 7, steal_window [3,6] | springs sideways-forward into the passing lane (ball comes from the right), right boot stops it, lands and gathers; ball **ends at the defender's feet** |
| block | 9 | set 1, block_contact 4, release 5 | side-on, arms behind the back; the shot hits the thigh/hip and deflects up and wide |
| shoulder_charge | 10 | load 3, contact 4 | jog-planted feet (0.19 m per frame); right shoulder into the attacker alongside. Partner: `tackled` at [0.2, 0.9] m, same facing |
| clear_header | 10 | takeoff 2, head_contact 5, release 5, land 7 | deep crouch, big leap, sends the ball high and long (`launch` elev 50°) |
| tackled | 10 | impact 1, stun_until 8 | the attacker who loses the ball: jolt, stagger to the right, windmill, recover. `root_local_m` |

* For two-actor moves, `atlas.partner = {anim, offset_local_m [forward, right], facing (same | opposite), start_on_frame}`. Nutmeg still uses its older `defender` key, which has the same shape.
* `block_contact` is not a toe or head contact, so QA does not check it.

## Batch E: goalkeeper (`gk_*`; all moves wear gloves)
* **New slot `gloves` / `gloves_s`** (255,96,0 / 170,50,0), drawn as chunky 3x3 mitts. Set it with `recolor3` look key `gloves`. Keepers use their own kit colours through the normal jersey, shorts and socks slots.
* For hand catches and saves, QA checks the ball against the gloves: within 5 px of a wrist on `hand_contact` frames.
* **Dives use the sideways body turn** (`cheat: "side"`). On rows within 30° of E/W, where a dive would otherwise run straight up or down the screen, the keeper turns 50° toward the camera so the dive runs diagonally. Dives never use the mirrored version (`solver_no_mirror`), because that would flip the dive side.
* The ball held against the chest is behind the body on rows facing away. This is allowed through `ball_hidden_allow` and flagged per frame in `ball_hidden`, so the engine draws its x-ray outline.

| move | frames | events | notes |
|---|---|---|---|
| gk_ready | 8 loop | – | set position, on the toes, gloves up |
| gk_shuffle_R / _L | 8 loop | – | side-step along the line (distance cycle, `travel_axis` y) |
| gk_catch_low | 10 | kneel 2, hand_contact 5, secure 7 | kneeling scoop (long barrier) |
| gk_catch_chest | 9 | hand_contact 4, secure 6 | W-shape gloves, cushion step |
| gk_catch_high | 10 | takeoff 2, hand_contact 5, secure 7, land 8 | jump catch with the knee up |
| gk_dive_low_R / _L | 12 | push 2, hand_contact 5, land 7, secure 10 | full-stretch low dive, catch; chain `gk_get_up_R/L` |
| gk_dive_low_R_parry / _L_parry | 12 | hand_contact 5 = release, land 7 | low dive, palmed wide (`launch`) |
| gk_dive_high_R / _L | 12 | as low | flying dive at full height, catch |
| gk_dive_high_R_parry / _L_parry | 12 | as low parry | flying dive, palmed wide |
| gk_get_up_R / _L | 10 | standing 7 | from a dive's lying end pose back to ready |
| gk_punch | 10 | takeoff 2, hand_contact 5 = release, land 8 | two-fisted punch clear |
| gk_tip_over | 10 | hand_contact 5 = release | fingertip flick over the bar (`launch` 75°, backwards) |
| gk_throw | 10 | windup_peak 4, release 6 | overarm throw |
| gk_roll_out | 9 | release 5 | bowling roll along the grass |
| gk_goal_kick | 10 | contact 5 = release | long kick with run-up (25 m/s, 30°) |
| gk_smother | 10 | launch 3, hand_contact 5, secure 8, steal_window [4,6] | rush and spread at the feet. Partner: `tackled` 1.25 m ahead, facing opposite, starts on f5 |

## Batch F: celebrations, reactions, officials
* **Celebrations:**
  * `cel_knee_slide` (12): run, drop, knee slide with dust, roar.
  * `cel_fist_pump` (10): leap with a fist pump, land, pull the fist down.
  * `cel_airplane` (8, distance loop): arms out like wings, banking.
  * `cel_spin_point` (12): hop-spin 360°, then point to the sky.
  * `cel_huddle` (8, loop): team-hug jumping; place players about 0.6 m apart.
* **Reactions:**
  * `dejected` (8, loop): hands on the head.
  * `appeal` (10): palms up, shrug, point; the row faces the referee.
* **Officials:**
  * `ref_run` (8, distance loop).
  * `ref_whistle` (8): blow on f3, then signal.
  * `ref_card` (10): card shown from f5. Slot `card`: yellow or red through `look["card"]`.
  * `ref_point` (10): straight-arm point along the row.
  * `ar_flag_up` (8): flag raised, fluttering.
  * `ar_run` (8, sideways distance loop): flag down. Flag slots `flag` / `flag_s` = `look["flag"]` and `look["flag2"]`.
* **Props:** the card and the flag are drawn in the hand on top of everything (pose key `prop`).

See **INTEGRATION.md** for the engine checklist and the full move table.
