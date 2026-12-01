# SoccerPros

A pixel-art soccer **manager / sim** game (HTML + canvas, no build step).

**Play it: https://dianteclark.github.io/SoccerPros/**

## Layout

| Path | What |
|---|---|
| `tools/v1/` | Python generators for the first sprite set (16x24 players, NES palette). Archived reference. |
| `assets/v1_archive/` | Exported v1 sprite batches (zips: strips, 8-direction sheets, preview GIFs). |
| `tools/v2/` | Generators for the v2 sprite set (32x48 players, slot colours, customisation layers). |
| `assets/sprites/` | v2 sprite sheets + JSON atlases used by the game. |
| `index.html`, `js/`, `css/` | The game (ES modules, runs straight from GitHub Pages). |

## Sprite system (v2)

Players are drawn in **slot colours** (skin, jersey main/trim, shorts, socks, boots, gloves...).
The game swaps slot colours for a player's real colours at load time, and draws hair /
headbands / accessories as separate overlays using per-frame head anchors. That makes
any combination of kit, skin tone, hairstyle and accessory possible without baking
millions of sheets.

Regenerate sprites: see `tools/v2/README.md`.
