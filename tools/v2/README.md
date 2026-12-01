# v2 sprite generators

```
./export_everything.sh       # EVERYTHING (sprites, hair, portraits, ball, pitch, crests, patterns, stadium)
./run_all.sh                 # every category
./run_all.sh shots passes    # just some categories
python3 export2.py hair      # hairstyle + headband overlays
```

* `v2.py` - body rig (32x48-class), slot colours, shading, heads, ball
* `hair.py` - 41 procedural hairstyles (front/back overlay layers) + headband
* `scene.py` - multi-actor scene renderer + effects (FX layer)
* `convert.py` - adapts the base animations and the v1 side-view moves to scenes
* `turnmoves.py`, `moves8-12.py`, `base_anims.py` - move definitions (pose data)
* `export2.py` - writes `assets/sprites/<category>/<move>/`:
  `actor_<id>.png` (slot colours), `actor_<id>_uv.png` (jersey UVs), `fx.png`, `atlas.json`, `preview.gif`

Atlas cells: rows = directions (E, SE, S, SW, W, NW, N, NE), columns = frames.
`cells[dir][frame]` lists the actors in draw order with their head anchor
(`x`, `y` in the frame, `dir` of the head, `rot` = 90-degree clockwise steps).
Draw order per actor: hair *back* layer -> body -> hair *front* layer -> headband. FX on top.

Recolouring: see `assets/sprites/slots.json`. Sleeve length = colour the `forearm` slot as
jersey (long) or skin (short); sock length = `shin` slot as sock or skin; gloves = `hand` slot;
armband = `armband` slot (jersey colour when no band).

v3 modules: `r3.py` (ray caster), `body3.py` (body primitives, head, shading, outlines), `portrait.py`,
`ball.py`, `moves13.py` (keeper dives), `moves14.py` (officials), `moves15.py` (celebrations),
`dev.py` / `hairdev.py` (preview sheets to /tmp). Other generators: `tools/pitch`, `tools/crests`,
`tools/patterns`, `tools/stadium`. Contract: `assets/CONTRACT.md`.
