// Live match renderer: draws the physics engine (engine.js) as a broadcast-style 3/4 view.
// Players are steered by the engine; this file only decides how they look: facing (with hysteresis so
// nobody flickers between directions), stride-synced run cycles, one-shot actions (kick, slide, fall,
// throw-in, celebrations) and anime cut-ins for special moves.
import { dirFromVec, toneRGB } from './sprites.js';
import { MOVE_CAT, prettyMove, KIT_COLOURS, RNG } from './data.js';
import { EGO, SSS } from './ego.js';
import { ARENAS } from './engine.js';
import { Engine, LEN, WID, GOAL_W, GOAL_H, TIME_SCALE, BOX_D, BOX_HW, SIX_D, SIX_HW, PEN_D, CIRCLE_R, setPitch, sizeOf } from './engine.js';
import { MatchAudio } from './audio.js';
import { nesReady, nesAtlas, nesFrame, nesLook, nesMoveFor, nesPrefetch, NES_BASE, NES_LIVE, setTint, nesTrim } from './nes3.js';
import { ABILITIES, ABILITY_BY_ID, TIERS, TYPES, evolved } from './abilities.js';

const PX = 16, PY = 12, ZP = 20, M = 70;        // px per metre (x, y, height), pitch margin
const VW = 960, VH = 540;
const CELEB = ['cel_robot', 'cel_cartwheel', 'cel_heart_hands', 'cel_salute', 'cel_arms_crossed', 'cel_finger_wag', 'badge_kiss', 'slide_pose', 'slide_pose', 'knee_slide', 'jump_fist_pump', 'airplane_run', 'backflip', 'point_to_sky', 'shush', 'muscle_flex', 'knee_punch'];
const sx = x => M + x * PX, sy = y => M + y * PY;
const DIRS8 = ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE'];
// cut-in art for abilities without their own move (B tier) in clashes
// engine action -> live one-actor animation (assets/sprites/live), and the frame to start on so the foot meets the ball
const OPP_DIR = { E: 'W', W: 'E', N: 'S', S: 'N', NE: 'SW', SW: 'NE', NW: 'SE', SE: 'NW' };
const LIVE_ACT = { predator_snap: 'predator_snap', tiki_one_two: 'tiki_one_two', engine_surge: 'engine_surge', hunter_lunge: 'hunter_lunge', overlap_whip: 'overlap_whip', commander_roar: 'commander_roar', fortress_set: 'fortress_set', sweeper_charge: 'sweeper_charge', gk_volley: 'gk_side_volley', gk_roll_sprint: 'gk_quick_roll_sprint', long_throw: 'long_throw', gk_sweep: 'gk_sweeper_slide', gk_scramble: 'gk_scramble_line', knuckle: 'knuckleball_shot', trivela: 'trivela_shot', trivela_pass: 'trivela_pass', curler: 'finesse_curler', panenka: 'panenka', no_look: 'no_look_pass', toe_poke: 'toe_poke', flying_volley: 'flying_volley', backheel: 'backheel_flick', header_down: 'header_down', chest_trap: 'chest_trap', gk_top_R: 'gk_fingertip_topcorner_R', gk_top_L: 'gk_fingertip_topcorner_L', gk_low_R: 'gk_flight_low_R', gk_low_L: 'gk_flight_low_L', gk_pen_R: 'gk_pen_dive_R', gk_pen_L: 'gk_pen_dive_L', gk_scramble: 'gk_scramble_line', gk_sweep: 'gk_sweeper_slide', gk_punch1: 'gk_punch_one', int_dive: 'interception_dive', shoulder_battle: 'shoulder_battle', shirt_tug: 'shirt_tug', shirt_tugged: 'shirt_tugged', nutmegged: 'nutmegged', sombreroed: 'sombreroed', elastico_fall: 'elastico_fall', gk_chipped: 'gk_chipped', sss_brace: 'gk_sss_brace', blown_back: 'gk_blown_back', sss_hold: 'gk_sss_hold', awe: 'awe_look', ego_steal: 'ego_steal', flash_ball: 'sss_flash_step_ball', awaken_run: 'ego_awaken_run', ego_awaken: 'ego_awaken', ego_cut: 'ego_gauntlet_cut', ego_long: 'ego_long_strike', ego_switch: 'ego_cross_field_pass', metavision: 'metavision', flash_step: 'sss_flash_step', sss_shot: 'sss_field_shot', spun: 'defender_spun', left_behind: 'defender_left_behind', crossed: 'crossed', pass: 'driven_pass', through: 'through_pass', lofted: 'lofted_pass', cross: 'cross', shot_power: 'shot_power', shot_placed: 'shot_placed',
  volley: 'volley_strike', header_attack: 'header_attack', header_defend: 'header_defend', chest: 'chest_trap', intercept: 'intercept_stretch',
  poke: 'poke_tackle', shoulder: 'shoulder_charge_live', block: 'standing_block', clear: 'clearance_kick', rabona: 'rabona', turn_touch: 'turn_touch', slide_block: 'slide_block', flick_on: 'flick_on', sim_dive: 'sim_dive', call: 'call', pen_runup: 'pen_runup', miss_hands: 'miss_hands', wall_jump: 'wall_jump', kneel: 'kneel', cramp: 'cramp', aerial_win: 'aerial_win', aerial_lose: 'aerial_lose', flip_throw: 'flip_throw', scorpion_clear: 'scorpion_clear', rainbow: 'rainbow', roulette: 'roulette', fake_shot: 'fake_shot', zone_awaken: 'zone_awaken', diving_header: 'diving_header', diving_clear: 'diving_clear', flying_intercept: 'flying_intercept', ankle_break: 'ankle_break', scan: 'scan', whiff: 'whiff', dash: 'dash_burst', punt: 'punt', star_block: 'star_block', stepover: 'stepover_live', feint: 'body_feint',
  dragback: 'drag_back', cruyff: 'cruyff_turn', burst: 'skill_burst', catch_low: 'catch_low', catch_chest: 'catch_chest', catch_high: 'catch_high',
  parry: 'parry_side', punch: 'punch_clear', goal_kick: 'goal_kick', roll_out: 'roll_out', throw_overarm: 'throw_overarm', smother: 'smother' };
const CONTACT = { pass: 3, through: 3, lofted: 3, cross: 3, shot_power: 3, shot_placed: 3, volley: 2, header_attack: 4, header_defend: 4, poke: 2, clear: 3,
  goal_kick: 3, roll_out: 3, throw_overarm: 3, shoulder: 2, punch: 3, parry: 2, kick: 1 };
const BALL_DIR = new Set(['knuckle', 'trivela', 'trivela_pass', 'curler', 'panenka', 'no_look', 'toe_poke', 'flying_volley', 'header_down', 'rabona', 'turn_touch', 'flick_on', 'aerial_win', 'scorpion_clear', 'diving_header', 'diving_clear', 'punt', 'kick', 'pass', 'through', 'lofted', 'cross', 'shot_power', 'shot_placed', 'volley', 'clear', 'goal_kick', 'roll_out', 'throw_overarm', 'header_attack', 'header_defend']);
const FACE_BALL = new Set(['chest', 'intercept', 'poke', 'shoulder', 'block', 'trap']);
const FALLBACK_MOVE = { pass: 'driven_pass', shot: 'power_shot', dribble: 'body_feint', defend: 'standing_tackle', keeper: 'keeper_low_dive' };
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
const STEP = 1 / 60;
const DIR_I = { E: 0, SE: 1, S: 2, SW: 3, W: 4, NW: 5, N: 6, NE: 7 };
const rgb = c => `rgb(${c[0]},${c[1]},${c[2]})`;

// ---------------------------------------------------------------- pitch art (procedural fallback)
function px(g, x, y, w = 1, h = 1) { g.fillRect(Math.round(x), Math.round(y), w, h); }
function pline(g, x0, y0, x1, y1, w = 2) {
  const n = Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)));
  for (let i = 0; i <= n; i++) px(g, x0 + (x1 - x0) * i / n - w / 2, y0 + (y1 - y0) * i / n - w / 2, w, w);
}
function parc(g, cx, cy, rx, ry, a0, a1, w = 2) {
  const n = Math.ceil((a1 - a0) * Math.max(rx, ry));
  for (let i = 0; i <= n; i++) { const a = a0 + (a1 - a0) * i / n; px(g, cx + Math.cos(a) * rx - w / 2, cy + Math.sin(a) * ry - w / 2, w, w); }
}

function drawPitch(home, away) {
  const c = document.createElement('canvas');
  c.width = LEN * PX + 2 * M; c.height = WID * PY + 2 * M;
  const g = c.getContext('2d');
  const r = RNG(77);
  // surround: dark track
  g.fillStyle = '#1d3b22'; g.fillRect(0, 0, c.width, c.height);
  // grass: mown stripes with a faint cross-cut
  const stripes = 18;
  for (let i = 0; i < stripes; i++) for (let j = 0; j < 6; j++) {
    const light = (i % 2) ^ (j % 2 && false);
    g.fillStyle = light ? '#3f9443' : '#37873b';
    g.fillRect(sx(i * LEN / stripes) - (i === 0 ? 40 : 0), sy(j * WID / 6) - (j === 0 ? 30 : 0),
      LEN * PX / stripes + 1 + (i === 0 || i === stripes - 1 ? 40 : 0), WID * PY / 6 + 1 + (j === 0 || j === 5 ? 30 : 0));
  }
  for (let j = 0; j < 12; j++) { g.fillStyle = j % 2 ? '#ffffff06' : '#00000006'; g.fillRect(sx(-2), sy(j * WID / 12), (LEN + 4) * PX, WID * PY / 12); }
  // blade noise (two tones), denser near the goal mouths where the grass is worn
  for (let k = 0; k < 26000; k++) {
    const x = sx(-2) + r() * (LEN + 4) * PX, y = sy(-1.5) + r() * (WID + 3) * PY;
    g.fillStyle = r() < 0.5 ? '#5fb25f22' : '#1f5a2522'; px(g, x, y, 1, r() < 0.3 ? 2 : 1);
  }
  for (const gx of [0, LEN]) for (let k = 0; k < 900; k++) {
    const x = sx(gx) + (r() - 0.5) * 9 * PX * r(), y = sy(WID / 2) + (r() - 0.5) * 12 * PY * r();
    g.fillStyle = '#8a7a4a33'; px(g, x, y, 2, 1);
  }
  drawMarkings(g, '#f2f7ee');
  decorate(g, home, away);
  // goals (back half: net and far post; the near post is drawn in front of the players)
  for (const side of [0, 1]) drawGoalBack(g, side);
  return c;
}

function decorate(g, home, away) {
  // advertising boards (top, and bottom edge)
  const boards = ['SOCCERPROS', home.short + ' FC', 'PIXEL COLA', away.short + ' FC', 'KICK+', 'GOAL TV'];
  g.font = '9px BoldPixels, ui-monospace, monospace'; g.textBaseline = 'middle';
  for (const [by, h] of [[sy(0) - 26, 14], [sy(WID) + 24, 14]]) {
    for (let i = 0, x = sx(-3); x < sx(LEN + 3); i++, x += 150) {
      const col = [home.kit.jersey, 3, away.kit.jersey, 1, 4, 0][i % 6];
      g.fillStyle = rgb(KIT_COLOURS[col].map(v => v * 0.75)); g.fillRect(x, by, 148, h);
      g.fillStyle = '#00000055'; g.fillRect(x, by + h - 2, 148, 2);
      g.fillStyle = KIT_COLOURS[col][0] + KIT_COLOURS[col][1] > 380 ? '#111' : '#fff';
      g.fillText(boards[i % boards.length], x + 10, by + h / 2);
    }
  }
  for (const fx of [0, LEN]) for (const fy of [0, WID]) {
    g.fillStyle = '#ddd'; g.fillRect(sx(fx) - 1, sy(fy) - 22, 2, 22);
    g.fillStyle = '#f2c230'; g.fillRect(sx(fx) + 1, sy(fy) - 22, 7, 5); g.fillStyle = '#c99a16'; g.fillRect(sx(fx) + 1, sy(fy) - 18, 7, 1);
  }
}

// art-team stadium (assets/stadium): crowd strips, ad boards, corner flags, recoloured per club
async function loadStadium(home, away, night = false, arena = null) {
  // each arena has its own stands (assets/stadium/arenas/<arena>/, same format); the classic stadium is the fallback
  let dir = 'assets/stadium/', meta;
  if (arena) { try { const r = await fetch(`assets/stadium/arenas/${arena}/stadium.json`); if (r.ok) { meta = await r.json(); dir = `assets/stadium/arenas/${arena}/`; } } catch (e) { /* fallback */ } }
  try {
    meta = meta || await (await fetch('assets/stadium/stadium.json')).json();
    const map = {}; for (const v of Object.values(meta.slots)) map[v.rgb.join(',')] = v;
    const H = KIT_COLOURS[home.kit.jersey], H2 = KIT_COLOURS[home.kit.trim], A = KIT_COLOURS[away.kit.jersey], A2 = KIT_COLOURS[away.kit.trim];
    const load = src => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = dir + src; });
    const recolour = async (file, bases) => {
      const img = await load(file);
      const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
      const g = c.getContext('2d'); g.drawImage(img, 0, 0);
      const d = g.getImageData(0, 0, c.width, c.height);
      for (let i = 0; i < d.data.length; i += 4) {
        if (!d.data[i + 3]) continue;
        const v = map[`${d.data[i]},${d.data[i + 1]},${d.data[i + 2]}`];
        if (!v || !bases[v.base]) continue;
        const rgb = toneRGB(v.base, v.tone, bases);
        d.data[i] = rgb[0]; d.data[i + 1] = rgb[1]; d.data[i + 2] = rgb[2];
      }
      g.putImageData(d, 0, 0);
      return c;
    };
    const bases = { home: H, home2: H2, away: A, away2: A2, seat: [44, 50, 62], board: H, board2: [245, 245, 240] };
    const crowd = {};
    const nf = night && meta.files['crowd_home_idle_night.png'] ? '_night' : '';
    for (const k of ['home_idle', 'home_cheer', 'away_idle', 'away_cheer']) crowd[k] = await recolour(`crowd_${k}${nf}.png`, bases);
    const bfile = night && meta.files['ad_boards_night.png'] ? 'ad_boards_night.png' : 'ad_boards.png';
    const boardsA = await recolour(bfile, bases);
    const boardsB = await recolour(bfile, { ...bases, board: A, board2: [20, 22, 28] });
    const flag = await recolour('corner_flag.png', bases);
    let track = null;
    try { track = { h: await recolour('track_h.png', { ...bases, track: [186, 78, 58] }), v: await recolour('track_v.png', { ...bases, track: [186, 78, 58] }) }; } catch (e) { /* optional */ }
    return { meta, crowd, boards: [boardsA, boardsB], flag, track, night: !!nf, dir };
  } catch (e) { return null; }
}

// art-team pitch (assets/pitch): base image + goal overlays layered with the players
// pitch markings (drawn at runtime on top of the art team's line-free grass)
function drawMarkings(g, colour) {
  g.fillStyle = colour;
  const L = (x0, y0, x1, y1) => pline(g, sx(x0), sy(y0), sx(x1), sy(y1));
  L(0, 0, LEN, 0); L(0, WID, LEN, WID); L(0, 0, 0, WID); L(LEN, 0, LEN, WID); L(LEN / 2, 0, LEN / 2, WID);
  parc(g, sx(LEN / 2), sy(WID / 2), CIRCLE_R * PX, CIRCLE_R * PY, 0, Math.PI * 2);
  px(g, sx(LEN / 2) - 2, sy(WID / 2) - 2, 4, 4);
  for (const side of [0, 1]) {
    const d = side ? -1 : 1, x0 = side ? LEN : 0;
    const B = BOX_HW, S6 = SIX_HW;
    L(x0, WID / 2 - B, x0 + d * BOX_D, WID / 2 - B); L(x0 + d * BOX_D, WID / 2 - B, x0 + d * BOX_D, WID / 2 + B); L(x0, WID / 2 + B, x0 + d * BOX_D, WID / 2 + B);
    L(x0, WID / 2 - S6, x0 + d * SIX_D, WID / 2 - S6); L(x0 + d * SIX_D, WID / 2 - S6, x0 + d * SIX_D, WID / 2 + S6); L(x0, WID / 2 + S6, x0 + d * SIX_D, WID / 2 + S6);
    px(g, sx(x0 + d * PEN_D) - 1, sy(WID / 2) - 1, 2, 2);          // a small spot: it must never read as a ball
    const ARC = 5.5, a = Math.acos((BOX_D - PEN_D) / ARC);       // the "D" outside the box
    if (side) parc(g, sx(LEN - PEN_D), sy(WID / 2), ARC * PX, ARC * PY, Math.PI - a, Math.PI + a);
    else parc(g, sx(PEN_D), sy(WID / 2), ARC * PX, ARC * PY, -a, a);
    for (const cy of [0, WID]) parc(g, sx(x0), sy(cy), 1 * PX, 1 * PY, 0, Math.PI * 2);
  }
}

async function loadArtPitch(home, away, deco = true, weather = {}, week = null) {
  try {
    const meta = await (await fetch(LEN > 72 ? 'assets/pitch/pitch.json' : 'assets/pitch/pitch8.json')).json();      // 105 x 68 bases for 9v9 and up, 8v8 bases below (no painted lines)
    const W2 = LEN * PX + 2 * M, H2 = WID * PY + 2 * M, dW = meta.width - W2, dH = Math.round((meta.height - H2) / 2);
    if (dW < 0 || dH < 0) return null;
    if (meta.px_per_m_x !== PX || meta.px_per_m_y !== PY || meta.margin !== M) return null;
    const img = src => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = 'assets/pitch/' + src; });
    const V = meta.base_variants || {};
    const pick = weather.snow && V.snow ? V.snow : weather.rain && V.wet ? V.wet : week != null && week >= 24 && V.worn ? V.worn : [null, V.checker, V.diagonal, V.rings][home.id % 4] || null;
    let base;
    // arena turf drawn by the art team (assets/pitch/arenas/<name>/), when it exists for this surface
    const AR = weather.snow ? 'snow' : weather.dome ? 'dome' : { worn: 'worn_park', turf: 'artificial_turf', dry: 'desert_heat' }[weather.surface] || (weather.arena === 'stadium' ? 'lush_stripes' : null);
    if (AR && LEN > 72) { try { base = await img(`arenas/${AR}/pitch_base.png`); } catch (e) { base = null; } }
    if (!base) try { base = await img(pick || meta.base || meta.image); } catch (e) { base = await img(meta.base || meta.image); }
    // smaller formats: centred crop of the grass plus the real edges (surround, goal-mouth shadows) from the art
    const c = document.createElement('canvas'); c.width = W2; c.height = H2;
    const g = c.getContext('2d'), ox0 = Math.round(dW / 2);
    g.drawImage(base, ox0, dH, W2, H2, 0, 0, W2, H2);
    if (dW || dH) {
      const E = M, Wb = meta.width, Hb = meta.height;
      g.drawImage(base, ox0, 0, W2, E, 0, 0, W2, E); g.drawImage(base, ox0, Hb - E, W2, E, 0, H2 - E, W2, E);
      g.drawImage(base, 0, dH, E, H2, 0, 0, E, H2); g.drawImage(base, Wb - E, dH, E, H2, W2 - E, 0, E, H2);
      for (const [sx0, sy0, dx, dy] of [[0, 0, 0, 0], [Wb - E, 0, W2 - E, 0], [0, Hb - E, 0, H2 - E], [Wb - E, Hb - E, W2 - E, H2 - E]]) g.drawImage(base, sx0, sy0, E, E, dx, dy, E, E);
    }
    // until every arena has its own art: tint the grass to read as the surface
    if (!base.src || !/arenas\//.test(base.src)) {
      const T = { turf: 'rgba(40,140,90,0.16)', dry: 'rgba(200,170,80,0.26)', worn: 'rgba(110,90,50,0.16)' }[weather.surface];
      if (T) { g.save(); g.globalCompositeOperation = 'source-atop'; g.fillStyle = T; g.fillRect(M, M, W2 - 2 * M, H2 - 2 * M); g.restore(); }
      if (weather.surface === 'worn') { g.fillStyle = 'rgba(95,70,40,0.35)'; for (const gx of [M, W2 - M]) { g.beginPath(); g.ellipse(gx + (gx === M ? 40 : -40), H2 / 2, 46, 70, 0, 0, Math.PI * 2); g.fill(); } }
    }
    const LC = meta.line_colour || {}, lc = (weather.snow && LC.snow) || LC.default || [242, 247, 238];
    drawMarkings(g, `rgb(${lc[0]},${lc[1]},${lc[2]})`);
    if (deco) decorate(g, home, away);
    const goals = [];
    for (const [k, side] of [['left', 0], ['right', 1]]) {
      const G = meta.goals[k];
      let im = await img(G.file);
      // team-coloured nets: each goal wears the colour of the side defending it
      if (G.team_file && meta.net_slot) {
        try {
          const tim = await img(G.team_file), cc = document.createElement('canvas'); cc.width = tim.width; cc.height = tim.height;
          const cg = cc.getContext('2d'); cg.drawImage(tim, 0, 0);
          const d = cg.getImageData(0, 0, cc.width, cc.height), slot = {};
          for (const [tone, rgb] of Object.entries(meta.net_slot)) slot[rgb.join(',')] = tone;
          const t = side ? away : home, jc = KIT_COLOURS[t.kit.jersey], col = (0.3 * jc[0] + 0.59 * jc[1] + 0.11 * jc[2]) < 50 ? KIT_COLOURS[t.kit.trim] : jc;
          for (let i = 0; i < d.data.length; i += 4) {
            if (!d.data[i + 3]) continue;
            const tone = slot[`${d.data[i]},${d.data[i + 1]},${d.data[i + 2]}`];
            if (!tone) continue;
            const c = toneRGB('net', tone, { net: col });
            d.data[i] = c[0]; d.data[i + 1] = c[1]; d.data[i + 2] = c[2];
          }
          cg.putImageData(d, 0, 0); im = cc;
        } catch (e) { /* plain net */ }
      }
      goals.push({ side, img: im, x: side ? G.x - dW : G.x, y: G.y - dH });
    }
    return { canvas: c, goals };
  } catch (e) { return null; }
}

function goalPts(side) {
  const d = side ? 1 : -1, gx = side ? LEN : 0;
  const y1 = WID / 2 - GOAL_W / 2, y2 = WID / 2 + GOAL_W / 2, depth = 2;
  return { gx, d, y1, y2, depth };
}
function drawGoalBack(g, side) {
  const { gx, d, y1, y2, depth } = goalPts(side);
  const H = GOAL_H * ZP, bx = sx(gx + d * depth);
  // net mesh: back wall and roof
  g.fillStyle = '#ffffff1c';
  g.beginPath(); g.moveTo(bx, sy(y1) - H * 0.75); g.lineTo(bx, sy(y2) - H * 0.75); g.lineTo(bx, sy(y2)); g.lineTo(bx, sy(y1)); g.fill();
  g.beginPath(); g.moveTo(sx(gx), sy(y1) - H); g.lineTo(bx, sy(y1) - H * 0.75); g.lineTo(bx, sy(y2) - H * 0.75); g.lineTo(sx(gx), sy(y2) - H); g.fill();
  g.fillStyle = '#ffffff40';
  for (let i = 0; i <= 12; i++) { const y = sy(y1) + (sy(y2) - sy(y1)) * i / 12; pline(g, bx, y - H * 0.75, bx, y, 1); pline(g, sx(gx), y - H, bx, y - H * 0.75, 1); }
  for (let j = 0; j <= 5; j++) { const z = H * 0.75 * j / 5; pline(g, bx, sy(y1) - z, bx, sy(y2) - z, 1); }
  for (let j = 1; j < 4; j++) { const t = j / 4, x = sx(gx) + (bx - sx(gx)) * t, z = H + (H * 0.75 - H) * t; pline(g, x, sy(y1) - z, x, sy(y2) - z, 1); }
  // far side net
  for (let j = 0; j <= 4; j++) { const z = H * j / 4; pline(g, sx(gx), sy(y1) - z, bx, sy(y1) - z * 0.75, 1); }
  // far post + crossbar
  g.fillStyle = '#c9cfd6'; g.fillRect(sx(gx) - 1, sy(y1) - H, 3, H);
  g.fillStyle = '#ffffff'; g.fillRect(sx(gx) - 1, sy(y1) - H, 2, H);
}
function drawGoalFront(g, side, ox, oy) {
  const { gx, d, y1, y2, depth } = goalPts(side);
  const H = GOAL_H * ZP, bx = sx(gx + d * depth) - ox, X = sx(gx) - ox;
  g.fillStyle = '#ffffff40';
  for (let j = 0; j <= 4; j++) { const z = H * j / 4; pline(g, X, sy(y2) - oy - z, bx, sy(y2) - oy - z * 0.75, 1); }
  for (let i = 1; i < 4; i++) { const x = X + (bx - X) * i / 4; pline(g, x, sy(y2) - oy, x, sy(y2) - oy - H * (1 - 0.25 * i / 4), 1); }
  // crossbar + near post with a shaded edge
  g.fillStyle = '#c9cfd6'; g.fillRect(X - 1, sy(y1) - oy - H, 3, sy(y2) - sy(y1) + 1); g.fillRect(X - 1, sy(y2) - oy - H, 3, H + 1);
  g.fillStyle = '#ffffff'; g.fillRect(X - 1, sy(y1) - oy - H, 2, sy(y2) - sy(y1)); g.fillRect(X - 1, sy(y2) - oy - H, 2, H);
}

// stands behind the top touchline: rows of fans in both clubs' colours, two bob frames
function drawCrowd(home, away, frame) {
  const c = document.createElement('canvas');
  c.width = LEN * PX + 2 * M; c.height = M - 28;
  const g = c.getContext('2d'), r = RNG(991);
  g.fillStyle = '#20242c'; g.fillRect(0, 0, c.width, c.height);
  for (let row = 0; row < 6; row++) {
    g.fillStyle = row % 2 ? '#2a2f39' : '#262a33'; g.fillRect(0, row * 7, c.width, 7);
  }
  const cols = [KIT_COLOURS[home.kit.jersey], KIT_COLOURS[home.kit.trim], KIT_COLOURS[away.kit.jersey], [200, 200, 200], [60, 60, 70], [150, 40, 40]];
  for (let row = 0; row < 6; row++) for (let x = 2; x < c.width - 2; x += 4 + Math.floor(r() * 2)) {
    if (r() < 0.07) continue;
    const home_ = x < c.width / 2 ? 0.7 : 0.3;
    const col = r() < home_ ? cols[Math.floor(r() * 2)] : cols[2 + Math.floor(r() * 4)];
    const bob = frame && r() < 0.5 ? -1 : 0, arms = frame && r() < 0.25;
    const y = row * 7 + 2 + bob;
    g.fillStyle = rgb(col.map(v => v * (0.7 + row * 0.05))); g.fillRect(x, y + 2, 3, 3);
    g.fillStyle = ['#f0c8a0', '#c68c60', '#8d5532', '#5a3020'][Math.floor(r() * 4)]; g.fillRect(x + 0.5 | 0, y, 2, 2);
    if (arms) { g.fillStyle = rgb(col); g.fillRect(x - 1, y - 1, 1, 2); g.fillRect(x + 3, y - 1, 1, 2); }
  }
  return c;
}

// 8x8 pixel ball, 4 roll frames
function ballFrames() {
  const F = [];
  const base = ['..KKKK..', '.KWWWWK.', 'KWWWWWWK', 'KWWWWWWK', 'KWWWWWWK', 'KWWWWWWK', '.KWWWWK.', '..KKKK..'];
  const spots = [[[3, 3], [4, 3], [3, 4], [4, 4], [1, 2], [6, 5]], [[4, 2], [5, 2], [4, 3], [2, 5], [1, 4], [6, 6]], [[3, 4], [4, 4], [3, 5], [4, 5], [6, 2], [1, 1]], [[2, 3], [3, 3], [2, 4], [5, 5], [6, 3], [4, 1]]];
  for (let f = 0; f < 4; f++) {
    const c = document.createElement('canvas'); c.width = c.height = 8; const g = c.getContext('2d');
    base.forEach((row, y) => [...row].forEach((ch, x) => { if (ch === '.') return; g.fillStyle = ch === 'K' ? '#1a1420' : (y > 4 || x > 5 ? '#c9ccd4' : '#ffffff'); g.fillRect(x, y, 1, 1); }));
    g.fillStyle = '#2a2430';
    for (const [x, y] of spots[f]) if (base[y][x] === 'W') g.fillRect(x, y, 1, 1);
    F.push(c);
  }
  return F;
}

