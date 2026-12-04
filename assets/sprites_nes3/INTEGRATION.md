# NES3 sprite set: integration guide

There are 243 moves under `assets/sprites_nes3/<move>/`. Each move has all 8 directions, and every one passes `tools/qa3.py` (results in `qa_report.txt`).
Every number below comes from that move's `atlas.json`, which is the source of truth.

## 1. Sheets and drawing
* **Sheet layout:** rows are directions `E, SE, S, SW, W, NW, N, NE`, columns are frames. Each cell is `frame_w` x `frame_h`.
* **Placement:** `origin[dir]` is the feet / ground anchor. Draw the cell at `player_pos - origin`.
* **Scale:** draw at a whole-number **2x**: 1 sprite px = 2 view px, and the pitch is 32 view px per metre across and 24 down. Sprites are authored at 16 px/m across and 12 px/m down.
* **Layer order for one player:**
  1. Shadow: `shadow.png` stretched to `shadow[dir][f]` = `[dx, dy, width]`, relative to the origin.
  2. `fx.png` (dust, speed lines; final colours), drawn **under** the body.
  3. Ball, if `ball[dir][f][3]` (front) is false.
  4. Composed body.
  5. Ball, if front is true.
  6. `fx_over.png` (stars, final colours).
  7. If `ball_hidden[dir][f]` is true, draw the ball's dark outline over the body (x-ray).
* **Composing the body** (once per player look and move, kept offscreen), all in slot colours:
  1. `body.png`
  2. `hair_<shape>.png` (no layer for bald)
  3. `headband_<shape>.png`, only if the player wears one
  4. `patterns/<pattern>_<shape>.png`, applied only over pixels that are exactly the `jersey` or `jersey_s` slot colour
  5. Recolour every slot RGB. `tools/recolor3.py` is the reference implementation.
* **Slots** (`slots.json`): `skin, hair, jersey, jersey2, sleeve, forearm, shorts, socks, boots, headband, gloves, card, flag`, each with an `_s` shade tone, plus `outline`.
  * Short sleeves: `forearm` takes the skin colours. Long sleeves: `forearm` takes the sleeve colours.
  * Keepers use `gloves`. The referee's card uses `card` (yellow or red). The assistant's flag uses `flag` / `flag_s` as its two check colours.
  * Referees and keepers use the normal kit slots in their own colours.

## 2. Directions, body turns, mirroring
* **Mirroring for left-footers:** all sources are right-footed. Flip the sheet horizontally and swap rows E<->W, SE<->SW, NE<->NW.
  * Flip `origin.x`, `ball.dx`, `shadow.dx` and the screen-x of `root_px`.
  * Swap `_R`/`_L` move pairs (jockey, turn, gk_shuffle, gk dives, gk_get_up).
  * Event names stay the same.
* **`body_facing_deg[dir]`:** some rows show the body turned away from the row direction, for readability. Only the drawing changes; move the player along the row direction as usual. The turns are:
  * 35° on N/S rows for shots and tackles.
  * 50° on E/W rows for keeper dives.
  * Ball-choreography turns of up to 50°.
* **`mirrored_rows`:** on these rows the left-foot version of the move is used so the ball stays visible. These rows are already baked into the sheet; there is nothing to do except swap any foot-specific logic.
* **`end_turn`:** the player's facing after the move is `dirs[(i + end_turn) % 8]`.

## 3. Moving the player
* **Distance loops** (`cycle: "distance"`): `frame = floor(dist / stride_m * frames) % frames`. Planted feet then never slide.
  * `travel_axis: "y"` means the move travels sideways, to the facing's right (jockey, gk_shuffle, ar_run). The `_L` versions, or the frames played in reverse, go left.
  * backpedal travels backwards.
* **`root_m[f]`:** metres to move along the row direction when frame f starts.
* **`root_local_m[f]`:** `[forward, right]` metres to move when frame f starts, relative to the row's facing.
* **`root_px[dir][f]`:** the same movement already converted to screen px for each row.
* **`durations`** are ms per frame for one-shots and idles. Distance loops ignore them.
* **`holds`:** intentional pauses. A repeated frame there is deliberate.

## 4. Ball
* **`ball[dir][f]`:** `[dx, dy, h, front]` or `null`. dx/dy is the ball's ground point relative to the origin in px, and h is its height in px. Draw `ball.png` (5x5, roll frame `f % 2`) centred at `(dx, dy - h - 2)`.
* **`null`** means the engine owns the ball on that frame.
* **Who owns the ball:** see `ball_owner` in the atlas.
  * Kicks, headers and throws: the anim draws the ball up to `release` (or `contact`). The engine takes over from the next frame and uses `launch` (`speed_mps`, `elev_deg`, plus optional `curl`/`spin`/`direction`).
  * Incoming balls (first_touch, volley, header, intercept, block, keeper catches and dives): line the engine's incoming ball up with `ball[0..contact]`.
  * Steals (poke_steal, intercept, gk catches and smother): the ball ends at the player's feet or in the gloves.
* **`ball_hidden[dir][f]`:** the ball is behind the body and fully covered on that frame, so draw its outline over the body. These frames are deliberate and recorded in each move's `ball_hidden_allow`: mostly N rows, and balls held against a keeper's chest.

## 5. Events (frame indices, 0-based)
`contact`, `release`, `touch_R`/`touch_L`/`receive_R`/`receive_L` (lists), `head_contact`, `hand_contact`, `block_contact`, `steal_window` [first, last], `stun_until`, `secure`, `control`, `plant`, `windup_peak`, `smear`, `land`, and others. They are listed per move below.

## 6. Two-actor moves
`partner` (nutmeg uses the older key `defender`) = `{anim, offset_local_m [forward, right], facing same|opposite, start_on_frame}`.
* Place the partner at the main actor's origin plus the offset, rotated into the row direction.
* Play `anim` from `start_on_frame` on the partner's row: the opposite row (`dirs[(i+4)%8]`) or the same row.
* Sort the two players by ground y each frame.
* nutmeg: the ball passes between the defender's feet on f8. Draw it after the defender's far leg.

## 8. Move list

### Locomotion & idle

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| idle | 8 | 22x35 (11,29) | loop | - | - | - |
| walk | 10 | 20x37 (10,29) | loop, distance `stride_m` 1.062 | - | - | - |
| jog | 10 | 22x37 (11,30) | loop, distance `stride_m` 2.125 | - | - | - |
| run | 8 | 22x39 (11,32) | loop, distance `stride_m` 3.255 | - | - | - |
| sprint | 10 | 30x38 (15,31) | loop, distance `stride_m` 3.5 | - | - | `fx.png` |
| backpedal | 10 | 22x36 (11,29) | loop, distance `stride_m` -1.125 | - | - | - |
| jockey_R | 8 | 24x37 (12,29) | loop, distance `stride_m` 0.75 | - | - | - |
| jockey_L | 8 | 24x37 (12,29) | loop, distance `stride_m` -0.75 | - | - | - |
| turn_R | 8 | 26x37 (13,30) | one-shot, `root_local_m`, `end_turn` 2 | plant 1, pivot 3 | - | - |
| turn_L | 8 | 26x37 (13,30) | one-shot, `root_local_m`, `end_turn` -2 | plant 1, pivot 3 | - | - |
| first_touch | 10 | 26x36 (13,30) | one-shot | contact 5, control 7 | anim until control | - |

