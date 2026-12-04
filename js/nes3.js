// NES3 sprite set (assets/sprites_nes3): faceless chunky players, slot-palette recolouring.
// Exposes atlases shaped like the old ones (frames, durations, origin, end_turn, stride_m) so the renderer's
// action system can play them unchanged; frames are composed per player look and cached.
import { KIT_COLOURS, SKIN, HAIR_COL, BOOTS } from './data.js';

const ROOT = 'assets/sprites_nes3/';
const DIRS = ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE'];
export const HAIR_SHAPES = ['short', 'long', 'afro', 'spiky', 'short', 'spiky', 'long', 'bald'];
const PATTERN = { stripes: 'stripes', pinstripes: 'stripes', wide_stripes: 'stripes', twin_stripes: 'stripes', center_stripe: 'stripes', left_stripe: 'stripes', diagonal_stripes: 'sash',
  hoops: 'hoops', thin_hoops: 'hoops', chest_band: 'hoops', tri_band: 'hoops', pinstripe_hoops: 'hoops', half_hoops: 'hoops', waist_band: 'hoops', collar_band: 'hoops',
  halves: 'halves', quarters: 'halves', harlequin: 'halves', checkers: 'halves', side_panels: 'halves', back_panel: 'halves',
  sash: 'sash', sash_reverse: 'sash', chevron: 'sash', arrow: 'sash', yoke_v: 'sash', cross: 'sash', diamond: 'sash' };

let SLOTS = null;
const imgCache = new Map(), atlasCache = new Map(), sheetCache = new Map();
// recoloured sheets are per player look: drop them between matches (and cap them during one) so phones don't run out of memory
// Phones cap total canvas memory (iOS Safari ~384 MB), so every recoloured sheet is ONE flattened canvas, frames are
// references into it (no per-frame copies), and sheets live under a byte budget: the least recently drawn are freed
// (their frames are simply re-dressed if they are needed again).
const SHEET_BUDGET = 170 * 1048576;
const live = new Map();               // key -> resolved sheet record { flat, bytes, lastUse, dead, k }
let liveBytes = 0, CLOCK = 0;
export function nesTick(t) { CLOCK = t; }
export function nesTouch(S) { S.lastUse = CLOCK; }
export function nesTouchAll() { for (const S of live.values()) S.lastUse = CLOCK; }   // a match starting: what was dressed for it counts as fresh
export function nesMemory() { return { sheets: live.size, mb: Math.round(liveBytes / 1048576) }; }
export function nesFlats() { return new Set([...live.values()].map(S => S.flat)); }
function freeSheet(S) { if (S.dead) return; S.dead = true; liveBytes -= S.bytes; live.delete(S.k); sheetCache.delete(S.k); if (S.flat) { S.flat.width = 0; S.flat.height = 0; } }
function sheetEvict() {
  if (liveBytes <= SHEET_BUDGET) return;
  const old = [...live.values()].filter(S => !S.pin && CLOCK - S.lastUse > 12).sort((a, b) => a.lastUse - b.lastUse);
  for (const S of old) { if (liveBytes <= SHEET_BUDGET * 0.8) break; freeSheet(S); }
}
export function nesTrim() { for (const S of [...live.values()]) freeSheet(S); sheetCache.clear(); }
function sheetPut(k, p) { sheetCache.set(k, p); }
const loadImg = src => {
  if (!imgCache.has(src)) imgCache.set(src, new Promise(res => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = src; }));
  return imgCache.get(src);
};

export async function nesReady() {
  if (!SLOTS) { try { SLOTS = (await (await fetch(ROOT + 'slots.json')).json()).slots; } catch (e) { SLOTS = null; } }
  return !!SLOTS;
}

