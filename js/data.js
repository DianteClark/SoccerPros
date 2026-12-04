// Game data: seeded RNG, names, clubs, players, stats, grades, move unlocks.

export function RNG(seed) {
  let s = seed >>> 0 || 1;
  const r = () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
  r.int = (a, b) => a + Math.floor(r() * (b - a + 1));
  r.pick = arr => arr[Math.floor(r() * arr.length)];
  r.norm = (m, sd) => { let u = 0, v = 0; while (!u) u = r(); while (!v) v = r(); return m + sd * Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
  r.chance = p => r() < p;
  return r;
}

export const OUTFIELD_STATS = ['speed', 'offense', 'defense', 'pass', 'shoot', 'dribble'];
export const OUTFIELD_LABELS = { speed: 'Speed', offense: 'Offense', defense: 'Defense', pass: 'Pass', shoot: 'Shooting', dribble: 'Dribbling' };
export const GK_STATS = ['save', 'block', 'catch', 'position', 'reaction', 'coaching'];
export const GK_LABELS = { save: 'Save', block: 'Blocking', catch: 'Catching', position: 'Positioning', reaction: 'Reaction', coaching: 'Coaching' };

export const GRADES = [['S', 90], ['A', 80], ['B', 70], ['C', 60], ['D', 50], ['E', 40], ['F', 30], ['G', 0]];
export const grade = v => GRADES.find(([, min]) => v >= min)[0];

// position weights for the position rating (stats still show raw on the hexagon)
export const ROLE_WEIGHTS = {
  CB: { speed: 1.0, offense: 0.3, defense: 2.4, pass: 0.8, shoot: 0.2, dribble: 0.4 },
  FB: { speed: 1.6, offense: 0.7, defense: 1.6, pass: 1.0, shoot: 0.3, dribble: 0.8 },
  DM: { speed: 0.8, offense: 0.5, defense: 1.8, pass: 1.5, shoot: 0.4, dribble: 0.7 },
  CM: { speed: 0.8, offense: 1.0, defense: 1.0, pass: 1.8, shoot: 0.7, dribble: 1.0 },
  AM: { speed: 0.9, offense: 1.6, defense: 0.3, pass: 1.6, shoot: 1.0, dribble: 1.5 },
  W: { speed: 1.8, offense: 1.3, defense: 0.4, pass: 0.9, shoot: 0.9, dribble: 1.6 },
  ST: { speed: 1.1, offense: 1.9, defense: 0.2, pass: 0.6, shoot: 2.2, dribble: 1.0 },
  GK: { save: 1.6, block: 1.2, catch: 1.0, position: 1.3, reaction: 1.4, coaching: 0.6 },
};
export const ROLE_GROUP = { GK: 'GK', CB: 'DF', FB: 'DF', DM: 'MF', CM: 'MF', AM: 'MF', W: 'FW', ST: 'FW' };
// four positions is all a player shows: keeper, defender, midfielder, striker. (Inside, a slot in a shape still
// knows if it is a centre-back or a wing; the player's build is his style.)
export const POS_LABEL = { GK: 'GK', DF: 'DEF', MF: 'MID', FW: 'ST' };
export const posLabel = role => POS_LABEL[ROLE_GROUP[role] || role] || role;

// a competitive league: nobody under B (70). Lifts a player's stats evenly (his best stay his best) to B or a bit more.
export const B_CUT = 70;
export function liftToB(p, r = Math.random) {
  const ov = overall(p); if (ov >= B_CUT) return false;
  const keys = p.role === 'GK' ? GK_STATS : OUTFIELD_STATS, add = B_CUT - ov + Math.floor(r() * 4);
  for (const k of keys) p.stats[k] = Math.min(99, p.stats[k] + add);
  if (p.potential != null) p.potential = Math.max(p.potential, overall(p));
  return true;
}
export function overall(p) {
  const keys = p.role === 'GK' ? GK_STATS : OUTFIELD_STATS;
  return Math.round(keys.reduce((a, k) => a + p.stats[k], 0) / keys.length);
}
export function rating(p) {
  const w = ROLE_WEIGHTS[p.role];
  let s = 0, t = 0;
  for (const k in w) { s += p.stats[k] * w[k]; t += w[k]; }
  return Math.round(s / t);
}

// ---------------------------------------------------------------- moves unlocked by stats
export const MOVE_UNLOCKS = [
  // [move, category, stat, min]
  ['power_shot', 'shots', 'shoot', 70], ['finesse_curl', 'shots', 'shoot', 78], ['chip_shot', 'shots', 'shoot', 75],
  ['toe_poke', 'shots', 'shoot', 60], ['half_volley', 'shots', 'shoot', 74], ['trivela', 'shots', 'shoot', 84],
  ['knuckle_drive', 'shots', 'shoot', 86], ['curl_bullet', 'shots', 'shoot', 88], ['drive_shot', 'shots', 'shoot', 90],
  ['thunder_strike', 'shots', 'shoot', 92], ['rabona', 'shots', 'shoot', 88], ['bicycle_kick', 'shots', 'shoot', 91],
  ['scorpion_kick', 'shots', 'shoot', 95], ['meteor_volley', 'shots', 'shoot', 93], ['scissor_volley', 'shots', 'shoot', 85],
  ['header_power', 'shots', 'offense', 75], ['diving_header', 'shots', 'offense', 82], ['panenka', 'shots', 'shoot', 87],
  ['fake_shot', 'shots', 'dribble', 78], ['fake_volley', 'shots', 'dribble', 92], ['corkscrew_volley', 'shots', 'shoot', 94],
  ['step_over', 'dribbles', 'dribble', 70], ['scissors', 'dribbles', 'dribble', 72], ['body_feint', 'dribbles', 'dribble', 68],
  ['la_croqueta', 'dribbles', 'dribble', 78], ['cruyff_turn', 'dribbles', 'dribble', 75], ['drag_back_turn', 'dribbles', 'dribble', 72],
  ['ball_roll_sole', 'dribbles', 'dribble', 74], ['heel_chop', 'dribbles', 'dribble', 80], ['elastico', 'dribbles', 'dribble', 85],
  ['roulette', 'dribbles', 'dribble', 84], ['stepover_quick_touch', 'dribbles', 'dribble', 76], ['hook_and_go', 'dribbles', 'dribble', 77],
  ['pullback_hop', 'dribbles', 'dribble', 79], ['chop_past_lunge', 'dribbles', 'dribble', 81], ['drag_cut', 'dribbles', 'dribble', 80],
  ['block_turn', 'dribbles', 'dribble', 73], ['burst_cut', 'dribbles', 'speed', 88], ['nutmeg', 'dribbles', 'dribble', 86],
  ['rainbow_flick', 'dribbles', 'dribble', 90], ['sombrero_flick', 'dribbles', 'dribble', 89], ['samba_spin', 'dribbles', 'dribble', 92],
  ['double_weave', 'dribbles', 'dribble', 91], ['around_the_world', 'dribbles', 'dribble', 94],
  ['short_pass', 'passes', 'pass', 0], ['driven_pass', 'passes', 'pass', 65], ['through_ball', 'passes', 'pass', 75],
  ['long_ball', 'passes', 'pass', 72], ['whipped_cross', 'passes', 'pass', 74], ['outside_foot_pass', 'passes', 'pass', 82],
  ['switch_of_play', 'passes', 'pass', 80], ['one_two', 'passes', 'pass', 70], ['backheel_pass', 'passes', 'pass', 84],
  ['lob_through', 'passes', 'pass', 83], ['no_look_heel_pass', 'passes', 'pass', 88], ['laser_through_pass', 'passes', 'pass', 92],
  ['standing_tackle', 'defense', 'defense', 60], ['sliding_block', 'defense', 'defense', 72], ['interception', 'defense', 'defense', 70],
  ['block_cross', 'defense', 'defense', 74], ['jockey_backpedal', 'defense', 'defense', 0], ['shoulder_charge', 'defense', 'defense', 78],
  ['shoulder_shield_steal', 'defense', 'defense', 80], ['clearing_header', 'defense', 'defense', 72], ['diving_header_clear', 'defense', 'defense', 82],
  ['flying_block', 'defense', 'defense', 86], ['spin_steal', 'defense', 'defense', 88], ['shadow_intercept', 'defense', 'defense', 91],
  ['shockwave_block', 'defense', 'defense', 93],
  ['keeper_catch_hold', 'set_pieces', 'catch', 0], ['keeper_high_catch', 'keeper', 'catch', 65], ['keeper_low_dive', 'keeper', 'save', 65],
  ['keeper_punch', 'keeper', 'block', 60], ['keeper_fingertip', 'keeper', 'save', 75], ['keeper_tip_post', 'keeper', 'reaction', 80],
  ['keeper_smother', 'keeper', 'block', 74], ['keeper_star_block', 'keeper', 'block', 82], ['keeper_penalty_save', 'keeper', 'reaction', 84],
  ['keeper_sweeper_clear', 'keeper', 'position', 80], ['keeper_double_save', 'keeper', 'reaction', 88], ['keeper_aura_wall', 'keeper', 'save', 92],
  ['twin_comet', 'shots', 'shoot', 84], ['phoenix_drive', 'shots', 'shoot', 92], ['cyclone_rise', 'shots', 'shoot', 93],
  ['starlight_through', 'passes', 'pass', 84], ['skyline_switch', 'passes', 'pass', 92], ['mirage_step', 'dribbles', 'dribble', 84], ['lightning_zigzag', 'dribbles', 'dribble', 93],
  ['shadow_snatch', 'defense', 'defense', 84], ['iron_wall_block', 'defense', 'defense', 93], ['guardian_catch', 'keeper', 'reaction', 84], ['titan_palm', 'keeper', 'block', 92],
  ['keeper_throw', 'set_pieces', 'coaching', 0], ['keeper_punt', 'set_pieces', 'coaching', 0], ['keeper_drop_kick', 'keeper', 'coaching', 70],
];
export const MOVE_CAT = Object.fromEntries(MOVE_UNLOCKS.map(([m, c]) => [m, c]));
export function unlockedMoves(p, cat = null) {
  return MOVE_UNLOCKS.filter(([m, c, s, min]) => (cat === null || c === cat) && p.stats[s] !== undefined && p.stats[s] >= min).map(r => r[0]);
}
export const prettyMove = m => m.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

// ---------------------------------------------------------------- names
const FIRST = ['Kai', 'Leo', 'Mateo', 'Noah', 'Hugo', 'Luca', 'Ren', 'Haruto', 'Yuto', 'Sora', 'Diego', 'Rafael', 'Tiago', 'Joao', 'Marco',
  'Enzo', 'Theo', 'Elias', 'Jonas', 'Felix', 'Omar', 'Yusuf', 'Karim', 'Amadou', 'Kofi', 'Kwame', 'Tunde', 'Sadio', 'Idris', 'Malik',
  'Andre', 'Bruno', 'Caio', 'Davi', 'Emil', 'Finn', 'Gabe', 'Ivan', 'Jae', 'Min', 'Seo', 'Hyun', 'Lars', 'Nils', 'Oskar', 'Pavel',
  'Quinn', 'Rui', 'Santi', 'Tomas', 'Ugo', 'Vito', 'Wim', 'Xavi', 'Yann', 'Zane', 'Ayo', 'Bilal', 'Cyrus', 'Dario', 'Eiji', 'Femi',
  'Gio', 'Hamza', 'Ilya', 'Jude', 'Kenji', 'Lamine', 'Musa', 'Nico', 'Otto', 'Pedri', 'Raul', 'Saka', 'Tiwa', 'Umar', 'Vini', 'Wes'];
const LAST = ['Silva', 'Santos', 'Costa', 'Moreau', 'Dubois', 'Rossi', 'Bianchi', 'Muller', 'Schmidt', 'Nakamura', 'Tanaka', 'Sato',
  'Kim', 'Park', 'Lee', 'Okafor', 'Mensah', 'Diallo', 'Traore', 'Kone', 'Garcia', 'Lopez', 'Fernandes', 'Novak', 'Kowalski', 'Hansen',
  'Larsen', 'Berg', 'Ivanov', 'Petrov', 'Yilmaz', 'Demir', 'Haddad', 'Mansour', 'Reyes', 'Cruz', 'Vargas', 'Ortega', 'Mendes', 'Rocha',
  'Isagi', 'Kurogane', 'Shidou', 'Hayate', 'Kaneda', 'Mbeki', 'Adeyemi', 'Owusu', 'Nkosi', 'Abara', 'Lindqvist', 'Virtanen', 'Moller',
  'Byrne', 'Walsh', 'Hughes', 'Carter', 'Brooks', 'Price', 'Doyle', 'Varga', 'Horvat', 'Kovac', 'Marin', 'Popescu', 'Stoica', 'Rahman',
  'Akhtar', 'Haider', 'Quispe', 'Mamani', 'Ramos', 'Pereira', 'Amaral', 'Leclerc', 'Girard', 'Fontaine', 'Ricci', 'Conti', 'Gallo'];
const CITY = ['Harbor', 'Ironvale', 'Northgate', 'Redcliff', 'Stonebridge', 'Westmere', 'Eastport', 'Kingsfield', 'Riverton', 'Ashford',
  'Blackwater', 'Coldridge', 'Duskhaven', 'Elmswood', 'Frostfield', 'Goldcrest', 'Highmoor', 'Lakeside', 'Marshfield', 'Oakhurst',
  'Pinecrest', 'Queensbury', 'Ravenhill', 'Silverton', 'Thornbury', 'Umberlee', 'Valecross', 'Windmere', 'Yarrowby', 'Zenith Bay'];
const SUFFIX = ['FC', 'United', 'City', 'Athletic', 'Rovers', 'Wanderers', 'Albion', 'Town', 'SC', 'Rangers', 'Dynamo', 'Sporting', 'Olympic', 'Star'];
export const KIT_COLOURS = [[220, 30, 40], [30, 90, 200], [250, 250, 250], [20, 20, 24], [250, 200, 20], [20, 140, 60], [120, 30, 140],
  [250, 120, 20], [110, 190, 240], [130, 20, 40], [0, 80, 70], [240, 120, 170], [90, 90, 100], [200, 170, 110], [0, 170, 170], [60, 40, 120]];
export const PATTERNS = ['plain', 'stripes', 'hoops', 'halves', 'sash', 'pinstripes', 'center_stripe', 'chevron', 'quarters', 'shoulders', 'wide_stripes', 'thin_hoops', 'chest_band', 'tri_band', 'twin_stripes', 'side_panels', 'yoke_v', 'arrow', 'diagonal_stripes', 'checkers', 'harlequin', 'cross', 'sash_reverse', 'fade', 'pinstripe_hoops', 'half_hoops', 'left_stripe', 'collar_band', 'waist_band', 'diamond', 'back_panel'];
export const SKIN = [[255, 214, 170], [241, 194, 150], [224, 172, 128], [198, 140, 96], [171, 112, 72], [141, 85, 50], [112, 64, 38], [86, 48, 28]];
export const HAIR_COL = [[20, 16, 18], [58, 36, 22], [96, 60, 34], [140, 96, 56], [214, 176, 98], [240, 226, 170], [176, 64, 26], [122, 40, 30],
  [200, 200, 200], [60, 90, 200], [220, 80, 160], [40, 160, 90]];
export const BOOTS = [[20, 20, 20], [250, 250, 250], [240, 60, 40], [40, 200, 240], [250, 210, 40], [60, 230, 120], [250, 120, 200], [255, 140, 0]];

// formations for every format (keeper included in the count); career clubs use the 8-player shapes
const FORMATION_ROLES = {
  // 11v11
  '4-4-2': ['GK', 'FB', 'CB', 'CB', 'FB', 'W', 'CM', 'CM', 'W', 'ST', 'ST'],
  '4-3-3': ['GK', 'FB', 'CB', 'CB', 'FB', 'CM', 'DM', 'CM', 'W', 'ST', 'W'],
  '4-2-3-1': ['GK', 'FB', 'CB', 'CB', 'FB', 'DM', 'DM', 'W', 'AM', 'W', 'ST'],
  '3-5-2': ['GK', 'CB', 'CB', 'CB', 'W', 'CM', 'DM', 'CM', 'W', 'ST', 'ST'],
  '5-3-2': ['GK', 'FB', 'CB', 'CB', 'CB', 'FB', 'CM', 'DM', 'CM', 'ST', 'ST'],
  '4-1-4-1': ['GK', 'FB', 'CB', 'CB', 'FB', 'DM', 'W', 'CM', 'CM', 'W', 'ST'],
  // 10v10
  '4-3-2': ['GK', 'FB', 'CB', 'CB', 'FB', 'CM', 'DM', 'CM', 'ST', 'ST'],
  '3-4-2': ['GK', 'CB', 'CB', 'CB', 'W', 'CM', 'CM', 'W', 'ST', 'ST'],
  '3-3-3': ['GK', 'FB', 'CB', 'FB', 'CM', 'DM', 'CM', 'W', 'ST', 'W'],
  '4-2-3': ['GK', 'FB', 'CB', 'CB', 'FB', 'CM', 'CM', 'W', 'ST', 'W'],
  // 9v9
  '3-3-2': ['GK', 'FB', 'CB', 'FB', 'W', 'CM', 'W', 'ST', 'ST'],
  '3-2-3': ['GK', 'FB', 'CB', 'FB', 'CM', 'CM', 'W', 'ST', 'W'],
  '2-4-2': ['GK', 'CB', 'CB', 'W', 'DM', 'AM', 'W', 'ST', 'ST'],
  '4-3-1': ['GK', 'FB', 'CB', 'CB', 'FB', 'CM', 'DM', 'CM', 'ST'],
  // 8v8
  '3-3-1': ['GK', 'FB', 'CB', 'FB', 'W', 'CM', 'W', 'ST'],
  '2-3-2': ['GK', 'CB', 'CB', 'W', 'CM', 'W', 'ST', 'ST'],
  '3-2-2': ['GK', 'FB', 'CB', 'FB', 'CM', 'CM', 'ST', 'ST'],
  '2-4-1': ['GK', 'CB', 'CB', 'W', 'DM', 'AM', 'W', 'ST'],
  '3-1-3': ['GK', 'FB', 'CB', 'FB', 'DM', 'W', 'ST', 'W'],
  // 7v7
  '2-3-1': ['GK', 'CB', 'CB', 'W', 'CM', 'W', 'ST'],
  '3-2-1': ['GK', 'FB', 'CB', 'FB', 'CM', 'CM', 'ST'],
  '2-2-2': ['GK', 'CB', 'CB', 'CM', 'CM', 'ST', 'ST'],
  // 6v6
  '2-2-1': ['GK', 'CB', 'CB', 'CM', 'CM', 'ST'],
  '2-1-2': ['GK', 'CB', 'CB', 'CM', 'ST', 'ST'],
  '3-1-1': ['GK', 'FB', 'CB', 'FB', 'CM', 'ST'],
  // 5v5
  '2-2': ['GK', 'CB', 'CB', 'ST', 'ST'],
  '1-2-1': ['GK', 'CB', 'W', 'W', 'ST'],
  // 4v4
  '2-1': ['GK', 'CB', 'CB', 'ST'],
  '1-2': ['GK', 'CB', 'W', 'ST'],
  // 3v3
  '1-1': ['GK', 'CB', 'ST'],
  '0-2': ['GK', 'ST', 'ST'],
  // short-handed survivors
  '1': ['GK', 'ST'],
};
// slot positions: x = across (0 left .. 1 right), y = depth (0 own goal .. 1 opponent goal)
export const FORMATIONS = {
  '4-4-2': [[.5, .04], [.14, .26], [.38, .2], [.62, .2], [.86, .26], [.12, .5], [.38, .46], [.62, .46], [.88, .5], [.38, .8], [.62, .8]],
  '4-3-3': [[.5, .04], [.14, .26], [.38, .2], [.62, .2], [.86, .26], [.3, .5], [.5, .4], [.7, .5], [.14, .76], [.5, .84], [.86, .76]],
  '4-2-3-1': [[.5, .04], [.14, .26], [.38, .2], [.62, .2], [.86, .26], [.36, .4], [.64, .4], [.14, .64], [.5, .62], [.86, .64], [.5, .85]],
  '3-5-2': [[.5, .04], [.26, .2], [.5, .18], [.74, .2], [.08, .52], [.32, .5], [.5, .4], [.68, .5], [.92, .52], [.38, .8], [.62, .8]],
  '5-3-2': [[.5, .04], [.08, .3], [.28, .2], [.5, .18], [.72, .2], [.92, .3], [.3, .48], [.5, .42], [.7, .48], [.38, .8], [.62, .8]],
  '4-1-4-1': [[.5, .04], [.14, .26], [.38, .2], [.62, .2], [.86, .26], [.5, .37], [.12, .58], [.38, .54], [.62, .54], [.88, .58], [.5, .84]],
  '4-3-2': [[.5, .04], [.14, .26], [.38, .2], [.62, .2], [.86, .26], [.28, .5], [.5, .42], [.72, .5], [.36, .8], [.64, .8]],
  '3-4-2': [[.5, .04], [.24, .22], [.5, .19], [.76, .22], [.1, .52], [.38, .47], [.62, .47], [.9, .52], [.36, .8], [.64, .8]],
  '3-3-3': [[.5, .04], [.18, .25], [.5, .2], [.82, .25], [.3, .48], [.5, .4], [.7, .48], [.15, .76], [.5, .84], [.85, .76]],
  '4-2-3': [[.5, .04], [.14, .26], [.38, .2], [.62, .2], [.86, .26], [.36, .46], [.64, .46], [.15, .76], [.5, .84], [.85, .76]],
  '3-3-2': [[.5, .04], [.18, .24], [.5, .2], [.82, .24], [.13, .52], [.5, .46], [.87, .52], [.36, .8], [.64, .8]],
  '3-2-3': [[.5, .04], [.18, .24], [.5, .2], [.82, .24], [.34, .46], [.66, .46], [.15, .76], [.5, .84], [.85, .76]],
  '2-4-2': [[.5, .04], [.32, .22], [.68, .22], [.1, .52], [.5, .4], [.5, .6], [.9, .52], [.36, .82], [.64, .82]],
  '4-3-1': [[.5, .04], [.14, .26], [.38, .2], [.62, .2], [.86, .26], [.28, .5], [.5, .42], [.72, .5], [.5, .8]],
  '3-3-1': [[.5, .04], [.18, .24], [.5, .2], [.82, .24], [.14, .55], [.5, .48], [.86, .55], [.5, .82]],
  '2-3-2': [[.5, .04], [.32, .22], [.68, .22], [.12, .52], [.5, .46], [.88, .52], [.34, .8], [.66, .8]],
  '3-2-2': [[.5, .04], [.16, .26], [.5, .2], [.84, .26], [.34, .48], [.66, .48], [.34, .8], [.66, .8]],
  '2-4-1': [[.5, .04], [.32, .22], [.68, .22], [.12, .55], [.5, .4], [.5, .62], [.88, .55], [.5, .84]],
  '3-1-3': [[.5, .04], [.18, .24], [.5, .2], [.82, .24], [.5, .42], [.15, .74], [.5, .84], [.85, .74]],
  '2-3-1': [[.5, .04], [.3, .22], [.7, .22], [.14, .52], [.5, .46], [.86, .52], [.5, .8]],
  '3-2-1': [[.5, .04], [.18, .25], [.5, .2], [.82, .25], [.34, .5], [.66, .5], [.5, .8]],
  '2-2-2': [[.5, .04], [.3, .22], [.7, .22], [.32, .5], [.68, .5], [.34, .8], [.66, .8]],
  '2-2-1': [[.5, .04], [.3, .22], [.7, .22], [.3, .52], [.7, .52], [.5, .8]],
  '2-1-2': [[.5, .04], [.3, .22], [.7, .22], [.5, .46], [.3, .78], [.7, .78]],
  '3-1-1': [[.5, .04], [.18, .25], [.5, .2], [.82, .25], [.5, .5], [.5, .8]],
  '2-2': [[.5, .04], [.3, .25], [.7, .25], [.3, .72], [.7, .72]],
  '1-2-1': [[.5, .04], [.5, .22], [.18, .5], [.82, .5], [.5, .78]],
  '2-1': [[.5, .04], [.3, .26], [.7, .26], [.5, .72]],
  '1-2': [[.5, .04], [.5, .25], [.25, .62], [.75, .62]],
  '1-1': [[.5, .04], [.5, .3], [.5, .7]],
  '0-2': [[.5, .04], [.3, .6], [.7, .6]],
  '1': [[.5, .04], [.5, .55]],
};
export const formationsFor = n => Object.keys(FORMATIONS).filter(f => FORMATIONS[f].length === n);
// 8v8 league saves move up to the matching 11-a-side shape
export const LEGACY_FORMATION = { '2-3-2': '4-4-2', '3-1-3': '4-3-3', '2-4-1': '4-2-3-1', '3-2-2': '3-5-2', '3-3-1': '4-3-3' };
export const formationRoles = f => FORMATION_ROLES[f];

const ROLE_PROFILE = {
  GK: {},
  CB: { speed: -6, offense: -18, defense: 12, pass: -4, shoot: -20, dribble: -12 },
  FB: { speed: 8, offense: -6, defense: 6, pass: 0, shoot: -14, dribble: -2 },
  DM: { speed: -4, offense: -8, defense: 8, pass: 6, shoot: -10, dribble: -4 },
  CM: { speed: -2, offense: 0, defense: 0, pass: 8, shoot: -4, dribble: 2 },
  AM: { speed: 0, offense: 8, defense: -14, pass: 8, shoot: 2, dribble: 8 },
  W: { speed: 12, offense: 4, defense: -14, pass: 0, shoot: 0, dribble: 10 },
  ST: { speed: 2, offense: 12, defense: -20, pass: -6, shoot: 12, dribble: 2 },
};

function clamp(v, a = 20, b = 99) { return Math.max(a, Math.min(b, Math.round(v))); }

let PID = 1;
export function syncPID(world) {
  const ids = world.teams.flatMap(t => t.players.map(p => p.id))
    .concat((world.clubs || []).flatMap(t => t.players.map(p => p.id)), (world.pool || []).map(p => p.id), world.run ? world.run.squad.map(p => p.id) : []);
  PID = 1 + Math.max(0, ...ids);
}
export const CITY_NAMES = () => CITY;
export const ROLE_BOOST = r => ROLE_PROFILE[r] || {};
export function makePlayer(r, role, level, kit, num) {
  const stats = {};
  const star = r.chance(0.08) ? r.int(6, 14) : 0;
  if (role === 'GK') {
    for (const k of GK_STATS) stats[k] = clamp(r.norm(level + star, 7));
  } else {
    const prof = ROLE_PROFILE[role];
    for (const k of OUTFIELD_STATS) stats[k] = clamp(r.norm(level + prof[k] + star * (prof[k] >= 0 ? 1 : 0.3), 7));
  }
  const age = r.int(17, 34);
  const p = {
    id: PID++, name: `${r.pick(FIRST)} ${r.pick(LAST)}`, role, age, num, stats,
    potential: clamp(level + star + (age < 23 ? r.int(4, 16) : r.int(-2, 4)), 40, 99),
    form: 0, fitness: 100, goals: 0, assists: 0, apps: 0,
    look: {
      skin: r.int(0, SKIN.length - 1), hair: r.int(0, 55), hairCol: r.int(0, HAIR_COL.length - 1),
      longSleeve: r.chance(0.25), longSock: r.chance(0.75), boot: r.int(0, BOOTS.length - 1),
      headband: r.chance(0.12) ? r.int(0, KIT_COLOURS.length - 1) : -1, armband: false,
    },
  };
  // accessories: hairbands for some outfielders, caps for some keepers
  if (role === 'GK' && r.chance(0.3)) { p.look.headband = r.pick([3, 1, 12]); p.look.accessory = 'cap'; }
  else if (p.look.headband >= 0 && r.chance(0.4)) p.look.accessory = 'hairband';
  return p;
}

export const SQUAD_ROLES = ['GK', 'GK', 'CB', 'CB', 'CB', 'FB', 'FB', 'FB', 'DM', 'CM', 'CM', 'CM', 'AM', 'W', 'W', 'W', 'ST', 'ST'];
export function makeTeam(r, idx, level) {
  const c1 = r.int(0, KIT_COLOURS.length - 1);
  let c2 = r.int(0, KIT_COLOURS.length - 1); if (c2 === c1) c2 = (c1 + 2) % KIT_COLOURS.length;
  const name = `${CITY[idx % CITY.length]} ${r.pick(SUFFIX)}`;
  const kit = { jersey: c1, trim: c2, pattern: r.pick(PATTERNS), shorts: r.pick([c1, c2, 2, 3]), sock: r.pick([c1, c2, 2]) };
  const formation = r.pick(formationsFor(11));
  const roles = SQUAD_ROLES;   // 18-man 11v11 squad
  const used = new Set();
  const players = roles.map((ro) => {
    let n; do { n = r.int(1, 45); } while (used.has(n)); used.add(n);
    return makePlayer(r, ro, level, kit, n);
  });
  const t = { id: idx, name, short: name.split(' ')[0].slice(0, 3).toUpperCase(), kit, formation, mentality: 'balanced',
    players, lineup: [], crest: { shape: r.int(0, 4), c1, c2, initial: name[0] }, budget: r.int(20, 120) * 1e5 };
  autoLineup(t);
  const cap = t.players.find(p => p.id === t.lineup[2]); if (cap) cap.look.armband = true;
  return t;
}

export function autoLineup(t) {
  const roles = formationRoles(t.formation);
  const taken = new Set();
  t.lineup = roles.map(role => {
    let pool = t.players.filter(p => !taken.has(p.id) && !(p.injured > 0));
    if (!pool.some(p => (role === 'GK') === (p.role === 'GK'))) pool = t.players.filter(p => !taken.has(p.id));
    let best = null, bs = -Infinity;
    for (const p of pool) {
      const fit = (ROLE_GROUP[p.role] === ROLE_GROUP[role] ? 6 : -25) + (role === 'GK' ? (p.role === 'GK' ? 0 : -99) : (p.role === 'GK' ? -99 : 0));
      let s = rating({ ...p, role }) + fit + ((p.fitness ?? 100) - 100) * 0.2;
      if (!isFinite(s)) s = -500 + overall(p) * 0.1;              // out of position with no stats for it: last resort
      if (s > bs) { bs = s; best = p; }
    }
    if (!best) return null;
    taken.add(best.id);
    return best.id;
  }).filter(id => id != null);
}

export function teamStrength(t) {
  const ps = (t.lineup || []).map(id => t.players.find(p => p.id === id)).filter(Boolean);
  if (!ps.length) return t.players.length ? Math.round(t.players.reduce((a, p) => a + overall(p), 0) / t.players.length) : 0;
  // a man out of position (an outfielder in goal has no keeper stats) counts at well under his rating
  return Math.round(ps.reduce((a, p, i) => { const r = rating({ ...p, role: formationRoles(t.formation)[i] || p.role }); return a + (isFinite(r) ? r : overall(p) * 0.4); }, 0) / ps.length);
}

export function newWorld(seed) {
  const r = RNG(seed);
  PID = 1;
  const teams = [];
  for (let i = 0; i < 16; i++) teams.push(makeTeam(r, i, r.int(70, 82)));
  for (const t of teams) for (const p of t.players) liftToB(p, r);
  const fixtures = roundRobin(teams.map(t => t.id), r);
  return { seed, season: 1, week: 0, teams, fixtures, results: [], myTeam: null, news: [] };
}

function roundRobin(ids, r) {
  const n = ids.length, half = n / 2, arr = ids.slice();
  const rounds = [];
  for (let k = 0; k < n - 1; k++) {
    const round = [];
    for (let i = 0; i < half; i++) {
      const a = arr[i], b = arr[n - 1 - i];
      round.push(k % 2 ? [a, b] : [b, a]);
    }
    rounds.push(round);
    arr.splice(1, 0, arr.pop());
  }
  const second = rounds.map(rd => rd.map(([a, b]) => [b, a]));
  return rounds.concat(second);
}

export function table(world) {
  const rows = Object.fromEntries(world.teams.map(t => [t.id, { id: t.id, P: 0, W: 0, D: 0, L: 0, GF: 0, GA: 0, Pts: 0 }]));
  for (const m of world.results) {
    const a = rows[m.home], b = rows[m.away];
    a.P++; b.P++; a.GF += m.hg; a.GA += m.ag; b.GF += m.ag; b.GA += m.hg;
    if (m.hg > m.ag) { a.W++; b.L++; a.Pts += 3; } else if (m.hg < m.ag) { b.W++; a.L++; b.Pts += 3; } else { a.D++; b.D++; a.Pts++; b.Pts++; }
  }
  return Object.values(rows).sort((x, y) => y.Pts - x.Pts || (y.GF - y.GA) - (x.GF - x.GA) || y.GF - x.GF);
}

// every match is 7v7: a team's match-day seven (its own 7-a-side shape, best fits picked), the club squad untouched
export const SEVEN = ['2-3-1', '3-2-1', '2-2-2'];
export function as7(t) {
  if (t.lineup && t.lineup.length === 7 && SEVEN.includes(t.formation)) return t;
  if ((t.players || []).length < 7 || (t.lineup && t.lineup.length < 7)) return t;      // the Academy's small-sided rungs keep their own size
  const c = { ...t, formation: SEVEN.includes(t.seven) ? t.seven : '2-3-1' };
  autoLineup(c);
  return c;
}