// ---------------------------------------------------------------- officials
function official(id, skin, kitCol = 3) {
  return {
    player: { id, role: 'REF', look: { skin, hair: [0, 3, 7, 12][id.length % 4], hairCol: 0, longSleeve: false, longSock: true, boot: 0, headband: -1, armband: false } },
    team: { id: 'ref' + kitCol, kit: { jersey: kitCol, trim: kitCol === 3 ? 4 : 3, pattern: 'plain', shorts: 3, sock: kitCol } },
  };
}

// ---------------------------------------------------------------- the view
export class LiveMatch {
  constructor(canvas, home, away, seed, { onEvent, onDone, crests, human = -1, knockout = false, week = null, weatherSeed = null, arena = null, wx = null } = {}) {
    this.crests = crests || [];
    this.audio = new MatchAudio();
    // phones get a closer camera (fewer metres on screen, bigger players)
    this.VW = VW; this.VH = VH;
    this.cv = canvas; canvas.width = this.VW; canvas.height = this.VH;
    this.g = canvas.getContext('2d'); this.g.imageSmoothingEnabled = false;
    this.home = home; this.away = away;
    this.onEvent = onEvent || (() => {}); this.onDone = onDone || (() => {});
    nesTrim();                                                     // last match's recoloured sheets are not needed any more
    this.E = new Engine(home, away, seed, { human, knockout, week, deferCuts: true, weatherSeed, arena, wx });
    this.week = week;
    setPitch(sizeOf(home, away));
    this.pitch = drawPitch(home, away);
    this.crowd = [drawCrowd(home, away, 0), drawCrowd(home, away, 1)];
    this.ballF = ballFrames();
    this.speed = 1; this.acc = 0; this.t = 0; this.evSeen = 0; this.running = false;
    this.ready = new Map(); this.promises = new Map();
    this.cam = { x: LEN / 2, y: WID / 2, vx: 0, vy: 0 };
    this.banner = null; this.cut = null; this.excite = 0; this.ballRoll = 0;
    // kit clash: the away side changes kit (render-only clone of the team)
    const cd = (a, c) => Math.hypot(...KIT_COLOURS[a].map((v, i) => v - KIT_COLOURS[c][i]));
    const hk = home.kit, ak = away.kit;
    let awayLook = away;
    if (cd(hk.jersey, ak.jersey) < 140) {
      const alt = [ak.trim, 2, 3, 4, 8, 0, 1].find(j => cd(j, hk.jersey) >= 140 && cd(j, hk.trim) >= 60) ?? 2;
      const trim = cd(ak.jersey, alt) >= 100 ? ak.jersey : (alt === 3 ? 2 : 3);
      awayLook = { ...away, id: away.id + ':alt', kit: { ...ak, jersey: alt, trim, shorts: alt, sock: alt } };
    }
    this.kitTeam = [home, awayLook];
    // glow colour of each player's Ego/SSS layers: white-gold for SSS, otherwise his ability type
    for (const pl of this.E.players) setTint(pl.p, pl.sss ? [255, 236, 160] : (pl.ab && pl.ab[0] ? TYPES[pl.ab[0].type].col : [120, 220, 255]));
    this.look = new Map();
    for (const pl of this.E.players) { const t = this.kitTeam[pl.side]; this.look.set(pl, { pl, dir: pl.side ? 'W' : 'E', cand: null, candT: 0, phase: Math.random() * 8, act: null, seenAct: 0, cast: { main: { player: pl.p, team: t }, main_keeper: { player: pl.p, team: t } } }); }
    // the officials wear a colour that clashes with nobody
    const used = [hk.jersey, this.kitTeam[1].kit.jersey];
    const refKit = [3, 11, 14, 12, 0, 6].find(j => used.every(u => cd(j, u) >= 140)) ?? 12;   // never yellow: keepers wear it
    // officials: referee + two assistants on the diagonal system
    this.refs = [
      { kind: 'ref', x: LEN / 2 - 6, y: WID / 2 + 8, vx: 0, vy: 0, ...official('ref', 2, refKit) },
      { kind: 'ar', top: true, x: LEN * 0.75, y: -0.55, vx: 0, vy: 0, ...official('ar1', 4, refKit) },
      { kind: 'ar', top: false, x: LEN * 0.25, y: WID + 1.2, vx: 0, vy: 0, ...official('ar2', 1, refKit) },
    ];
    for (const o of this.refs) o.look = { dir: 'S', cand: null, candT: 0, phase: 0, act: null, cast: { main: { player: o.player, team: o.team } } };
  }