// an atlas object compatible with the old renderer (plus nes fields)
export async function nesAtlas(name) {
  if (atlasCache.has(name)) return atlasCache.get(name);
  const p = (async () => {
    try {
      const m = await (await fetch(`${ROOT}${name}/atlas.json`)).json();
      const a = { ...m, nes: true, base: 'nes3:' + name, actors: ['main'], name };
      if (m.end_turn == null) a.end_turn = 0;
      a.ball_in_sheet = false;                       // the engine draws the ball (contact frames come from events)
      a.contactF = m.events ? (m.events.contact ?? m.events.release ?? m.events.thigh_contact ?? m.events.head_contact ?? (m.events.steal_window ? m.events.steal_window[0] : null) ?? m.events.hand_contact ?? null) : null;
      if (a.stride_m != null) a.stride_m = Math.abs(a.stride_m);
      return a;
    } catch (e) { return null; }
  })();
  atlasCache.set(name, p);
  return p;
}

const shade = c => (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2] > 200) ? [c[0] * 0.74, c[1] * 0.76, Math.min(255, c[2] * 0.82 + 14)].map(Math.round) : [c[0] * 0.62, c[1] * 0.62, Math.min(255, c[2] * 0.68 + 18)].map(Math.round);

// the look of one actor in slot terms
// glow colour for a player's tint layers (Ego / SSS eyes, auras, rings): set by the renderer per match
const TINT = new WeakMap();
export function setTint(player, col) { if (player) TINT.set(player, col); }
export function nesLook(player, team, opts = {}) {
  const L = player.look || {}, kit = (team && team.kit) || { jersey: 1, trim: 2, pattern: 'plain', shorts: 2, sock: 1 };
  const keeper = player.role === 'GK' || opts.keeper;
  const kc = i => KIT_COLOURS[i] || [200, 200, 200];
  let jersey = kc(kit.jersey), jersey2 = kc(kit.trim), shorts = kc(kit.shorts), socks = kc(kit.sock);
  if (keeper) {                                   // keepers: a contrasting kit picked from the team colours
    const alt = [[250, 200, 20], [60, 200, 90], [240, 120, 20], [120, 220, 240], [40, 40, 44]];
    const dist = (a, b) => Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]);
    jersey = alt.find(c => dist(c, kc(kit.jersey)) > 220 && dist(c, kc(kit.trim)) > 160) || alt[4]; jersey2 = shade(jersey); shorts = [30, 30, 34]; socks = jersey;
  }
  const skin = SKIN[L.skin ?? 2] || SKIN[2], hair = HAIR_COL[L.hairCol ?? 0] || HAIR_COL[0];
  // a shirt that reads as bare skin loses the team: swap it with the trim (or deepen it)
  if (!keeper) {
    const d1 = (a, b) => Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]);
    const skinny = c => SKIN.some(s => d1(s, c) < 110);
    if (skinny(jersey)) { if (!skinny(jersey2)) [jersey, jersey2] = [jersey2, jersey]; else jersey = jersey.map(v => Math.round(v * 0.55)); }
  }
  const look = {
    hairShape: opts.hairShape || HAIR_SHAPES[(L.hair ?? 0) % HAIR_SHAPES.length],
    headband: L.headband >= 0 ? kc(L.headband) : null,
    pattern: keeper ? null : (PATTERN[kit.pattern] || null),
    longSleeve: !!L.longSleeve || keeper,
    c: { skin, hair, jersey, jersey2, sleeve: jersey, shorts, socks, boots: BOOTS[L.boot ?? 0] || [20, 20, 20], gloves: keeper ? [250, 250, 250] : [255, 255, 255], card: opts.card || [250, 210, 20], flag: [240, 220, 20] },
  };
  if (opts.override) Object.assign(look.c, opts.override);
  look.tint = opts.tint || TINT.get(player) || [120, 220, 255];
  look.key = JSON.stringify([look.hairShape, !!look.headband && look.headband, look.pattern, look.longSleeve, look.c, look.tint]);
  return look;
}

