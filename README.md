# SoccerPros

A pixel-art soccer **manager / sim** game (HTML + canvas, no build step).

**Play it: https://dianteclark.github.io/SoccerPros/**

![Goal replay from a live match](docs/gameplay_goal_replay.gif)

## What's in the game

**Manager career**: 16 clubs, 30-week double round robin, the knockout *Pixel Cup* (penalties on a draw),
transfer market with budgets, prize money and trophies, weekly training focus, formations and mentality,
player growth, stat hexagons with S-G grades, and 8-bit portraits.

**Live matches** (`js/engine.js` + `js/live.js`): a real-time physics simulation, not a scripted replay.
* Ball: 3D position and velocity, gravity, bounce, rolling friction, posts and crossbar, out of play.
* Players: steering with acceleration and top speed from their stats, separation (no overlapping), stamina,
  and facing hysteresis (no flicker).
* AI: team shape that follows the ball, pressing, marking, forward runs, pass / shoot / dribble / cross /
  clear decisions, tackles, interceptions, headers.
* Keepers: position on the shot line, and plan saves that resolve when the ball actually arrives
  (dives, catches, parries).
* Set pieces: kick-offs, throw-ins, goal kicks, corners with box positioning, free kicks with walls,
  penalties, fouls, yellow and red cards.
* Touchline: change mentality live, and make up to 5 substitutions (applied at the next stoppage).
  AI managers sub tired players.
* Presentation: broadcast camera, crowd that cheers, officials with whistle, card and flag animations,
  anime cut-ins for special moves unlocked by player stats, goal celebrations, player ratings and man of
  the match.
* Extras: instant goal replays in slow motion, penalty shootouts for level cup ties, floodlit night
  matches and rain (a wet pitch makes the ball skid), a radar minimap, a pre-match screen with line-ups,
  shirt numbers, team-coloured nets, and a running track and stands.
* Seasons: retirements, academy graduates, a season review (champions, Golden Boot, player of the season).
* Quick sim uses a fast stat model (`js/sim.js`) for every other fixture.

Engine tuning: `node tools/game/tune.js 20` runs 20 headless matches and prints goals, shots and event rates.

## Layout

| Path | What |
|---|---|
| `tools/v1/` | Python generators for the first sprite set (16x24 players, NES palette). Archived reference. |
| `assets/v1_archive/` | Exported v1 sprite batches (zips: strips, 8-direction sheets, preview GIFs). |
| `tools/v2/` | Generators for the v2 sprite set (32x48 players, slot colours, customisation layers). |
| `assets/sprites/` | v2 sprite sheets + JSON atlases used by the game. |
| `assets/pitch`, `assets/stadium`, `assets/crests`, `assets/portraits`, `assets/patterns` | Pitch, stands and ad boards, 128 crests, UI busts, 31 jersey patterns (see `assets/CONTRACT.md`). |
| `index.html`, `js/`, `css/` | The game (ES modules, runs straight from GitHub Pages). |
| `js/engine.js` / `js/live.js` | Live match physics + AI / renderer. |
| `js/career.js` | Transfers, cup, prize money. |

## Sprite system (v2)

Players are drawn in **slot colours** (skin, jersey main/trim, shorts, socks, boots, gloves...).
The game swaps slot colours for a player's real colours at load time, and draws hair /
headbands / accessories as separate overlays using per-frame head anchors. That makes
any combination of kit, skin tone, hairstyle and accessory possible without baking
millions of sheets.

Regenerate sprites: see `tools/v2/README.md`.