### Reactions

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| crossed_stumble | 12 | 30x39 (15,30) | one-shot, `root_local_m` | commit 2, slip 5, stun_until 11 | - | `fx.png` |
| stunned | 4 | 30x37 (15,31) | loop | - | - | `fx_over.png`; wider sway (batch M) |
| fall | 10 | 48x48 (24,30) | one-shot, `root_m` | impact 4, down 6 | - | `fx.png`; turned rows S/N |
| get_up | 10 | 48x47 (24,29) | one-shot | standing 8 | - | `fx.png`; turned rows S/N |
| beaten_spin | 12 | 28x35 (14,29) | one-shot, `root_local_m`, `end_turn` 4 | stun_until 9 | - | `fx.png` |
| tackled | 10 | 32x37 (16,30) | one-shot, `root_local_m` | impact 1, stun_until 8 | - | `fx.png` |
| dejected | 8 | 22x36 (11,30) | loop | - | - | - |
| appeal | 10 | 28x38 (14,31) | one-shot | plead 4, shrug 5, point 8 | - | - |

### Ball skills

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| dribble | 10 | 22x38 (11,30) | loop, distance `stride_m` 2.0 | touch_R [9] | anim | mirrored rows NW/N |
| crossover | 12 | 26x39 (13,29) | loop, distance `stride_m` 0.75 | touch_R [0], receive_L [2], touch_L [6], receive_R [8] | anim | turned rows NW/N/NE |
| stepover | 12 | 32x43 (16,32) | one-shot | fake 4, plant 6, touch_L [8] | anim until f11 | `fx.png`; mirrored rows W/NW/N; turned rows S/NW/N/NE |
| drag_back | 10 | 26x36 (13,29) | one-shot, `root_local_m`, `end_turn` 4 | sole [2], pull 3, turn 6 | anim | mirrored rows SW/W/NW; turned rows S/N |
| cruyff | 12 | 26x36 (13,29) | one-shot, `root_local_m`, `end_turn` 4 | plant 1, fake_peak 3, touch_R [4], turn 7 | anim | mirrored rows SE/S/W/NW; turned rows SE/S/SW/NW/N/NE |
| nutmeg | 12 | 30x37 (15,29) | one-shot, `root_local_m` | feint 2, touch_R [4], through_legs 8 | anim until f11 | `fx.png`; partner `crossed_stumble` at [1.25, 0.0] m, opposite, from f2; mirrored rows NW; turned rows S/NW/N/NE |
| elastico | 12 | 32x42 (16,32) | one-shot | touch_R [2, 6], snap 5 | anim until f11 | `fx.png`; mirrored rows W; turned rows S/NW/N/NE |
| burst_cut | 10 | 28x39 (14,31) | one-shot, `root_local_m`, `end_turn` -1 | touch_R [1], plant 2, burst 3 | anim | `fx.png`; mirrored rows NW; turned rows S/N |
| shield | 8 | 30x34 (15,29) | loop | sole [0, 1, 2, 3, 4, 5, 6, 7] | anim | mirrored rows SE/S; turned rows S |

### Passing & shooting

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| short_pass | 8 | 24x37 (12,30) | one-shot | contact 3, release 3, plant 1, backswing 2 | anim until release; launch 11 m/s @ 0° | mirrored rows N/NE; turned rows S/NW/N/NE (batch M: S row now turned 35° so the swing reads) |
| driven_pass | 9 | 26x39 (13,30) | one-shot | contact 4, release 4, plant 1, windup_peak 3 | anim until release; launch 20 m/s @ 2° | mirrored rows NW; turned rows S/N |
| through_ball | 9 | 26x37 (13,29) | one-shot | contact 3, release 3, plant 1, backswing 2 | anim until release; launch 16 m/s @ 1° | mirrored rows N/NE; turned rows S/N |
| lofted_pass | 10 | 26x37 (13,29) | one-shot | contact 5, release 5, plant 2, windup_peak 4 | anim until release; launch 21 m/s @ 32° | mirrored rows NW; turned rows S/N |
| cross | 10 | 30x37 (15,29) | one-shot | contact 5, release 5, plant 2, windup_peak 4 | anim until release; launch 22 m/s @ 18° | mirrored rows NE; turned rows S/N |
| chip | 9 | 24x36 (12,28) | one-shot | contact 4, release 4, plant 1, windup_peak 3 | anim until release; launch 13 m/s @ 48° | mirrored rows NW; turned rows S/N |
| powershot | 10 | 26x38 (13,29) | one-shot | contact 6, release 6, plant 2, windup_peak 4, smear 5 | anim until release; launch 27 m/s @ 6° | mirrored rows NW; turned rows S/N |
| placed_shot | 9 | 28x37 (14,29) | one-shot | contact 4, release 4, plant 1, windup_peak 3 | anim until release; launch 17 m/s @ 3° | mirrored rows N/NE; turned rows S/NW/N/NE |
| volley | 10 | 32x37 (16,30) | one-shot | contact 6, release 6, windup_peak 4, smear 5 | anim until release; launch 25 m/s @ 4° | turned rows S/N |
| header | 10 | 28x40 (14,33) | one-shot | crouch 1, takeoff 2, head_contact 5, release 5, land 7 | anim until release; launch 15 m/s @ -8° | turned rows S/N |
| throw_in | 10 | 26x35 (13,29) | one-shot | windup_peak 4, release 6 | anim until release; launch 12 m/s @ 25° | turned rows E/S/N |