// whole composed sheet (all dirs x frames) for one atlas + look
async function composeSheet(a, look) {
  const k = a.base + '|' + look.key;
  if (sheetCache.has(k)) { const v = sheetCache.get(k); sheetCache.delete(k); sheetCache.set(k, v); return v; }
  const p = (async () => {
    const dir = ROOT + a.name + '/', h = look.hairShape;
    const [body, hair, band, pat, fx, fxo, ft, fto] = await Promise.all([
      loadImg(dir + 'body.png'), h !== 'bald' ? loadImg(dir + `hair_${h}.png`) : null, look.headband ? loadImg(dir + `headband_${h}.png`) : null,
      look.pattern ? loadImg(dir + `patterns/${look.pattern}_${h}.png`) : null, a.fx ? loadImg(dir + a.fx) : null, a.fx_over ? loadImg(dir + a.fx_over) : null,
      a.fx_tint ? loadImg(dir + a.fx_tint) : null, a.fx_tint_over ? loadImg(dir + a.fx_tint_over) : null]);
    if (!body) return null;
    // tint layers are near-white glow: multiply in the player's colour, keep their alpha
    const tint = im => { if (!im) return null; const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const tg = c.getContext('2d');
      tg.drawImage(im, 0, 0); tg.globalCompositeOperation = 'multiply'; tg.fillStyle = `rgb(${look.tint.join(',')})`; tg.fillRect(0, 0, c.width, c.height);
      tg.globalCompositeOperation = 'destination-in'; tg.drawImage(im, 0, 0); return c; };
    const W = body.width, H = body.height, c = document.createElement('canvas'); c.width = W; c.height = H;
    const g = c.getContext('2d', { willReadFrequently: true });
    g.drawImage(body, 0, 0); if (hair) g.drawImage(hair, 0, 0); if (band) g.drawImage(band, 0, 0);
    const d = g.getImageData(0, 0, W, H), px = d.data;
    // pattern only over jersey pixels
    if (pat) {
      const t = document.createElement('canvas'); t.width = W; t.height = H; const tg = t.getContext('2d'); tg.drawImage(pat, 0, 0);
      const pd = tg.getImageData(0, 0, W, H).data, J = SLOTS.jersey, Js = SLOTS.jersey_s; t.width = 0;
      for (let i = 0; i < px.length; i += 4) if (pd[i + 3] && px[i + 3] && ((px[i] === J[0] && px[i + 1] === J[1] && px[i + 2] === J[2]) || (px[i] === Js[0] && px[i + 1] === Js[1] && px[i + 2] === Js[2]))) { px[i] = pd[i]; px[i + 1] = pd[i + 1]; px[i + 2] = pd[i + 2]; }
    }
    // recolour every slot
    const C = look.c, map = new Map(), put = (slot, col) => { if (SLOTS[slot]) map.set(SLOTS[slot].join(','), col); };
    for (const s of ['skin', 'hair', 'jersey', 'jersey2', 'sleeve', 'shorts', 'socks', 'boots', 'gloves', 'card', 'flag']) { put(s, C[s]); put(s + '_s', shade(C[s])); }
    put('headband', look.headband || C.hair); put('headband_s', shade(look.headband || C.hair));
    const fa = look.longSleeve ? C.sleeve : C.skin; put('forearm', fa); put('forearm_s', shade(fa));
    for (let i = 0; i < px.length; i += 4) { if (!px[i + 3]) continue; const col = map.get(px[i] + ',' + px[i + 1] + ',' + px[i + 2]); if (col) { px[i] = col[0]; px[i + 1] = col[1]; px[i + 2] = col[2]; } }
    g.putImageData(d, 0, 0);
    // flatten the glow/effect layers in draw order (tint under, fx under, body, fx over, tint over) into one canvas
    const tf = tint(ft), tfo = tint(fto);
    let flat = c;
    if (tf || fx || fxo || tfo) {
      flat = document.createElement('canvas'); flat.width = W; flat.height = H; const fg = flat.getContext('2d');
      if (tf) fg.drawImage(tf, 0, 0); if (fx) fg.drawImage(fx, 0, 0); fg.drawImage(c, 0, 0); if (fxo) fg.drawImage(fxo, 0, 0); if (tfo) fg.drawImage(tfo, 0, 0);
      c.width = 0; if (tf) tf.width = 0; if (tfo) tfo.width = 0;
    }
    const S = { flat, W, H, k, bytes: W * H * 4, lastUse: CLOCK, dead: false };
    live.set(k, S); liveBytes += S.bytes; sheetEvict();
    return S;
  })();
  sheetPut(k, p);
  return p;
}