  async preload(progress) {
    const st = this.stadium = await loadStadium(this.home, this.away, !!this.E.weather.night, this.E.weather.arena);
    await this.loadCards();
    const art = await loadArtPitch(this.home, this.away, !st, this.E.weather, this.week);
    if (art) { this.pitch = art.canvas; this.goalArt = art.goals; }
    if (st) {
      // crowd strips (home fans left, away fans right) baked per frame into full-width canvases; boards in front
      const W = this.pitch.width, fw = st.meta.files['crowd_home_idle.png'].frame_w, fh = st.meta.files['crowd_home_idle.png'].frame_h;
      this.crowd = [];
      for (const mood of ['idle', 'cheer']) for (let f = 0; f < 4; f++) {
        const c = document.createElement('canvas'); c.width = W; c.height = fh; const g = c.getContext('2d');
        for (let x = 0; x < W; x += fw) g.drawImage(st.crowd[(x < W / 2 ? 'home_' : 'away_') + mood], f * fw, 0, fw, fh, x, 0, fw, fh);
        this.crowd.push(c);
      }
      const B = st.meta.files['ad_boards.png'], pg = this.pitch.getContext('2d');
      const boardRow = (y, flip) => { for (let i = 0, x = sx(-4); x < sx(LEN + 4); i++, x += B.board_w) { const k = (i + (flip ? 5 : 0)) % B.count; pg.drawImage(st.boards[(i + (flip ? 1 : 0)) % 2], 0, k * B.board_h, B.board_w, B.board_h, x, y, B.board_w, B.board_h); } };
      this.boardTop = sy(0) - 22; this.boardRow = boardRow;
      // running track: bottom edge (kerb toward the pitch) and behind both goals
      if (st.track) {
        const H = st.track.h, V = st.track.v, PH = this.pitch.height, PW = this.pitch.width;
        for (let x = 0; x < PW; x += H.width) pg.drawImage(H, x, PH - H.height);
        for (let y = 0; y < PH - H.height; y += V.height) {
          pg.drawImage(V, PW - V.width + 12, y);
          pg.save(); pg.translate(V.width - 12, y); pg.scale(-1, 1); pg.drawImage(V, 0, 0); pg.restore();
        }
      }
      boardRow(sy(WID) + 22, true);
      this.flagF = st.meta.files['corner_flag.png'];
    }
    const A = this.A = {};
    this.L = {};
    // NES3 art is the only moveset: engine animation names map onto NES3 moves
    if (!(await nesReady())) throw new Error('sprites failed to load');
    this.nes = true;
    await Promise.all(Object.entries(NES_BASE).map(async ([k, v]) => { const a = await nesAtlas(v); if (a) A[k] = a; }));
    await Promise.all(Object.entries(NES_LIVE).map(async ([k, v]) => { const a = await nesAtlas(v); if (a) this.L[k] = a; }));
    if (A.ref_card_red) A.ref_card_red = { ...A.ref_card_red, base: A.ref_card_red.base + ':red', cardCol: [228, 0, 88] };
    if (A.ref_card_sprint) A.ref_card_sprint_red = { ...A.ref_card_sprint, base: A.ref_card_sprint.base + ':red', cardCol: [228, 0, 88] };
    for (const o of this.refs) o.look.runA = o.kind === 'ar' && A.linesman_run ? A.linesman_run : null;
    this.fxShadows = false;
    // skill beats (the frame the defender is beaten on) and how long every action lasts in the art
    const dur = a => a ? a.durations.reduce((x, y) => x + y, 0) / 1000 : 0, upTo = (a, f) => a.durations.slice(0, f).reduce((x, y) => x + y, 0) / 1000;
    const BEAT = { phantom_step: 'burst', crossover: 'touch_L', stepover: 'touch_L', elastico: 'snap', nutmeg: 'through_legs', drag_back: 'turn', cruyff: 'turn', burst_cut: 'burst', roulette: 'touch_L', rainbow_flick: 'apex', fake_shot: 'burst', ego_gauntlet_cut: 'cut', la_croqueta: 'touch_L', heel_chop: 'touch_R', ball_roll: 'touch_R', scoop_turn: 'touch_R', sombrero_flick: 'touch_R', burst_cut_R: 'touch_R' };
    this.E.skillT = {};
    for (const [m, ev] of Object.entries(BEAT)) { const a = this.L[m]; if (!a) continue; const e = a.events && a.events[ev]; const f = Array.isArray(e) ? e[0] : e; this.E.skillT[m] = { beat: f != null ? upTo(a, f) : dur(a) * 0.55, total: dur(a) }; }
    this.E.actT = {};
    for (const [n, k] of Object.entries(LIVE_ACT)) if (this.L[k]) this.E.actT[n] = dur(this.L[k]);
    this.E.actT.fall = dur(A.tackled || A.fall) + 0.2;
    // tell the engine how long each kick takes to reach contact in the art, so wind-ups play at 1x
    this.E.contactT = {};
    for (const n of ['gk_volley', 'gk_roll_sprint', 'long_throw', 'pass', 'through', 'lofted', 'cross', 'goal_kick', 'punt', 'clear', 'shot_power', 'shot_placed', 'volley', 'flip_throw', 'rabona', 'ego_long', 'ego_switch', 'sss_shot', 'knuckle', 'trivela', 'trivela_pass', 'curler', 'panenka', 'no_look', 'toe_poke', 'backheel']) {
      const a = this.L[LIVE_ACT[n]]; if (!a || !a.contactF) continue;
      this.E.contactT[n] = Math.max(0.18, Math.min(n.startsWith('ego') || n.startsWith('sss') ? 1.2 : 0.7, a.durations.slice(0, a.contactF).reduce((x, y) => x + y, 0) / 1000));
    }
    if (this.E.weather.night) { try { this.glow = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = (this.stadium && this.stadium.dir || 'assets/stadium/') + 'light_glow.png'; }); } catch (e) { this.glow = null; } }
    // NES3 ball (5 px, 2 roll frames) + its shadow
    try {
      const img = src => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = 'assets/sprites_nes3/' + src; });
      this.ballArt = { frame: 5, frames: 2, centre: [2.5, 2.5], img: await img('ball.png'), sh: await img('shadow.png') };
      if (this.E.weather.snow) {                         // the orange winter ball
        const bi = this.ballArt.img, c = document.createElement('canvas'); c.width = bi.width; c.height = bi.height;
        const g = c.getContext('2d'); g.drawImage(bi, 0, 0);
        const d = g.getImageData(0, 0, c.width, c.height);
        for (let i = 0; i < d.data.length; i += 4) {
          if (!d.data[i + 3]) continue;
          const l = (d.data[i] + d.data[i + 1] + d.data[i + 2]) / 3;
          if (l > 120) { const k = l / 255; d.data[i] = 255 * k; d.data[i + 1] = 120 * k; d.data[i + 2] = 20 * k; }
        }
        g.putImageData(d, 0, 0); this.ballArt.img = c;
      }
    } catch (e) { this.ballArt = null; }
    // special-move atlases for everything the 22 players can do (json only; frames are dressed on demand)
    this.moves = {};
    const want = new Set();
    for (const pl of this.E.players) for (const cat of ['shots', 'dribbles', 'defense', 'passes', 'keeper']) for (const m of this.E.unlocked(pl, cat)) want.add(m);
    want.add('set_piece_kick');
    for (const pl of this.E.players) for (const a of pl.ab || []) {
      if (a.move) want.add(a.move);
      const typ = a.type === 'tech' ? 'technique' : a.type;
      for (const e_ of ['clash', 'breakthrough', 'locked_down']) this.fxImg(`${e_}_${typ}.png`);
    }
    for (const m of Object.values(FALLBACK_MOVE)) want.add(m);
    // cut-ins: with NES3 art every special maps onto the matching NES3 move
    await Promise.all([...want].map(async m => { const cat = MOVE_CAT[m]; if (!cat) return; const n = nesMoveFor(m, cat); if (n) this.moves[m] = await nesAtlas(n); }));
    // dress run + idle for everyone up front (so nobody pops in)
    const all = [...this.E.players.map(pl => this.lookOf(pl).cast), ...this.refs.map(o => o.look.cast)];
    let n = 0;
    for (const pl of this.E.players.filter(p => p.gk)) if (A.keeper_ready) for (const d of ['E', 'W', 'SE', 'SW', 'NE', 'NW', 'S', 'N']) for (let f = 0; f < A.keeper_ready.frames; f++) this.load(A.keeper_ready, d, f, this.lookOf(pl).cast);
    for (const cast of all) {
      const jobs = [];
      for (const d of ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE']) {
        for (let f = 0; f < A.run.frames; f++) jobs.push(this.load(A.run, d, f, cast));
        for (let f = 0; f < A.idle.frames; f++) jobs.push(this.load(A.idle, d, f, cast));
        for (const g of [A.jog, A.walk, A.sprint, A.dribble, A.backpedal, A.jockey, A.stunned, A.turn_L, A.turn_R, A.sprint_turn, A.sprint_turn_right, this.L.shield, A.solo_charge, this.L.idle_look_around, A.gk_rush_out, this.L.chase_recover, A.slide_tackle, A.tackled, this.L.whiff_lunge, this.L.dash_burst]) if (g) for (let f = 0; f < g.frames; f++) jobs.push(this.load(g, d, f, cast));
      }
      await Promise.all(jobs);
      progress && progress(++n / all.length);
    }
    // every other move: layer files fetched in the background (common moves first), so a first use never stalls
    { const looks = [...new Map(all.map(c => { const l = nesLook(c.main.player, c.main.team); return [l.hairShape + '|' + l.pattern + '|' + !!l.headband, l]; })).values()];
      const first = ['short_pass', 'driven_pass', 'through_ball', 'lofted_pass', 'powershot', 'placed_shot', 'first_touch', 'thigh_trap', 'tackle', 'poke_steal', 'whiff_lunge', 'crossed_stumble', 'ankle_break', 'tackled', 'get_up', 'header', 'clear_header', 'crossover', 'stepover', 'nutmeg', 'drag_back', 'burst_cut', 'cruyff', 'chase_recover', 'intercept'];
      const rest = [...new Set([...Object.values(NES_BASE), ...Object.values(NES_LIVE)])].filter(m => !first.includes(m));
      setTimeout(() => nesPrefetch(first.concat(rest), looks), 300); }
    // warm kicks in the background
    for (const cast of all.slice(0, 22)) for (const d of ['E', 'W', 'SE', 'NE', 'SW', 'NW']) for (let f = 0; f < A.kick.frames; f++) this.req(A.kick, d, f, cast);
  }

  // size the canvas to the screen: whole device pixels per game pixel (crisp), ~380-440 game px tall
  fit(cssW, cssH) {
    // in match mode the canvas is CSS-sized to the whole screen (100vw x 100dvh); measure what it really got
    if (cssW == null) {
      const full = document.body.classList.contains('match-mode');
      const r = full ? this.cv.getBoundingClientRect() : null;
      const vv = window.visualViewport;
      cssW = (r && r.width) || Math.max(window.innerWidth, vv ? vv.width : 0);
      cssH = (r && r.height) || Math.max(window.innerHeight, vv ? vv.height : 0);
    }
    this.fitCss = [cssW, cssH];
    const dpr = window.devicePixelRatio || 1;
    // close camera: ~250 game px tall (players ~12% of the screen); duels zoom further in (see zoomK)
    const z = Math.max(1, Math.round(cssH * dpr / 250));
    const VW = Math.max(400, Math.floor(cssW * dpr / z)), VH = Math.max(220, Math.floor(cssH * dpr / z));
    this.VW = Math.min(VW, 1400); this.VH = Math.min(VH, 700);
    const c = this.cv; c.width = this.VW; c.height = this.VH;
    if (!document.body.classList.contains('match-mode')) { c.style.width = (this.VW * z / dpr) + 'px'; c.style.height = (this.VH * z / dpr) + 'px'; }
    else { c.style.width = ''; c.style.height = ''; }   // CSS stretches the last <1 game-pixel to the screen edge
    this.g = c.getContext('2d'); this.g.imageSmoothingEnabled = false;
    // HUD on its own overlay at a finer pixel (hp device px per HUD px), so the close camera doesn't blow it up
    const hp = Math.max(1, Math.round(z / 1.7));
    if (!this.hud || !this.hud.isConnected) {
      this.hud = document.createElement('canvas'); this.hud.className = 'hudlayer';
      this.hud.style.cssText = 'position:absolute;pointer-events:none;image-rendering:pixelated;z-index:1';
      c.insertAdjacentElement('afterend', this.hud);
      const par = c.parentElement; if (par && getComputedStyle(par).position === 'static') par.style.position = 'relative';
    }
    this.hudW = Math.round(this.VW * z / hp); this.hudH = Math.round(this.VH * z / hp);
    this.hud.width = this.hudW; this.hud.height = this.hudH;
    this.hudG = this.hud.getContext('2d'); this.hudG.imageSmoothingEnabled = false;
    this.placeHud();
    this.drops = null; this.flakes = null;
    if (!this.running) this.draw && this.pitch && this.A && this.draw();
  }

  placeHud() {
    const c = this.cv, h = this.hud; if (!h) return;
    if (getComputedStyle(c).position === 'fixed') { h.style.position = 'fixed'; h.style.zIndex = '2'; const r = c.getBoundingClientRect(); h.style.left = r.left + 'px'; h.style.top = r.top + 'px'; h.style.width = r.width + 'px'; h.style.height = r.height + 'px'; }
    else { h.style.position = 'absolute'; h.style.zIndex = '1'; h.style.left = c.offsetLeft + 'px'; h.style.top = c.offsetTop + 'px'; h.style.width = c.offsetWidth + 'px'; h.style.height = c.offsetHeight + 'px'; }
  }
  lookOf(pl) {
    let L = this.look.get(pl);
    if (!L) {
      const t = this.kitTeam[pl.side];
      L = { pl, dir: 'N', cand: null, candT: 0, phase: 0, act: null, seenAct: pl.actN, cast: { main: { player: pl.p, team: t }, main_keeper: { player: pl.p, team: t } } };
      this.look.set(pl, L);
    }
    return L;
  }
  // dress the incoming player first, then queue the change for the next stoppage
  async requestSub(side, outId, inId) {
    const p = this.E.teams[side].players.find(x => x.id === inId);
    if (!p) return false;
    const cast = { main: { player: p, team: this.kitTeam[side] }, main_keeper: { player: p, team: this.kitTeam[side] } };
    const jobs = [];
    for (const d of ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE']) {
      for (let f = 0; f < this.A.run.frames; f++) jobs.push(this.load(this.A.run, d, f, cast));
      for (let f = 0; f < this.A.idle.frames; f++) jobs.push(this.load(this.A.idle, d, f, cast));
    }
    await Promise.all(jobs);
    return this.E.requestSub(side, outId, inId);
  }

  key(a, d, f, cast) { return `${a.base}|${d}|${f}|` + Object.entries(cast).map(([k, v]) => k + ':' + v.player.id + ':' + v.team.id).join(','); }
  load(a, d, f, cast) {
    const k = this.key(a, d, f, cast);
    if (!this.promises.has(k)) {
      const job = nesFrame(a, d, f, nesLook(cast.main.player, cast.main.team, { card: a.cardCol }));
      this.promises.set(k, job.then(c => { this.ready.set(k, c); return c; }).catch(() => null));
    }
    return this.promises.get(k);
  }
  warmNear() {
    const E = this.E, b = E.ball, Lv = this.L, A = this.A;
    const atk = ['driven_pass', 'short_pass', 'through_ball', 'lofted_pass', 'powershot', 'placed_shot', 'cross', 'chip', 'crossover', 'stepover', 'nutmeg', 'drag_back', 'cruyff', 'burst_cut', 'elastico', 'roulette', 'rainbow_flick', 'phantom_step', 'fake_shot', 'shield', 'first_touch', 'thigh_trap'];
    const def = ['tackle', 'poke_steal', 'whiff_lunge', 'crossed_stumble', 'ankle_break', 'tackled', 'get_up', 'chase_recover', 'intercept', 'flying_intercept', 'block', 'clear_header', 'header', 'aerial_win', 'aerial_lose'];
    const pick = n => Lv[n] || A[n] || (Lv[Object.keys(NES_LIVE).find(k => NES_LIVE[k] === n)]) || null;
    if (!this.warmSets) this.warmSets = { atk: atk.map(pick).filter(Boolean), def: def.map(pick).filter(Boolean) };
    for (const pl of E.players) {
      const d = Math.hypot(pl.x - b.x, pl.y - b.y); if (d > 12) continue;
      const cast = this.lookOf(pl).cast, set = b.owner === pl || d < 4 ? this.warmSets.atk.concat(this.warmSets.def) : this.warmSets.def;
      for (const a of set) this.req(a, 'E', 0, cast);
    }
  }
  // per-frame sprite lookup without building strings: atlas -> cast -> [dir*64 + frame] (no garbage, no GC hitches)
  req(a, d, f, cast) {
    if (!a) return null;
    const rc = this.rc || (this.rc = new WeakMap());
    let m = rc.get(a); if (!m) rc.set(a, m = new WeakMap());
    let arr = m.get(cast); if (!arr) m.set(cast, arr = []);
    const i = (DIR_I[d] || 0) * 64 + f, c = arr[i];
    if (c) return c;
    if (c === undefined) {
      const done = this.ready.get(this.key(a, d, f, cast));          // already dressed (e.g. preloaded): hand it over now, no blank frame
      if (done) return (arr[i] = done);
      arr[i] = null; this.load(a, d, f, cast).then(img => { arr[i] = img || undefined; });
    }
    return null;
  }

  start() { this.running = true; this.last = performance.now(); try { this.audio.start(); this.audio.whistle(); } catch (e) { /* no audio */ } requestAnimationFrame(ts => this.loop(ts)); this.warmCutins(); }
  // compose the single-actor A/S cut-in frames in the background so a special never opens on an empty band
  warmCutins() {
    const jobs = [];
    for (const pl of this.E.players) for (const ab of pl.ab || []) {
      if (ab.tier === 'B' || !ab.move) continue;
      const a = this.moves[ab.move]; if (!a || a.actors.some(id => id !== 'main' && id !== 'main_keeper')) continue;
      const t = this.kitTeam[pl.side], cast = { main: { player: pl.p, team: t }, main_keeper: { player: pl.p, team: t } };
      for (const dir of ['E', 'W']) for (let f = 0; f < a.frames; f++) jobs.push([a, dir, f, cast]);
    }
    const step = () => { if (!this.running) return; for (let i = 0; i < 4 && jobs.length; i++) this.load(...jobs.shift()); if (jobs.length) setTimeout(step, 30); };
    setTimeout(step, 1500);
  }
  stop() {
    this.running = false; this.audio.stop(); if (this.hud) { this.hud.remove(); this.hud = null; this.hudG = null; }
    if (this.keepAfterStop) return;                     // the highlights reel still needs its art
    this.release();
  }
  // free the big canvases now instead of waiting for GC (phones run out of canvas memory after a few matches otherwise)
  release() {
    const kill = c => { if (c && c.getContext) { c.width = 0; c.height = 0; } };
    kill(this.pitch); kill(this.wc); kill(this.lightMap); (this.crowd || []).forEach(kill);
    if (this.cardCache) for (const v of this.cardCache.values()) kill(v);
    if (this.ready) for (const v of this.ready.values()) kill(v);
    this.ready = new Map(); this.promises = new Map(); this.cardCache = null; this.crowd = []; this.lightMap = null;
    nesTrim();
  }

  skip() {
    this.stop();
    const E = this.E;
    let guard = 0;
    while (!E.done && guard++ < 500000) { E.clearHighlight(); E.step(STEP * 2); }
    this.flushEvents();
    return E.result();
  }

  loop(ts) {
    if (!this.running) return;
    if (this.cv && !this.cv.isConnected && this.t > 1) { this.stop(); return; }   // navigated away
    const dt = Math.max(0, Math.min(0.05, (ts - this.last) / 1000)); this.last = Math.max(ts, this.last);
    this.update(dt);
    this.draw();
    if (this.E.done && !this.doneFired) {
      this.doneT = (this.doneT || 0) + dt;
      if (this.doneT > 1.5) { this.doneFired = true; this.running = false; this.onDone(this.E.result()); return; }
    }
    requestAnimationFrame(t => this.loop(t));
  }

  flushEvents() {
    const ev = this.E.events;
    while (this.evSeen < ev.length) {
      const e = ev[this.evSeen++];
      this.onEvent(e);
      const ref = this.refs[0], au = this.audio;
      // anime playmaking cues
      if (e.type === 'link' || e.type === 'vision') {
        const pl = this.E.players.find(p => p.p.id === e.player);
        if (pl && e.zone) (this.zonesFX = this.zonesFX || []).push({ fx: pl.x, fy: pl.y, x: e.zone[0], y: e.zone[1], t: 0, kind: e.type, col: e.type === 'vision' ? TYPES.read.col : TYPES.speed.col });
      }
      if (['beaten', 'solo', 'dash'].includes(e.type) && this.speed <= 2) {
        const pl = this.E.players.find(p => p.p.id === e.player), vic = e.victim && this.E.players.find(p => p.p.id === e.victim);
        const pops = this.textPops = this.textPops || [];
        if (e.type === 'beaten' && vic) { this.zoomHold = this.t + 1.3; pops.push({ pl: vic, text: e.count >= 2 ? `x${e.count}!` : 'CROSSED!', col: [255, 120, 80], t: 0 }); if (!(this.lastSlow > this.t - 5)) { this.slowmo = 0.32; this.lastSlow = this.t; } }
        if (e.type === 'solo' && pl) pops.push({ pl, text: 'SOLO RUN!', col: [248, 184, 0], t: 0 });
        if (e.type === 'dash' && pl) pops.push({ pl, text: 'DASH!', col: TYPES.speed.col, t: 0 });
      }
      if (e.type === 'ability') {
        const pl = this.E.players.find(p => p.p.id === e.player), ab = ABILITY_BY_ID[e.ability] && evolved(ABILITY_BY_ID[e.ability], e.evo || 0);
        if (pl && ab && (ab.cat === 'shot' || ab.cat === 'pass')) this.trailCol = rgb(TYPES[ab.type].col);
        if (pl && ab) { (this.popups = this.popups || []).push({ pl, ab, t: 0 }); if (this.speed <= 2) au.cheer(ab.tier === 'B' ? 0.08 : 0.16); }
      }
      if (['foul', 'penalty', 'freekick', 'kickoff'].includes(e.type) && this.speed <= 2) au.whistle();
      else if (e.type === 'halftime') au.whistle('double');
      else if (e.type === 'fulltime') au.whistle('long');
      if (e.type === 'save' && this.L.gk_save_roar && Math.random() < 0.5) { const k = this.E.players.find(p => p.gk && p.side === e.team); if (k) { const Lk = this.lookOf(k); setTimeout(() => { if (!Lk.act && this.E.ball.owner === k) Lk.act = { a: this.L.gk_save_roar, f: 0, ft: 0, dir: this.E.dirOf(k.side) > 0 ? 'E' : 'W' }; }, 700); } }
      if (e.type === 'goal' && this.L.rally_clap) { const cap = this.E.players.filter(p => p.side !== e.team && !p.gk).sort((a, b) => (b.p.ovr || 0) - (a.p.ovr || 0))[0]; if (cap) { const Lc = this.lookOf(cap), rc = this.L.rally_clap; setTimeout(() => { if (!Lc.act) Lc.act = { a: rc, f: 0, ft: 0, dir: Lc.dir, next: rc, then: rc }; }, 2600); } }
      if (e.type === 'goal') { { const k = this.E.players.find(p => p.gk && p.side !== e.team); if (k && this.L.gk_kick_post && Math.random() < 0.6) { const Lk = this.lookOf(k); setTimeout(() => { if (!Lk.act) Lk.act = { a: this.L.gk_kick_post, f: 0, ft: 0, dir: this.E.dirOf(k.side) > 0 ? 'W' : 'E', hold: true }; }, 1100); } }
        au.roar(); if (this.speed <= 2) { this.slowmo = 0.55; this.shake = 0.45; } try { navigator.vibrate && navigator.vibrate([40, 40, 90]); } catch (er) {} }
      else if ((e.type === 'post' || e.type === 'bar') && this.speed <= 2) this.shake = Math.max(this.shake || 0, 0.25);
      else if (['save', 'post', 'bar'].includes(e.type) && this.speed <= 2) au.ooh();
      else if (e.type === 'pen') e.scored ? au.cheer(0.45) : au.ooh();
      else if (e.type === 'shot' && e.move && this.speed <= 2) au.cheer(0.18);
      if (e.type === 'foul') this.officialAct(ref, 'ref_whistle');
      else if (e.type === 'yellow' || e.type === 'red') {
        const vp = this.E.players.find(p => p.p.id === e.player), far = vp && Math.hypot(ref.x - vp.x, ref.y - vp.y) > 5 && this.A.ref_card_sprint;
        const nm = far ? (e.type === 'red' ? 'ref_card_sprint_red' : 'ref_card_sprint') : 'ref_card_' + e.type;
        if (ref.look.act) ref.look.act.next = this.A[nm] || this.A['ref_card_' + e.type]; else this.officialAct(ref, this.A[nm] ? nm : 'ref_card_' + e.type);
      }
      else if (e.type === 'pen') { if (!(e.scored ? this.showCard('goal', e.team, { sub: e.text, dur: 1.5 }) : this.showCard('save', 1 - e.team, { sub: e.text, dur: 1.5 }))) this.banner = { text: e.scored ? 'SCORED!' : 'MISSED!', sub: e.text, t: 0, dur: 1.4, big: true }; if (e.scored) this.excite = 2; }
      else if (e.type === 'advantage') { if (this.A.ref_advantage) this.officialAct(ref, 'ref_advantage'); const vp = this.E.players.find(p => p.p.id === e.player); if (vp) (this.textPops = this.textPops || []).push({ pl: vp, text: 'ADVANTAGE', col: [120, 220, 255], t: 0 }); }
      else if (e.type === 'sub') { const T = this.E.teams[e.team], pin = T && T.players.find(p => p.id === e.player), pout = T && T.players.find(p => p.id === e.out); if (pin && pout) this.subBoard = { t: 0, side: e.team, pin, pout }; }
      else if (e.type === 'goal') { this.officialAct(ref, 'ref_point', null, LEN / 2, WID / 2); this.clipPending = 50; this.lastGoalText = `${e.min}'  ${e.text}`; }
      else if (['throw', 'corner', 'goalkick'].includes(e.type)) {
        const b = this.E.ball, ar = this.refs.slice(1).sort((p, q) => Math.hypot(p.x - b.x, p.y - b.y) - Math.hypot(q.x - b.x, q.y - b.y))[0];
        this.officialAct(ar, 'linesman_flag_up');
      }
      if (e.type === 'goal') { if (!this.showCard('goal', e.team, { sub: e.text.replace(/^GOAL! /, ''), dur: 2.8 })) this.banner = { text: 'GOAL!', sub: e.text.replace(/^GOAL! /, ''), t: 0, dur: 2.6, big: true }; this.excite = 4; }
      else if (e.type === 'penalty' && this.speed <= 2) this.showCard('penalty', e.team, { dur: 2 });
      else if (e.type === 'offside' && this.speed <= 2) this.showCard('offside', null, { scale: 1, dur: 1.6, y: 60 });
      else if (e.type === 'save' && e.move && !e.routine && this.speed <= 2) this.showCard('save', e.team, { scale: 1, dur: 1.5, y: 60 });
      if ((e.type === 'halftime' || e.type === 'fulltime') && !this.E.so) this.statCard = { t: 0, dur: e.type === 'halftime' ? 4 : 5, title: e.type === 'halftime' ? 'HALF-TIME' : 'FULL-TIME' };
      if (['halftime', 'fulltime', 'kickoff'].includes(e.type) && this.statCard && e.type !== 'kickoff') { /* card shows instead of banner */ }
      if (e.type === 'kickoff') this.showCard('kick_off', null, { scale: 1, dur: 1.8, y: 96 });
      if (e.type === 'halftime' || e.type === 'fulltime') this.showCard(e.type === 'halftime' ? 'half_time' : 'full_time', null, { scale: 1, dur: this.statCard ? this.statCard.dur : 3, y: 20 });
      if (['halftime', 'fulltime', 'kickoff'].includes(e.type) && this.statCard && e.type !== 'kickoff') { /* card shows instead of banner */ }
      else if (['halftime', 'fulltime', 'kickoff'].includes(e.type)) {
        const W = this.E.weather, cond = e.type === 'kickoff' ? [ARENAS[W.arena] ? ARENAS[W.arena].name : null, W.night ? 'Under the lights' : null, { snow: 'Snow', rain: 'Rain', heat: 'Heat', cold: 'Freezing', fog: 'Fog', dome: 'Perfect conditions' }[W.kind] || (W.overcast ? 'Overcast' : null)].filter(Boolean).join(' · ') : '';
        this.banner = { text: e.text + (cond ? '  ·  ' + cond : ''), t: 0, dur: 2.6 };
      }
      else if (e.type === 'save' || e.type === 'post' || e.type === 'bar') this.excite = Math.max(this.excite, 1.5);
    }
  }

  // ---------------------------------------------------------------- update
  update(dt) {
    this.t += dt;
    const E = this.E;
    if (this.banner) { this.banner.t += dt; if (this.banner.t > this.banner.dur) this.banner = null; }
    if (this.statCard) { this.statCard.t += dt; if (this.statCard.t > this.statCard.dur) this.statCard = null; }
    if (this.card) { this.card.t += dt; if (this.card.t > this.card.dur) this.card = null; }
    this.excite = Math.max(0, this.excite - dt);
    this.updateFX(dt);
    if (document.body.classList.contains('match-mode') && (this.t - (this.fitChk || 0)) > 0.4) {
      this.fitChk = this.t;
      const r = this.cv.getBoundingClientRect(), f = this.fitCss || [0, 0];
      if (Math.abs(r.width - f[0]) > 2 || Math.abs(r.height - f[1]) > 2) { this.fit(); this.onRefit && this.onRefit(); }
    }
    if (this.paused) { this.last = performance.now(); this.updateCamera(dt); return; }
    if (this.cut) { this.updateCut(dt); return; }
    if (this.replay) {
      const R = this.replay;
      R.i += dt * 60 * R.rate; R.t += dt;
      const S = R.clip[Math.min(R.clip.length - 1, Math.floor(R.i))];
      const c = this.rcam, tx = S.b[0], ty = S.b[1];
      c.vx += ((tx - c.x) * 6.25 - c.vx * 5) * dt; c.vy += ((ty - c.y) * 6.25 - c.vy * 5) * dt; c.x += c.vx * dt; c.y += c.vy * dt;
      if (R.i >= R.clip.length - 1 || R.skip) { this.replay = null; this.last = performance.now(); }
      return;
    }
    if (this.reel) {
      const next = this.reel.shift();
      if (!next) { this.reel = null; this.running = false; const f = this.onReelEnd; this.onReelEnd = null; f && f(); return; }
      const b0 = next.clip[0].b;
      this.replay = { clip: next.clip, i: 0, t: 0, rate: 0.7, caption: next.text };
      this.rcam = { x: b0[0], y: b0[1], vx: 0, vy: 0 };
      setTimeout(() => this.audio.roar(), 2600);
      return;
    }
    if (this.goalClip && this.t >= this.replayAt) {
      const clip = this.goalClip; this.goalClip = null;
      const b0 = clip[0].b;
      this.replay = { clip, i: 0, t: 0, rate: 0.72 };
      this.rcam = { x: b0[0], y: b0[1], vx: 0, vy: 0 };
      return;
    }
    if (E.highlight) this.beginSpot(E.highlight);
    // hit-stop / spotlight: slow motion is stepped smoothly (one small step per frame, not fewer whole steps)
    const sp = this.spot; if (sp) this.updateSpot(dt);
    const slow = this.spot ? this.spotSlow() : this.slowmo > 0 ? 0.28 : 1; if (this.slowmo > 0) this.slowmo -= dt;
    if (slow < 0.99) {
      const h = Math.min(STEP, dt * this.speed * slow);
      E.step(h); this.animStep(h); if (E.highlight) this.beginSpot(E.highlight);
      this.acc = 0;
      this.flushEvents(); this.updateOfficials(dt * this.speed * slow); this.updateCamera(dt);
      return;
    }
    this.acc += dt * this.speed * slow;
    // frame-pacing: phones deliver ~16.7 ms frames with jitter; snap to whole steps so every displayed frame
    // advances the match exactly once (no 0-then-2 step judder against the moving camera)
    { const k = Math.round(this.acc / STEP); if (k >= 1 && Math.abs(this.acc - k * STEP) < STEP * 0.35) this.acc = k * STEP + 1e-9; }
    let steps = 0;
    while (this.acc >= STEP && steps < 12) {
      E.step(STEP); this.acc -= STEP; steps++;
      this.animStep(STEP);
      if (E.highlight) { this.acc = 0; this.beginSpot(E.highlight); break; }
    }
    this.flushEvents();
    { const b = E.ball, dg = Math.min(b.x, LEN - b.x); this.audio.tension(Math.min(1, Math.max(0, (28 - dg) / 22) * 0.8 + this.excite * 0.2)); }
    this.updateOfficials(dt * this.speed);
    this.updateCamera(dt);
  }

  snapshot() {
    const E = this.E, b = E.ball, R = E.restart;
    const lk = L => [L.dir, L.phase, L.speed, L.act ? { a: L.act.a, f: L.act.f, dir: L.act.dir } : null, L.cyc || 0];
    const hidden = b.dead && !E.pendingGoal && R && R.kind === 'kickoff' && R.wait < 1.2 && b.inNet != null;
    return {
      ps: E.players.map(pl => [pl, pl.x, pl.y, ...lk(this.lookOf(pl))]),
      rs: this.refs.map(o => [o, o.x, o.y, ...lk(o.look)]),
      b: [b.x, b.y, b.z, this.ballRoll, b.owner, hidden],
    };
  }
  applySnapshot(S) {
    const E = this.E, b = E.ball;
    const save = { ps: E.players.map(pl => [pl, pl.x, pl.y, ...(L => [L.dir, L.phase, L.speed, L.act, L.cyc])(this.lookOf(pl))]),
      rs: this.refs.map(o => [o, o.x, o.y, o.look.dir, o.look.phase, o.look.speed, o.look.act, o.look.cyc]), b: [b.x, b.y, b.z, this.ballRoll, b.owner, b.dead] };
    for (const [pl, x, y, dir, ph, sp, act, cyc] of S.ps) { pl.x = x; pl.y = y; const L = this.lookOf(pl); L.dir = dir; L.phase = ph; L.speed = sp; L.act = act; L.cyc = cyc; }
    for (const [o, x, y, dir, ph, sp, act, cyc] of S.rs) { o.x = x; o.y = y; o.look.dir = dir; o.look.phase = ph; o.look.speed = sp; o.look.act = act; o.look.cyc = cyc; }
    [b.x, b.y, b.z, this.ballRoll, b.owner] = S.b; this.replayHide = S.b[5];
    return save;
  }
  restoreSnapshot(save) {
    const b = this.E.ball;
    for (const [pl, x, y, dir, ph, sp, act, cyc] of save.ps) { pl.x = x; pl.y = y; const L = this.lookOf(pl); L.dir = dir; L.phase = ph; L.speed = sp; L.act = act; L.cyc = cyc; }
    for (const [o, x, y, dir, ph, sp, act, cyc] of save.rs) { o.x = x; o.y = y; o.look.dir = dir; o.look.phase = ph; o.look.speed = sp; o.look.act = act; o.look.cyc = cyc; }
    [b.x, b.y, b.z, this.ballRoll, b.owner, b.dead] = save.b; this.replayHide = null;
  }

  animStep(dt) {
    const E = this.E, b = E.ball;
    if (E.leaving) for (const pl of E.leaving) { const L = this.lookOf(pl); L.act = null; L.mode = null; L.speed = 1.6; L.gait = 'walk'; L.dir = pl.leaveY < 0 ? 'N' : 'S'; L.cyc = (L.cyc || 0) + 1.6 * dt / ((this.A.walk && this.A.walk.stride_m) || 1.15); }
    if ((this.warmN = (this.warmN || 0) + 1) % 15 === 0) this.warmNear();
    // rolling history for instant replays (~5.5 s)
    (this.hist = this.hist || []).push(this.snapshot());
    if (this.hist.length > 330) this.hist.shift();
    if (this.clipPending != null && --this.clipPending <= 0) {
      this.clipPending = null;
      const clip = this.hist.slice(-190);
      (this.goalClips = this.goalClips || []).push({ clip, text: this.lastGoalText || 'GOAL!', min: Math.floor(this.E.clock / 60) });
      if (this.speed <= 2) { this.goalClip = clip; this.replayAt = this.t + 1.4; }
    }
    this.ballRoll += Math.hypot(b.vx, b.vy) * dt * 2.2;
    for (const pl of E.players) {
      const L = this.lookOf(pl);
      if (pl.actN !== L.seenAct) { L.seenAct = pl.actN; this.startAct(pl, L, pl.act); }
      if (L.act) {
        L.act.ft += dt * 1000 * (L.act.rate || 1);
        while (L.act && L.act.ft >= L.act.a.durations[L.act.f]) {
          L.act.ft -= L.act.a.durations[L.act.f]; L.act.f++;
          if (L.act.f >= L.act.a.frames && L.act.loopFrom != null && (L.act.loopUntil == null || E.clock < L.act.loopUntil) && (!L.act.holdEnd || E.pendingGoal)) { L.act.f = L.act.loopFrom; continue; }
          if (L.act.f >= L.act.a.frames && L.act.holdEnd && E.pendingGoal) { L.act.f = L.act.a.frames - 1; L.act.ft = 0; break; }   // a pose held while the celebration lasts
          if (L.act.f >= L.act.a.frames) {
            if (L.act.endTurn) { const i = DIRS8.indexOf(L.act.dir); L.dir = DIRS8[(i + L.act.endTurn + 8) % 8]; L.cand = null; }
            L.act = L.act.next ? { a: L.act.next, f: 0, ft: 0, dir: L.act.dir } : null;
          }
        }
      }
      // smoothed velocity: the AI re-targets every few frames, raw velocity jitters
      const kv = 1 - Math.exp(-dt / 0.1);
      L.svx = (L.svx ?? pl.vx) + (pl.vx - (L.svx ?? pl.vx)) * kv; L.svy = (L.svy ?? pl.vy) + (pl.vy - (L.svy ?? pl.vy)) * kv;
      const sp = Math.hypot(L.svx, L.svy);
      // facing: where he runs; the ball when standing, jockeying or drifting slowly into position
      const jockey = pl.jockey && sp < 4.5 && Math.hypot(b.x - pl.x, b.y - pl.y) < 7;
      L.faceBall = jockey || sp < 1.3 || (b.owner && b.owner !== pl && sp < 2.4 && b.owner.side !== pl.side && Math.hypot(b.x - pl.x, b.y - pl.y) < 12);
      const fvx = L.faceBall ? (b.x - pl.x) * PX : L.svx * PX, fvy = L.faceBall ? (b.y - pl.y) * PY : L.svy * PY;
      if (Math.hypot(fvx, fvy) > 1e-3) {
        // angular hysteresis: only turn once the heading is clearly in the next sector (stops N/NE/N flicker)
        const want = dirFromVec(fvx, fvy), cur = DIRS8.indexOf(L.dir) * Math.PI / 4;
        let da = Math.atan2(fvy, fvx) - cur; while (da > Math.PI) da -= 2 * Math.PI; while (da < -Math.PI) da += 2 * Math.PI;
        if (want !== L.dir && Math.abs(da) > Math.PI / 8 + 0.14) {
          if (want === L.cand) L.candT += dt; else { L.cand = want; L.candT = 0; }
          const hold = L.faceBall ? (Math.abs(da) > 2 ? 0.12 : 0.28) : Math.abs(da) > 1.9 ? 0 : sp > 3 ? 0.04 : 0.1;
          if (L.candT > hold) { L.dir = want; L.cand = null; }
        } else L.cand = null;
      }
      // stride-synced run cycle: ~3.9 m per 8 frames at sprint, never slower than a jog cadence
      L.speed = sp; L.boosted = !!(pl.boost || pl.dash); L.injured = !!pl.injured; L.tired = pl.stamina < 0.5; L.carrier = E.ball.owner === pl; L.solo = L.carrier && pl.soloUntil > E.clock; L.ego = !L.carrier && !!pl.egoRun && !pl.egoRun.carry;
      // shoulder to shoulder: two opponents running the same line within a body's width
      L.battle = false;
      if (L.speed > 3.2 && (L.carrier || !E.ball.owner)) for (const o of E.players) { if (o.side === pl.side || o.gk) continue; const dx = o.x - pl.x, dy = o.y - pl.y; if (dx * dx + dy * dy < 1.3 && (o.vx * pl.vx + o.vy * pl.vy) > 0.75 * L.speed * Math.hypot(o.vx, o.vy)) { L.battle = true; const Lo = this.lookOf(o); Lo.battleT = this.t; break; } }
      if (this.t - (L.battleT || -9) < 0.1) L.battle = true;
      L.engineRun = pl.engineUntil > E.clock; L.sweepRun = !!(pl.gk && pl.commit && pl.ego === 'sweep' && pl.egoT != null && E.clock - pl.egoT < 40); L.breathe = !!(pl.gk && pl.endureUntil > E.clock);
      // waiting to kick off with the ball at his feet: a few keepy-uppies
      L.keepy = !!(E.restart && E.restart.kind === 'kickoff' && E.ball.owner === pl && L.speed < 0.3 && E.restart.t > 0.6); L.egoCarry = L.carrier && ((pl.egoRun && pl.egoRun.carry) || (pl.gauntlet && pl.gauntlet.ego && pl.gauntlet.until > E.clock));
      // gait with hysteresis so players near a threshold don't flip walk/jog/run every frame
      const gt = L.gait || 'walk';
      L.gait = gt === 'walk' ? (sp > 2.5 ? (sp > 5.4 ? 'run' : 'jog') : 'walk')
        : gt === 'jog' ? (sp < 1.9 ? 'walk' : sp > 5.5 ? 'run' : 'jog')
        : (sp < 4.8 ? (sp < 1.9 ? 'walk' : 'jog') : 'run');
      L.ready = pl.gk && Math.abs(b.x - E.ownGoalX(pl.side)) < 35 && b.owner !== pl;
      this.locoMode(pl, L, sp, dt);
      // gait-matched cycle: one full cycle per stride length (walk 1.5 m, jog 2.6 m, sprint 3.9 m)
      this._gait = L.gait; const st = (L.locoA && L.locoA.stride_m) || this.stride(sp); L.cyc = (L.cyc || 0) + (sp > 0.12 ? sp * dt / st : 0); this._gait = null;
      L.phase += Math.max(sp, 3.2) * dt * (8 / 3.9) * (sp > 0.35 ? 1 : 0) + (sp <= 0.35 ? dt * 4 : 0);
    }
    // goal celebration
    if (E.pendingGoal && E.pendingGoal.scorer && !this.celebrated) {
      this.celebrated = E.pendingGoal;
      const pl = E.pendingGoal.scorer, L = this.lookOf(pl);
      const egoGoal = pl.egoT != null && E.clock - pl.egoT < 90 && this.L.cel_ego_pose;
      const a = egoGoal ? this.L.cel_ego_pose : this.A[CELEB[Math.floor(Math.random() * CELEB.length)]];
      if (a && pl.side === E.pendingGoal.side) L.act = { a, f: 0, ft: 0, dir: pl.side ? 'SW' : 'SE', hold: true, holdEnd: egoGoal || a.name === 'cel_slide_pose', loopFrom: egoGoal ? (a.loop_from ?? 8) : null };
    }
    if (!E.pendingGoal) this.celebrated = null;
  }

  // special locomotion: defenders jockey/backpedal facing the ball, carriers shield, keepers shuffle, runners cut
  locoMode(pl, L, sp, dt) {
    const E = this.E, b = E.ball, A = this.A, LV = this.L || {};
    L.mode = null; L.modeA = null; L.rev = false;
    if (L.act) return;
    if (pl.injured && pl.stun > 0.35 && A.injured_down) { L.mode = 'injured'; L.modeA = A.injured_down; L.downed = true; return; }
    if (L.downed && A.get_up) { L.downed = false; L.act = A.side_roll ? { a: A.side_roll, f: 0, ft: 0, dir: L.dir, next: A.get_up, rev: true } : { a: A.get_up, f: 0, ft: 0, dir: L.dir, next: null }; return; }
    { const R = E.restart;
      if (R && (R.kind === 'freekick' || R.kind === 'corner') && R.taker === pl && R.placed && (R.kind === 'corner' ? LV.corner_signal : LV.freekick_setup)) { L.fkT = (L.fkT || 0) + dt; const a = R.kind === 'corner' ? LV.corner_signal : LV.freekick_setup; L.mode = 'fk'; L.modeA = a; L.fkF = this.frameAt(a, L.fkT); L.dir = E.dirOf(pl.side) > 0 ? 'E' : 'W'; return; }
      L.fkT = 0;
      if (pl.gk && R && R.kind === 'freekick' && R.wall && R.side !== pl.side && (LV.gk_wall_shout || LV.gk_organise_wall)) { const WA = (pl.p.id % 2 && LV.gk_wall_shout) || LV.gk_organise_wall || LV.gk_wall_shout; L.orgT = (L.orgT || 0) + dt; L.mode = 'fk'; L.modeA = WA; L.fkF = this.frameAt(WA, L.orgT); L.dir = E.dirOf(pl.side) > 0 ? 'E' : 'W'; return; }
      L.orgT = 0;
      const pg = E.pendingGoal;
      if (pg && pg.scorer && pg.scorer !== pl && pl.side === pg.side && LV.team_hug && Math.hypot(pl.x - pg.scorer.x, pl.y - pg.scorer.y) < 1.8) { L.mode = 'hug'; L.modeA = pl.p.id % 2 && LV.high_five ? LV.high_five : LV.team_hug; L.dir = dirFromVec((pg.scorer.x - pl.x) * PX, (pg.scorer.y - pl.y) * PY); return; } }
    if (pl.gk && E.restart && E.restart.kind === 'penalty' && E.restart.side !== pl.side && LV.gk_penalty_ready) { L.mode = 'penready'; L.modeA = LV.gk_penalty_ready; L.dir = E.dirOf(pl.side) > 0 ? 'E' : 'W'; return; }
    if (pl.stun > 0 && pl.crossed > E.clock && A.stunned) { L.mode = 'stunned'; L.modeA = A.stunned; return; }
    const fxs = (L.svx ?? pl.vx) * PX, fys = (L.svy ?? pl.vy) * PY;
    // sharp cuts at speed
    const head = Math.atan2(fys, fxs);
    if (sp > 4.8 && L.lastHead != null && (L.turnCd || 0) <= 0) {
      let dh = head - L.lastHead; while (dh > Math.PI) dh -= 2 * Math.PI; while (dh < -Math.PI) dh += 2 * Math.PI;
      if (Math.abs(dh) / dt > 7 && A.sprint_turn) {
        const a = dh > 0 ? A.sprint_turn_right : A.sprint_turn;
        if (a) { L.act = { a, f: 0, ft: 0, dir: L.dir, endTurn: 0 }; L.turnCd = 0.9; for (let f = 0; f < a.frames; f++) this.req(a, L.dir, f, L.cast); }
      }
    }
    L.lastHead = sp > 1 ? head : null; L.turnCd = (L.turnCd || 0) - dt;
    if (L.act) return;
    // pushing off / pulling up: short transitions so starts and stops don't glide
    const prevSp = L.prevSp ?? sp; L.prevSp = sp;
    if (prevSp < 0.5 && sp > 1.6 && A.run_start && !pl.gk) { L.act = { a: A.run_start, f: 0, ft: 0, dir: dirFromVec(fxs, fys) }; L.dir = L.act.dir; L.cyc = 0; return; }
    if (prevSp > 4 && sp < 1.5 && A.run_stop && !pl.gk && b.owner !== pl) { L.act = { a: A.run_stop, f: 0, ft: 0, dir: L.dir }; return; }
    const db = Math.hypot(b.x - pl.x, b.y - pl.y);
    // carrier under pressure: shield
    if (b.owner === pl && sp < 1.1 && LV.shield) {
      const [o, od] = E.nearestOpp(pl);
      if (o && od < 1.7) { L.mode = 'shield'; L.modeA = LV.shield; L.dir = dirFromVec((pl.x - o.x) * PX * -1, (pl.y - o.y) * PY * -1) === L.dir ? L.dir : L.dir; return; }
    }
    // keeper side-stepping across his line
    if (pl.gk && L.ready && sp > 0.3 && sp < 2.6 && Math.abs(pl.vy) > Math.abs(pl.vx) * 1.4 && LV.set_shuffle) {
      const st = LV.set_shuffle.stride_m || 0.8;
      L.cyc2 = (L.cyc2 || 0) + sp * dt / st;
      L.dir = E.dirOf(pl.side) > 0 ? 'E' : 'W';
      // facing E, 'right' is screen-down (+y); NES3 has a sheet for each side
      const toRight = (E.dirOf(pl.side) > 0 ? 1 : -1) * pl.vy > 0;
      L.mode = 'shuffle'; L.modeA = !toRight && LV.set_shuffle_L ? LV.set_shuffle_L : LV.set_shuffle;
      L.rev = !toRight && !LV.set_shuffle_L;
      return;
    }
    // defenders (and anyone drifting while watching the ball): face it and shuffle / backpedal instead of moonwalking
    if (((pl.jockey && sp < 4.6 && db < 8) || (L.faceBall && sp < 2.6)) && sp > 0.3 && (A.jockey || A.backpedal)) {
      const fx = (b.x - pl.x) * PX, fy = (b.y - pl.y) * PY, fl = Math.hypot(fx, fy) || 1, vl = Math.hypot(fxs, fys) || 1;
      const cos = (fx * fxs + fy * fys) / (fl * vl);
      if (pl.jockey) { L.dir = dirFromVec(fx, fy); L.cand = null; }
      if (cos < -0.55 && A.backpedal) { L.mode = 'back'; L.modeA = A.backpedal; L.cyc2 = (L.cyc2 || 0) + sp * dt / (A.backpedal.stride_m || 1.1); return; }
      if (cos < 0.55 && A.jockey) {
        L.mode = 'jockey'; L.modeA = A.jockey; L.cyc2 = (L.cyc2 || 0) + sp * dt / (A.jockey.stride_m || 0.9);
        L.rev = (fx * fys - fy * fxs) < 0;                 // moving to the facing's left: play the shuffle backwards
        return;
      }
    }
  }

  // grass (or spray in the wet, powder in snow) kicked up by a strike or a slide
  kickDust(pl, name) {
    const W = this.E.weather, n = name === 'slide_tackle' ? 14 : name.startsWith('shot') || name === 'volley' ? 10 : 6;
    const col = W.snow ? ['#f4f8ff', '#dfe8f2'] : W.rain ? ['#cfe3f2', '#8fb4cf', '#4f8a45'] : ['#4f9a3e', '#6fb84f', '#3a7a2e', '#8a6a3a'];
    const P = this.parts = this.parts || [];
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2, v = 1.5 + Math.random() * (name === 'slide_tackle' ? 4 : 3);
      P.push({ x: pl.x + (Math.random() - 0.5) * 0.5, y: pl.y + (Math.random() - 0.5) * 0.3, z: 0.05, vx: Math.cos(a) * v * 0.5 + (pl.vx || 0) * 0.3, vy: Math.sin(a) * v * 0.35 + (pl.vy || 0) * 0.3, vz: 1.2 + Math.random() * 2.4, t: 0, life: 0.45 + Math.random() * 0.35, c: col[i % col.length] });
    }
    if (P.length > 160) P.splice(0, P.length - 160);
  }
  updateFX(dt) {
    const P = this.parts; if (P) {
      for (const p of P) { p.t += dt; p.x += p.vx * dt; p.y += p.vy * dt; p.vz -= 9.8 * dt; p.z = Math.max(0, p.z + p.vz * dt); if (p.z === 0) { p.vx *= 0.8; p.vy *= 0.8; } }
      for (let i = P.length - 1; i >= 0; i--) if (P[i].t > P[i].life) P.splice(i, 1);
    }
    // ball trail for hard-hit balls (tinted by the ability that launched it)
    const b = this.E.ball, bs = Math.hypot(b.vx, b.vy), T = this.trail = this.trail || [];
    if (bs > 17 && !b.owner && !b.dead) T.push({ x: b.x, y: b.y, z: b.z, t: 0, c: this.trailCol || null });
    for (const q of T) q.t += dt;
    while (T.length && (T[0].t > 0.22 || T.length > 18)) T.shift();
    if (b.owner || b.dead) this.trailCol = null;
    if (this.shake > 0) this.shake -= dt;
  }
  drawFX(g, ox, oy) {
    const E = this.E;
    // speed streaks behind dashing players
    for (const pl of E.players) {
      const sp = Math.hypot(pl.vx, pl.vy);
      if (!(pl.dash || (pl.boost && sp > 5.5))) continue;
      const col = TYPES.speed.col, X = sx(pl.x) - ox, Y = sy(pl.y) - oy, ux = -pl.vx / (sp || 1), uy = -pl.vy / (sp || 1);
      g.save(); g.globalAlpha = 0.75;
      for (let i = 0; i < 4; i++) {
        const off = (i - 1.5) * 5, len = 10 + sp * 2.2 + ((this.t * 40 + i * 7) % 8);
        const x0 = Math.round(X - uy * off * 0.6), y0 = Math.round(Y - 12 + ux * off * 0.6);
        g.fillStyle = i % 2 ? rgb(col) : '#ffffff';
        for (let k = 0; k < len; k += 3) g.fillRect(Math.round(x0 + ux * (8 + k) * PX / 16), Math.round(y0 + uy * (8 + k) * PY / 16 * 1.6), 2, 1);
      }
      g.restore();
    }
    // vision / link: the pass line and the zone it was played into
    if (this.zonesFX) {
      for (const z of this.zonesFX) {
        z.t += 1 / 60; const a = Math.max(0, 1 - z.t / 1.4), X1 = sx(z.fx) - ox, Y1 = sy(z.fy) - oy, X2 = sx(z.x) - ox, Y2 = sy(z.y) - oy;
        g.save(); g.globalAlpha = a; g.fillStyle = rgb(z.col);
        const L = Math.hypot(X2 - X1, Y2 - Y1), n = Math.floor(L / 6);
        for (let i = 0; i < n; i++) if ((i + Math.floor(z.t * 12)) % 2) g.fillRect(Math.round(X1 + (X2 - X1) * i / n), Math.round(Y1 + (Y2 - Y1) * i / n), 2, 2);
        g.strokeStyle = rgb(z.col); g.lineWidth = 2; const rr = 10 + Math.sin(z.t * 10) * 2;
        g.beginPath(); g.ellipse(Math.round(X2), Math.round(Y2), rr * 1.3, rr * 0.8, 0, 0, Math.PI * 2); g.stroke();
        g.font = '10px BoldPixels, ui-monospace, monospace'; g.textAlign = 'center'; g.fillStyle = '#000'; g.fillText(z.kind === 'vision' ? 'VISION' : 'LINK-UP', Math.round(X2) + 1, Math.round(Y2) - 15); g.fillStyle = rgb(z.col); g.fillText(z.kind === 'vision' ? 'VISION' : 'LINK-UP', Math.round(X2), Math.round(Y2) - 16); g.textAlign = 'left';
        g.restore();
      }
      this.zonesFX = this.zonesFX.filter(z => z.t < 1.4);
    }
    // rising text pops
    if (this.textPops) {
      for (const p of this.textPops) {
        p.t += 1 / 60; const a = Math.max(0, 1 - p.t / 1.1), X = Math.round(sx(p.pl.x) - ox), Y = Math.round(sy(p.pl.y) - oy - 34 - p.t * 14);
        g.save(); g.globalAlpha = a; g.font = '10px BoldPixels, ui-monospace, monospace'; g.textAlign = 'center';
        g.fillStyle = '#000'; g.fillText(p.text, X + 1, Y + 1); g.fillStyle = rgb(p.col); g.fillText(p.text, X, Y); g.restore();
      }
      this.textPops = this.textPops.filter(p => p.t < 1.1);
    }
    if (this.clashPops) {
      for (const p of this.clashPops) {
        p.t += 1 / 60; const k = p.t / 0.9, X = Math.round(sx(p.x) - ox), Y = Math.round(sy(p.y) - oy) - 22, col = TYPES[p.win.type].col;
        g.save(); g.globalAlpha = Math.max(0, 1 - k); g.strokeStyle = rgb(col); g.lineWidth = 3;
        g.beginPath(); g.arc(X, Y, 8 + k * 34, 0, Math.PI * 2); g.stroke();
        g.lineWidth = 2; for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4 + p.t * 2, r0 = 10 + k * 20, r1 = r0 + 10; g.beginPath(); g.moveTo(X + Math.cos(a) * r0, Y + Math.sin(a) * r0); g.lineTo(X + Math.cos(a) * r1, Y + Math.sin(a) * r1); g.stroke(); }
        g.font = '12px BoldPixels, ui-monospace, monospace'; g.textAlign = 'center'; g.fillStyle = '#000'; g.fillText(p.result === 'break' ? 'BREAK!' : 'LOCKED!', X + 1, Y - 30 - k * 10 + 1); g.fillStyle = rgb(col); g.fillText(p.result === 'break' ? 'BREAK!' : 'LOCKED!', X, Y - 30 - k * 10); g.textAlign = 'left';
        g.restore();
      }
      this.clashPops = this.clashPops.filter(p => p.t < 0.9);
    }
    const T = this.trail;
    if (T && T.length > 1) {
      for (let i = 1; i < T.length; i++) {
        const p = T[i - 1], q = T[i], a = Math.max(0, 1 - q.t / 0.22) * (i / T.length);
        g.globalAlpha = a * 0.7; g.strokeStyle = q.c || '#ffffff'; g.lineWidth = 1 + Math.round(a * 2);
        g.beginPath(); g.moveTo(Math.round(sx(p.x) - ox), Math.round(sy(p.y) - oy - p.z * ZP) - 3); g.lineTo(Math.round(sx(q.x) - ox), Math.round(sy(q.y) - oy - q.z * ZP) - 3); g.stroke();
      }
      g.globalAlpha = 1;
    }
    if (this.parts) for (const p of this.parts) {
      g.globalAlpha = Math.max(0, 1 - p.t / p.life); g.fillStyle = p.c;
      g.fillRect(Math.round(sx(p.x) - ox), Math.round(sy(p.y) - oy - p.z * ZP), 2, 2);
    }
    g.globalAlpha = 1;
  }

  // metres travelled per full gait cycle (atlas stride_m when the art provides it)
  stride(sp) {
    const A = this.A;
    const gt = this._gait;
    if (gt ? gt === 'walk' : sp < 2.2) return (A.walk && A.walk.stride_m) || 1.15;
    if (gt ? gt === 'jog' : sp < 5.2) return (A.jog && A.jog.stride_m) || 1.9;
    return (A.run && A.run.stride_m) || 2.8;
  }
  advanceAct(L, dt) {
    if (!L.act) return;
    L.act.ft += dt * 1000 * (L.act.rate || 1);
    while (L.act && L.act.ft >= L.act.a.durations[L.act.f]) {
      L.act.ft -= L.act.a.durations[L.act.f]; L.act.f++;
      if (L.act.f >= L.act.a.frames) L.act = L.act.next ? { a: L.act.next, f: 0, ft: 0, dir: L.act.dir, next: L.act.then || null } : null;
    }
  }
  officialAct(o, name, then = null, tx = null, ty = null) {
    const a = this.A[name]; if (!a) return;
    const b = this.E.ball;
    const dir = o.kind === 'ar' ? (o.top ? 'S' : 'N') : dirFromVec(((tx ?? b.x) - o.x) * PX, ((ty ?? b.y) - o.y) * PY);
    o.look.dir = dir;
    o.look.act = { a, f: 0, ft: 0, dir, next: then ? this.A[then] : null };
    for (const n of [name, then]) if (n && this.A[n]) for (let f = 0; f < this.A[n].frames; f++) this.req(this.A[n], dir, f, o.look.cast);
  }

  startAct(pl, L, name) {
    if (['shot_power', 'shot_placed', 'volley', 'slide_tackle', 'clear', 'goal_kick', 'lofted', 'cross'].includes(name) && this.speed <= 2) this.kickDust(pl, name);
    const A = this.A, b = this.E.ball;
    let a = null, next = null, dir = L.dir;
    if (BALL_DIR.has(name) && this.speed <= 2) this.audio.kick(Math.min(1, (name.startsWith('header') ? 0.2 : 0.35) + Math.hypot(b.vx, b.vy) / 30));
    // left-footed players use the mirrored sheets where the art has them
    const leftFoot = (pl.p.id * 7) % 5 === 0;
    if (!this._chain) this._chain = { crossed: 'chase_recover', ankle_break: 'chase_recover' };
    if (L.act && !L.act.hold && !L.act.a.loop && L.act.f < L.act.a.frames - 2 && !BALL_DIR.has(name) && !['fall', 'crossed', 'ankle_break', 'dive', 'parry', 'punch', 'whiff'].includes(name) && !name.startsWith('nes:') && !(L.act.a.contactF > L.act.f)) return;
    const key = name.startsWith('nes:') ? name.slice(4) : LIVE_ACT[name];
    const la = key && this.L && ((leftFoot && this.L[key + '_left']) || this.L[key]);
    if (la) {
      a = la;
      if (name === 'parry') {                         // dive to the side the ball is on, high or low
        const right = this.E.dirOf(pl.side) * (b.y - pl.y) > 0, hi = b.z > 1.3;
        a = this.L[hi ? (right ? 'parry_high_R' : 'parry_high_L') : (right ? 'parry_side' : 'parry_side_L')] || la;
        next = this.A[right ? 'gk_get_up_R' : 'gk_get_up_L'] || null;
      }
      const bs = Math.hypot(b.vx, b.vy);
      if (pl.pendingKick && pl.kickAim) dir = dirFromVec((pl.kickAim[0] - pl.x) * PX, (pl.kickAim[1] - pl.y) * PY);   // wind-up: face the target
      else if (BALL_DIR.has(name) && bs > 1) dir = dirFromVec(b.vx * PX, b.vy * PY);
      else if (FACE_BALL.has(name)) dir = dirFromVec((b.x - pl.x) * PX, (b.y - pl.y) * PY);
      else if (name === 'flip_throw') dir = pl.y < WID / 2 ? 'S' : 'N';
      else if (name.startsWith('catch') || name === 'parry' || name === 'punch' || name === 'smother') dir = this.E.dirOf(pl.side) > 0 ? 'E' : 'W';
      if (name.startsWith('header') && pl.face && !(bs > 1)) dir = dirFromVec(pl.face[0] * PX, pl.face[1] * PY);
      const pk = pl.pendingKick || (pl.actLead ? { t: pl.actLead } : null), cf = a.contactF ?? (CONTACT[name] ? CONTACT[name] : 0); pl.actLead = 0;
      // instant contacts (headers, traps, steals) start two frames before the touch so the reach still reads
      const f0 = pk ? 0 : Math.max(0, Math.min(a.frames - 1, cf ? cf - 2 : 0));
      let rate = 1;
      if (pk && cf) { const toC = a.durations.slice(0, cf).reduce((x, y) => x + y, 0) / 1000; rate = Math.max(0.8, Math.min(1.35, toC / Math.max(0.05, pk.t))); }
      if (name === 'awe' && pl.aweAt) dir = dirFromVec((pl.aweAt.x - pl.x) * PX, (pl.aweAt.y - pl.y) * PY);       // row = toward the awakened player
      if ((name === 'sss_brace' || name === 'sss_hold' || name === 'blown_back') ) dir = this.E.dirOf(pl.side) > 0 ? 'E' : 'W';
      if (name === 'sss_brace') next = null;
      if (name === 'awaken_run') next = this.L.ego_aura_run || null;
      L.dir = dir;
      if (!next && /^diving_/.test(name)) next = this.A.get_up;
      if (!next && this._chain[name] && !pl.injured) next = this.L[this._chain[name]] || this.A[this._chain[name]] || null;
      if (name === 'cramp') next = this.L.hobble_up || null;
      L.act = { a, f: name === 'awe' ? 3 : f0, ft: 0, dir, next, hideBall: !!a.ball_in_sheet, endTurn: a.end_turn || 0, rate };
      if (name === 'awe') { L.act.loopFrom = 7; L.act.loopUntil = this.E.clock + 12; }
      if (name === 'blown_back') { L.act.holdEnd = true; }
      for (let f = 0; f < a.frames; f++) this.req(a, dir, f, L.cast);
      return;
    }
    if (name === 'kick') { a = A.kick; const s = Math.hypot(b.vx, b.vy); if (s > 1) dir = dirFromVec(b.vx * PX, b.vy * PY); }
    else if (name === 'pass') { a = A.pass || A.kick; const s = Math.hypot(b.vx, b.vy); if (s > 1) dir = dirFromVec(b.vx * PX, b.vy * PY); }
    else if (name === 'header') { a = A.header; if (pl.face) dir = dirFromVec(pl.face[0] * PX, pl.face[1] * PY); }
    else if (name === 'trap') { a = A.trap; }
    else if (name === 'jumpcatch') { a = A.keeper_jump_catch; dir = this.E.dirOf(pl.side) > 0 ? 'E' : 'W'; }
    else if (name === 'keeperthrow') { a = A.keeper_throw || A.kick; const s = Math.hypot(b.vx, b.vy); if (s > 1) dir = dirFromVec(b.vx * PX, b.vy * PY); }
    else if (name === 'throw') { a = A.throw_in && A.throw_in.actors.length === 1 ? A.throw_in : A.kick; dir = pl.y < WID / 2 ? 'S' : 'N'; }
    else if (name === 'slide_tackle') { a = A.slide_tackle; const s = Math.hypot(pl.vx, pl.vy); if (s > 0.5) dir = dirFromVec(pl.vx * PX, pl.vy * PY); }
    else if (name === 'fall') { a = A.tackled || A.fall; next = pl.injured ? (A.side_roll || null) : A.get_up; }
    else if (name === 'dive') {
      // dives are relative to the keeper's facing (E for home, W for away): facing E, 'right' is screen-down
      dir = this.E.dirOf(pl.side) > 0 ? 'E' : 'W';
      const right = this.E.dirOf(pl.side) * pl.diveDir > 0;
      const LR = right ? 'R' : 'L', Lk = this.L;
      // full-flight saves from the new art first: penalty dives, top-corner fingertips, low full-stretch
      a = (pl.penDive && Lk['gk_pen_dive_' + LR]) || (pl.diveHigh && Lk['gk_fingertip_topcorner_' + LR]) || (!pl.diveHigh && Lk['gk_flight_low_' + LR])
        || (pl.flying && A[right ? 'gk_air_denial_R' : 'gk_air_denial_L']) || A[`keeper_dive_${right ? 'right' : 'left'}_${pl.diveHigh ? 'high' : 'low'}`];
      if (a && a.contactF != null && pl.actLead) { const toC = a.durations.slice(0, a.contactF).reduce((x, y) => x + y, 0) / 1000; L.diveRate = Math.max(0.6, Math.min(1.6, toC / Math.max(0.08, pl.actLead))); }
      pl.actLead = 0;
      if (!a) { a = A.fall; next = A.get_up; dir = pl.diveDir > 0 ? 'S' : 'N'; } else next = A[right ? 'gk_get_up_R' : 'gk_get_up_L'] || A.get_up;
    }
    if (!a) return;
    L.dir = dir;
    L.act = { a, f: 0, ft: 0, dir, next, rate: name === 'dive' && L.diveRate ? L.diveRate : 1 }; L.diveRate = 0;
    for (let f = 0; f < a.frames; f++) this.req(a, dir, f, L.cast);
    if (next) for (let f = 0; f < next.frames; f++) this.req(next, dir, f, L.cast);
  }

  updateOfficials(dt) {
    const E = this.E, b = E.ball;
    for (const o of this.refs) {
      let tx, ty;
      if (o.kind === 'ref') {
        tx = b.x - 8 * Math.sign(b.x - LEN / 2 || 1); ty = b.y + (b.y < WID / 2 ? 8 : -8);
        // diagonal system, but never parked inside the play: step away from anyone within 3 m
        for (const p of E.players) { const dx = tx - p.x, dy = ty - p.y, d = Math.hypot(dx, dy); if (d < 3 && d > 0.01) { tx += dx / d * (3 - d); ty += dy / d * (3 - d); } }
        tx = Math.max(1, Math.min(LEN - 1, tx)); ty = Math.max(1, Math.min(WID - 1, ty));
      }
      else {
        // follow the second-last defender of the side defending this AR's half
        // 8v8 has no offside: linesmen just shadow play in their half
        tx = o.top ? Math.max(LEN / 2, b.x) : Math.min(LEN / 2, b.x);
        ty = o.top ? -0.55 : WID + 1.1;                    // on the touchline strip, in front of the boards (not up in the crowd)
      }
      const dx = tx - o.x, dy = ty - o.y, d = Math.hypot(dx, dy);
      const want = Math.min(o.kind === 'ref' ? 6.5 : 7, d * 1.5);
      const wx = d > 0.05 ? dx / d * want : 0, wy = d > 0.05 ? dy / d * want : 0;
      o.vx += (wx - o.vx) * Math.min(1, dt * 3); o.vy += (wy - o.vy) * Math.min(1, dt * 3);
      o.x += o.vx * dt; o.y += o.vy * dt;
      const L = o.look;
      this.advanceAct(L, dt);
      if (L.act) { o.vx *= 0.8; o.vy *= 0.8; }
      const sp = Math.hypot(o.vx, o.vy);
      if (L.act) continue;
      const want2 = sp > 0.9 ? dirFromVec(o.vx * PX, o.vy * PY) : dirFromVec((b.x - o.x) * PX, (b.y - o.y) * PY);
      if (want2 !== L.dir) { if (want2 === L.cand) L.candT += dt; else { L.cand = want2; L.candT = 0; } if (L.candT > 0.25) L.dir = want2; }
      L.speed = sp; L.phase += (sp > 0.35 ? Math.max(sp, 3.2) * (8 / 3.9) : 4) * dt;
      L.cyc = (L.cyc || 0) + (sp > 0.35 ? sp * dt / this.stride(sp) : 0);
    }
  }

  updateCamera(dt) {
    const E = this.E, b = E.ball, c = this.cam;
    // ---- where the ball will be: its spot, led a little along its flight (the ball is the subject, always)
    const k = 1 - Math.exp(-dt / 0.3);
    this.cvx = (this.cvx || 0) + (b.vx - (this.cvx || 0)) * k; this.cvy = (this.cvy || 0) + (b.vy - (this.cvy || 0)) * k;
    const RS = E.restart && E.restart.kind !== 'kickoff' && E.restart.wait > 0.45 ? E.restart : null;
    const want = RS ? (RS.kind === 'corner' ? [100, 56] : RS.kind === 'throw' ? [0, 40] : [0, 0]) : [0, 0];
    const ks = 1 - Math.exp(-dt / 0.35);
    this.slack = this.slack || [0, 0];
    this.slack[0] += (want[0] - this.slack[0]) * ks; this.slack[1] += (want[1] - this.slack[1]) * ks;
    const by = b.y - b.z * (ZP / PY);                    // a lofted ball is drawn higher up the screen: frame where it is drawn
    // a re-spotted ball (restart placement, centre spot after a goal) jumps: glide there instead of snapping
    const jump = this.lastBall ? Math.hypot(b.x - this.lastBall[0], b.y - this.lastBall[1]) : 0;
    if (jump > 15) { c.x = b.x; c.y = by; c.vx = c.vy = 0; this.aim = { x: b.x, y: by }; this.camGlide = 0; }          // a long re-spot: cut, like TV does
    else if (jump > 3) { this.camGlide = 0.45; this.glideFrom = [c.x, c.y]; }                                            // a short one: quick eased pan
    this.lastBall = [b.x, b.y];
    const placed = RS && Math.hypot(b.x - RS.spot[0], b.y - RS.spot[1]) < 1.5;
    let ax, ay;
    if (RS && placed) { ax = RS.spot[0]; ay = RS.spot[1]; this.cvx *= 0.8; this.cvy *= 0.8; }
    else if (E.pendingGoal && E.pendingGoal.scorer && E.pendingGoal.t > 1.4) { const sc = E.pendingGoal.scorer; ax = (sc.x + b.x) / 2; ay = (sc.y + by) / 2; }   // the celebration, ball still in shot
    else if (b.owner) { ax = b.x + b.owner.vx * 0.45; ay = by + b.owner.vy * 0.3; }
    else { const lead = Math.min(1, 9 / Math.max(9, Math.hypot(this.cvx, this.cvy))); ax = b.x + this.cvx * 0.32 * lead; ay = by + this.cvy * 0.22 * lead; }
    const ka = 1 - Math.exp(-dt / 0.14);
    if (this.aim == null) this.aim = { x: ax, y: ay };
    this.aim.x += (ax - this.aim.x) * ka; this.aim.y += (ay - this.aim.y) * ka;
    // ---- critically damped follow with a small dead zone
    const dzx = 1.6, dzy = 1.1;
    const ex = this.aim.x - c.x, ey = this.aim.y - c.y;
    const tx = c.x + Math.sign(ex) * Math.max(0, Math.abs(ex) - dzx), ty = c.y + Math.sign(ey) * Math.max(0, Math.abs(ey) - dzy);
    const w = RS ? 3.4 : 3.0, kk = w * w, damp = 2 * w;
    c.vx += ((tx - c.x) * kk - c.vx * damp) * dt; c.vy += ((ty - c.y) * kk - c.vy * damp) * dt;
    c.x += c.vx * dt; c.y += c.vy * dt;
    if (this.camGlide > 0) {
      this.camGlide = Math.max(0, this.camGlide - dt);
      const u = 1 - this.camGlide / 0.45, e = u * u * (3 - 2 * u), f = this.glideFrom;
      c.x = f[0] + (b.x - f[0]) * e; c.y = f[1] + (by - f[1]) * e; c.vx = c.vy = 0;
    }
    // ---- action zoom: only while the ball is in the middle of a duel / wind-up, and never if the ball would leave the window
    {
      const o = b.owner; let wantZ = 1, focus = null;
      if (o && !E.restart && !E.pendingGoal) {
        let near = null, nd = 9; for (const p of E.players) if (p.side !== o.side) { const d = Math.hypot(p.x - o.x, p.y - o.y); if (d < nd) { nd = d; near = p; } }
        const shooting = o.pendingKick && Math.abs(o.x - E.goalX(o.side)) < 26;
        if (nd < 3.4 || shooting) { wantZ = shooting ? 1.35 : 1.45; focus = near && nd < 3.4 ? [(o.x * 0.35 + near.x * 0.25 + b.x * 0.4), (o.y * 0.35 + near.y * 0.25 + by * 0.4)] : [b.x, by]; }
      }
      if (this.zoomHold > this.t && b.owner) { wantZ = Math.max(wantZ, 1.4); focus = focus || [b.x, by]; }
      if (this.cut || this.speed > 2 || (!this.spot && Math.hypot(b.vx, b.vy) > 11)) wantZ = 1;
      // spotlight close-up: right in on the real moment (subject, opponent/keeper and ball)
      if (this.spot && this.speed <= 2) {
        const S = this.spot, P = S.pl, O = S.other, bw = b.owner ? 0.35 : 0.6;
        const ws = [[P, O ? 0.4 : 0.6], [O, O ? 0.25 : 0], [{ x: b.x, y: by }, bw]].filter(q => q[0] && q[1] > 0), tw = ws.reduce((a, q) => a + q[1], 0);
        focus = [ws.reduce((a, q) => a + q[0].x * q[1], 0) / tw, ws.reduce((a, q) => a + q[0].y * q[1], 0) / tw];
        wantZ = S.zoom * Math.min(1, 0.4 + S.t * 3);
      }
      const kz = 1 - Math.exp(-dt / (this.spot ? 0.16 : wantZ > (this.zoomK || 1) ? 0.45 : 0.22));
      this.zoomK = (this.zoomK || 1) + (wantZ - (this.zoomK || 1)) * kz;
      if (this.zoomK < 1.003) this.zoomK = 1;
      const fb = focus || [b.x, by];
      this.zoomFm = this.zoomFm ? [this.zoomFm[0] + (fb[0] - this.zoomFm[0]) * Math.max(kz, k), this.zoomFm[1] + (fb[1] - this.zoomFm[1]) * Math.max(kz, k)] : fb.slice();
    }
    // ---- hard guarantee: the ball stays inside the inner 60% x 64% of what is on screen (zoom included)
    const zk = this.zoomK || 1, visW = (this.VW - (this.padR || 0)) / zk / PX, visH = this.VH / zk / PY;
    const mx = visW * 0.3, my = visH * 0.32;
    const keep = (cv, bpos, half, m, vk, bvel) => {
      const lo = bpos - (half - m), hi = bpos + (half - m);
      if (cv < lo) { c[vk] = Math.max(c[vk], bvel); return lo; }
      if (cv > hi) { c[vk] = Math.min(c[vk], bvel); return hi; }
      return cv;
    };
    if (!(this.camGlide > 0)) { c.x = keep(c.x, b.x, visW / 2, mx, 'vx', b.vx); c.y = keep(c.y, by, visH / 2, my, 'vy', b.vy); }
    // the zoom window is centred on the camera (which now always holds the ball) nudged toward the duel
    const [ox0, oy0] = this.viewOffsetRaw();
    const zf = this.zoomFm || [c.x, c.y];
    const fx = sx(c.x * 0.5 + zf[0] * 0.5) - ox0, fy = sy(c.y * 0.5 + zf[1] * 0.5) - oy0 - 10;
    this.zoomF = [fx, fy];
    // and if the zoomed window still can't hold the ball, open the zoom up this frame
    if (zk > 1.003) {
      const wz = this.VW / zk, hz = this.VH / zk;
      const x0 = Math.max(0, Math.min(this.VW - wz, fx - wz / 2)), y0 = Math.max(0, Math.min(this.VH - hz, fy - hz / 2));
      const BX = sx(b.x) - ox0, BY = sy(by) - oy0;
      if (BX < x0 + 16 || BX > x0 + wz - 16 || BY < y0 + 16 || BY > y0 + hz - 16) this.zoomK = Math.max(1, zk - dt * 4);
    }
  }

  // ---------------------------------------------------------------- spotlight: the live close-up cut-in
  // No freeze, no dark panel: the action starts at once, the camera dives in on the real spot, time slows,
  // and you watch the move happen to the real opponent and ball. A title card rides on top.
  beginSpot(h) {
    const E = this.E, b = E.ball;
    if (!h || h.kind === 'celebrate' || this.speed > 2) { E.clearHighlight(); return; }
    const pl = h.player; if (!pl) { E.clearHighlight(); return; }
    const opps = E.players.filter(o => o.side !== pl.side);
    const cat = h.move ? MOVE_CAT[h.move] : null;
    const shotLike = cat === 'shots' || (h.ability && h.ability.cat === 'shot') || h.ego === 'long' || h.sss === 'field_shot' || h.kind === 'pk';
    let other = h.other && h.other !== pl ? h.other : null;
    if (!other && pl.gk && b.shot) other = b.shot.by;                                // keeper: the shooter is in the shot
    if (!other && shotLike) other = opps.find(o => o.gk);                            // shooter: the keeper is in the shot
    if (!other) other = opps.filter(o => !o.gk).sort((p, q) => Math.hypot(p.x - pl.x, p.y - pl.y) - Math.hypot(q.x - pl.x, q.y - pl.y))[0];
    if (other && Math.hypot(other.x - pl.x, other.y - pl.y) > 14) other = shotLike || pl.gk ? other : null;
    let text, sub = pl.p.name, card = null, col = this.typeCol(pl), tier = h.ability ? h.ability.tier : null;
    if (h.kind === 'ego' || h.kind === 'sss') {
      const D = h.kind === 'sss' ? SSS[h.sss] : EGO[h.ego];
      text = h.kind === 'sss' ? D.short : D.text; sub = h.kind === 'sss' ? `${pl.p.name} · SSS` : `${pl.p.name} ${D.sub}`;
      card = h.kind === 'sss' ? 'tier_sss' : 'tier_s'; if (h.kind === 'sss') col = [255, 236, 160]; tier = h.kind === 'sss' ? 'SSS' : 'S';
    } else if (h.kind === 'zone') { text = 'ZONE'; sub = `${pl.p.name} has awakened`; card = 'tier_s'; tier = 'S'; }
    else if (h.kind === 'gauntlet') { text = `1 VS ${h.n}`; sub = `${pl.p.name} · ${h.ability ? h.ability.name : ''}`; }
    else if (h.kind === 'clash') { text = 'CLASH'; card = 'tier_a'; sub = `${pl.p.name} vs ${other ? other.p.name : ''}`; tier = 'A'; }
    else { text = h.ability ? h.ability.name.toUpperCase() : prettyMove(h.move || 'skill').toUpperCase(); if (h.ability) col = TYPES[h.ability.type].col; card = tier === 'S' ? 'tier_s' : tier === 'A' ? 'tier_a' : null; }
    const big = tier === 'SSS' || tier === 'S';
    this.spot = { pl, other, text, sub, card, col, t: 0, min: big ? 1.5 : 1.1, max: shotLike || pl.gk ? 3.2 : big ? 2.4 : 1.8, zoom: big ? 2.15 : 1.9, slow: big ? 0.26 : 0.34, sss: h.kind === 'sss', shot: shotLike || pl.gk, out: 0 };
    this.zoomHold = 0;
    if (big) this.audio.roar && this.audio.roar();
    E.clearHighlight();                                                                 // the real move plays now
    this.last = performance.now();
  }
  updateSpot(dt) {
    const S = this.spot, b = this.E.ball; S.t += dt;
    const busy = (S.shot && (b.shot || (S.pl.pendingKick))) || S.pl.pendingKick || (this.lookOf(S.pl).act && S.t < S.max);
    if (S.out > 0) { S.out += dt; if (S.out > 0.35) this.spot = null; return; }
    if ((S.t > S.min && !busy) || S.t > S.max || this.E.pendingGoal || this.E.restart) S.out = 0.001;
  }
  spotSlow() {
    const S = this.spot; if (!S) return 1;
    const inK = Math.min(1, S.t / 0.18), outK = S.out > 0 ? Math.min(1, S.out / 0.35) : 0;
    return 1 - (1 - S.slow) * inK * (1 - outK);
  }
  drawSpot(g) {
    const S = this.spot; if (!S) return;
    const VW = this.VW, VH = this.VH, a = Math.min(1, S.t / 0.15) * (S.out > 0 ? Math.max(0, 1 - S.out / 0.35) : 1);
    const col = S.sss ? this.prism(this.t) : S.col;
    g.save();
    // light frame, not a blackout: a soft coloured vignette and a few speed streaks at the edges
    const vg = g.createRadialGradient(VW / 2, VH / 2, Math.min(VW, VH) * 0.35, VW / 2, VH / 2, Math.max(VW, VH) * 0.7);
    vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, rgba(col, 0.32 * a)); g.fillStyle = vg; g.fillRect(0, 0, VW, VH);
    g.fillStyle = rgba([255, 255, 255], 0.18 * a);
    for (let i = 0; i < 14; i++) { const y = ((i * 53 + Math.floor(this.t * 90) * 7) % VH), len = 30 + (i * 37) % 70, side = i % 2; g.fillRect(side ? VW - len : 0, y, len, 1); }
    // letterbox bars for the slow-motion feel
    const bar = Math.round(VH * 0.07 * a); g.fillStyle = 'rgba(0,0,0,0.55)'; g.fillRect(0, 0, VW, bar); g.fillRect(0, VH - bar, VW, bar);
    // title: the drawn card if there is one, else the move's name, along the bottom
    const M0 = S.card && this.cardMeta && this.cardMeta.cards[S.card], M_ = M0 && M0.frame_w <= VW * 0.26 ? M0 : null, cimg = M_ && this.cardCanvas(S.card, S.pl.side);   // only the small badges: big word-cards would cover the action
    const by = VH - bar - 8;
    g.globalAlpha = a;
    if (cimg) {
      let ms = S.t * 1000, f = 0; const tot = M_.durations.reduce((x, y) => x + y, 0);
      if (ms < tot) { while (f < M_.frames - 1 && ms >= M_.durations[f]) { ms -= M_.durations[f]; f++; } } else f = M_.loop_from + Math.floor((ms - tot) / 80) % (M_.frames - M_.loop_from);
      // bottom-left corner, clear of the action in the middle of the close-up
      const sc = Math.max(1, Math.floor(Math.min(VW * 0.2 / M_.frame_w, VH * 0.14 / M_.frame_h))), w = M_.frame_w * sc, h = M_.frame_h * sc;
      g.imageSmoothingEnabled = false; g.drawImage(cimg, f * M_.frame_w, 0, M_.frame_w, M_.frame_h, 10 + (this.safe ? this.safe.l : 0), Math.round(VH - bar - h - 4), w, h);
      S.cardW = w;
    }
    // the move's name and the player, bottom-left beside the card, sliding in
    const lx = 10 + (this.safe ? this.safe.l : 0) + (cimg ? (S.cardW || 0) + 8 : 0) + Math.round((1 - Math.min(1, S.t / 0.2)) * -40);
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.font = '18px BoldPixels, ui-monospace, monospace'; g.fillStyle = '#000'; g.fillText(S.text, lx + 2, by + 2 - 14); g.fillStyle = rgb(col); g.fillText(S.text, lx, by - 14);
    g.font = '11px BoldPixels, ui-monospace, monospace'; g.fillStyle = '#000'; g.fillText(S.sub, lx + 1, by + 1); g.fillStyle = '#fff'; g.fillText(S.sub, lx, by);
    g.restore();
  }

  // ---------------------------------------------------------------- cut-ins (legacy panels; the spotlight replaced them)
  beginHighlight(h) {
    const E = this.E;
    if (h.kind === 'celebrate') { E.clearHighlight(); return; }
    if (h.kind === 'clash') return this.beginClash(h);
    if (h.kind === 'gauntlet') {
      if (this.speed > 2) { E.clearHighlight(); return; }
      const pl = h.player;
      this.cut = { shout: true, pl, text: `1 VS ${h.n}!`, sub: `${pl.p.name} · ${h.ability.name}`, t: 0, dur: 1.35, col: TYPES[h.ability.type].col };
      return;
    }
    if (h.kind === 'ego' || h.kind === 'sss') {
      if (this.speed > 2) { E.clearHighlight(); return; }
      const pl = h.player, sss = h.kind === 'sss', D = sss ? SSS[h.sss] : EGO[h.ego];
      // the opponent he is about to destroy, in the panel beside him (keepers face the shooter)
      const other = E.players.filter(o => o.side !== pl.side && (pl.gk ? true : !o.gk)).sort((p, q) => Math.hypot(p.x - pl.x, p.y - pl.y) - Math.hypot(q.x - pl.x, q.y - pl.y))[0];
      const col = sss ? [255, 240, 160] : this.typeCol(pl);
      this.cut = { shout: true, pl, other: h.ego === 'gauntlet' || h.ego === 'domain' || sss ? other : null, text: sss ? 'SSS' : D.text, sub: sss ? `${pl.p.name} · ${D.short}` : `${pl.p.name} ${D.sub}`, t: 0, dur: sss ? 2.2 : 1.7, col, zone: true, sss, cardKind: sss ? 'tier_sss' : h.ego === 'metavision' ? null : 'ego' };
      this.audio.roar && this.audio.roar(); return;
    }
    if (h.kind === 'zone') {
      if (this.speed > 2) { E.clearHighlight(); return; }
      const pl = h.player, col = this.typeCol(pl);
      this.cut = { shout: true, pl, text: 'ZONE!', sub: `${pl.p.name} has awakened`, t: 0, dur: 1.9, col, zone: true, cardKind: 'awakening' };
      this.audio.roar && this.audio.roar(); return;
    }
    const a = this.moves[h.move];
    if (!a || this.speed > 2) { E.clearHighlight(); return; }
    const pl = h.player;
    const keeperMove = MOVE_CAT[h.move] === 'keeper';
    let dir = E.dirOf(pl.side) > 0 ? 'E' : 'W';
    if (a.name === 'bicycle_kick') dir = OPP_DIR[dir];          // the overhead kick goes back over his head
    const cast = { main: { player: pl.p, team: this.kitTeam[pl.side] }, main_keeper: { player: pl.p, team: this.kitTeam[pl.side] } };
    const opps = E.players.filter(o => o.side !== pl.side);
    const near = h.other && h.other.side !== pl.side ? h.other : opps.filter(o => !o.gk).sort((p, q) => Math.hypot(p.x - pl.x, p.y - pl.y) - Math.hypot(q.x - pl.x, q.y - pl.y))[0];
    for (const id of a.actors) {
      if (id.startsWith('opp')) { const o = id === 'opp1' ? near : opps.filter(x => !x.gk)[(+id.slice(3) || 1) % 10]; if (o) cast[id] = { player: o.p, team: this.kitTeam[o.side] }; }
      if (id.startsWith('keeper')) { const k = opps.find(o => o.gk); if (k) cast[id] = { player: k.p, team: this.kitTeam[k.side] }; }
      if (id.startsWith('mate')) { const m = E.players.filter(x => x.side === pl.side && x !== pl && !x.gk).sort((p, q) => Math.hypot(p.x - pl.x, p.y - pl.y) - Math.hypot(q.x - pl.x, q.y - pl.y))[0]; if (m) cast[id] = { player: m.p, team: this.kitTeam[m.side] }; }
    }
    const jobs = [];
    for (let f = 0; f < a.frames; f++) jobs.push(this.load(a, dir, f, cast));
    // a duel close-up: the beaten (or tackled) opponent shares the shot
    const cat = MOVE_CAT[h.move], A = this.A;
    let duel = null;
    if (near && (cat === 'dribbles' || (cat === 'defense' && h.other))) {
      const vcast = this.lookOf(near).cast, vdir = dir === 'E' ? 'SW' : 'SE';          // 3/4 to camera, facing the attacker
      const pre = cat === 'dribbles' ? (A.jockey || A.idle) : (A.dribble || A.run);
      const post = cat === 'dribbles' ? ((h.ability && h.ability.tier === 'S' && this.L.ankle_break) || A.crossed_stumble || A.stunned) : (A.tackled || A.fall);
      duel = { hdir: dir === 'E' ? 'SE' : 'SW', kind: cat === 'dribbles' ? 'dribble' : 'tackle', vs: near, vcast, vdir, pre, post, after: cat === 'dribbles' ? A.stunned : null, beatF: a.contactF ?? Math.floor(a.frames * 0.5) };
      for (const z of [pre, post, duel.after, A.run]) if (z) for (let f = 0; f < z.frames; f++) jobs.push(this.load(z, z === A.run ? duel.hdir : vdir, f, z === A.run ? cast : vcast));
      for (let f = 0; f < a.frames; f++) jobs.push(this.load(a, duel.hdir, f, cast));
    }
    this.cut = { a, dir, cast, pl, f: 0, ft: 0, t: 0, stage: 'load', name: h.ability ? h.ability.name : prettyMove(h.move), ab: h.ability || null, side: E.dirOf(pl.side) > 0 ? 0 : 1, col: KIT_COLOURS[this.kitTeam[pl.side].kit.jersey], col2: KIT_COLOURS[this.kitTeam[pl.side].kit.trim] };
    const cut = this.cut; cut.duel = duel;
    // S-tier: a manga-panel intro (eyes, the opponent, the move's name) before the band
    if (h.ability && h.ability.tier === 'S') { cut.panels = true; cut.other = near || null; cut.colT = TYPES[h.ability.type].col; }
    Promise.all(jobs).then(() => { if (this.cut === cut) { cut.stage = cut.panels ? 'panel' : 'in'; cut.tIn = 0; cut.tPanel = 0; cut.tShout = 0; } });
  }
  typeCol(pl) { const ab = (pl.ab || [])[0]; return ab ? TYPES[ab.type].col : [255, 220, 80]; }
  // head-and-shoulders crop of a player's idle sprite, for manga panels
  portrait(pl) {
    const L = this.lookOf(pl), a = this.A.idle; if (!a) return null;
    const img = this.req(a, 'S', 0, L.cast); if (!img) return null;
    return { img, sx: 0, sy: 0, w: a.frame_w, h: a.frame_h };
  }
  drawPortrait(g, pl, cx, cy, h, flip = false) {
    const P = pl && this.portrait(pl); if (!P) return;
    const k = h / P.h, w = P.w * k;
    g.save(); g.imageSmoothingEnabled = false; g.translate(Math.round(cx), Math.round(cy)); if (flip) g.scale(-1, 1);
    g.drawImage(P.img, P.sx, P.sy, P.w, P.h, Math.round(-w / 2), Math.round(-h / 2), Math.round(w), Math.round(h));
    g.restore();
  }
  // the anime "shout": dark freeze, manga panels with close-ups, the move's name slammed across the screen
  drawShout(g, S, t, dur) {
    const VW = this.VW, VH = this.VH, fin = Math.min(1, t / 0.12), fout = Math.max(0, (t - dur + 0.22) / 0.22), vis = fin * (1 - fout);
    const col = S.sss ? this.prism(t) : S.col || [255, 220, 80];
    g.save(); g.globalAlpha = vis;
    g.fillStyle = 'rgba(4,5,10,0.86)'; g.fillRect(0, 0, VW, VH);
    const split = S.other ? 0.6 : 1;
    // left panel: the hero, slowly pushing in, speed lines behind
    g.save(); g.beginPath(); g.moveTo(0, 0); g.lineTo(VW * split + 40, 0); g.lineTo(VW * split - 40, VH); g.lineTo(0, VH); g.closePath(); g.clip();
    g.fillStyle = '#0b0f14'; g.fillRect(0, 0, VW, VH);
    for (let i = 0; i < 26; i++) { const y = (i * 53 + t * 900) % (VH + 40) - 20, x = ((i * 131) % VW); g.fillStyle = i % 3 ? rgba(col, 0.55) : 'rgba(255,255,255,0.35)'; g.fillRect(x - 200, y, 160 + (i * 37) % 200, i % 4 ? 2 : 3); }
    if (S.zone) { for (let r = 0; r < 4; r++) { const rr = ((t * 160 + r * 60) % 240) + 20; g.strokeStyle = rgba(col, Math.max(0, 0.7 - rr / 300)); g.lineWidth = 3; g.beginPath(); g.ellipse(VW * split / 2, VH * 0.48, rr * 1.4, rr, 0, 0, Math.PI * 2); g.stroke(); } }
    const ph = VH * (0.78 + Math.min(0.06, t * 0.05));
    this.drawPortrait(g, S.pl, VW * split / 2 - (S.other ? 20 : 0), VH * 0.55, ph);
    // eye glint
    if (t > 0.22 && t < 0.6) { const k = 1 - Math.abs(t - 0.4) / 0.2, ex = VW * split / 2 - (S.other ? 20 : 0) + ph * 0.1, ey = VH * 0.4 - ph * 0.12, r = 4 + k * 18;
      g.fillStyle = '#fff'; g.fillRect(ex - r, ey - 1, r * 2, 3); g.fillRect(ex - 1, ey - r, 3, r * 2); g.fillRect(ex - 3, ey - 3, 7, 7); }
    g.restore();
    // right panel: the opponent bracing
    if (S.other) {
      g.save(); g.beginPath(); g.moveTo(VW * split + 46, 0); g.lineTo(VW, 0); g.lineTo(VW, VH); g.lineTo(VW * split - 34, VH); g.closePath(); g.clip();
      g.fillStyle = '#141824'; g.fillRect(0, 0, VW, VH);
      for (let i = 0; i < 12; i++) { g.fillStyle = 'rgba(255,255,255,0.08)'; g.fillRect(VW * split, (i * 37 + t * 300) % VH, VW, 1); }
      this.drawPortrait(g, S.other, VW * (split + 1) / 2 + 10, VH * 0.58, VH * 0.6, true);
      g.restore();
      g.strokeStyle = '#fff'; g.lineWidth = 5; g.beginPath(); g.moveTo(VW * split + 43, 0); g.lineTo(VW * split - 37, VH); g.stroke();
    }
    // the name, slammed in
    const pop = t < 0.14 ? 1.8 - t / 0.14 * 0.8 : 1, shake = t < 0.4 ? (Math.random() - 0.5) * 4 : 0;
    const size = Math.round(Math.min(60, VW * 0.075) * pop);
    // drawn title cards for Ego / SSS / awakenings; the text banner is the fallback
    const ck = S.cardKind, M_ = ck && this.cardMeta && this.cardMeta.cards[ck], cimg = M_ && this.cardCanvas(ck, S.pl ? S.pl.side : null);
    if (cimg) {
      let ms = t * 1000, f = 0; const tot = M_.durations.reduce((a, b) => a + b, 0);
      if (ms < tot) { while (f < M_.frames - 1 && ms >= M_.durations[f]) { ms -= M_.durations[f]; f++; } } else f = M_.loop_from + Math.floor((ms - tot) / 80) % (M_.frames - M_.loop_from);
      const sc = Math.max(1, Math.floor(Math.min(VW * 0.62 / M_.frame_w, VH * 0.3 / M_.frame_h))), w = M_.frame_w * sc, h = M_.frame_h * sc;
      g.imageSmoothingEnabled = false; g.drawImage(cimg, f * M_.frame_w, 0, M_.frame_w, M_.frame_h, Math.round(VW / 2 - w / 2 + shake), Math.round(VH * 0.8 - h / 2 + shake), w, h);
      if (S.sub) { g.font = '14px BoldPixels, ui-monospace, monospace'; g.textAlign = 'center'; g.fillStyle = '#000'; g.fillText(S.sub, VW / 2 + 1, VH * 0.8 - h / 2 - 7); g.fillStyle = rgb(col); g.fillText(S.sub, VW / 2, VH * 0.8 - h / 2 - 8); }
      g.restore(); return;
    }
    g.translate(VW / 2 + shake, VH * 0.8 + shake); g.transform(1, 0, -0.22, 1, 0, 0);
    g.font = `${size}px BoldPixels, ui-monospace, monospace`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.lineJoin = 'round'; g.strokeStyle = '#000'; g.lineWidth = 12; g.strokeText(S.text, 4, 4);
    g.strokeStyle = rgb(col); g.lineWidth = 8; g.strokeText(S.text, 0, 0);
    g.fillStyle = '#fff'; g.fillText(S.text, 0, 0);
    if (S.sub) { g.font = '14px BoldPixels, ui-monospace, monospace'; g.fillStyle = rgb(col); g.fillText(S.sub, 0, -size * 0.75); }
    g.restore();
  }

  beginClash(h) {
    const E = this.E;
    if (this.speed > 2) { E.clearHighlight(); return; }
    // two B-tier skills: no full-screen cut-in, just a flash on the pitch and the result card
    if (h.ability.tier === 'B' && h.dAbility.tier === 'B') {
      (this.clashPops = this.clashPops || []).push({ x: (h.player.x + h.other.x) / 2, y: (h.player.y + h.other.y) / 2, t: 0, win: h.result === 'break' ? h.ability : h.dAbility, result: h.result });
      this.showCard(h.result === 'break' ? 'breakthrough' : 'locked_down', null, { scale: 1, dur: 1.1, y: 70 });
      E.clearHighlight(); return;
    }
    // one shared close-up: they run at each other, both moves play into the collision, the winner goes through
    const A = this.A, L = this.L;
    const fb = { pass: L[LIVE_ACT.pass], shot: L[LIVE_ACT.shot_power], dribble: L[LIVE_ACT.feint], defend: A.slide_tackle, keeper: A.keeper_dive_right_low };
    const side = (pl, ab, dir) => {
      const t = this.kitTeam[pl.side];
      return { pl, ab, a: this.moves[ab.move] || fb[ab.cat] || A.run, dir, cast: { main: { player: pl.p, team: t }, main_keeper: { player: pl.p, team: t } } };
    };
    const atkDir = E.dirOf(h.player.side) > 0 ? 'SE' : 'SW';                       // 3/4 to camera, facing each other
    const S1 = side(h.player, h.ability, atkDir), S2 = side(h.other, h.dAbility, atkDir === 'SE' ? 'SW' : 'SE');
    const brk = h.result === 'break', keeper = S2.ab.cat === 'keeper';
    // what each does after the collision
    S1.post = brk ? (S1.ab.cat === 'dribble' ? A.run : null) : (S1.ab.cat === 'shot' || S1.ab.cat === 'pass' ? A.idle : (A.tackled || A.fall));
    S2.pre = keeper ? (A.keeper_ready || A.idle) : (A.jockey || A.idle);
    const tipSave = keeper && /tip|punch|palm|parry/.test((S2.ab.move || '') + (S2.ab.id || ''));
    S2.post = keeper ? (!brk && !tipSave ? (L.catch_chest || null) : null) : brk ? ((S1.ab.tier === 'S' && L.ankle_break) || A.crossed_stumble || A.stunned) : null;
    S2.after = brk && !keeper ? A.stunned : null;
    const brace = !keeper && S1.ab.cat !== 'shot' && S1.ab.cat !== 'pass' && L.clash_brace;
    const shove = !brk && !keeper ? [L.clash_lose_knockback, L.clash_win_shove] : null;
    const jobs = [];
    for (const S of [S1, S2]) for (const a of [S.a, S.pre, S.post, S.after, A.run, brace, ...(shove || [])].filter(Boolean)) for (let f = 0; f < a.frames; f++) jobs.push(this.load(a, S.dir, f, S.cast));
    this.cut = { clash: true, A: S1, D: S2, result: h.result, keeper, tipSave, brace, shove, t: 0, stage: 'load', tIn: 0 };
    const cut = this.cut;
    Promise.all(jobs).then(() => { if (this.cut === cut) { cut.stage = 'in'; cut.tIn = 0; } });
    this.audio.whistle('short');
  }
  updateClash(dt) {
    const c = this.cut;
    c.t += dt;
    if (c.stage === 'load') { if (c.t > 1.8) this.endCut(); return; }
    const next = (st) => { c.stage = st; c.ts = 0; };
    c.ts = (c.ts || 0) + dt;
    if (c.stage === 'in') { c.tIn += dt; if (c.tIn > 0.25) next('approach'); return; }
    if (c.stage === 'approach') { if (c.ts > 0.7) { next('play'); c.tm = 0; } return; }
    if (c.stage === 'play') {
      // both moves run at 0.75x until the attacker's beat: then freeze on the collision
      c.tm += dt * 0.75;
      const beat = c.A.a.contactF ?? Math.floor(c.A.a.frames * 0.55);
      if (this.frameAt(c.A.a, c.tm) >= beat) { next('impact'); c.tBeat = c.tm; this.audio.kick && this.audio.kick(1); }
      return;
    }
    if (c.stage === 'impact') { if (c.ts > 0.55) { next('result'); if (c.result === 'break') this.audio.roar(); else this.audio.ooh(); } return; }
    if (c.stage === 'result') { c.tm += dt * 0.75; if (c.ts > 1.5) next('out'); return; }
    if (c.stage === 'out') { c.tm += dt * 0.75; if (c.ts > 0.35) this.endCut(); }
  }
  frameAt(a, secs) { let t = secs * 1000, f = 0; while (f < a.frames - 1 && t >= a.durations[f]) { t -= a.durations[f]; f++; } return f; }
  // the clash face-off: one stage, both fighters, the collision, the verdict
  drawClash(g) {
    const c = this.cut, VW = this.VW, VH = this.VH, A = this.A, S1 = c.A, S2 = c.D;
    if (c.stage === 'load') return;
    const kin = Math.min(1, (c.tIn || 0) / 0.25), kout = c.stage === 'out' ? Math.min(1, c.ts / 0.35) : 0, vis = kin * (1 - kout);
    const S = Math.max(3, Math.round(VH * 0.46 / 36)), dirx = S1.dir === 'SE' || S1.dir === 'E' ? 1 : -1, cx = VW / 2, gy = Math.round(VH * 0.72);
    const shake = c.stage === 'impact' && c.ts < 0.3 ? Math.round((Math.random() - 0.5) * 6) : 0;
    g.save(); g.globalAlpha = vis; g.translate(shake, 0);
    // the grass where they meet, blown up; each half tinted with its fighter's type colour
    const mx = (S1.pl.x + S2.pl.x) / 2, my = (S1.pl.y + S2.pl.y) / 2, w = VW / S, h = VH / S;
    g.imageSmoothingEnabled = false;
    g.drawImage(this.pitch, Math.round(sx(mx) - w / 2), Math.round(sy(my) - h * 0.8), Math.ceil(w), Math.ceil(h), 0, 0, Math.ceil(w) * S, Math.ceil(h) * S);
    const c1 = TYPES[S1.ab.type].col, c2 = TYPES[S2.ab.type].col;
    // the power line: where the two auras meet (moves toward the loser after the collision)
    const res = c.stage === 'result' || c.stage === 'out';
    const push = res ? Math.min(1, c.ts / 0.4) * (c.result === 'break' ? 1 : -1) : c.stage === 'impact' ? Math.sin(c.ts * 40) * 0.05 : 0;
    const seam = cx + dirx * push * VW * 0.45;
    const gl = (x0, x1, col) => { const gr = g.createLinearGradient(x0, 0, x1, 0); gr.addColorStop(0, rgba(col, 0)); gr.addColorStop(1, rgba(col, 0.32)); g.fillStyle = gr; g.fillRect(Math.min(x0, x1), 0, Math.abs(x1 - x0), VH); };
    if (dirx > 0) { gl(0, seam, c1); gl(VW, seam, c2); } else { gl(VW, seam, c1); gl(0, seam, c2); }
    for (let i = 0; i < 20; i++) { const y = (i * 37) % VH, len = 40 + (i * 53) % 140, sp = ((i * 97 + c.t * 700) % (VW / 2)); g.fillStyle = rgba(i % 2 ? c1 : c2, 0.35);
      if (i % 2) g.fillRect(Math.round(dirx > 0 ? sp - len : VW - sp), y, len, 2); else g.fillRect(Math.round(dirx > 0 ? VW - sp : sp - len), y, len, 2); }
    const vg = g.createRadialGradient(cx, gy - 60, 60, cx, gy - 60, VW * 0.75); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(4,6,12,0.7)'); g.fillStyle = vg; g.fillRect(0, 0, VW, VH);
    // positions: they close in during the approach; afterwards the winner drives through
    const ap = c.stage === 'approach' ? Math.min(1, c.ts / 0.7) : 1;
    let gap = c.keeper ? 7 - 2 * ap : 3.4 - 1.9 * ap;             // metres between them (a shot needs room to fly)
    if (c.brace && c.stage === 'impact') gap = 1.5 - Math.min(1, c.ts / 0.12) * 0.65;
    let x1 = cx - dirx * gap / 2 * PX * S, x2 = cx + dirx * gap / 2 * PX * S;
    if (res && c.result === 'break' && S1.ab.cat === 'dribble') x1 += dirx * Math.min(3.2, c.ts * 3) * PX * S;
    if (res && c.result !== 'break' && !c.keeper) x1 -= dirx * Math.min(0.7, c.ts * 1.2) * PX * S;   // knocked back off the ball
    // keeper clashes: the goal behind him (side-on: near post, far post, crossbar, net)
    const goalX = x2 + dirx * 1.6 * PX * S;
    if (c.keeper) {
      const H2 = 49 * S, dep = 34 * S, nx = goalX, ny = gy + 8 * S;
      g.strokeStyle = 'rgba(255,255,255,0.35)'; g.lineWidth = 1;
      for (let k = 1; k < 8; k++) { g.beginPath(); g.moveTo(nx + dirx * k * 3 * S, ny - dep - H2); g.lineTo(nx + dirx * k * 3 * S, ny); g.stroke(); }
      for (let k = 1; k < 8; k++) { g.beginPath(); g.moveTo(nx, ny - k * H2 / 8); g.lineTo(nx + dirx * 22 * S, ny - k * H2 / 8 - dep * 0.5); g.stroke(); }
      g.fillStyle = '#f4f4f4';
      g.fillRect(Math.round(nx - S), Math.round(ny - dep - H2), 2 * S, H2);                   // far post
      g.fillRect(Math.round(nx - S), Math.round(ny - H2), 2 * S, H2);                         // near post
      g.beginPath(); g.moveTo(nx - S, ny - H2); g.lineTo(nx + S, ny - H2); g.lineTo(nx + S, ny - dep - H2); g.lineTo(nx - S, ny - dep - H2); g.closePath(); g.fill();  // crossbar
    }
    const lane = res && c.result === 'break' && S1.ab.cat === 'dribble' ? Math.round(Math.min(1, c.ts * 2) * 9 * S) : 0;
    const put = (atl, dir, f, cast, x, dy = 0) => { if (!atl) return; const img = this.req(atl, dir, Math.min(f, atl.frames - 1), cast); if (!img) return; const o = atl.origin[dir];
      g.fillStyle = 'rgba(0,0,0,0.35)'; g.fillRect(Math.round(x - 5 * S), gy + dy - S, 10 * S, 2 * S);
      g.drawImage(img, Math.round(x - o[0] * S), Math.round(gy + dy - o[1] * S), atl.frame_w * S, atl.frame_h * S); };
    // attacker
    let a1 = S1.a, f1 = 0;
    if (c.stage === 'approach' || c.stage === 'in') { a1 = A.run; f1 = Math.floor(c.t * 12) % A.run.frames; }
    else if (c.stage === 'play' || c.stage === 'impact') f1 = this.frameAt(S1.a, c.stage === 'impact' ? c.tBeat : c.tm);
    else { const tt = c.tm; f1 = this.frameAt(S1.a, tt); if (tt * 1000 > S1.a.durations.reduce((x, y) => x + y, 0) && S1.post) { a1 = S1.post; f1 = Math.floor(c.t * 12) % a1.frames; } }
    // defender
    let a2 = S2.pre, f2 = Math.floor(c.t * 8) % (S2.pre ? S2.pre.frames : 1);
    if (c.stage === 'play' || c.stage === 'impact') { a2 = S2.a; f2 = this.frameAt(S2.a, c.stage === 'impact' ? c.tBeat : c.tm); }
    if (c.stage === 'impact' && c.brace) { a1 = a2 = c.brace; f1 = f2 = Math.floor(c.ts * 12) % c.brace.frames; }
    else if (res) {
      if (S2.post) { const tt = c.ts * 0.75; a2 = S2.post; f2 = this.frameAt(S2.post, tt); if (S2.after && tt * 1000 > S2.post.durations.reduce((x, y) => x + y, 0) + 150) { a2 = S2.after; f2 = Math.floor(c.t * 9) % a2.frames; } }
      else if (c.shove && c.shove[1]) { a2 = c.shove[1]; f2 = this.frameAt(a2, c.ts * 0.8); }
      else { a2 = S2.a; f2 = this.frameAt(S2.a, c.tm); }
      if (c.shove && c.shove[0] && c.ts * 0.8 > (a2.durations ? a2.durations.slice(0, 2).reduce((x, y) => x + y, 0) / 1000 : 0)) { a1 = c.shove[0]; f1 = this.frameAt(a1, c.ts * 0.8 - 0.15); }
    }
    const order = lane > 0 ? [[a2, S2, f2, x2, 0], [a1, S1, f1, x1, lane]] : [[a1, S1, f1, x1, 0], [a2, S2, f2, x2, 0]];
    for (const [atl, Sd, f, x, dy] of order) put(atl, (Sd === S1 && atl === A.run) ? S1.dir : Sd.dir, f, Sd.cast, x, dy);
    // the ball: at the attacker's feet, or struck at the defender (shots/passes), or won by the defender
    if (this.ballArt) {
      const BA = this.ballArt, bf = Math.floor(c.t * 10) % 2; let bx = x1 + dirx * 0.6 * PX * S, by = gy + lane - 5 * S;
      const struck = (S1.ab.cat === 'shot' || S1.ab.cat === 'pass') && (c.stage === 'impact' || res);
      if (struck && c.keeper) {
        // shot: flies at the keeper; through him into the net, or into his gloves
        const k = c.stage === 'impact' ? 0.82 : Math.min(1, 0.82 + c.ts * 0.9);
        // goal bound: into the net / tipped: up and over the bar / caught: into his chest and held
        const tx = c.result === 'break' ? goalX + dirx * 8 * S : c.tipSave ? goalX + dirx * 6 * S : x2 - dirx * 0.12 * PX * S;
        const ty = c.result === 'break' ? gy - 30 * S : c.tipSave ? gy - 62 * S : gy - 16 * S;
        bx = x1 + dirx * 0.6 * PX * S + (tx - x1 - dirx * 0.6 * PX * S) * k; by = gy - 5 * S + (ty - gy + 5 * S) * k;
      } else if (struck) { const k = c.stage === 'impact' ? 0.6 : c.result === 'break' ? 0.6 + c.ts * 1.6 : 0.55; bx = x1 + (x2 - x1) * Math.min(1.8, k); by = gy - (c.result === 'break' && res ? 18 + c.ts * 30 : 18) * S / 2; }
      else if (res && c.result !== 'break') bx = x2 - dirx * 0.6 * PX * S;
      g.drawImage(BA.img, bf * 5, 0, 5, 5, Math.round(bx - 2.5 * S), Math.round(by), 5 * S, 5 * S);
    }
    // the collision: white flash, a shock ring in both colours, sparks
    if (c.stage === 'impact') {
      const k = c.ts / 0.55, ix = (x1 + x2) / 2, iy = gy - 18 * S;
      if (c.ts < 0.08) { g.fillStyle = `rgba(255,255,255,${0.32 * (1 - c.ts / 0.08)})`; g.fillRect(-10, 0, VW + 20, VH); }
      for (const [col, r0] of [[c1, 0], [c2, 14]]) { g.strokeStyle = rgba(col, 1 - k); g.lineWidth = 3 * S / 3; g.beginPath(); g.ellipse(ix, iy, 20 + r0 + k * 160, 10 + r0 / 2 + k * 70, 0, 0, Math.PI * 2); g.stroke(); }
      for (let i = 0; i < 16; i++) { const an = i / 16 * Math.PI * 2 + i, r = 10 + k * (60 + (i * 13) % 50); g.fillStyle = i % 2 ? rgb(c1) : rgb(c2); g.fillRect(Math.round(ix + Math.cos(an) * r * 1.6), Math.round(iy + Math.sin(an) * r * 0.7), S, S); }
    }
    if (res && S2.after) { const hy = gy - 34 * S; for (let i = 0; i < 4; i++) { const an = c.t * 5 + i * 1.57, x = Math.round(x2 + Math.cos(an) * 9 * S), y = Math.round(hy + Math.sin(an) * 2.5 * S); g.fillStyle = i % 2 ? '#f8b800' : '#fcfcfc'; g.fillRect(x - S, y, 3 * S, S); g.fillRect(x, y - S, S, 3 * S); } }
    g.restore();
    // name plates for both sides, then the verdict
    g.save(); g.globalAlpha = vis;
    const fs = VW < 700 ? 15 : 24; g.font = `${fs}px BoldPixels, ui-monospace, monospace`; g.textBaseline = 'middle';
    const plate = (Sd, left) => {
      const col = TYPES[Sd.ab.type].col, label = Sd.ab.name.toUpperCase(), w = g.measureText(label).width + 44, x = left ? 10 : VW - w - 10, y0 = VH - fs - 26;
      g.fillStyle = rgb(col); g.fillRect(x, y0, w, fs + 14); g.fillStyle = '#000'; g.fillRect(x + 3, y0 + 3, w - 6, fs + 8);
      g.fillStyle = '#fff'; g.fillText(label, x + 32, y0 + 7 + fs / 2); this.tierBadge(g, Sd.ab, x + 9, y0 + 7 + fs / 2 - 9, 18);
      g.font = `${Math.round(fs * 0.7)}px BoldPixels, ui-monospace, monospace`; g.textAlign = left ? 'left' : 'right'; g.fillStyle = '#000'; g.fillText(Sd.pl.p.name, (left ? x : x + w) + 1, y0 - 9); g.fillStyle = '#fff'; g.fillText(Sd.pl.p.name, left ? x : x + w, y0 - 10); g.textAlign = 'left';
      g.font = `${fs}px BoldPixels, ui-monospace, monospace`;
    };
    plate(S1, dirx > 0); plate(S2, dirx < 0);
    if (c.stage === 'approach' || c.stage === 'play') { g.font = `${fs * 2}px BoldPixels, ui-monospace, monospace`; g.textAlign = 'center'; g.fillStyle = '#fff'; g.globalAlpha = vis * (c.stage === 'approach' ? Math.min(1, c.ts * 3) : 1); g.fillText('VS', cx, VH * 0.22); g.textAlign = 'left'; }
    if (res) {
      const v = c.result === 'break' ? (c.keeper ? 'GOAL BOUND!' : 'BREAKTHROUGH!') : c.keeper ? 'DENIED!' : 'LOCKED DOWN!', col = c.result === 'break' ? c1 : c2, pop = Math.min(1, c.ts / 0.15);
      g.globalAlpha = vis; g.font = `${Math.round(fs * 2 * (1.4 - 0.4 * pop))}px BoldPixels, ui-monospace, monospace`; g.textAlign = 'center';
      g.fillStyle = '#000'; g.fillText(v, cx + 3, VH * 0.26 + 3); g.fillStyle = rgb(col); g.fillText(v, cx, VH * 0.26); g.textAlign = 'left';
    }
    g.restore();
  }
  updateCut(dt) {
    const c = this.cut;
    if (c.clash) return this.updateClash(dt);
    if (c.shout) { c.t += dt; if (c.t > c.dur) this.endCut(); return; }
    c.t += dt;
    if (c.stage === 'panel') { c.tPanel += dt; if (c.tPanel > 1.05) { c.stage = 'in'; c.tIn = 0; } return; }
    if (c.stage === 'in' || c.stage === 'play') c.tShout = (c.tShout || 0) + dt;
    if (c.stage === 'load') { c.tIn = 0; if (c.t > 1.6) this.endCut(); return; }
    if (c.stage === 'in') { c.tIn = (c.tIn || 0) + dt; if (c.tIn > 0.22) c.stage = 'play'; return; }
    if (c.stage === 'play') {
      c.ft += dt * 1000 * (c.duel ? 0.7 : 1); c.tPlay = (c.tPlay || 0) + dt * (c.duel ? 0.7 : 1);
      while (c.f < c.a.frames && c.ft >= c.a.durations[c.f]) { c.ft -= c.a.durations[c.f]; c.f++; }
      if (c.f >= c.a.frames) { c.f = c.a.frames - 1; if (c.duel && !c.held) { c.held = true; c.stage = 'hold'; c.tHold = 0; } else { c.stage = 'out'; c.tOut = 0; } }
      return;
    }
    if (c.stage === 'hold') { c.tHold += dt; c.tPlay += dt; if (c.tHold > 0.75) { c.stage = 'out'; c.tOut = 0; } return; }
    if (c.stage === 'out') { c.tOut += dt; c.tPlay = (c.tPlay || 0) + dt; if (c.tOut > 0.45) this.endCut(); }
  }
  endCut() { this.cut = null; this.E.clearHighlight(); this.last = performance.now(); }

  // close-up duel: the real grass under them, both players big, the move against the reaction, then the result
  drawDuelCut(g, c) {
    const D = c.duel, VW = this.VW, VH = this.VH, A = this.A;
    const kin = c.stage === 'in' ? Math.min(1, (c.tIn || 0) / 0.22) : 1, kout = c.stage === 'out' ? Math.min(1, c.tOut / 0.45) : 0, vis = kin * (1 - kout);
    const S = Math.max(3, Math.round(VH * 0.42 / 36));                // a player ~40% of the screen tall
    const dirx = c.dir === 'E' ? 1 : -1, cx = VW / 2, gy = Math.round(VH * 0.72), HD = D.hdir || c.dir;
    g.save(); g.globalAlpha = vis;
    // the pitch where it happens, blown up
    const px = sx(c.pl.x), py = sy(c.pl.y), w = VW / S, h = VH / S;
    g.imageSmoothingEnabled = false;
    g.drawImage(this.pitch, Math.round(px - w / 2), Math.round(py - h * 0.8), Math.ceil(w), Math.ceil(h), 0, 0, Math.ceil(w) * S, Math.ceil(h) * S);
    const vg = g.createRadialGradient(cx, gy - 60, 40, cx, gy - 60, VW * 0.7); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(4,6,12,0.75)');
    g.fillStyle = vg; g.fillRect(0, 0, VW, VH);
    // speed lines in the hero's type colour behind the action
    const col = c.ab ? TYPES[c.ab.type].col : c.col;
    for (let i = 0; i < 18; i++) { const y = (i * 41) % VH, len = 60 + (i * 53) % 160, x = ((i * 131 - (c.t * 900 * dirx)) % (VW + 300) + VW + 300) % (VW + 300) - 150; g.fillStyle = rgba(col, 0.25); g.fillRect(Math.round(x), y, len, 2); }
    // timeline: hero runs through the move and past; the opponent reacts at the beat
    const a = c.a, hf = Math.min(c.f, a.frames - 1), tot = a.durations.reduce((x, y) => x + y, 0) / 1000;
    const prog = Math.min(1, (c.tPlay || 0) / Math.max(0.3, tot)), after = c.stage === 'hold' || c.stage === 'out';
    const beat = c.f >= D.beatF || after;
    const travel = D.kind === 'dribble' ? 2.6 : 0.8;               // metres the attacker covers (ends past the defender)
    const extra = after ? (c.tHold || 0) * 3 + (c.tOut || 0) * 3 : 0;
    const heroX = cx + dirx * (-1.4 + prog * travel + extra) * PX * S, vsX = cx + dirx * 0.6 * PX * S;
    const lane = D.kind === 'dribble' ? Math.round(Math.sin(Math.min(1, prog * 1.2) * Math.PI / 2) * 6 * S) : 0;
    const shadow = (x, wd) => { g.fillStyle = 'rgba(0,0,0,0.35)'; g.fillRect(Math.round(x - wd * S / 2), gy - S, Math.round(wd * S), 2 * S); };
    const put = (atl, dir, f, cast, x, dy = 0) => { const img = this.req(atl, dir, f, cast); if (!img) return; const o = atl.origin[dir]; g.drawImage(img, Math.round(x - o[0] * S), Math.round(gy + dy - o[1] * S), atl.frame_w * S, atl.frame_h * S); };
    // defender: braced before, then the stumble / ankle break, then dazed
    let va, vf;
    if (!beat) { va = D.pre; vf = Math.floor(c.t * 8) % va.frames; }
    else {
      if (c.beatT == null) c.beatT = c.t;
      const dtb = (c.t - c.beatT) * 1000 * 0.7; let acc = 0, f = 0; while (f < D.post.frames - 1 && acc + D.post.durations[f] < dtb) { acc += D.post.durations[f]; f++; }
      va = D.post; vf = f;
      if (f >= D.post.frames - 1 && D.after && dtb > acc + 200) { va = D.after; vf = Math.floor(c.t * 9) % va.frames; }
    }
    // ball: under the hero's feet (dribble) or squirting loose (tackle)
    const drawOrder = lane > 0 ? ['vs', 'hero'] : ['hero', 'vs'];
    g.save(); g.translate(0, lane); shadow(heroX, 10); g.restore(); g.save(); g.translate(0, -Math.round(lane * 0.4)); shadow(vsX, 10); g.restore();
    for (const who of drawOrder) {
      if (who === 'vs') put(va, D.vdir, vf, D.vcast, vsX, -Math.round(lane * 0.4));
      else if (after && D.kind === 'dribble' && A.run) put(A.run, HD, Math.floor(c.t * 12) % A.run.frames, c.cast, heroX, lane);
      else put(a, HD, hf, c.cast, heroX, lane);
    }
    if (D.kind === 'dribble' && this.ballArt) { const BA = this.ballArt, bx = heroX + dirx * 0.55 * PX * S; g.drawImage(BA.img, (Math.floor(c.t * 10) % 2) * 5, 0, 5, 5, Math.round(bx - 2.5 * S), gy + lane - 5 * S, 5 * S, 5 * S); }
    // the beat: impact flash and a dazed-stars ring over the defender
    if (beat && c.beatT != null && c.t - c.beatT < 0.18) { g.fillStyle = 'rgba(255,255,255,' + (0.5 - (c.t - c.beatT) * 2.5) + ')'; g.fillRect(0, 0, VW, VH); }
    if (beat && D.kind === 'dribble') {
      const hy = gy - 34 * S;
      for (let i = 0; i < 4; i++) { const an = c.t * 5 + i * 1.57, x = Math.round(vsX + Math.cos(an) * 9 * S), y = Math.round(hy + Math.sin(an) * 2.5 * S); g.fillStyle = i % 2 ? '#f8b800' : '#fcfcfc'; g.fillRect(x - S, y, 3 * S, S); g.fillRect(x, y - S, S, 3 * S); }
    }
    g.restore();
    // caption plates: the move, then the verdict
    g.save(); g.globalAlpha = 1 - kout;
    const fs = VW < 700 ? 16 : 26; g.font = `${fs}px BoldPixels, ui-monospace, monospace`; g.textBaseline = 'middle';
    const label = c.name.toUpperCase() + '!';
    const lw = g.measureText(label).width + 34 + (c.ab ? 22 : 0), lx = dirx > 0 ? 10 : VW - lw - 10;
    g.fillStyle = rgb(col); g.fillRect(lx, 12, lw, fs + 16); g.fillStyle = '#000'; g.fillRect(lx + 3, 15, lw - 6, fs + 10);
    g.fillStyle = '#fff'; g.fillText(label, lx + 14 + (c.ab ? 22 : 0), 20 + fs / 2);
    if (c.ab) this.tierBadge(g, c.ab, lx + 8, 20 + fs / 2 - 9, 18);
    g.font = `${Math.round(fs * 0.7)}px BoldPixels, ui-monospace, monospace`;
    g.fillStyle = '#fff'; g.fillText(`${c.pl.p.name}`, lx, fs + 42);
    if (beat) {
      const v = D.kind === 'dribble' ? (va === D.after || after ? `${D.vs.p.name.split(' ').pop().toUpperCase()} IS DAZED!` : 'CROSSED!') : 'TACKLED!';
      const vw2 = g.measureText(v).width + 20, vx = dirx > 0 ? VW - vw2 - 10 : 10;
      g.fillStyle = '#000'; g.fillRect(vx, VH - fs - 26, vw2, fs + 12); g.fillStyle = D.kind === 'dribble' ? '#f8b800' : '#e40058'; g.fillText(v, vx + 10, VH - fs / 2 - 20);
    }
    g.restore();
  }

  // ---------------------------------------------------------------- draw
  sprite(g, a, dir, f, cast, x, y, ox, oy, L = null) {
    let img = this.req(a, dir, f, cast);
    if (!img && L && L.lastI) { g.drawImage(L.lastI, Math.round(sx(x) - ox - L.lastOx), Math.round(sy(y) - oy - L.lastOy)); return true; }
    if (!img) return false;
    const o = a.origin[dir];
    if (L) { L.lastI = img; L.lastOx = o[0]; L.lastOy = o[1]; }
    const tr = a.travel && a.travel[dir] && a.travel[dir][f];
    // travel: the actor's ground point moves inside the frame; keep the feet on the engine position
    g.drawImage(img, Math.round(sx(x) - ox - o[0] - (tr ? tr[0] : 0)), Math.round(sy(y) - oy - o[1] - (tr ? tr[1] : 0)));
    return true;
  }

  drawActor(g, L, x, y, ox, oy) {
    const A = this.A, AU = window.__audit;
    if (L.act) {
      const a = L.act.a, f0_ = Math.min(L.act.f, a.frames - 1), f = L.act.rev ? a.frames - 1 - f0_ : f0_;
      if (this.sprite(g, a, L.act.dir, f, L.cast, x, y, ox, oy, L)) { if (AU && L.pl) AU(L, 'act', a.name, f, !this.req(a, L.act.dir, f, L.cast)); return; }
      if (AU && L.pl) AU(L, 'act', a.name, f, true);
    }
    const moving = L.speed > 0.12;
    let a, f = null;
    if (L.mode && L.modeA) {
      a = L.modeA;
      const n = a.frames, k = Math.floor((L.cyc2 || 0) * n) % n;
      f = L.mode === 'fk' ? L.fkF : L.mode === 'hug' ? 3 + Math.floor(this.t * 9) % Math.max(1, n - 4) : L.mode === 'injured' || L.mode === 'penready' ? Math.floor(this.t * 1000 / 150) % n : L.mode === 'shield' || L.mode === 'stunned' ? Math.floor(this.t * 9) % n : L.rev ? (n - 1 - k) : k;
    }
    else if (!moving) a = L.ready && A.keeper_ready ? A.keeper_ready : L.tired && this.E.ball.dead && A.hands_on_knees ? A.hands_on_knees
      : L.pl && this.L.idle_look_around && (L.pl.p.id * 7 + Math.floor(this.t / 3.5)) % 3 === 0 ? this.L.idle_look_around : A.idle;      // idle variety: some look around
    else if (L.runA) a = L.runA;
    else if (L.pl && L.pl.gk && A.gk_rush_out && L.speed > 3.6 && !L.carrier) a = A.gk_rush_out;
    else if (L.injured && A.limp) a = A.limp;
    else if (L.keepy && this.L.keepy_uppy) a = this.L.keepy_uppy;
    else if (L.engineRun && L.speed > 3 && this.L.engine_surge) a = this.L.engine_surge;                      // Engine Surge: steam-train running
    else if (L.sweepRun && L.speed > 2.5 && this.L.sweeper_charge) a = this.L.sweeper_charge;
    else if (L.breathe && L.speed < 0.6 && this.L.endurance_breath) a = this.L.endurance_breath;   // Unbreakable: calm breathing
    else if (L.battle && this.L.shoulder_battle && !L.egoCarry) a = this.L.shoulder_battle;
    else if (L.egoCarry && this.L.ego_dribble && L.speed > 1.2) a = this.L.ego_dribble;
    else if (L.ego && this.L.ego_aura_run && L.speed > 3) a = this.L.ego_aura_run;
    else if (L.solo && A.solo_charge) a = A.solo_charge;
    else if (L.carrier && A.dribble && L.speed > 1.2) a = A.dribble;
    else if (L.tired && !L.boosted && A.fatigue_jog && L.speed > 1.6) a = A.fatigue_jog;
    else if (L.boosted && A.sprint && L.speed > 4) a = A.sprint;
    else a = (L.gait ? L.gait === 'walk' : L.speed < 2.2) && A.walk ? A.walk : (L.gait ? L.gait !== 'run' : L.speed < 5.2) && A.jog ? A.jog : A.run;
    if (!L.mode) L.locoA = a;
    if (f == null) f = moving && L.cyc != null ? Math.floor(L.cyc * a.frames) % a.frames : Math.floor(L.phase) % a.frames;
    const ok = this.sprite(g, a, L.dir, f, L.cast, x, y, ox, oy, L);
    if (!ok) this.sprite(g, A.idle, L.dir, 0, L.cast, x, y, ox, oy);
    if (AU && L.pl) AU(L, L.mode ? 'mode' : 'loco', a.name, f, !ok);
  }

  shadow(g, X, Y, w = 9) {
    g.fillStyle = '#0000004a';
    g.fillRect(X - w + 2, Y - 2, 2 * w - 4, 4); g.fillRect(X - w, Y - 1, 2 * w, 2);
  }

  draw() {
    if (this.replay) {
      const R = this.replay, S = R.clip[Math.min(R.clip.length - 1, Math.floor(R.i))];
      const save = this.applySnapshot(S), cam = this.cam;
      this.cam = this.rcam;
      this.drawScene();
      this.cam = cam;
      this.restoreSnapshot(save);
      this.drawReplayOverlay();
      return;
    }
    this.drawScene();
  }
  // art FX (assets/fx): tier auras per ability type, clash / locked-down / breakthrough bursts
  fxImgP(file) { return this.fxImg('../sprites_nes3/fx_sss/' + file); }
  fxImg(file) {
    this.fxCache = this.fxCache || {};
    if (!(file in this.fxCache)) {
      this.fxCache[file] = null;
      const i = new Image(); i.onload = () => { this.fxCache[file] = i; }; i.src = 'assets/fx/' + file;
    }
    return this.fxCache[file];
  }
  auraFor(pl) {
    const p = this.popups && this.popups.find(q => q.pl === pl);
    if (p) return { tier: p.ab.tier, type: p.ab.type, t: p.t, alpha: Math.max(0, 1 - Math.max(0, p.t - 1.2) / 0.4) };
    const s = pl.ab && pl.ab.find(a => a.tier === 'S');
    if (s && pl.spirit >= TIERS.S.cost && !this.replay) return { tier: 'B', type: s.type, t: this.t, alpha: 0.55 };
    return null;
  }
  prism(t) { const h = (t * 1.3) % 1, f = k => Math.round(200 + 55 * Math.sin((h + k) * Math.PI * 2)); return [f(0), f(1 / 3), f(2 / 3)]; }
  drawAura(g, pl, layer, ox, oy) {
    const E = this.E, egoAge = pl.egoT != null ? E.clock - pl.egoT : 1e9;
    // Flash Step: a fading streak of afterimages from where he was to where he is
    if (pl.flashFrom && E.clock - pl.flashFrom.t < 14 && layer === 'back') {
      const a = 1 - (E.clock - pl.flashFrom.t) / 14, col = this.prism(this.t);
      g.save(); g.globalCompositeOperation = 'lighter';
      for (let i = 0; i < 8; i++) { const k = i / 8, X = Math.round(sx(pl.flashFrom.x + (pl.x - pl.flashFrom.x) * k) - ox), Y = Math.round(sy(pl.flashFrom.y + (pl.y - pl.flashFrom.y) * k) - oy);
        g.fillStyle = rgba(col, a * (0.15 + k * 0.35)); g.fillRect(X - 5, Y - 26, 10, 26); }
      g.restore();
    }
    // SSS: the prismatic aura sprite (white-gold), behind and in front of him
    if (egoAge < 70 && pl.egoSSS) {
      const F = this.fxImgP(layer === 'back' ? 'aura_sss_back_gold.png' : 'aura_sss_front_gold.png');
      if (F) { const fr = Math.floor(this.t * 1000 / 70) % 8, X = Math.round(sx(pl.x) - ox), Y = Math.round(sy(pl.y) - oy);
        g.save(); g.globalAlpha = Math.min(1, (70 - egoAge) / 20); g.drawImage(F, fr * 72, 0, 72, 88, X - 36, Y - 76, 72, 88); g.restore(); }
    }
    // Ego / SSS aura: a hard burst, then a shimmer while the moment lasts
    if (egoAge < 70 && layer === 'back') {
      const X = Math.round(sx(pl.x) - ox), Y = Math.round(sy(pl.y) - oy), col = pl.egoSSS ? this.prism(this.t) : this.typeCol(pl), k = (Math.sin(this.t * 10) + 1) / 2, fresh = Math.max(0, 1 - egoAge / 70);
      g.save(); g.globalCompositeOperation = 'lighter';
      g.fillStyle = rgba(col, fresh * (0.18 + k * 0.12)); g.beginPath(); g.ellipse(X, Y - 13, 10 + k * 3, 18 + k * 4, 0, 0, Math.PI * 2); g.fill();
      for (let i = 0; i < 8; i++) { const ph = (this.t * 2.2 + i / 8) % 1; g.fillStyle = rgba(col, fresh * (1 - ph)); g.fillRect(X - 9 + ((i * 5) % 18), Y - 2 - ph * 34, 1, 3); }
      g.restore();
    }
    if (pl.zone && layer === 'back') {
      const X = Math.round(sx(pl.x) - ox), Y = Math.round(sy(pl.y) - oy), col = this.typeCol(pl), k = (Math.sin(this.t * 8) + 1) / 2;
      const fresh = Math.max(0, 1 - (this.E.clock - (pl.zoneStart ?? this.E.clock)) / 48);      // ~4 s burst, then a faint shimmer
      g.save(); g.globalCompositeOperation = 'lighter';
      g.fillStyle = rgba(col, (0.05 + k * 0.04) + fresh * (0.13 + k * 0.08)); g.beginPath(); g.ellipse(X, Y - 12, 9 + k * 2, 16 + k * 3, 0, 0, Math.PI * 2); g.fill();
      for (let i = 0; i < 5; i++) { const ph = (this.t * 1.6 + i / 5) % 1; g.fillStyle = rgba(col, 1 - ph); g.fillRect(X - 7 + ((i * 7) % 14), Y - 4 - ph * 28, 1, 2); }
      g.restore();
    }
  }
  // ability popups (rising name + tier badge) and auras (ring at the feet, sparks for S tier)
  drawAbilityFX(g, ox, oy) {
    const dt = Math.min(0.05, this.t - (this.fxT ?? this.t)); this.fxT = this.t;
    if (this.popups) {
      this.popups = this.popups.filter(p => (p.t += dt) < 1.6);
      for (const p of this.popups) {
        const ab = p.ab, col = TYPES[ab.type].col, X = Math.round(sx(p.pl.x) - ox), Y = Math.round(sy(p.pl.y) - oy);
        const k = Math.min(1, p.t / 0.2), fade = Math.max(0, 1 - Math.max(0, p.t - 1.2) / 0.4);
        // aura ring (fallback when the aura art isn't loaded)
        g.save(); g.globalAlpha = 0.85 * fade;
        g.strokeStyle = rgb(col); g.lineWidth = ab.tier === 'S' ? 3 : 2;
        g.beginPath(); g.ellipse(X, Y, 10 + 8 * k + (ab.tier === 'S' ? Math.sin(this.t * 20) * 2 : 0), 4 + 3 * k, 0, 0, Math.PI * 2); g.stroke();
        if (ab.tier === 'S') for (let i = 0; i < 6; i++) { const a = this.t * 6 + i; g.fillStyle = '#fff'; g.fillRect(Math.round(X + Math.cos(a) * 14), Math.round(Y - 16 + Math.sin(a * 1.7) * 13), 2, 2); }
        // label (A and S only: B-tier abilities just flash their ring so duels stay readable)
        if (ab.tier === 'B') { g.restore(); continue; }
        g.globalAlpha = fade;
        // a small tag above the head (A/S only), lifting away as it fades so the duel underneath stays readable
        g.font = '8px BoldPixels, ui-monospace, monospace'; g.textBaseline = 'middle';
        const label = ab.name.toUpperCase(), w = Math.round(g.measureText(label).width) + 14, lx = Math.round(X - w / 2), ly = Math.round(Y - 50 - p.t * 14);
        g.fillStyle = '#000000c8'; g.fillRect(lx, ly, w, 10);
        g.fillStyle = rgb(TIERS[ab.tier].col); g.fillRect(lx + 1, ly + 1, 8, 8);
        g.fillStyle = '#000'; g.fillText(ab.tier, lx + 3, ly + 5);
        g.fillStyle = '#fff'; g.fillText(label, lx + 11, ly + 5);
        g.restore();
      }
    }
    // S-tier players glow faintly while their signature is charged (fallback when no aura art)
    if (!this.replay) for (const pl of this.E.players) {
      const s = pl.ab && pl.ab.find(a => a.tier === 'S');
      if (!s || pl.spirit < TIERS.S.cost) continue;
      const X = Math.round(sx(pl.x) - ox), Y = Math.round(sy(pl.y) - oy), col = TYPES[s.type].col;
      g.save(); g.globalAlpha = 0.5 + Math.sin(this.t * 5 + pl.p.id) * 0.2; g.fillStyle = rgb(col);
      for (let i = 0; i < 3; i++) { const a = this.t * 3 + i * 2.1 + pl.p.id; g.fillRect(Math.round(X + Math.cos(a) * 9), Math.round(Y - 20 - ((this.t * 18 + i * 13) % 30)), 2, 2); }
      g.restore();
    }
  }

  drawStands(g, ox, oy, cf = 0) {
    if (this.stadium) {
      const f = Math.floor(this.t * (this.excite > 0 ? 8 : 5)) % 4;
      g.drawImage(this.crowd[(this.excite > 0 ? 4 : 0) + f], -ox, -oy - 2);
      if (oy < 80) {
        const B = this.stadium.meta.files['ad_boards.png'];
        for (let i = 0, x = sx(-4); x < sx(LEN + 4); i++, x += B.board_w) if (x - ox > -B.board_w && x - ox < this.VW) g.drawImage(this.stadium.boards[i % 2], 0, (i % B.count) * B.board_h, B.board_w, B.board_h, x - ox, this.boardTop - oy, B.board_w, B.board_h);
      }
      const F = this.flagF, ff = Math.floor(this.t * 1000 / F.ms) % F.frames;
      for (const fx of [0, LEN]) for (const fy of [0, WID]) g.drawImage(this.stadium.flag, ff * F.frame_w, 0, F.frame_w, F.frame_h, Math.round(sx(fx) - ox - F.pole_foot[0]), Math.round(sy(fy) - oy - F.pole_foot[1]), F.frame_w, F.frame_h);
    } else g.drawImage(this.crowd[cf], -ox, -oy);
  }

  // ---------------------------------------------------------------- pixel title cards (assets/ui)
  async loadCards() {
    try {
      const meta = await (await fetch('assets/ui/goal_card.json')).json();
      const img = src => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = 'assets/ui/' + src; });
      this.cardMeta = meta; this.cardImgs = {};
      for (const [k, c] of Object.entries(meta.cards)) this.cardImgs[k] = await img(c.file);
      this.cardCache = new Map();
    } catch (e) { this.cardMeta = null; }
  }
  cardCanvas(kind, side) {
    const key = kind + ':' + side;
    if (this.cardCache.has(key)) return this.cardCache.get(key);
    const im = this.cardImgs[kind]; if (!im) return null;
    const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
    const g = c.getContext('2d'); g.drawImage(im, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height), map = {};
    for (const [slot, tones] of Object.entries(this.cardMeta.slots)) for (const [tone, rgbv] of Object.entries(tones)) map[rgbv.join(',')] = [slot, tone];
    const kt = side == null ? null : this.kitTeam[side].kit;
    const light = c3 => 0.3 * c3[0] + 0.59 * c3[1] + 0.11 * c3[2];
    let main = kt ? KIT_COLOURS[kt.jersey] : [242, 194, 48], sec = kt ? KIT_COLOURS[kt.trim] : [70, 50, 20];
    if (kt && light(main) < 60) [main, sec] = [sec, main];
    const bases = { team: main, team2: light(sec) > light(main) - 20 && Math.abs(light(sec) - light(main)) < 40 ? main.map(v => v * 0.5) : sec };
    for (let i = 0; i < d.data.length; i += 4) {
      if (!d.data[i + 3]) continue;
      const hit = map[`${d.data[i]},${d.data[i + 1]},${d.data[i + 2]}`];
      if (!hit) continue;
      const v = toneRGB(hit[0], hit[1], bases);
      d.data[i] = v[0]; d.data[i + 1] = v[1]; d.data[i + 2] = v[2];
    }
    g.putImageData(d, 0, 0);
    this.cardCache.set(key, c);
    return c;
  }
  showCard(kind, side = null, { scale = 2, dur = 2.4, y = null, sub = '' } = {}) {
    if (!this.cardMeta || !this.cardImgs[kind]) return false;
    this.card = { kind, side, scale: this.VW < 700 ? Math.max(1, scale - 1) : scale, dur, t: 0, y, sub };
    return true;
  }
  drawCard(g) {
    const C = this.card, M_ = this.cardMeta.cards[C.kind], img = this.cardCanvas(C.kind, C.side);
    if (!img) return;
    let ms = C.t * 1000, f = 0;
    const tot = M_.durations.reduce((a, b) => a + b, 0);
    if (ms < tot) { while (f < M_.frames - 1 && ms >= M_.durations[f]) { ms -= M_.durations[f]; f++; } }
    else { const lp = M_.durations.slice(M_.loop_from).reduce((a, b) => a + b, 0); ms = (ms - tot) % lp; f = M_.loop_from; while (f < M_.frames - 1 && ms >= M_.durations[f]) { ms -= M_.durations[f]; f++; } }
    const out = Math.max(0, (C.t - C.dur + 0.25) / 0.25);
    const w = M_.frame_w * C.scale, h = M_.frame_h * C.scale, x = Math.round((this.VW - w) / 2), y = Math.round(C.y ?? (this.VH / 2 - h / 2 - 10));
    g.save(); g.globalAlpha = 1 - Math.min(1, out); g.imageSmoothingEnabled = false;
    if (C.scale >= 2) { g.fillStyle = 'rgba(11,15,20,0.55)'; g.fillRect(0, y + h * 0.12, this.VW, h * 0.76); }
    g.drawImage(img, f * M_.frame_w, 0, M_.frame_w, M_.frame_h, x, y, w, h);
    if (C.sub) { g.font = '15px BoldPixels, ui-monospace, monospace'; g.textAlign = 'center'; g.fillStyle = '#000'; g.fillText(C.sub, this.VW / 2 + 1, y + h + 9); g.fillStyle = '#fff'; g.fillText(C.sub, this.VW / 2, y + h + 8); g.textAlign = 'left'; }
    g.restore();
  }

  // ---------------------------------------------------------------- weather + floodlights
  // the art team's weather sheets (assets/sprites_nes3/fx_weather): tiled overlays, drawn at 2x like the players
  ambImg(file) {
    const C = this.ambCache || (this.ambCache = {});
    if (!(file in C)) { C[file] = null; const i = new Image(); i.onload = () => { C[file] = i; }; i.src = (this.stadium.dir || 'assets/stadium/') + file; }
    return C[file];
  }
  wxImg(name) {
    const C = this.wxCache || (this.wxCache = {});
    if (!(name in C)) { C[name] = null; const i = new Image(); i.onload = () => { C[name] = i; }; i.src = `assets/sprites_nes3/fx_weather/${name}.png`; }
    return C[name];
  }
  wxTile(g, name, fw, fh, frames, ms, alpha = 1, off = [0, 0], scroll = [0, 0]) {
    const im = this.wxImg(name); if (!im) return false;
    const f = Math.floor(this.t * 1000 / ms) % frames, w = fw * 2, h = fh * 2;
    const x0 = -(((off[0] + this.t * scroll[0]) % w) + w) % w, y0 = -(((off[1] + this.t * scroll[1]) % h) + h) % h;
    g.save(); g.globalAlpha = alpha; g.imageSmoothingEnabled = false;
    for (let y = y0; y < this.VH; y += h) for (let x = x0; x < this.VW; x += w) g.drawImage(im, f * fw, 0, fw, fh, x, y, w, h);
    g.restore(); return true;
  }
  drawAtmosphere(g, ox, oy) {
    const W = this.E.weather, VWp = this.VW, VHp = this.VH;
    // sprite weather first; the procedural layers below are the fallback while the sheets load
    if (W.rain && this.wxTile(g, 'rain', 128, 128, 8, 40, 0.9) && this.wxTile(g, 'rain', 128, 128, 8, 40, 0.55, [37, 61])) { g.fillStyle = 'rgba(30,45,80,0.10)'; g.fillRect(0, 0, VWp, VHp); W._rainArt = true; }
    if (W.snow && this.wxTile(g, 'snowfall', 128, 128, 16, 110, 0.9, [0, 0], [6, 0]) && this.wxTile(g, 'snowfall', 128, 128, 16, 110, 0.6, [64, 40], [-4, 0])) W._snowArt = true;
    if (W.heat) this.wxTile(g, 'heat_shimmer', 128, 64, 6, 100, 0.6);
    if (W.fog) { const im = this.wxImg('fog_band'); if (im) { g.save(); g.imageSmoothingEnabled = false; const f = Math.floor(this.t * 5) % 4;
      for (let i = 0; i < 3; i++) { const y = Math.round(VHp * (0.12 + i * 0.32)), sxo = -(((i * 90 + this.t * (4 + i * 2)) % 512) + 512) % 512; g.globalAlpha = 0.5;
        for (let x = sxo; x < VWp; x += 512) g.drawImage(im, f * 256, 0, 256, 64, x, y, 512, 128); }
      g.restore(); } }
    if (W.night) {
      g.fillStyle = 'rgba(10,16,48,0.3)'; g.fillRect(0, 0, VWp, VHp);
      if (this.stadium && this.stadium.night && oy < M) { g.save(); g.beginPath(); g.rect(0, 0, VWp, M - oy - 2); g.clip(); this.drawStands(g, ox, oy); g.restore(); }
      // floodlight pools: rendered once into a pitch-sized light map, then blitted additively (cheap on phones)
      if (!this.lightMap) {
        const c = this.lightMap = document.createElement('canvas'); c.width = this.pitch.width; c.height = this.pitch.height;
        const lg = c.getContext('2d'); lg.globalCompositeOperation = 'lighter';
        for (const [mx, my] of [[-6, -8], [LEN + 6, -8], [-6, WID + 8], [LEN + 6, WID + 8], [LEN / 2, -10]]) {
          const X = sx(mx), Y = sy(my), R = 760;
          const gr = lg.createRadialGradient(X, Y, 10, X, Y, R);
          gr.addColorStop(0, 'rgba(255,240,200,0.24)'); gr.addColorStop(0.45, 'rgba(255,240,200,0.08)'); gr.addColorStop(1, 'rgba(255,245,215,0)');
          lg.fillStyle = gr; lg.fillRect(0, 0, c.width, c.height);
        }
      }
      g.save(); g.globalCompositeOperation = 'lighter'; g.drawImage(this.lightMap, -ox, -oy); g.restore();
      // floodlight lamps glowing above the stands
      if (this.glow && oy < M) {
        g.save(); g.globalCompositeOperation = 'lighter';
        for (const mx of [-4, LEN * 0.25, LEN * 0.75, LEN + 4]) { const X = sx(mx) - ox, Y = 8 - oy; g.drawImage(this.glow, Math.round(X - this.glow.width), Math.round(Y - this.glow.height), this.glow.width * 2, this.glow.height * 2); }
        g.restore();
      }
      // camera flashes in the stands
      if (oy < 70) for (let i = 0; i < 4; i++) if (Math.random() < 0.08 + this.excite * 0.1) { g.fillStyle = '#fff'; g.fillRect(Math.random() * VWp | 0, (Math.random() * (60 - oy)) | 0, 2, 2); }
    } else if (W.overcast) { g.fillStyle = 'rgba(40,52,66,0.07)'; g.fillRect(0, 0, VWp, VHp); }
    // heat: a warm wash and a shimmering haze band low over the grass
    if (W.heat) {
      g.fillStyle = 'rgba(255,190,90,0.07)'; g.fillRect(0, 0, VWp, VHp);
      g.save(); g.globalAlpha = 0.08;
      for (let y = 0; y < VHp; y += 6) { const o = Math.sin(this.t * 3 + y * 0.09) * 1.5; g.drawImage(g.canvas, 0, y, VWp, 3, o, y, VWp, 3); }
      g.restore();
    }
    // fog: drifting bands that thicken with distance from the camera centre
    if (W.fog) {
      const gr = g.createLinearGradient(0, 0, 0, VHp); gr.addColorStop(0, 'rgba(220,228,236,0.42)'); gr.addColorStop(0.5, 'rgba(220,228,236,0.16)'); gr.addColorStop(1, 'rgba(220,228,236,0.34)');
      g.fillStyle = gr; g.fillRect(0, 0, VWp, VHp);
      g.fillStyle = 'rgba(235,240,245,0.10)';
      for (let i = 0; i < 5; i++) { const y = ((i * 97 + this.t * 6) % (VHp + 60)) - 30; g.fillRect(((this.t * 9 + i * 140) % (VWp + 200)) - 200, y, 260, 22); }
    }
    // cold: breath puffs from players who are running
    if (W.cold && !W.dome) {
      const P = this.breath || (this.breath = []);
      if ((this.breathT = (this.breathT || 0) + 1) % 6 === 0) for (const pl of this.E.players) if (Math.hypot(pl.vx, pl.vy) > 3 && Math.random() < 0.25) P.push({ x: pl.x, y: pl.y, t: 0, d: pl.vx >= 0 ? 1 : -1 });
      const dt = 1 / 60;
      for (let i = P.length - 1; i >= 0; i--) { const q = P[i]; q.t += dt; if (q.t > 0.7) { P.splice(i, 1); continue; }
        g.fillStyle = `rgba(255,255,255,${0.45 * (1 - q.t / 0.7)})`; const X = Math.round(sx(q.x) - ox + q.d * (6 + q.t * 10)), Y = Math.round(sy(q.y) - oy - 30 - q.t * 6); g.fillRect(X, Y, 3 + (q.t * 4 | 0), 2); }
    }
    if (W.dome) { g.fillStyle = 'rgba(255,250,235,0.04)'; g.fillRect(0, 0, VWp, VHp); }
    // footsteps: splashes in the rain, slush spray in the snow, mud kicked up on a worn pitch
    const stepFx = W.rain ? (W.surface === 'worn' ? 'mud_splash' : 'splash') : W.snow ? 'slush_spray' : W.surface === 'worn' ? 'mud_splash' : W.surface === 'dry' ? 'grass_divot' : null;
    if (stepFx) {
      const im = this.wxImg(stepFx), P = this.steps || (this.steps = []), FS = { splash: [16, 10, 8, 8], slush_spray: [16, 12, 8, 10], mud_splash: [18, 14, 9, 12], grass_divot: [18, 14, 9, 12] }[stepFx], fw = FS[0], fh = FS[1], an = [FS[2], FS[3]];
      if ((this.stepTick = (this.stepTick || 0) + 1) % 4 === 0) for (const pl of this.E.players) { const v = Math.hypot(pl.vx, pl.vy); if (v > 3.5 && Math.random() < v / 28) P.push({ x: pl.x - pl.vx * 0.04, y: pl.y, t: this.t }); }
      if (P.length > 120) P.splice(0, P.length - 120);
      if (im) {
        g.save(); g.imageSmoothingEnabled = false;
        for (let i = P.length - 1; i >= 0; i--) { const q = P[i], f = Math.floor((this.t - q.t) * 20); if (f >= 6) { P.splice(i, 1); continue; }
          g.drawImage(im, f * fw, 0, fw, fh, Math.round(sx(q.x) - ox - an[0] * 2), Math.round(sy(q.y) - oy - an[1] * 2), fw * 2, fh * 2); }
        g.restore();
      }
    }
    // arena ambience from the stands art: falling leaves (park), roof light cones and vent steam (dome)
    const SF = this.stadium && this.stadium.meta && this.stadium.meta.files;
    if (SF) for (const [file, F] of Object.entries(SF)) {
      if (!/^ambient_/.test(file)) continue;
      const im = this.ambImg(file); if (!im) continue;
      const f = Math.floor(this.t * 1000 / F.ms) % F.frames;
      g.save(); g.imageSmoothingEnabled = false;
      if (F.kind === 'ambient_overlay') { g.globalAlpha = 0.85; const w = F.frame_w * 2, h = F.frame_h * 2; for (let y = 0; y < VHp; y += h) for (let x = 0; x < VWp; x += w) g.drawImage(im, f * F.frame_w, 0, F.frame_w, F.frame_h, x, y, w, h); }
      else if (F.kind === 'ambient_light') { g.globalCompositeOperation = 'lighter'; g.globalAlpha = 0.5; for (const mx of [LEN * 0.2, LEN * 0.5, LEN * 0.8]) for (const my of [-1, WID + 1]) { const X = Math.round(sx(mx) - ox - F.anchor[0] * 2), Y = Math.round(sy(my) - oy - (my < 0 ? 0 : F.frame_h * 2)); g.drawImage(im, f * F.frame_w, 0, F.frame_w, F.frame_h, X, Y, F.frame_w * 2, F.frame_h * 2); } }
      else if (F.kind === 'ambient_sprite') { for (const mx of [LEN * 0.12, LEN * 0.38, LEN * 0.62, LEN * 0.88]) { const X = Math.round(sx(mx) - ox - F.anchor[0] * 2), Y = Math.round(sy(WID + 2.2) - oy - F.anchor[1] * 2); g.drawImage(im, ((f + Math.round(mx)) % F.frames) * F.frame_w, 0, F.frame_w, F.frame_h, X, Y, F.frame_w * 2, F.frame_h * 2); } }
      g.restore();
    }
    if (W.snow && !W._snowArt) {
      const D = this.flakes || (this.flakes = Array.from({ length: 160 }, () => ({ x: Math.random() * VWp, y: Math.random() * VHp, v: 30 + Math.random() * 40, ph: Math.random() * 6, s: Math.random() < 0.3 ? 2 : 1 })));
      const dt = Math.min(0.05, this.t - (this.snowT ?? this.t)); this.snowT = this.t;
      g.fillStyle = 'rgba(255,255,255,0.85)';
      for (const d of D) {
        d.y += d.v * dt; d.x += Math.sin(this.t * 1.3 + d.ph) * 12 * dt;
        if (d.y > VHp) { d.y = -4; d.x = Math.random() * VWp; }
        g.fillRect(d.x | 0, d.y | 0, d.s, d.s);
      }
    }
    if (W.rain && !W._rainArt) {
      g.fillStyle = 'rgba(30,45,80,0.10)'; g.fillRect(0, 0, VWp, VHp);
      const D = this.drops || (this.drops = Array.from({ length: 200 }, () => ({ x: Math.random() * VWp, y: Math.random() * VHp, v: 520 + Math.random() * 260, l: 3 + (Math.random() * 4 | 0) })));
      const dt = Math.min(0.05, this.t - (this.rainT ?? this.t)); this.rainT = this.t;
      g.fillStyle = 'rgba(205,220,255,0.55)';
      for (const d of D) {
        d.y += d.v * dt; d.x -= d.v * dt * 0.22;
        if (d.y > VHp || d.x < 0) { d.y = -10; d.x = Math.random() * (VWp + 60); if (Math.random() < 0.6) (this.splash = this.splash || []).push({ x: Math.random() * VWp, y: Math.random() * VHp, t: 0 }); }
        for (let k = 0; k < d.l; k++) g.fillRect((d.x + k * 0.22) | 0, (d.y - k) | 0, 1, 1);
      }
      if (this.splash) {
        g.fillStyle = 'rgba(220,235,255,0.45)';
        this.splash = this.splash.filter(sp => (sp.t += dt) < 0.18);
        for (const sp of this.splash) { const r = 1 + sp.t * 14 | 0; g.fillRect(sp.x - r | 0, sp.y | 0, 1, 1); g.fillRect(sp.x + r | 0, sp.y | 0, 1, 1); }
      }
    }
  }

  // post-match: play every goal back to back on the given canvas
  playHighlights(canvas, onEnd) {
    if (!this.goalClips || !this.goalClips.length) return false;
    this.cv = canvas; canvas.width = this.VW; canvas.height = this.VH;
    this.g = canvas.getContext('2d'); this.g.imageSmoothingEnabled = false;
    this.reel = this.goalClips.slice(); this.onReelEnd = onEnd; this.cut = null; this.E.clearHighlight();
    try { this.audio.start(); } catch (e) { /* no audio */ }
    this.running = true; this.last = performance.now(); this.doneFired = true;
    requestAnimationFrame(ts => this.loop(ts));
    return true;
  }
  skipReplay() { if (this.replay) this.replay.skip = true; }
  drawReplayOverlay() {
    const g = this.g, R = this.replay, W = this.VW, H = this.VH;
    const k = Math.min(1, R.t / 0.25), bar = Math.round(26 * k);
    g.fillStyle = '#05060c'; g.fillRect(0, 0, W, bar); g.fillRect(0, H - bar, W, bar);
    g.fillStyle = 'rgba(10,12,30,0.12)'; g.fillRect(0, 0, W, H);
    g.font = '15px BoldPixels, ui-monospace, monospace'; g.textBaseline = 'middle';
    const x = 22, y = bar + 22;                                 // top left: the top right belongs to the match buttons
    g.fillStyle = '#0b0f14d0'; g.fillRect(x - 10, y - 13, 106, 26);
    if (Math.floor(R.t * 2) % 2 === 0) { g.fillStyle = '#e5484d'; g.beginPath(); g.arc(x + 2, y, 5, 0, Math.PI * 2); g.fill(); }
    g.fillStyle = '#fff'; g.fillText('REPLAY', x + 14, y);
    g.font = '11px BoldPixels, ui-monospace, monospace'; g.fillStyle = '#9fb0c4'; g.fillText('tap to skip', 12, H - Math.max(10, bar / 2));
    if (R.caption) { g.font = '13px BoldPixels, ui-monospace, monospace'; g.fillStyle = '#f2c230'; g.fillText(R.caption, 12, bar + 48); }
  }
  viewOffsetRaw() {
    const sl = this.slack || [0, 0], sf = this.safe || { l: 0, r: 0 };
    // the pitch image bounds the camera, except when the ball itself is beyond it: then it pans as far as needed
    const b = this.E.ball, W = this.VW - (this.padR || 0), bx = sx(b.x), byy = sy(b.y) - b.z * ZP, m = 40;
    const xmin = Math.min(-Math.max(sl[0], sf.l), bx - m), xmax = Math.max(this.pitch.width - this.VW + Math.max(sl[0], sf.r), bx - W + m);
    const ymin = Math.min(-sl[1], byy - m), ymax = Math.max(this.pitch.height - this.VH + sl[1], byy - this.VH + m);
    const ox = Math.round(Math.max(xmin, Math.min(xmax, sx(this.cam.x) - W / 2)));
    const oy = Math.round(Math.max(ymin, Math.min(ymax, sy(this.cam.y) - this.VH / 2)));
    return [ox, oy];
  }
  viewOffset() {
    const sl = this.slack || [0, 0], sf = this.safe || { l: 0, r: 0 };
    // the pitch image bounds the camera, except when the ball itself is beyond it: then it pans as far as needed
    const b = this.E.ball, W = this.VW - (this.padR || 0), bx = sx(b.x), byy = sy(b.y) - b.z * ZP, m = 40;
    const xmin = Math.min(-Math.max(sl[0], sf.l), bx - m), xmax = Math.max(this.pitch.width - this.VW + Math.max(sl[0], sf.r), bx - W + m);
    const ymin = Math.min(-sl[1], byy - m), ymax = Math.max(this.pitch.height - this.VH + sl[1], byy - this.VH + m);
    const ox = Math.round(Math.max(xmin, Math.min(xmax, sx(this.cam.x) - W / 2)));
    const oy = Math.round(Math.max(ymin, Math.min(ymax, sy(this.cam.y) - this.VH / 2)));
    if (this.shake > 0 && !this.replay) { const k = Math.min(1, this.shake / 0.3) * 3; return [ox + Math.round((Math.random() - 0.5) * 2 * k), oy + Math.round((Math.random() - 0.5) * 2 * k)]; }
    return [ox, oy];
  }
  edgeColour() {
    try { const c = document.createElement('canvas'); c.width = c.height = 1; const x = c.getContext('2d'); x.drawImage(this.pitch, this.pitch.width - 2, this.pitch.height >> 1, 1, 1, 0, 0, 1, 1); const d = x.getImageData(0, 0, 1, 1).data; return `rgb(${d[0]},${d[1]},${d[2]})`; } catch (e) { return '#2a3a2a'; }
  }
  drawScene() {
    const main = this.g, E = this.E, b = E.ball, zk = this.replay ? 1 : (this.zoomK || 1);
    let g = main;
    if (zk > 1.004) {                    // action zoom: draw the world off-screen, then blow up the middle of it
      if (!this.wc || this.wc.width !== this.VW || this.wc.height !== this.VH) { this.wc = document.createElement('canvas'); this.wc.width = this.VW; this.wc.height = this.VH; this.wcg = this.wc.getContext('2d'); this.wcg.imageSmoothingEnabled = false; }
      g = this.wcg;
    }
    const [ox, oy] = this.viewOffset();
    if (ox < 0 || oy < 0 || ox > this.pitch.width - this.VW || oy > this.pitch.height - this.VH) { g.fillStyle = '#10151b'; g.fillRect(0, 0, this.VW, this.VH); }
    g.drawImage(this.pitch, -ox, -oy);
    const cf = this.excite > 0 ? (Math.floor(this.t * 8) & 1) : Math.floor(this.t * 1.3 + 0.5) % 7 === 0 ? 1 : 0;
    this.drawStands(g, ox, oy, cf);
    // depth-sorted scene: players, officials, ball, near goal frames
    const items = [];
    for (const pl of E.players) items.push({ y: pl.y, pl });
    if (E.leaving) for (const pl of E.leaving) items.push({ y: pl.y, pl });
    for (const o of this.refs) items.push({ y: o.y, o });
    items.push({ y: b.y + 0.05, ball: true });
    if (!this.goalArt) items.push({ y: WID / 2 + GOAL_W / 2 + 0.01, goal: 0 }, { y: WID / 2 + GOAL_W / 2 + 0.01, goal: 1 });
    items.sort((p, q) => p.y - q.y);
    // with the art-team goals: everything behind a goal line is drawn first, then the goal overlays, then the rest
    const behind = it => { const x = it.pl ? it.pl.x : it.o ? it.o.x : it.ball ? b.x : 50; return x < -0.05 || x > LEN + 0.05; };
    const order = this.goalArt ? [...items.filter(behind), { goals: true }, ...items.filter(it => !behind(it))] : items;
    if (!this.fxShadows) {
      for (const pl of E.players) { const La = this.look.get(pl), ac = La && La.act; if (ac && ac.a.shadow_hidden && ac.a.shadow_hidden.includes(ac.f)) continue; this.shadow(g, Math.round(sx(pl.x) - ox), Math.round(sy(pl.y) - oy)); }
      for (const o of this.refs) this.shadow(g, Math.round(sx(o.x) - ox), Math.round(sy(o.y) - oy));
    }
    const R = E.restart;
    const ownerL = b.owner && this.look.get(b.owner);
    const sheetBall = ownerL && ownerL.act && ((ownerL.act.hideBall && ownerL.act.f >= 3) || (ownerL.act.a.ball_vanish && ownerL.act.a.ball_vanish.includes(ownerL.act.f)));
    const ballHidden = sheetBall ? true : this.replayHide != null ? this.replayHide : b.dead && !E.pendingGoal && R && R.kind === 'kickoff' && R.wait < 1.2 && b.inNet != null;   // ball boys: never show it snapping
    // ball shadow shrinks as it rises
    if (!ballHidden && this.ballArt) {
      const BA = this.ballArt, a = Math.max(0.25, 1 - b.z * 0.18);
      g.globalAlpha = a; g.drawImage(BA.sh, Math.round(sx(b.x) - ox - BA.sh.width / 2), Math.round(sy(b.y) - oy - BA.sh.height / 2)); g.globalAlpha = 1;
    } else if (!ballHidden) { const s = Math.max(2, 5 - b.z * 0.8); g.fillStyle = '#00000055'; g.fillRect(Math.round(sx(b.x) - ox - s), Math.round(sy(b.y) - oy), Math.round(2 * s), 2); }
    // when the ball is re-spotted for a restart, fade the old one out where it stopped instead of a hard teleport
    if (this.lastB && b.dead && Math.hypot(b.x - this.lastB[0], b.y - this.lastB[1]) > 2) this.ghost = { x: this.lastB[0], y: this.lastB[1], t: this.t };
    this.lastB = [b.x, b.y];
    if (this.ghost && this.ballArt && !this.replay) {
      const a = 1 - (this.t - this.ghost.t) / 0.45, BA = this.ballArt;
      if (a <= 0) this.ghost = null;
      else { g.globalAlpha = a; g.drawImage(BA.img, 0, 0, BA.frame, BA.frame, Math.round(sx(this.ghost.x) - ox - BA.centre[0]), Math.round(sy(this.ghost.y) - oy - BA.frame + 1), BA.frame, BA.frame); g.globalAlpha = 1; }
    }
    const carrier = b.owner;
    for (const it of order) {
      if (it.goals) { for (const G of this.goalArt) g.drawImage(G.img, G.x - ox, G.y - oy); continue; }
      if (it.pl) {
        const L = this.lookOf(it.pl);
        this.drawAura(g, it.pl, 'back', ox, oy);
        this.drawActor(g, L, it.pl.x, it.pl.y, ox, oy);
        this.drawAura(g, it.pl, 'front', ox, oy);
        if (this.showNames && !this.replay) {
          const X = Math.round(sx(it.pl.x) - ox), Y = Math.round(sy(it.pl.y) - oy) + 6;
          const nm = `${it.pl.p.num} ${it.pl.p.name.split(' ').slice(-1)[0]}`;
          g.font = '9px BoldPixels, ui-monospace, monospace'; g.textAlign = 'center'; g.textBaseline = 'top';
          g.fillStyle = '#000a'; g.fillText(nm, X + 1, Y + 1); g.fillStyle = it.pl.side === this.E.human ? '#fff' : '#cfd6e0'; g.fillText(nm, X, Y);
          g.textAlign = 'left';
        }
        if (it.pl === carrier && !this.cut) {
          const X = Math.round(sx(it.pl.x) - ox), Y = Math.round(sy(it.pl.y) - oy) - 38;
          const kc = rgb(KIT_COLOURS[this.kitTeam[it.pl.side].kit.jersey]);
          g.fillStyle = '#0008'; g.fillRect(X - 2, Y + 1, 5, 1); g.fillRect(X - 1, Y + 2, 3, 1); g.fillRect(X, Y + 3, 1, 1);
          g.fillStyle = kc; g.fillRect(X - 2, Y, 5, 1); g.fillRect(X - 1, Y + 1, 3, 1); g.fillRect(X, Y + 2, 1, 1);
        }
      } else if (it.o) {
        this.drawActor(g, it.o.look, it.o.x, it.o.y, ox, oy);
      } else if (it.ball) {
        if (ballHidden) continue;
        // SSS shots burn: the fire trail sits under the ball, row = its direction of travel
        if (b.shot && b.shot.sss && !b.owner) {
          const F = this.fxImgP('ball_fire.png'), sp = Math.hypot(b.vx, b.vy);
          if (F && sp > 3) { const row = DIRS8.indexOf(dirFromVec(b.vx * PX, b.vy * PY)), fr = Math.floor(this.t * 20) % 6;
            g.drawImage(F, fr * 56, row * 40, 56, 40, Math.round(sx(b.x) - ox - 28), Math.round(sy(b.y) - oy - b.z * ZP - 22), 56, 40); }
        }
        if (this.ballArt) {
          const BA = this.ballArt, f = Math.floor(this.ballRoll * 2) % BA.frames;
          g.drawImage(BA.img, f * BA.frame, 0, BA.frame, BA.frame, Math.round(sx(b.x) - ox - BA.centre[0]), Math.round(sy(b.y) - oy - BA.frame + 1 - b.z * ZP), BA.frame, BA.frame);
        } else {
          const f = Math.floor(this.ballRoll) % 4;
          g.drawImage(this.ballF[f], Math.round(sx(b.x) - ox - 4), Math.round(sy(b.y) - oy - 7 - b.z * ZP));
        }
      } else if (it.goal !== undefined) drawGoalFront(g, it.goal, ox, oy);
    }
    this.drawFX(g, ox, oy);
    this.drawAbilityFX(g, ox, oy);
    this.drawAtmosphere(g, ox, oy);
    if (g !== main) {
      const w = this.VW / zk, h = this.VH / zk, fx = this.zoomF ? this.zoomF[0] : this.VW / 2, fy = this.zoomF ? this.zoomF[1] : this.VH / 2;
      const x0 = Math.max(0, Math.min(this.VW - w, fx - w / 2)), y0 = Math.max(0, Math.min(this.VH - h, fy - h / 2));
      main.drawImage(this.wc, x0, y0, w, h, 0, 0, this.VW, this.VH);
      g = main;
    }
    const H = this.hudG;
    if (H) {
      H.clearRect(0, 0, this.hudW, this.hudH);
      if (!this.replay && !(this.cut && !this.cut.shout && this.cut.stage !== 'load')) {
        if ((this.hudChk = (this.hudChk || 0) + 1) % 30 === 0) this.placeHud();
        const vw = this.VW, vh = this.VH, sf0 = this.safe, hk = this.hudW / vw; this.VW = this.hudW; this.VH = this.hudH;
        if (sf0) this.safe = { l: Math.round(sf0.l * hk), r: Math.round(sf0.r * hk), t: Math.round(sf0.t * hk), b: Math.round(sf0.b * hk) };
        try { this.drawHUD(H); } finally { this.VW = vw; this.VH = vh; this.safe = sf0; }
      }
    } else if (!this.replay) this.drawHUD(g);
    if (this.cut) this.drawCut(g);
    if (this.spot && !this.replay) this.drawSpot(main);
  }

  drawHUD(g) {
    const sf = this.safe || { l: 0, r: 0, t: 0, b: 0 };
    { const gr = g.createLinearGradient(0, 0, 0, 52 + sf.t); gr.addColorStop(0, 'rgba(6,8,12,0.55)'); gr.addColorStop(1, 'rgba(6,8,12,0)'); g.fillStyle = gr; g.fillRect(0, 0, this.VW, 52 + sf.t); }
    g.save(); g.translate(sf.l, sf.t);
    this.drawHUDLeft(g);
    g.restore();
    g.save(); g.translate(-sf.r, -sf.b);
    this.drawHUDRight(g);
    g.restore();
    this.drawHUDCentre(g);
  }
  drawHUDLeft(g) {
    const E = this.E;
    const H = this.home, A = this.away;
    const min = Math.min(90, Math.floor(E.clock / 60)), sec = Math.floor(E.clock % 60);
    // score bug
    g.fillStyle = '#0b0f14e6'; g.fillRect(12, 12, 236, 30);
    g.fillStyle = rgb(KIT_COLOURS[H.kit.jersey]); g.fillRect(12, 12, 5, 30);
    g.fillStyle = rgb(KIT_COLOURS[A.kit.jersey]); g.fillRect(160, 12, 4, 30);
    g.font = '15px BoldPixels, ui-monospace, monospace'; g.textBaseline = 'middle';
    if (this.crests[0]) g.drawImage(this.crests[0], 22, 15, 24, 24);
    if (this.crests[1]) g.drawImage(this.crests[1], 180, 15, 24, 24);
    g.fillStyle = '#fff'; g.fillText(H.short, 50, 28); g.fillText(A.short, 208, 28);
    g.fillStyle = '#f2c230'; g.fillText(`${E.score[0]}`, 102, 28); g.fillText('-', 120, 28); g.fillText(`${E.score[1]}`, 138, 28);
    g.fillStyle = '#0b0f14e6'; g.fillRect(252, 12, 64, 30);
    g.fillStyle = '#cfe3ff';
    if (E.so) {
      g.fillText('PENS', 261, 28);
      // kick-by-kick tally under the score bug
      for (const side of [0, 1]) E.so.kicks[side].forEach((k, i) => { g.fillStyle = k ? '#3ecf6e' : '#e5484d'; g.fillRect(24 + i * 12 + side * 0, 46 + side * 10, 8, 7); });
      g.fillStyle = '#0b0f14aa'; g.font = '9px BoldPixels, ui-monospace, monospace';
    } else g.fillText(`${String(min).padStart(2, '0')}:${String(sec).padStart(2, '0')}`, 261, 28);
    // ball carrier name
    const c = E.ball.owner;
    if (c && !this.cut) {
      g.font = '12px BoldPixels, ui-monospace, monospace';
      const w = g.measureText((c.ace ? '★ ' : '') + c.p.name + (c.zone ? '  ZONE' : '')).width + 46;
      g.fillStyle = '#0b0f14cc'; g.fillRect(12, this.VH - 36, w, 24);
      g.fillStyle = rgb(KIT_COLOURS[this.kitTeam[c.side].kit.jersey]); g.fillRect(12, this.VH - 36, 4, 24);
      g.fillStyle = '#9fb0c4'; g.fillText(String(c.p.num).padStart(2, ' '), 22, this.VH - 24);
      g.fillStyle = c.ace ? '#f2c230' : '#fff'; g.fillText((c.ace ? '★ ' : '') + c.p.name, 44, this.VH - 24);
      if (c.zone) { const nw = g.measureText((c.ace ? '★ ' : '') + c.p.name + '  ').width; g.fillStyle = rgb(this.typeCol(c)); g.fillText('ZONE', 44 + nw, this.VH - 24); }
    }
    // possession bar under the score bug
    if (!E.so) {
      const tp = E.stats.poss[0] + E.stats.poss[1] || 1, ph = E.stats.poss[0] / tp;
      g.fillStyle = '#0b0f14cc'; g.fillRect(12, 44, 236, 6);
      g.fillStyle = rgb(KIT_COLOURS[this.kitTeam[0].kit.jersey]); g.fillRect(13, 45, Math.round(234 * ph), 4);
      g.fillStyle = rgb(KIT_COLOURS[this.kitTeam[1].kit.jersey]); g.fillRect(13 + Math.round(234 * ph), 45, 234 - Math.round(234 * ph), 4);
    }
  }
  drawHUDRight(g) {
    const E = this.E;
    // radar
    {
      const RW = this.VW < 700 ? 96 : 132, RH = Math.round(RW * WID / LEN), X0 = this.VW - RW - 12, Y0 = this.VH - RH - 12;
      // fade out of the way when the ball, a keeper or a goal mouth is underneath it
      {
        const T = g.getTransform(), [vx, vy] = this.viewOffset(), pad = 26;
        const L0 = X0 + T.e - pad, T0 = Y0 + T.f - pad, R0 = X0 + T.e + RW + pad, B0 = Y0 + T.f + RH + pad;
        const under = (x, y) => { const X = sx(x) - vx, Y = sy(y) - vy; return X > L0 && X < R0 && Y > T0 && Y < B0; };
        const hide = under(E.ball.x, E.ball.y) || E.players.some(p => p.gk && under(p.x, p.y)) || under(0, WID / 2) || under(LEN, WID / 2) || (E.ball.owner && under(E.ball.owner.x, E.ball.owner.y));
        this.mmA = (this.mmA ?? 1) + ((hide ? 0.14 : 1) - (this.mmA ?? 1)) * 0.15;
        g.globalAlpha = this.mmA;
      }
      g.fillStyle = 'rgba(10,30,14,0.72)'; g.fillRect(X0 - 2, Y0 - 2, RW + 4, RH + 4);
      g.strokeStyle = 'rgba(255,255,255,0.35)'; g.lineWidth = 1;
      g.strokeRect(X0 + 0.5, Y0 + 0.5, RW - 1, RH - 1);
      g.beginPath(); g.moveTo(X0 + RW / 2 + 0.5, Y0); g.lineTo(X0 + RW / 2 + 0.5, Y0 + RH); g.stroke();
      g.strokeRect(X0 + 0.5, Y0 + RH * (WID / 2 - BOX_HW) / WID, RW * BOX_D / LEN, RH * 2 * BOX_HW / WID);
      g.strokeRect(X0 + RW - RW * BOX_D / LEN - 0.5, Y0 + RH * (WID / 2 - BOX_HW) / WID, RW * BOX_D / LEN, RH * 2 * BOX_HW / WID);
      // camera window
      const [ox, oy] = this.viewOffset();
      g.strokeStyle = 'rgba(255,255,255,0.55)';
      g.strokeRect(X0 + ((ox - M) / PX) * RW / LEN, Y0 + ((oy - M) / PY) * RH / WID, (this.VW / PX) * RW / LEN, (this.VH / PY) * RH / WID);
      for (const pl of E.players) {
        const kk = this.kitTeam[pl.side].kit, jc = KIT_COLOURS[kk.jersey], lumj = 0.3 * jc[0] + 0.59 * jc[1] + 0.11 * jc[2];
        g.fillStyle = rgb(lumj < 70 ? KIT_COLOURS[kk.trim] : jc);
        const px_ = Math.round(X0 + pl.x * RW / LEN), py_ = Math.round(Y0 + pl.y * RH / WID);
        g.fillRect(px_ - 1, py_ - 1, 3, 3);
        if (pl.gk) { g.fillStyle = '#f2c230'; g.fillRect(px_ - 1, py_ - 1, 3, 3); }
      }
      const b = E.ball; g.fillStyle = '#fff'; g.fillRect(Math.round(X0 + b.x * RW / LEN) - 1, Math.round(Y0 + b.y * RH / WID) - 1, 2, 2);
      g.globalAlpha = 1;
    }
    if (this.speed > 1) { g.fillStyle = '#0b0f14cc'; g.fillRect(this.VW - 52, 12, 40, 22); g.fillStyle = '#f2c230'; g.font = '12px BoldPixels, ui-monospace, monospace'; g.fillText(`${this.speed}x`, this.VW - 44, 23); }
  }
  // the fourth official's board: OUT (red) / IN (green), team colour stripe
  drawSubBoard(g) {
    const S = this.subBoard; if (!S) return;
    S.t += 1 / 60; if (S.t > 3.2) { this.subBoard = null; return; }
    const a = Math.min(1, S.t / 0.2) * Math.min(1, (3.2 - S.t) / 0.3), sf = this.safe || { l: 0, b: 0 };
    const fs = Math.max(11, Math.round(this.VH / 26)), w = fs * 15, h = fs * 3.6, x = Math.round(sf.l + 12), y = Math.round(this.VH - h - 12 - sf.b);
    g.save(); g.globalAlpha = a;
    g.fillStyle = '#000'; g.fillRect(x, y, w, h); g.fillStyle = rgb(KIT_COLOURS[this.kitTeam[S.side].kit.jersey]); g.fillRect(x, y, 4, h);
    g.font = `${fs}px BoldPixels, ui-monospace, monospace`; g.textBaseline = 'middle';
    const row = (yy, col, arrow, p) => { g.fillStyle = col; g.fillText(arrow, x + 12, yy); g.fillText(String(p.num ?? ''), x + 12 + fs * 1.4, yy); g.fillStyle = '#fff'; g.fillText(p.name, x + 12 + fs * 3.4, yy); };
    row(y + h * 0.3, '#e40058', '▼', S.pout); row(y + h * 0.72, '#3ecf6e', '▲', S.pin);
    g.restore();
  }
  drawHUDCentre(g) {
    this.drawSubBoard(g);
    const E = this.E;
    if (this.statCard) this.drawStatCard(g);
    if (this.card && this.cardMeta) this.drawCard(g);
    if (this.banner) {
      const bn = this.banner, k = Math.min(1, bn.t / 0.18), out = Math.max(0, (bn.t - bn.dur + 0.3) / 0.3);
      g.save(); g.globalAlpha = 1 - out; g.textAlign = 'center';
      if (bn.big) {
        const s = 1 + (1 - k) * 0.8;
        g.fillStyle = '#0b0f14b0'; g.fillRect(0, this.VH / 2 - 52, this.VW, 104);
        g.font = `${Math.round(72 * s)}px BoldPixels, ui-monospace, monospace`;
        g.fillStyle = '#000'; g.fillText(bn.text, this.VW / 2 + 4, this.VH / 2 - 6 + 4);
        g.fillStyle = '#f2c230'; g.fillText(bn.text, this.VW / 2, this.VH / 2 - 6);
        g.font = '15px BoldPixels, ui-monospace, monospace'; g.fillStyle = '#fff'; g.fillText(bn.sub || '', this.VW / 2, this.VH / 2 + 36);
      } else {
        g.fillStyle = '#0b0f14d0'; g.fillRect(this.VW / 2 - 230, 54, 460, 30);
        g.font = '14px BoldPixels, ui-monospace, monospace'; g.fillStyle = '#fff'; g.fillText(bn.text, this.VW / 2, 70);
      }
      g.restore();
    }
  }

  drawStatCard(g) {
    const E = this.E, C = this.statCard, k = Math.min(1, C.t / 0.25) * Math.min(1, (C.dur - C.t) / 0.3);
    const W = Math.min(420, this.VW - 40), H = 200, x = (this.VW - W) / 2, y = (this.VH - H) / 2;
    g.save(); g.globalAlpha = Math.max(0, k);
    g.fillStyle = '#0b0f14ee'; g.fillRect(x, y, W, H);
    g.fillStyle = rgb(KIT_COLOURS[this.kitTeam[0].kit.jersey]); g.fillRect(x, y, 6, H);
    g.fillStyle = rgb(KIT_COLOURS[this.kitTeam[1].kit.jersey]); g.fillRect(x + W - 6, y, 6, H);
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '13px BoldPixels, ui-monospace, monospace'; g.fillStyle = '#f2c230'; g.fillText(C.title, x + W / 2, y + 20);
    g.font = '26px BoldPixels, ui-monospace, monospace'; g.fillStyle = '#fff';
    g.fillText(`${this.home.short}  ${E.score[0]} - ${E.score[1]}  ${this.away.short}`, x + W / 2, y + 50);
    const tp = E.stats.poss[0] + E.stats.poss[1] || 1;
    const onT = side => E.events.filter(e => (e.type === 'goal' && e.team === side) || (e.type === 'save' && e.team === 1 - side)).length;
    const rows = [['Possession', Math.round(100 * E.stats.poss[0] / tp) + '%', Math.round(100 * E.stats.poss[1] / tp) + '%'], ['Shots', E.stats.shots[0], E.stats.shots[1]],
      ['On target', onT(0), onT(1)], ['Corners', E.stats.corners[0], E.stats.corners[1]], ['Fouls', E.stats.fouls[0], E.stats.fouls[1]]];
    g.font = '12px BoldPixels, ui-monospace, monospace';
    rows.forEach(([lbl, a, b], i) => {
      const yy = y + 82 + i * 22;
      g.fillStyle = '#9fb0c4'; g.fillText(lbl, x + W / 2, yy);
      g.fillStyle = '#fff'; g.fillText(String(a), x + 60, yy); g.fillText(String(b), x + W - 60, yy);
    });
    g.restore(); g.textAlign = 'left';
  }

  tierBadge(g, ab, x, y, sz = 16) {
    const T = TIERS[ab.tier], ty = TYPES[ab.type];
    g.fillStyle = '#0b0f14'; g.fillRect(x - 1, y - 1, sz + 2, sz + 2);
    g.fillStyle = rgb(T.col); g.fillRect(x, y, sz, sz);
    g.fillStyle = '#0b0f14'; g.font = `${Math.round(sz * 0.8)}px BoldPixels, ui-monospace, monospace`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(ab.tier, x + sz / 2, y + sz / 2 + 1);
    g.fillStyle = rgb(ty.col); g.fillRect(x + sz + 3, y, 4, sz);
    g.textAlign = 'left';
  }
  drawCut(g) {
    const c = this.cut;
    if (c.clash) return this.drawClash(g);
    if (c.shout) return this.drawShout(g, c, c.t, c.dur);
    if (c.stage === 'load') return;
    if (c.duel && c.stage !== 'panel') return this.drawDuelCut(g, c);
    if (c.stage === 'panel') return this.drawShout(g, { pl: c.pl, other: c.other, text: c.name.toUpperCase() + '!', sub: c.pl.p.name, col: c.colT }, c.tPanel, 1.05);                       // nothing until the frames are ready (no empty band)
    const kin = c.stage === 'in' ? Math.min(1, (c.tIn || 0) / 0.22) : 1;
    const kout = c.stage === 'out' ? Math.min(1, c.tOut / 0.45) : 0;
    const vis = kin * (1 - kout);
    g.save();
    g.fillStyle = `rgba(5,6,12,${0.55 * vis})`; g.fillRect(0, 0, this.VW, this.VH);
    // diagonal band in the player's colours with speed lines
    const bh = 236 * vis, cy = this.VH / 2;
    g.beginPath(); g.moveTo(0, cy - bh / 2 + 18); g.lineTo(this.VW, cy - bh / 2 - 18); g.lineTo(this.VW, cy + bh / 2 - 18); g.lineTo(0, cy + bh / 2 + 18); g.closePath();
    g.fillStyle = '#0b0f14'; g.fill(); g.clip();
    const dirx = c.side ? 1 : -1;
    for (let i = 0; i < 26; i++) {
      const y = cy - 130 + ((i * 37) % 260), len = 80 + (i * 53) % 220;
      const x = ((i * 131 + c.t * 1400 * dirx) % (this.VW + 300) + this.VW + 300) % (this.VW + 300) - 150;
      g.fillStyle = i % 3 ? rgb(c.col.map(v => v * 0.55)) : rgb(c.col2);
      g.fillRect(Math.round(x), Math.round(y), len, i % 4 ? 2 : 4);
    }
    // the move, 2x, centred
    const a = c.a, o = a.origin[c.dir];
    const img = this.req(a, c.dir, Math.min(c.f, a.frames - 1), c.cast);
    if (img) {
      const S = Math.max(2, Math.min(5, Math.round(bh * 0.5 / 48)));
      g.imageSmoothingEnabled = false;
      g.drawImage(img, Math.round(this.VW / 2 - o[0] * S + (c.side ? 60 : -60)), Math.round(cy + bh * 0.36 - o[1] * S), a.frame_w * S, a.frame_h * S);
    }
    g.restore();
    // move name plate
    const slide = (1 - kin) * 400;
    g.save(); g.globalAlpha = 1 - kout;
    const fs = this.VW < 700 ? 18 : 30;
    g.font = `${fs}px BoldPixels, ui-monospace, monospace`; g.textBaseline = 'middle';
    const label = c.name.toUpperCase() + '!';
    const w = g.measureText(label).width + 40 + (c.ab ? 24 : 0);
    const x = c.side ? this.VW - w - 14 + slide : 14 - slide;
    g.fillStyle = rgb(c.col); g.fillRect(x, cy - bh / 2 - 6, w, 44);
    g.fillStyle = '#0b0f14'; g.fillRect(x + 4, cy - bh / 2 - 2, w - 8, 36);
    g.fillStyle = '#fff'; g.fillText(label, x + 20 + (c.ab ? 24 : 0), cy - bh / 2 + 16);
    if (c.ab) this.tierBadge(g, c.ab, x + 12, cy - bh / 2 + 6, 20);
    g.font = '13px BoldPixels, ui-monospace, monospace'; g.fillStyle = '#cbbcff';
    g.fillText(`#${c.pl.p.num} ${c.pl.p.name}`, x + 6, cy + bh / 2 + 18);
    g.restore();
    // A-tier: the name is shouted across the band as it opens
    const ts = c.tShout || 0;
    if (c.ab && c.ab.tier !== 'B' && !c.panels && ts < 0.75) {
      const pop = ts < 0.12 ? 1.7 - ts / 0.12 * 0.7 : 1, a = Math.min(1, (0.75 - ts) / 0.2), size = Math.round(Math.min(54, this.VW * 0.065) * pop), col = TYPES[c.ab.type].col;
      g.save(); g.globalAlpha = a; g.translate(this.VW / 2 + (ts < 0.3 ? (Math.random() - 0.5) * 4 : 0), cy - bh * 0.22); g.transform(1, 0, -0.22, 1, 0, 0);
      g.font = `${size}px BoldPixels, ui-monospace, monospace`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
      g.strokeStyle = '#000'; g.lineWidth = 11; g.strokeText(label, 3, 3); g.strokeStyle = rgb(col); g.lineWidth = 7; g.strokeText(label, 0, 0); g.fillStyle = '#fff'; g.fillText(label, 0, 0);
      g.restore();
    }
  }
}