### Defending

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| poke_steal | 10 | 30x40 (15,29) | one-shot | lunge 2, contact 4, steal_window [2, 5], control 8 | anim (ends at the defender's feet) | partner `tackled` at [1.0, 0.0] m, opposite, from f4; mirrored rows NE; turned rows S/NW/N/NE |
| tackle | 10 | 36x42 (18,30) | one-shot, `root_m` | launch 2, smear 3, contact 4, release 5, steal_window [3, 6], recover 8 | anim until release; launch 9 m/s @ 10° | `fx.png`; partner `tackled` at [2.5, 0.0] m, opposite, from f4; turned rows S/N |
| intercept | 10 | 32x38 (16,30) | one-shot, `root_local_m` | read 1, spring 2, contact 5, control 7, steal_window [3, 6] | anim (ends at the defender's feet) | `fx.png`; mirrored rows W |
| block | 9 | 24x37 (12,29) | one-shot | set 1, block_contact 4, release 5 | anim until release; launch 10 m/s @ 35° | turned rows S/N |
| shoulder_charge | 10 | 26x37 (13,30) | one-shot, `root_m` | load 3, contact 4 | - | `fx.png`; partner `tackled` at [0.2, 0.9] m, same, from f4 |
| clear_header | 10 | 28x40 (14,34) | one-shot | crouch 1, takeoff 2, head_contact 5, release 5, land 7 | anim until release; launch 17 m/s @ 50° | turned rows S/N |

### Goalkeeper

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| gk_catch_chest | 9 | 24x34 (12,28) | one-shot | hand_contact 4, secure 6 | anim (held at the end) | turned rows S/NW/N/NE |
| gk_catch_high | 10 | 22x38 (11,32) | one-shot | takeoff 2, hand_contact 5, secure 7, land 8 | anim (held at the end) | turned rows S/NW/N/NE |
| gk_catch_low | 10 | 28x36 (14,28) | one-shot | kneel 2, hand_contact 5, secure 7 | anim (held at the end) | turned rows S/NW/N/NE |
| gk_dive_high_L | 12 | 38x43 (19,29) | one-shot, `root_local_m` | push 2, hand_contact 5, land 7, secure 10 | anim (held at the end) | `fx.png`; turned rows E/SE/W/N/NE |
| gk_dive_high_L_parry | 12 | 38x44 (19,29) | one-shot, `root_local_m` | push 2, hand_contact 5, land 7, release 5 | anim until release; launch 9 m/s @ 15° | `fx.png`; turned rows E/W/NE |
| gk_dive_high_R | 12 | 38x43 (19,29) | one-shot, `root_local_m` | push 2, hand_contact 5, land 7, secure 10 | anim (held at the end) | `fx.png`; turned rows E/SW/W/NW/N |
| gk_dive_high_R_parry | 12 | 38x45 (19,30) | one-shot, `root_local_m` | push 2, hand_contact 5, land 7, release 5 | anim until release; launch 9 m/s @ 15° | `fx.png`; turned rows E/W/NW |
| gk_dive_low_L | 12 | 38x43 (19,29) | one-shot, `root_local_m` | push 2, hand_contact 5, land 7, secure 10 | anim (held at the end) | `fx.png`; turned rows E/SE/W/N/NE |
| gk_dive_low_L_parry | 12 | 38x44 (19,29) | one-shot, `root_local_m` | push 2, hand_contact 5, land 7, release 5 | anim until release; launch 9 m/s @ 5° | `fx.png`; turned rows E/W/NE |
| gk_dive_low_R | 12 | 38x43 (19,29) | one-shot, `root_local_m` | push 2, hand_contact 5, land 7, secure 10 | anim (held at the end) | `fx.png`; turned rows E/SW/W/NW/N |
| gk_dive_low_R_parry | 12 | 38x44 (19,29) | one-shot, `root_local_m` | push 2, hand_contact 5, land 7, release 5 | anim until release; launch 9 m/s @ 5° | `fx.png`; turned rows E/W/NW |
| gk_get_up_L | 10 | 38x42 (19,29) | one-shot | standing 7 | - | turned rows E/W |
| gk_get_up_R | 10 | 38x42 (19,29) | one-shot | standing 7 | - | turned rows E/W |
| gk_goal_kick | 10 | 26x37 (13,29) | one-shot | contact 5, release 5, plant 2, windup_peak 4 | anim until release; launch 25 m/s @ 30° | mirrored rows NW; turned rows S/N |
| gk_punch | 10 | 26x40 (13,33) | one-shot | takeoff 2, hand_contact 5, release 5, land 8 | anim until release; launch 14 m/s @ 40° | turned rows S/N |
| gk_ready | 8 | 24x35 (12,29) | loop | - | - | - |
| gk_roll_out | 9 | 28x36 (14,29) | one-shot | windup_peak 2, hand_contact 5, release 5 | anim until release; launch 10 m/s @ 0° | mirrored rows SW/W/NW; turned rows S/N |
| gk_shuffle_L | 8 | 24x37 (12,29) | loop, distance `stride_m` -0.8 | - | - | - |
| gk_shuffle_R | 8 | 24x37 (12,29) | loop, distance `stride_m` 0.8 | - | - | - |
| gk_smother | 10 | 36x42 (18,28) | one-shot, `root_local_m` | rush 0, launch 3, hand_contact 5, secure 8, steal_window [4, 6] | anim (held at the end) | `fx.png`; partner `tackled` at [1.25, 0.0] m, opposite, from f5; mirrored rows W/NW; turned rows S/NW/N/NE |
| gk_throw | 10 | 28x38 (14,30) | one-shot | windup_peak 4, hand_contact 6, release 6 | anim until release; launch 16 m/s @ 20° | mirrored rows NW; turned rows S/N |
| gk_tip_over | 10 | 34x41 (17,35) | one-shot | takeoff 2, hand_contact 5, release 5, land 8 | anim until release; launch 8 m/s @ 75° | turned rows S/N |

### Celebrations

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| cel_knee_slide | 12 | 30x37 (15,29) | one-shot, `root_m` | drop 3, slide 4, roar 9 | - | `fx.png`; turned rows S/N |
| cel_fist_pump | 10 | 22x38 (11,32) | one-shot | takeoff 2, pump 4, land 6, pull_down 8 | - | turned rows S/N |
| cel_airplane | 8 | 30x37 (15,30) | loop, distance `stride_m` 1.7 | - | - | - |
| cel_spin_point | 12 | 26x37 (13,31) | one-shot | spin 1, point 8 | - | - |
| cel_huddle | 8 | 26x37 (13,31) | loop | - | - | - |

### Officials

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| ref_run | 8 | 20x37 (10,30) | loop, distance `stride_m` 1.6 | - | - | - |
| ref_whistle | 8 | 24x35 (12,29) | one-shot | blow 3, signal 6 | - | - |
| ref_card | 10 | 22x36 (11,30) | one-shot | reach 2, show 5 | - | - |
| ref_point | 10 | 24x37 (12,30) | one-shot | point 4 | - | - |
| ar_flag_up | 8 | 28x38 (14,32) | one-shot | raise 3 | - | - |
| ar_run | 8 | 26x38 (13,29) | loop, distance `stride_m` 1.3 | - | - | - |

### Batch G: reactions, burst, injury, extra keeper and defending moves

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| whiff_lunge | 8 | 30x37 (15,28) | one-shot, `root_local_m` | lunge 2, miss 3, stun_until 6 | - | `fx.png`; turned rows S/N. A beaten defender stabs and misses; use instead of poke_steal/tackle when the duel is lost |
| dash_burst | 6 | 32x39 (16,32) | one-shot, `root_m` (1.8 m) | load 1, burst 2 | - | `fx.png` (dust, speed lines); `chain` sprint. Off-ball speed-skill burst |
| injured_down | 6 | 38x32 (19,19) | loop | - | - | Lying on the right side clutching the knee, rocking. Cut in after fall/tackled; leave with get_up, then limp |
| limp | 10 | 22x37 (11,29) | loop, distance `stride_m` 0.812 | - | - | Right leg drags, body dips onto it, hand on the thigh. Walking pace |
| gk_punt | 10 | 26x37 (13,29) | one-shot | plant 2, drop 3, windup_peak 4, contact 5, release 5 | anim until release; launch 26 m/s @ 35° (`launch.drop_kick` 24 m/s @ 18°) | gloves; turned rows S/N. Punt or drop kick from the hands |
| thigh_trap | 10 | 24x35 (12,28) | one-shot | thigh_contact 4, touch_R [6], control 7 | anim until control | mirrored rows NW; turned rows S/N. Use thigh_contact as the contact frame |
| clearance | 10 | 26x39 (13,30) | one-shot | plant 2, windup_peak 4, smear 5, contact 5, release 5 | anim until release; launch 24 m/s @ 40° | mirrored rows NW; turned rows S/N. Big defensive hoof |
| gk_star_block | 8 | 28x37 (14,29) | one-shot | spread 2, block_contact 3, release 4, land 5 | anim until release; launch 9 m/s @ 25° (rebound) | gloves; mirrored rows N; E/W rows turned 50° (`cheat: side`). Spread-eagle 1-v-1 block |

### Batch H: fatigue, vision, airborne defending, ankle break, injury transition

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| fatigue_jog | 10 | 24x38 (12,30) | loop, distance `stride_m` 1.625 | - | - | Hunched exhausted jog; use instead of jog/run when stamina is low |
| hands_on_knees | 6 | 32x35 (16,29) | loop | - | - | Gassed at a stoppage, back heaving |
| scan | 10 | 26x36 (13,30) | one-shot | check_L 2, check_R 5, lock 7, point 9 | - | `fx_over.png` (vision glint); head turns on the shoulder checks |
| flying_intercept | 10 | 34x43 (17,35) | one-shot, `root_local_m` | read 1, takeoff 2, contact 5, land 7, control 8, steal_window [3, 6] | anim (ends at the defender's feet); pass comes from the right | `fx.png`; mirrored rows W |
| diving_header | 10 | 48x47 (24,29) | one-shot, `root_local_m` | takeoff 2, head_contact 4, release 4, land 6 | anim until release; launch 18 m/s @ 4° (`launch.clearance` 15 m/s @ 30°) | `fx.png`; turned rows S/N; last frame = get_up's first frame (`chain` get_up) |
| ankle_break | 16 | 32x37 (16,28) | one-shot, `root_local_m` | commit 2, slip 4, down 6, rise 11, stun_until 14 | - | `fx.png`, `fx_over.png` (stars f7-10); turned rows S/N; hold f9 to stay sat down |
| side_roll | 6 | 48x43 (24,25) | one-shot, `root_local_m` | on_side 5 | - | `fx.png`. f0 = fall's last frame, f5 = injured_down's f0 (pixel-exact on every row). Play backwards (negate the root motion) to go from injured_down to get_up |

### Batch I: showboat skills, acrobatic finishes, Zone, solo runs

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| rainbow_flick | 12 | 28x37 (14,30) | one-shot, `root_local_m` (0.9 m) | touch_R [2, 11], flick 4, apex 7 | anim (heel flick over the head, taken in stride) | `fx.png`; mirrored rows SE/NW; turned rows S/N. Also sombrero flick |
| roulette | 12 | 28x37 (14,30) | one-shot, `root_local_m`, `end_turn` 0 | touch_R [2], spin 4, touch_L [7] | anim | `fx.png` (speed lines). 360° drag-spin; also samba spin |
| bicycle_kick | 12 | 44x44 (22,32) | one-shot | takeoff 2, scissor 4, smear 5, contact 6, release 6, land 8 | anim until release; launch 24 m/s @ -5°, BACKWARDS | `fx.png`; turned rows S/N. Ends on the back. Also scorpion/scissor volleys |
| backheel_pass | 8 | 24x36 (12,29) | one-shot | step_over 2, heel_contact 3, release 3 | anim until release; launch 12 m/s @ 0°, BACKWARDS | mirrored rows SW; turned rows S/N. Use heel_contact as the contact frame. Also no-look heel pass |
| fake_shot | 10 | 28x37 (14,30) | one-shot, `root_local_m` | plant 2, windup_peak 3, fake 5, touch_R [6], burst 7 | anim (no launch) | `fx.png`; mirrored rows N/NE (the cut goes RIGHT there: negate the right component of root_local_m); turned rows S/N. Also fake volley |
| zone_awaken | 10 | 26x38 (13,31) | one-shot | charge 1, awaken 3, roar 4, settle 8 | - | `fx.png` (dust shock-ring), `fx_over.png` (eye glint) |
| solo_charge | 10 | 30x38 (15,30) | loop, distance `stride_m` 3.125 | touch_R [9] | anim | `fx.png` (speed lines); mirrored rows NW/N. Head-down breakaway dribble |

### Batch J: anime showpieces (afterimages in `fx.png`, impact bursts in `fx_over.png`)

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| tornado_volley | 12 | 34x41 (17,34) | one-shot, in place | takeoff 2, spin 3, windup_peak 5, contact 6, release 6, land 9 | anim until release; launch 28 m/s @ 3° | 360° spin in the air with afterimages; burst f6-7; turned rows S/N |
| power_charge_shot | 12 | 40x49 (20,35) | one-shot, `root_m` (2 m) | plant 2, takeoff 3, windup_peak 4, smear 5, contact 6, release 6, land 8 | anim until release; launch 32 m/s @ 6° | both feet leave the ground, strike in mid-air; afterimages, burst; turned rows S/N |
| phantom_step | 10 | 34x40 (17,30) | one-shot, `root_local_m` | touch_R [1], blink_L 2, touch_L [3, 4], blink_R 5, burst 6 | anim | afterimage double touch + speed-line burst; mirrored rows NW (negate the right component of root_local_m there); turned rows S/N |
| sombrero_volley | 14 | 38x37 (19,30) | one-shot, `end_turn` 4 | touch_R [2], flick 2, turn 5, apex 6, windup_peak 10, contact 11, release 11 | anim until release; launch 26 m/s @ 8° along the END facing | flick over the head, 180 turn with afterimages, volley; burst; turned rows S/N |
| flip_throw | 12 | 66x43 (33,32) | one-shot, `root_local_m` (1 m) | plant 3, flip 4, land 7, hand_contact 8, release 8 | anim until release; launch 18 m/s @ 22° | handspring throw-in; afterimages f4-6, burst f8; turned rows S/N. Start 1 m behind the line |
| scorpion_clear | 10 | 48x47 (24,29) | one-shot, `root_local_m` | takeoff 2, curl 3, contact 5, release 5, land 7 | anim until release; launch 18 m/s @ 35° (`launch.save` 12 m/s @ 55°) | heels whip over the back; burst; last frame = get_up's first frame (`chain` get_up); turned rows S/N |
| cel_slide_pose | 14 | 40x47 (20,32) | one-shot, `root_m` (2.9 m) | drop 2, slide 3, stop 8, pose 10 | - | knee slide with spray + afterimages into a fist-to-the-sky hero pose (burst f10-11, eye glint f12-13); hold the last frame |

### Batch K: recovery, clash face-off, aerial duel, keeper showpieces

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| chase_recover | 8 | 30x38 (15,31) | one-shot, `root_local_m` (-0.75 m), `end_turn` 4 | plant 1, pivot 2, drive 4 | - | Beaten defender pivots 180 and sprints after the carrier; chain run/sprint |
| clash_brace | 6 | 28x36 (14,29) | loop | - | - | `fx.png`. Shoulder-first straining; `partner` clash_brace at [0.85, 0] m, opposite |
| clash_win_shove | 8 | 32x39 (16,31) | one-shot, `root_local_m` (+0.41 m) | load 1, shove 2, through 3 | - | `fx.png`, `fx_over.png` (burst f2). `partner` clash_lose_knockback at [0.85, 0] m, opposite, from f2 |
| clash_lose_knockback | 10 | 36x40 (18,30) | one-shot, `root_local_m` (-0.55 m) | impact 1, stagger 3, stun_until 7 | - | `fx.png` (afterimages) |
| aerial_win | 10 | 30x42 (15,35) | one-shot | crouch 1, takeoff 2, bump 4, head_contact 5, release 5, land 7 | anim until release; launch 15 m/s @ -8° (`launch.clearance` 17 m/s @ 45°) | turned rows S/N. `partner` aerial_lose at [0, -0.6] m, same facing |
| aerial_lose | 10 | 28x40 (14,33) | one-shot, `root_local_m` (0.26 m left) | crouch 1, takeoff 2, bumped 4, land 6, stun_until 8 | - | turned rows S/N. `partner` aerial_win at [0, 0.6] m, same facing |
| gk_air_denial_R / _L | 12 | 44x45 (22,30) | one-shot, `root_local_m` | push 2, hand_contact 5, release 5, land 7 | anim until release; launch 11 m/s @ 20° | gloves; afterimages + speed lines f2-5, burst f5-6; E/W rows turned 50°; chain gk_get_up_R / _L |
| gk_rush_out | 10 | 24x38 (12,30) | loop, distance `stride_m` 2.875 | - | - | gloves spread wide while charging off the line |

### Batch L: set pieces, reactions, celebrations, referee

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| freekick_setup | 12 | 34x35 (17,28) | one-shot, `root_local_m` (backs off) | place 3, step_back 6, ready 11 | anim (placed on the spot) | turned rows S/N; hold f11 until the whistle |
| wall_jump | 8 | 22x38 (11,32) | one-shot | crouch 1, jump 2, apex 3, land 5 | - | hands covering; hold f0 while waiting |
| penalty_stutter_runup | 10 | 28x36 (14,29) | one-shot, `root_m` (1.45 m) | stutter 4, pause 5, go 7 | engine's (on the spot) | turned rows S/N; chain placed_shot / powershot |
| gk_penalty_ready | 8 | 30x37 (15,30) | loop | - | - | gloves; bouncing, arms spread and waving |
| miss_hands_on_head | 10 | 30x37 (15,31) | one-shot | react 1, hands 2, slump 6 | - | hold f9 |
| kneel_dejected | 10 | 32x36 (16,28) | one-shot | kneel 4, slump 8 | - | turned rows S/N; hold f9 |
| cramp_down | 12 | 30x38 (15,29) | one-shot | seize 1, grab 2, down 6, stretch 10 | - | turned rows S/N; hold f11 (= hobble_up f0) |
| hobble_up | 10 | 30x38 (15,29) | one-shot, `root_local_m` | push_up 2, standing 6, test_leg 8 | - | turned rows S/N; chain limp / fatigue_jog |
| cel_team_hug | 10 | 28x38 (14,31) | one-shot, `root_m` | embrace 3, jump 4, jump2 6 | - | `fx_over.png` (glint); turned rows S/N; `partner` cel_team_hug at [0.5, 0] m, opposite; f3-8 loopable |
| cel_badge_kiss | 10 | 28x36 (14,30) | one-shot | grab 2, kiss 5, point 8 | - | `fx_over.png` (glint, burst); hold f9 |
| ref_advantage | 8 | 26x37 (13,30) | one-shot | signal 3 | - | row = direction of play; referee look |

### Batch N: art agent's pick (life details, showpieces, officials)

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| sim_dive | 12 | 36x43 (18,30) | one-shot, `root_local_m` (0.53 m) | clip 1, launch 2, land 5, roll 6, appeal 9 | - | `fx.png`, `fx_over.png`; turned rows S/N; hold f11 |
| gk_kick_post | 10 | 26x36 (13,30) | one-shot | despair 1, kick 4, hands_on_hips 7 | - | gloves; burst at the boot f4; row = facing the post |
| ref_card_sprint | 8 | 22x38 (11,31) | one-shot, `root_m` (1.15 m) | arrive 3, reach 4, show 5 | - | card prop (slot `card`); hold f7 |
| call_for_ball | 8 | 24x36 (12,30) | one-shot | raise 1, wave 3, point_feet 5 | - | `fx_over.png` glint |
| idle_look_around | 12 | 22x35 (11,29) | loop | - | - | idle variation: hands on hips, looks over each shoulder |
| high_five | 8 | 28x41 (14,34) | one-shot, `root_m` (0.6 m) | jump 3, slap 4, land 5 | - | burst at the hands; `partner` high_five at [0.7, 0] m, opposite |
| gk_organise_wall | 10 | 26x35 (13,29) | one-shot | point 1, wave_over 2, count 6, set 9 | - | gloves; row = facing the wall |
| sliding_block | 10 | 40x41 (20,29) | one-shot, `root_local_m` (0.41 m) | drop 1, slide 2, block_contact 4, release 5, recover 7 | anim until release; launch 11 m/s @ 40° (deflection) | `fx.png`, burst f4; turned rows S/N |
| chest_volley | 11 | 32x37 (16,29) | one-shot | chest_contact 3, windup_peak 6, contact 7, release 7 | anim until release; launch 27 m/s @ 4° | bursts f3/f7; turned rows S/N |
| goal_line_clear | 10 | 34x40 (17,30) | one-shot, `root_local_m` (0.26 m) | lunge 3, contact 4, release 4, fall 5, relief 9 | anim until release; launch 15 m/s @ 30° | mirrored rows N/NE (ball from the right there); turned rows S/N |
| header_flick_on | 8 | 28x39 (14,33) | one-shot | crouch 1, takeoff 2, head_contact 4, release 4, land 6 | anim until release; launch 13 m/s @ 20° BACKWARDS | turned rows S/N |

### Batch O: art agent's pick, part 2

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| rabona_cross | 10 | 28x38 (14,30) | one-shot | plant 2, wrap 3, contact 5, release 5 | anim until release; launch 21 m/s @ 20° (outswinging) | mirrored rows N/NE; turned rows S/N; small burst at contact |
| cel_backflip | 10 | 40x39 (20,31) | one-shot, `root_local_m` (-0.24 m) | crouch 1, takeoff 2, inverted 4, land 7, salute 8 | - | afterimages f3-5, inverted head f4, burst f8, glint f9; turned rows S/N; real 'backflip' |
| cel_shush | 8 | 22x36 (11,29) | one-shot, `root_m` (0.55 m) | stop 2, shush 3, turn_to_crowd 5 | - | turned rows S/N; real 'shush' |
| gk_save_roar | 8 | 26x37 (13,30) | one-shot | coil 1, roar 2, clap_back 6 | - | gloves; glint + dust |
| rally_clap | 6 | 24x34 (12,28) | loop | clap 1 | - | captain claps above the head turning left/right; burst on claps |
| corner_signal | 8 | 24x34 (12,28) | one-shot, `root_local_m` (backs off) | signal 2, step_back 4, ready 7 | anim (on the spot) | mirrored rows NW; turned rows S/N; hold f7, then cross / lofted_pass |
| first_touch_turn | 10 | 30x37 (15,31) | one-shot, `root_local_m`, `end_turn` 4 | touch_R [3], spin 4, away 6 | anim (ball arrives from ahead, leaves the other way) | speed lines; mirrored rows E/SE/NE (spins the other way there; end_turn is still 4) |

### Batch P: Ego / awakening, SSS tier, gauntlet reactions

New layers: `fx_tint.png` (under the body) and `fx_tint_over.png` (over it) are near-white + alpha. Fill them with the
ego / tier colour (canvas `source-atop`) before drawing: aura afterimages and flaring outlines go under, glowing eyes,
energy crackle and ground shockwave rings go over. `sss_flash_step` frames 3-5 have an EMPTY body (vanish): hide the
shadow there (`atlas.shadow_hidden`). SSS aura layers, the fire-trail ball FX and the EGO! / AWAKENING! / SSS cards are
in `fx_sss/` (see `fx_sss/fx_sss.json`; same formats as assets/fx auras and assets/ui cards).

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| ego_awaken | 14 | 30x41 (15,32) | one-shot, in place | head_down 2, still 4, snap 6, glow 7, ready 11 | - | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png` |
| ego_aura_run | 10 | 30x38 (15,31) | loop, loop, distance `stride_m` 3.5 | - | - | `fx.png`, `fx_tint.png`, `fx_tint_over.png` |
| ego_gauntlet_cut | 7 | 34x38 (17,30) | one-shot, `root_local_m` [0.71, -0.5] m, `end_turn` -1 | plant 1, touch_R [2], cut 2, burst 4 | - | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png`; mirrored rows N/NE |
| ego_long_strike | 12 | 38x42 (19,30) | one-shot, in place | plant 2, windup_peak 4, smear 5, contact 6, release 6, land 10 | launch 30 m/s @ 8° | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png`; mirrored rows NW |
| ego_cross_field_pass | 10 | 30x38 (15,29) | one-shot, in place | plant 2, windup_peak 4, contact 5, release 5 | launch 24 m/s @ 24° | `fx.png`, `fx_over.png`, `fx_tint_over.png`; mirrored rows NW |
| metavision | 15 | 28x35 (14,29) | loop, in place | lock_L 3, lock_R 10 | - | `fx_over.png`, `fx_tint_over.png` |
| sss_flash_step | 10 | 66x58 (33,34) | one-shot, `root_m` 3.9 m | load 2, vanish 3, reappear 6, run 7 | - | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png` |
| sss_field_shot | 14 | 44x46 (22,32) | one-shot, in place | plant 2, coil 3, windup_peak 5, smear 6, contact 7, release 7, land 11, pose 13 | launch 38 m/s @ 10° | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png`; mirrored rows NW |
| defender_spun | 12 | 30x37 (15,29) | one-shot, `root_local_m` [-0.07, 0.02] m, `end_turn` -3 | turned 1, spin 3, down 7, stun_until 11 | - | `fx.png`, `fx_over.png` |
| defender_left_behind | 10 | 30x37 (15,30) | one-shot, `root_local_m` [0.05, -0.1] m, `end_turn` -2 | bite 2, late_turn 3, reach 6, stun_until 8 | - | `fx.png` |

### Batch Q: SSS keeper payoff, awe, ego dribble / steal / celebration, awakening on the run

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| gk_sss_brace | 8 | 28x38 (14,29) | one-shot, `root_local_m` [-0.12, 0.0] m | set 2, hands_up 4, pressure 5, hand_contact 7 | anim until hand_contact | `fx.png`, `fx_tint.png`, `fx_tint_over.png` |
| gk_blown_back | 12 | 38x51 (19,33) | one-shot, `root_local_m` [-1.8, 0.0] m | impact 0, airborne 1, land 6, slump 9 | - | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png` |
| gk_sss_hold | 12 | 28x39 (14,29) | one-shot, `root_local_m` [-0.6, 0.0] m | impact 0, slide 1, stop 7, secure 9 | anim (held) | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png` |
| awe_look | 10 | 24x36 (12,30) | one-shot, in place | notice 1, turn 3, freeze 5, hold_from 7 | - | ; loop_from 7 |
| ego_dribble | 10 | 24x39 (12,30) | loop, distance `stride_m` 2.0 | touch_R [9] | anim | `fx_tint.png`, `fx_tint_over.png`; mirrored rows NW/N |
| ego_steal | 10 | 36x41 (18,29) | one-shot, `root_local_m` [0.44, 0.0] m | lunge 2, contact 4, steal_window [2, 5], control 8 | anim (ends at the defender's feet) | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png`; mirrored rows N |
| sss_flash_step_ball | 10 | 66x58 (33,34) | one-shot, `root_m` 3.9 m | load 2, vanish 3, reappear 6, touch_R [6], run 7 | anim | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png`; mirrored rows NW |
| cel_ego_pose | 12 | 30x41 (15,32) | one-shot, in place | turn 2, point_self 6, loop_from 8 | - | `fx.png`, `fx_over.png`, `fx_tint.png`, `fx_tint_over.png`; loop_from 8 |
| ego_awaken_run | 8 | 28x43 (14,33) | one-shot, distance `stride_m` 3.255 | snap 1, flare 2, drive 4 | - | `fx_over.png`, `fx_tint.png`, `fx_tint_over.png` |

### Batch R1: named skills, finishes, keeper flights, defending, reactions

Contact frames are exact (QA: ball centre within 3.6 px of the toe, 7 px of the head, 5 px of a glove on every contact
/ touch / head_contact / hand_contact frame). Ball offset at contact = `atlas.ball[dir][contact]`. Keeper flights carry
`atlas.flight` and the lateral travel in `root_local_m[f][1]`. Hitboxes for every move: `hitboxes.json` (see below).

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| knuckleball_shot | 9 | 26x37 (13,29) | one-shot | contact 5, release 5, plant 2, windup_peak 3, smear 4 | launch 29 m/s @ 6° | mirrored rows NW |
| trivela_shot | 10 | 28x37 (14,29) | one-shot | contact 5, release 5, plant 2, windup_peak 4 | launch 24 m/s @ 5° | mirrored rows NW |
| trivela_pass | 8 | 26x37 (13,29) | one-shot | contact 3, release 3, plant 1, backswing 2 | launch 17 m/s @ 3° | mirrored rows NW |
| finesse_curler | 9 | 30x37 (15,30) | one-shot | contact 4, release 4, plant 1, windup_peak 3 | launch 19 m/s @ 9° | mirrored rows N/NE |
| panenka | 10 | 24x35 (12,28) | one-shot | contact 5, release 5, plant 2, fake_peak 3 | launch 9 m/s @ 42° | mirrored rows NW |
| no_look_pass | 8 | 26x36 (13,29) | one-shot | contact 3, release 3, plant 1, backswing 2 | launch 12 m/s @ 0° | mirrored rows N/NE |
| toe_poke | 6 | 26x38 (13,30) | one-shot | contact 2, release 2, stab 2 | launch 22 m/s @ 3° | mirrored rows NW |
| flying_volley | 10 | 38x49 (19,33) | one-shot | contact 4, release 4, takeoff 2, windup_peak 3, land 7 | launch 28 m/s @ 2° |  |
| backheel_flick | 8 | 24x36 (12,29) | one-shot | step_over 2, heel_contact 3, release 3 | launch 10 m/s @ 45° | mirrored rows SW |
| header_down | 10 | 32x40 (16,33) | one-shot | crouch 1, takeoff 2, head_contact 5, release 5, land 7 | launch 16 m/s @ -22° |  |
| la_croqueta | 8 | 28x36 (14,29) | one-shot, `root_local_m` [0.4, -0.28] m | touch_R [1], touch_L [3, 4], shift 2, go 5 | anim |  |
| heel_chop | 10 | 28x38 (14,31) | one-shot, `root_local_m` [0.23, -0.35] m, `end_turn` -2 | plant 3, touch_R [4], chop 4, away 6 | anim | mirrored rows SE/S/W/NW |
| ball_roll | 8 | 26x35 (13,29) | one-shot, `root_local_m` [0.11, -0.18] m | sole [1, 2, 3, 4], touch_R [1, 4], away 6 | anim | mirrored rows W/NW |
| scoop_turn | 8 | 28x36 (14,30) | one-shot, `root_local_m` [-0.24, -0.03] m, `end_turn` 4 | touch_R [1, 2, 3], scoop 2, away 5 | anim | mirrored rows SW/W/NW |
| sombrero_flick | 12 | 28x36 (14,29) | one-shot, `root_local_m` [0.96, 0.03] m | touch_R [2, 9], flick 2, apex 5, receive 9 | anim | mirrored rows NW |
| keepy_uppy | 12 | 22x34 (11,28) | loop | touch_R [0], touch_L [6] | anim |  |
| chest_trap | 10 | 28x36 (14,29) | one-shot | chest_contact 3, touch_R [6], control 7 | anim until control | mirrored rows NW |
| burst_cut_R | 10 | 30x39 (15,31) | one-shot, `root_local_m` [1.05, 0.7] m, `end_turn` 1 | touch_L [1], plant 2, burst 3 | anim | mirrored rows N/NE |
| gk_fingertip_topcorner_R | 12 | 40x46 (20,31) | one-shot, `root_local_m` [0.02, 2.4] m | push 2, takeoff 2, hand_contact 5, release 5, land 7 | launch 9 m/s @ 60° | flight takeoff 2, airborne [3, 6], land 7, lateral 2.4 m |
| gk_fingertip_topcorner_L | 12 | 40x46 (20,31) | one-shot, `root_local_m` [0.02, -2.4] m | push 2, takeoff 2, hand_contact 5, release 5, land 7 | launch 9 m/s @ 60° | flight takeoff 2, airborne [3, 6], land 7, lateral 2.4 m |
| gk_flight_low_R | 12 | 40x44 (20,29) | one-shot, `root_local_m` [0.02, 2.15] m | push 2, takeoff 2, hand_contact 5, release 5, land 7 | launch 9 m/s @ 10° | flight takeoff 2, airborne [3, 6], land 7, lateral 2.15 m |
| gk_flight_low_L | 12 | 40x44 (20,29) | one-shot, `root_local_m` [0.02, -2.15] m | push 2, takeoff 2, hand_contact 5, release 5, land 7 | launch 9 m/s @ 10° | flight takeoff 2, airborne [3, 6], land 7, lateral 2.15 m |
| gk_pen_dive_R | 12 | 40x44 (20,29) | one-shot, `root_local_m` [0.02, 1.77] m | push 2, takeoff 2, hand_contact 5, release 5, land 7 | launch 9 m/s @ 10° | flight takeoff 2, airborne [3, 6], land 7, lateral 1.77 m |
| gk_pen_dive_L | 12 | 40x44 (20,29) | one-shot, `root_local_m` [0.02, -1.77] m | push 2, takeoff 2, hand_contact 5, release 5, land 7 | launch 9 m/s @ 10° | flight takeoff 2, airborne [3, 6], land 7, lateral 1.77 m |
| gk_scramble_line | 10 | 38x40 (19,27) | one-shot, `root_local_m` [0.0, -0.71] m | push_up 1, lunge 3, hand_contact 6, secure 8 | anim (held at the end) | flight takeoff 3, airborne [4, 5], land 6, lateral 0.68 m |
| gk_sweeper_slide | 10 | 36x42 (18,30) | one-shot, `root_m` 3.15 m | launch 2, smear 3, contact 4, release 5, steal_window [3, 6], recover 8 | launch 14 m/s @ 18° |  |
| gk_punch_one | 10 | 32x43 (16,36) | one-shot | takeoff 2, hand_contact 5, release 5, land 8 | launch 15 m/s @ 35° |  |
| interception_dive | 10 | 36x44 (18,28) | one-shot, `root_local_m` [0.07, 0.65] m | read 1, dive 2, contact 4, steal_window [3, 5], land 5 | anim until f5 (then loose: engine) | flight takeoff 2, airborne [3, 4], land 5, lateral 0.65 m |
| shoulder_battle | 8 | 24x38 (12,30) | loop, distance `stride_m` 2.2 | lean_in 2 | - | partner shoulder_battle |
| shirt_tug | 8 | 28x38 (14,31) | one-shot, `root_m` 0.4 m | grab 2, pull 3, release 6, innocent 7 | - | partner shirt_tugged |
| shirt_tugged | 8 | 28x38 (14,31) | one-shot, `root_m` 0.25 m | yanked 1, held 3, appeal 7 | - |  |
| nutmegged | 10 | 34x38 (17,29) | one-shot, `end_turn` -3 | legs_open 2, through 3, look_between 5, turn 8 | - |  |
| sombreroed | 10 | 32x39 (16,32) | one-shot, `end_turn` 4 | look_up 2, reach 3, turn 4, chase 8 | - |  |
| elastico_fall | 10 | 30x38 (15,29) | one-shot, `root_local_m` [-0.07, -0.09] m | bite_right 2, bite_left 3, legs_cross 4, down 6, stun_until 9 | - |  |
| gk_chipped | 10 | 28x39 (14,33) | one-shot, `root_local_m` [-0.16, 0.0] m, `end_turn` 4 | backpedal 1, leap 2, reach 3, land 5, turn 6, despair 9 | - |  |

**hitboxes.json** (`tools/hitbox.py`): per move `head_height_m`, `foot_reach_m`, `body_half_width_m`, `airborne_frames`,
`contact` / `contact_ball`, and per dir/frame `box` [x0,y0,x1,y1], `head`, `toe` [R,L], `hand` [R,L] in sprite px from the
origin (x/16 = metres across, heights px/16 m).

**Batch R2 (arenas / weather)**: `assets/pitch/arenas/<name>/` (lush_stripes, worn_park, artificial_turf, snow,
desert_heat, dome) mirror `assets/pitch` exactly (pitch.json keys, geometry, goals, net slot); `tools/arenas.py`.
Weather FX in `fx_weather/` (`fx_weather.json`; `tools/fx_weather.py`).

### Batch S: celebrations, keeper distribution, long throw, wall shout

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| cel_robot | 8 | 22x35 (11,29) | loop | snap [0, 2, 4, 6] | - |  |
| cel_cartwheel | 10 | 38x36 (19,30) | one-shot, `root_local_m` [0.0, 0.51] m | hands_down 3, inverted 4, land 8 | - |  |
| cel_heart_hands | 8 | 22x36 (11,29) | one-shot, `root_m` 0.55 m | form 3, show_left 5, show_right 7 | - |  |
| cel_salute | 7 | 22x36 (11,29) | one-shot, `root_m` 0.45 m | attention 2, salute 3 | - |  |
| cel_arms_crossed | 8 | 22x36 (11,29) | one-shot, `root_m` 0.5 m | stop 2, cross 3 | - |  |
| cel_finger_wag | 8 | 22x35 (11,29) | loop | wag [1, 3, 5, 7] | - |  |
| gk_side_volley | 9 | 34x37 (17,30) | one-shot | drop 1, windup_peak 3, contact 4, release 4 | launch 26 m/s @ 14° |  |
| gk_quick_roll_sprint | 6 | 30x37 (15,30) | one-shot, `root_local_m` [0.45, 0.0] m | bowl 1, hand_contact 2, release 2, sprint 3 | launch 12 m/s @ 0° | mirrored rows SW/W |
| long_throw | 11 | 32x35 (16,28) | one-shot, `root_local_m` [0.49, 0.0] m | run_up 0, plant 3, windup_peak 5, hand_contact 7, release 7 | launch 18 m/s @ 30° |  |
| gk_wall_shout | 8 | 28x35 (14,29) | loop | shout_R 2, shout_L 6 | - |  |

**Batch S stands**: `assets/stadium/arenas/<arena>/` (stadium, park, turf, desert, alpine, dome) are drop-in copies of
`assets/stadium` (same stadium.json slots / file entries; `tools/stands.py`). Pairs with the pitch arenas are listed
in `assets/stadium/arenas/arenas.json`.

### Batch T: per-build Ego signatures (glow on fx_tint / fx_tint_over)

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| predator_snap | 8 | 34x41 (17,32) | one-shot, distance `stride_m` 3.255 | crouch 1, flash 2, finish_pose 4 | - |  |
| tiki_one_two | 8 | 30x38 (15,31) | one-shot, `root_local_m` [0.55, 0.0] m | call 1, contact 2, release 2, go 3 | launch 13 m/s @ 0° | mirrored rows N/NE |
| engine_surge | 10 | 30x40 (15,31) | loop, distance `stride_m` 3.375 | push [0, 5] | - |  |
| hunter_lunge | 10 | 38x41 (19,28) | one-shot, `root_local_m` [0.44, 0.0] m | stalk 1, lunge 2, contact 4, steal_window [2, 5], control 8 | - | mirrored rows N |
| overlap_whip | 10 | 30x38 (15,29) | one-shot | contact 5, release 5, plant 2, windup_peak 4 | launch 25 m/s @ 16° | mirrored rows NE |
| commander_roar | 6 | 34x42 (17,32) | one-shot | coil 1, roar 2, loop_from 3 | - | ; loop_from 3 |
| fortress_set | 8 | 32x38 (16,29) | one-shot | stamp 3, set 5 | - |  |
| sweeper_charge | 10 | 30x39 (15,31) | loop, distance `stride_m` 2.875 | - | - |  |
| endurance_breath | 8 | 28x38 (14,30) | loop | inhale 0, exhale 4 | - |  |

UI build emblems: `ui_builds/<build_id>.png` (16x16) + `builds_16.png` strip + `ui_builds.json` (badge = jersey/jersey_s
slots, symbol = jersey2, outline/white final). Footstep FX `fx_weather/mud_splash.png`, `grass_divot.png`.

### Batch V: moving shield, deceleration, half-turn receive; headers with a run-in

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| shield_walk | 10 | see atlas | loop, distance `stride_m` 1.375 | touch_R [9] | anim, right lane (far foot) | side-on, left arm out; for carriers shielding at 1.5-3 m/s |
| run_stop | 6 | see atlas | one-shot, `root_m` 0.71 m (0.32/0.22/0.12/0.05) | brake 1, plant 2, settle 4 | - | run -> idle deceleration |
| half_turn_receive | 10 | see atlas | one-shot, `root_local_m` ~0.6 m | open_hips 2, touch_R [4], control 4, drive 6 | anim (pass from behind-left) | receive on the half-turn while moving |

clear_header and header_flick_on (batch V): frame 0 is now the last running stride and `root_local_m` carries a run-in
(0.69 m / 0.56 m forward on f1-3); contact frames and the ball offsets at contact are unchanged.

### Batch W: carrying turns, receive on the run, jog stop, keeper set hop, recovery slide, 50/50, back header, side aerials

| move | frames | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| dribble_turn_45_R | 8 | 22x38 (11,30) | one-shot, `root_local_m` [1.25, 0.43] m, `end_turn` 1 | touch_R [4], turn 3 | anim |  |
| dribble_turn_45_L | 8 | 22x38 (11,30) | one-shot, `root_local_m` [1.25, -0.43] m, `end_turn` -1 | touch_L [4], turn 3 | anim |  |
| dribble_turn_90_R | 10 | 24x38 (12,30) | one-shot, `root_local_m` [1.11, 0.91] m, `end_turn` 2 | touch_R [4], turn 3 | anim |  |
| dribble_turn_90_L | 10 | 24x38 (12,30) | one-shot, `root_local_m` [1.11, -0.91] m, `end_turn` -2 | touch_L [4], turn 3 | anim |  |
| receive_outside_run | 10 | 22x37 (11,30) | one-shot, `root_m` 1.91 m | touch_R [4], control 5 | anim | ; mirrored rows NW |
| jog_stop | 5 | 22x37 (11,30) | one-shot, `root_m` 0.33 m | brake 1, plant 2, settle 3 | - |  |
| gk_set_hop | 4 | 24x36 (12,30) | one-shot | hop 1, set 2 | - |  |
| chase_slide | 10 | 36x42 (18,30) | one-shot, `root_m` 1.94 m | launch 2, smear 3, contact 4, release 5, steal_window [3, 6], recover 8 | launch 9 m/s @ 10° | partner tackled [2.0, 0.0] same |
| block_tackle | 8 | 34x39 (17,29) | one-shot | load 1, contact 3, release 3, recoil 4 | launch 4 m/s @ 55° | partner block_tackle [0.9, 0.0] opposite; mirrored rows N/NE |
| header_back | 8 | 32x39 (16,33) | one-shot | crouch 1, takeoff 2, head_contact 4, release 4, land 6 | launch 11 m/s @ 30° |  |
| aerial_side_win | 10 | 26x43 (13,36) | one-shot | crouch 1, takeoff 2, bump 4, head_contact 5, release 5, land 7 | launch 14 m/s @ 5° | partner aerial_side_lose [0.0, -0.6] same |
| aerial_side_lose | 10 | 28x39 (14,33) | one-shot, `root_local_m` [0.0, -0.26] m | crouch 1, takeoff 2, bumped 4, land 6, stun_until 8 | - | partner aerial_side_win [0.0, 0.6] same |

### Batch X: 1v1 face-offs, pressure, near-miss block, overtake race, goal-kick placement, loose-ball chases

All ten pass `qa3.py`. `tools/author_x.py` writes them. Total = sum of `durations` (one pass of the loop or one-shot).

| move | frames (total) | cell (origin) | type / motion | events | ball | extras |
|---|---|---|---|---|---|---|
| faceoff_set_attack | 4 (500 ms) | 26x36 (13,29) | loop, in place | - | anim (sits just in front of the right boot) | mirrored rows NW/N. 1v1 standoff: carrier crouched low over the ball, sole hovering (f1), breathing sway. Row = facing the defender |
| faceoff_set_defend | 4 (500 ms) | 28x36 (14,29) | loop, in place | - | - | low wide stance on the toes, arms out, weight foot to foot. Row = facing the carrier |
| jockey_pressure | 8 (640 ms) | 28x37 (14,29) | loop, distance `stride_m` 0.5, `travel_axis` y | - | - | close containing shuffle to the facing's RIGHT (reverse the frames for LEFT); lower and tighter than jockey_R, right hand reaching in. Row = toward the carrier |
| block_lunge_pass | 8 (640 ms) | 28x36 (14,28) | one-shot, `root_local_m` [0.05, 0.22] m | read 1, lunge 2, reach 4, miss 4, recover 6 | engine (untouched pass); `ball[]` = the pass line, ~7 px past the toe on f4 | `fx.png` dust f3; mirrored rows NW; hold f7. NO contact/release: the pass slips by |
| press_close_down | 8 (710 ms) | 30x38 (15,31) | one-shot, `root_m` 0.91 m | brake 2, plant 3, set 5 | - | `fx.png` (speed lines f0-2, dust f3); ends in the faceoff_set_defend stance; hold f7 |
| overtake | 10 (615 ms) | 30x39 (15,32) | one-shot, `root_m` 4.64 m (run pace, surge f4-8) | lean_in 2, bump 3, surge 4, settle 9 | - (engine) | `fx.png` speed lines f4-8, `fx_over.png` burst f3; partner `overtaken` at [0, -0.6] m, same facing, from f3; chain run. Don't add run speed on top of root_m |
| overtaken | 8 (570 ms) | 30x39 (15,32) | one-shot, `root_local_m` [2.34, -0.19] m | bumped 1, stumble 2, recover 4, run 7 | - | `fx.png` dust f2; loses ~2 m on overtake; chain run |
| gk_place_ball | 6 (910 ms) | 34x35 (17,28) | one-shot, `root_local_m` [-0.07, 0] m | place 3, hand_contact 3, step_back 4 | anim; ends on the ground in front (`ball[dir][5]`) | gloves; hold f5, then gk_goal_kick. N/NE rows: ball behind the body (x-ray via `ball_hidden`) |
| ball_chase_stretch | 8 (610 ms) | 30x37 (15,29) | one-shot, `root_local_m` [0.25, 0] m | lunge 3, contact 4, touch_R [4], control 6 | anim (ball rolling away, toed back on f4) | `fx.png`; mirrored rows NW; hold f7 |
| come_back_receive | 8 (670 ms) | 28x35 (14,28) | one-shot, `root_local_m` [0.23, 0] m | read 0, check 1, contact 5, touch_R [5], control 6 | anim (under-hit pass arriving from ahead) | `fx.png`; mirrored rows N/NE; hold f7 |

## 7. Rebuilding
`cd tools && python3 author_<a..q|r1|s|t|v|w|x>.py && python3 build3.py [moves] && python3 qa3.py && python3 previews3.py batchA..batchF` (batch G+ previews are kept outside the repo)
* Opt-in pose keys added in batch H: `head_yaw` (rig3: head looks round), `glint` (build3: vision sparkle in `fx_over.png`), `row_mods.<dir>.yaw_to` (build3: per-row body turn ramped over the move). Batch P adds tint keys `aura_trail`, `aura_flare`, `eyes`, `crackle`, `ring` and `vanish` (fx_tint layers; `tools/fx_sss.py` builds `fx_sss/`). Batch J adds `trail` (afterimages of the previous N frames, placed by the move's root motion, in `fx.png`) and `burst` ([x, y, z, r] impact starburst in `fx_over.png`); batch K adds `head_flip` (rig3: head pasted upside-down on inverted frames, used by flip_throw f4-5). Existing moves build byte-identical.

* Hand-edited frames go in `overrides/<move>/<dir>_<frame>.png` (slot colours, cell-sized). They survive rebuilds.
* The previews (`*_8dir.gif`, `batch*_showcase.gif`) also act out the engine's side: shadows, root motion, the ball after release and partners.