// one frame: fx (under) + body + fx_over, cut from the composed sheet
// a frame as a reference into its sheet (the live match draws these straight from the sheet)
export async function nesRef(a, dir, f, look, pin) {
  let S = await composeSheet(a, look); if (!S) return null;
  if (pin) S.pin = true;
  if (S.dead) { sheetCache.delete(S.k); S = await composeSheet(a, look); if (!S) return null; }
  nesTouch(S);
  return { S, sx: f * a.frame_w, sy: DIRS.indexOf(dir) * a.frame_h, w: a.frame_w, h: a.frame_h };
}
// a standalone copy of one frame (menus, cards)
export async function nesFrame(a, dir, f, look) {
  const r = await nesRef(a, dir, f, look); if (!r) return null;
  const c = document.createElement('canvas'); c.width = r.w; c.height = r.h;
  const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
  g.drawImage(r.S.flat, r.sx, r.sy, r.w, r.h, 0, 0, r.w, r.h);
  return c;
}

// old renderer names -> NES3 moves
export const NES_BASE = { idle: 'idle', run_stop: 'run_stop', jog_stop: 'jog_stop', run: 'run', walk: 'walk', jog: 'jog', backpedal: 'backpedal', jockey: 'jockey_R', sprint_turn: 'turn_L', sprint_turn_right: 'turn_R',
  fall: 'fall', get_up: 'get_up', slide_tackle: 'tackle', kick: 'short_pass', pass: 'short_pass', header: 'header', trap: 'first_touch', keeper_ready: 'gk_ready', keeper_set: 'gk_ready',
  keeper_dive_left_low: 'gk_dive_low_L', keeper_dive_right_low: 'gk_dive_low_R', keeper_dive_left_high: 'gk_dive_high_L', keeper_dive_right_high: 'gk_dive_high_R', keeper_jump_catch: 'gk_catch_high',
  throw_in: 'throw_in', keeper_throw: 'gk_throw', ref_whistle: 'ref_whistle', ref_card_yellow: 'ref_card', ref_card_red: 'ref_card', ref_point: 'ref_point', ref_advantage: 'ref_advantage', ref_card_sprint: 'ref_card_sprint', linesman_flag_up: 'ar_flag_up', linesman_run: 'ar_run',
  cel_robot: 'cel_robot', cel_cartwheel: 'cel_cartwheel', cel_heart_hands: 'cel_heart_hands', cel_salute: 'cel_salute', cel_arms_cel_arms_crossed: 'cel_arms_crossed', cel_finger_wag: 'cel_finger_wag', badge_kiss: 'cel_badge_kiss', slide_pose: 'cel_slide_pose', knee_slide: 'cel_knee_slide', jump_fist_pump: 'cel_fist_pump', airplane_run: 'cel_airplane', backflip: 'cel_backflip', point_to_sky: 'cel_spin_point', shush: 'cel_shush', muscle_flex: 'cel_fist_pump', knee_punch: 'cel_knee_slide',
  sprint: 'sprint', stunned: 'stunned', crossed_stumble: 'crossed_stumble', beaten_spin: 'beaten_spin', tackled: 'tackled', dejected: 'dejected', appeal: 'appeal', dribble: 'dribble', shield_loop: 'shield', injured_down: 'injured_down', limp: 'limp', side_roll: 'side_roll', gk_air_denial_R: 'gk_air_denial_R', gk_air_denial_L: 'gk_air_denial_L', gk_rush_out: 'gk_rush_out', solo_charge: 'solo_charge', fatigue_jog: 'fatigue_jog', hands_on_knees: 'hands_on_knees', gk_get_up_L: 'gk_get_up_L', gk_get_up_R: 'gk_get_up_R' };
export const NES_LIVE = { dribble_turn_45_L: 'dribble_turn_45_L', dribble_turn_45_R: 'dribble_turn_45_R', dribble_turn_90_L: 'dribble_turn_90_L', dribble_turn_90_R: 'dribble_turn_90_R', receive_outside_run: 'receive_outside_run', gk_set_hop: 'gk_set_hop', chase_slide: 'chase_slide', block_tackle: 'block_tackle', header_back: 'header_back', aerial_side_win: 'aerial_side_win', aerial_side_lose: 'aerial_side_lose', shield_walk: 'shield_walk', half_turn_receive: 'half_turn_receive', predator_snap: 'predator_snap', tiki_one_two: 'tiki_one_two', engine_surge: 'engine_surge', hunter_lunge: 'hunter_lunge', overlap_whip: 'overlap_whip', commander_roar: 'commander_roar', fortress_set: 'fortress_set', sweeper_charge: 'sweeper_charge', endurance_breath: 'endurance_breath', gk_side_volley: 'gk_side_volley', gk_quick_roll_sprint: 'gk_quick_roll_sprint', long_throw: 'long_throw', gk_wall_shout: 'gk_wall_shout', knuckleball_shot: 'knuckleball_shot', trivela_shot: 'trivela_shot', trivela_pass: 'trivela_pass', finesse_curler: 'finesse_curler', panenka: 'panenka', no_look_pass: 'no_look_pass', toe_poke: 'toe_poke', flying_volley: 'flying_volley', backheel_flick: 'backheel_flick', header_down: 'header_down', la_croqueta: 'la_croqueta', heel_chop: 'heel_chop', ball_roll: 'ball_roll', scoop_turn: 'scoop_turn', sombrero_flick: 'sombrero_flick', keepy_uppy: 'keepy_uppy', chest_trap: 'chest_trap', burst_cut_R: 'burst_cut_R', gk_fingertip_topcorner_R: 'gk_fingertip_topcorner_R', gk_fingertip_topcorner_L: 'gk_fingertip_topcorner_L', gk_flight_low_R: 'gk_flight_low_R', gk_flight_low_L: 'gk_flight_low_L', gk_pen_dive_R: 'gk_pen_dive_R', gk_pen_dive_L: 'gk_pen_dive_L', gk_scramble_line: 'gk_scramble_line', gk_sweeper_slide: 'gk_sweeper_slide', gk_punch_one: 'gk_punch_one', interception_dive: 'interception_dive', shoulder_battle: 'shoulder_battle', shirt_tug: 'shirt_tug', shirt_tugged: 'shirt_tugged', nutmegged: 'nutmegged', sombreroed: 'sombreroed', elastico_fall: 'elastico_fall', gk_chipped: 'gk_chipped', gk_sss_brace: 'gk_sss_brace', gk_blown_back: 'gk_blown_back', gk_sss_hold: 'gk_sss_hold', awe_look: 'awe_look', ego_dribble: 'ego_dribble', ego_steal: 'ego_steal', sss_flash_step_ball: 'sss_flash_step_ball', cel_ego_pose: 'cel_ego_pose', ego_awaken_run: 'ego_awaken_run', ego_awaken: 'ego_awaken', ego_aura_run: 'ego_aura_run', ego_gauntlet_cut: 'ego_gauntlet_cut', ego_long_strike: 'ego_long_strike', ego_cross_field_pass: 'ego_cross_field_pass', metavision: 'metavision', sss_flash_step: 'sss_flash_step', sss_field_shot: 'sss_field_shot', defender_spun: 'defender_spun', defender_left_behind: 'defender_left_behind', driven_pass: 'driven_pass', through_pass: 'through_ball', lofted_pass: 'lofted_pass', cross: 'cross', shot_power: 'powershot', shot_placed: 'placed_shot', volley_strike: 'volley',
  header_attack: 'header', header_defend: 'clear_header', chest_control: 'thigh_trap', intercept_stretch: 'intercept', poke_tackle: 'poke_steal', shoulder_charge_live: 'shoulder_charge', standing_block: 'block',
  clearance_kick: 'clearance', rainbow: 'rainbow_flick', roulette: 'roulette', fake_shot: 'fake_shot', zone_awaken: 'zone_awaken', backheel: 'backheel_pass', bicycle: 'bicycle_kick', diving_header: 'diving_header', diving_clear: 'diving_header', flying_intercept: 'flying_intercept', ankle_break: 'ankle_break', scan: 'scan', whiff: 'whiff_lunge', dash_burst: 'dash_burst', punt: 'gk_punt', star_block: 'gk_star_block', stepover_live: 'stepover', body_feint: 'crossover', drag_back: 'drag_back', cruyff_turn: 'cruyff', skill_burst: 'burst_cut', catch_low: 'gk_catch_low', catch_chest: 'gk_catch_chest',
  catch_high: 'gk_catch_high', parry_side: 'gk_dive_low_R_parry', punch_clear: 'gk_punch', goal_kick: 'gk_goal_kick', roll_out: 'gk_roll_out', throw_overarm: 'gk_throw', smother: 'gk_smother', shield: 'shield', set_shuffle: 'gk_shuffle_R',
  crossed: 'crossed_stumble', nutmeg: 'nutmeg', elastico: 'elastico',
  rabona: 'rabona_cross', turn_touch: 'first_touch_turn', gk_save_roar: 'gk_save_roar', rally_clap: 'rally_clap', corner_signal: 'corner_signal',
  slide_block: 'sliding_block', flick_on: 'header_flick_on', sim_dive: 'sim_dive', call: 'call_for_ball', gk_kick_post: 'gk_kick_post', high_five: 'high_five', gk_organise_wall: 'gk_organise_wall', idle_look_around: 'idle_look_around', chest_volley: 'chest_volley', goal_line_clear: 'goal_line_clear',
  pen_runup: 'penalty_stutter_runup', freekick_setup: 'freekick_setup', team_hug: 'cel_team_hug', ref_advantage: 'ref_advantage',
  miss_hands: 'miss_hands_on_head', wall_jump: 'wall_jump', kneel: 'kneel_dejected', cramp: 'cramp_down', hobble_up: 'hobble_up', gk_penalty_ready: 'gk_penalty_ready', badge_kiss: 'cel_badge_kiss',
  aerial_win: 'aerial_win', aerial_lose: 'aerial_lose', clash_brace: 'clash_brace', clash_win_shove: 'clash_win_shove', clash_lose_knockback: 'clash_lose_knockback', chase_recover: 'chase_recover',
  phantom_step: 'phantom_step', flip_throw: 'flip_throw', scorpion_clear: 'scorpion_clear',
  crossover: 'crossover', stepover: 'stepover', burst_cut: 'burst_cut', rainbow_flick: 'rainbow_flick', cruyff: 'cruyff', whiff_lunge: 'whiff_lunge',
  faceoff_set_attack: 'faceoff_set_attack', faceoff_set_defend: 'faceoff_set_defend', jockey_pressure: 'jockey_pressure', block_lunge_pass: 'block_lunge_pass', press_close_down: 'press_close_down', overtake: 'overtake', overtaken: 'overtaken', gk_place_ball: 'gk_place_ball', ball_chase_stretch: 'ball_chase_stretch', come_back_receive: 'come_back_receive',
  parry_side_L: 'gk_dive_low_L_parry', parry_high_R: 'gk_dive_high_R_parry', parry_high_L: 'gk_dive_high_L_parry', set_shuffle_L: 'gk_shuffle_L' };

// special move (data.js MOVE_UNLOCKS name + category) -> the NES3 move that plays it
// ability moves whose names don't say what they look like
const ABILITY_MOVE = { titan_palm: 'gk_air_denial_R', keeper_double_save: 'gk_air_denial_R', phoenix_drive: 'power_charge_shot', cyclone_rise: 'tornado_volley', scissor_volley: 'sombrero_volley', around_the_world: 'phantom_step', mirage_step: 'elastico', starlight_through: 'backheel_pass', twin_comet: 'placed_shot', cyclone_rise: 'volley', spin_steal: 'poke_steal' };
export function nesMoveFor(m, cat) {
  if (ABILITY_MOVE[m]) return ABILITY_MOVE[m];
  if (cat === 'shots' || m === 'set_piece_kick') return /chest/.test(m) ? 'chest_volley' : /tornado|cyclone/.test(m) ? 'tornado_volley' : /sombrero/.test(m) ? 'sombrero_volley' : /charge|phoenix|meteor/.test(m) ? 'power_charge_shot' : /bicycle|scorpion/.test(m) ? 'bicycle_kick' : /fake/.test(m) ? 'fake_shot' : /volley|scissor/.test(m) ? 'volley' : /chip|panenka|lob/.test(m) ? 'chip' : /header/.test(m) ? 'header' : /finesse|curl|toe|placed|knuckle/.test(m) ? 'placed_shot' : 'powershot';
  if (cat === 'dribbles') return /nutmeg/.test(m) ? 'nutmeg' : /elastico/.test(m) ? 'elastico' : /step|scissor/.test(m) ? 'stepover' : /phantom|double_touch/.test(m) ? 'phantom_step' : /rainbow|sombrero/.test(m) ? 'rainbow_flick' : /roulette|samba|spin/.test(m) ? 'roulette' : /fake/.test(m) ? 'fake_shot' : /cruyff/.test(m) ? 'cruyff' : /drag/.test(m) ? 'drag_back' : /burst|zigzag|cut|lightning|chop|hook/.test(m) ? 'burst_cut' : /shield/.test(m) ? 'shield' : 'crossover';
  if (cat === 'passes') return /heel/.test(m) ? 'backheel_pass' : /rabona|trivela/.test(m) ? 'rabona_cross' : /cross/.test(m) ? 'cross' : /lob|lofted|long|switch/.test(m) ? 'lofted_pass' : /through|threaded|killer/.test(m) ? 'through_ball' : 'short_pass';
  if (cat === 'defense') return /slid/.test(m) ? 'tackle' : /jockey|backpedal/.test(m) ? 'jockey_R' : /flying|snatch|shadow/.test(m) ? 'flying_intercept' : /intercept/.test(m) ? 'intercept' : /slid|sliding_block/.test(m) ? 'sliding_block' : /line/.test(m) ? 'goal_line_clear' : /block|wall/.test(m) ? 'block' : /shoulder/.test(m) ? 'shoulder_charge' : /header/.test(m) ? 'clear_header' : /clear/.test(m) ? 'clearance' : 'poke_steal';
  if (cat === 'keeper') return /punch/.test(m) ? 'gk_punch' : /star|wall|block/.test(m) ? 'gk_star_block' : /smother/.test(m) ? 'gk_smother' : /tip|fingertip/.test(m) ? 'gk_tip_over' : /drop_kick|punt/.test(m) ? 'gk_punt' : /sweeper_clear/.test(m) ? 'clearance' : /throw/.test(m) ? 'gk_throw' : /catch|guardian/.test(m) ? 'gk_catch_high' : /low/.test(m) ? 'gk_dive_low_R' : 'gk_dive_high_R';
  if (cat === 'control') return 'first_touch';
  return null;
}

// prime the HTTP cache with every layer this match can need (fetch, no decode: cheap on memory), common moves first
export async function nesPrefetch(moves, looks, conc = 6) {
  const urls = [];
  for (const m of moves) {
    const a = await nesAtlas(m); if (!a) continue;
    const dir = ROOT + m + '/';
    urls.push(dir + 'body.png'); if (a.fx) urls.push(dir + a.fx); if (a.fx_over) urls.push(dir + a.fx_over); if (a.fx_tint) urls.push(dir + a.fx_tint); if (a.fx_tint_over) urls.push(dir + a.fx_tint_over);
    for (const L of looks) {
      if (L.hairShape !== 'bald') urls.push(dir + `hair_${L.hairShape}.png`);
      if (L.headband) urls.push(dir + `headband_${L.hairShape}.png`);
      if (L.pattern) urls.push(dir + `patterns/${L.pattern}_${L.hairShape}.png`);
    }
  }
  const todo = [...new Set(urls)]; let i = 0;
  await Promise.all(Array.from({ length: conc }, async () => { while (i < todo.length) { const u = todo[i++]; try { await fetch(u, { cache: 'force-cache' }); } catch (e) {} } }));
  return todo.length;
}
