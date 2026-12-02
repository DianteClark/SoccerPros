// Builds (archetypes), point costs, passive traits and ability slots.
// A build is picked when you create your player: it shapes the starting spread, decides which stats are "core"
// (cheap to push to the top), what grows on its own, and which passive traits unlock as you level up.
import { OUTFIELD_STATS, GK_STATS, ROLE_GROUP } from './data.js';
import { ABILITIES, ABILITY_BY_ID, TIERS } from './abilities.js';

export const BUILDS = {
  // ---------------------------------------------------------------- goalkeepers
  gk_iron: { group: 'GK', name: 'Iron Wall', core: ['save', 'block'], support: 'position', traits: ['brick_wall', 'big_hands', 'last_stand'],
    desc: 'Pure shot-stopper. Huge reach, smothers one-on-ones. If it is on target, it is his.' },
  gk_endure: { group: 'GK', name: 'Endurance Wall', core: ['reaction', 'catch'], support: 'save', traits: ['unshakeable', 'big_hands', 'second_wind'],
    desc: 'Faces shot after shot and never cracks: holds everything, no rebounds, never rattled by skill.' },
  gk_sweeper: { group: 'GK', name: 'Sweeper Keeper', core: ['position', 'reaction'], support: 'coaching', traits: ['off_the_line', 'quick_release', 'last_stand'],
    desc: 'Lives on the edge of the box: rushes out to kill through balls and starts attacks fast.' },
  gk_commander: { group: 'GK', name: 'Commander', core: ['coaching', 'position'], support: 'catch', traits: ['organiser', 'quick_release', 'unshakeable'],
    desc: 'The voice at the back. Organises the defence (defenders play better) and distributes like a midfielder.' },
  // ---------------------------------------------------------------- defenders
  df_iron: { group: 'DF', name: 'Iron Wall', core: ['defense', 'speed'], support: 'pass', traits: ['iron_body', 'shadow', 'last_stand'],
    desc: 'Tackles everything and chases everything down. Nobody dribbles past him twice.' },
  df_ballplayer: { group: 'DF', name: 'Ball-Player', core: ['defense', 'pass'], support: 'dribble', traits: ['metronome', 'reader', 'iron_body'],
    desc: 'Wins it, then starts the attack with a pass through the lines.' },
  df_wingback: { group: 'DF', name: 'Overlapper', core: ['speed', 'pass'], support: 'defense', traits: ['engine', 'jet', 'whipped_cross'],
    desc: 'Up and down the flank all game: overlapping runs, crosses, then back to defend.' },
  // ---------------------------------------------------------------- midfielders
  mf_playmaker: { group: 'MF', name: 'Playmaker', core: ['pass', 'dribble'], support: 'offense', traits: ['metronome', 'silk', 'reader'],
    desc: 'The heartbeat. Keeps the ball, beats the press, picks the pass.' },
  mf_visionary: { group: 'MF', name: 'Visionary', core: ['pass', 'offense'], support: 'shoot', traits: ['reader', 'metronome', 'ghost_run'],
    desc: 'Sees the whole pitch: through balls nobody else sees, and arrives late in the box himself.' },
  mf_box: { group: 'MF', name: 'Box-to-Box', core: ['speed', 'shoot'], support: 'defense', traits: ['engine', 'long_shot', 'iron_body'],
    desc: 'Everywhere at once. Never tires, wins it back, and shoots from range.' },
  mf_destroyer: { group: 'MF', name: 'Destroyer', core: ['defense', 'pass'], support: 'speed', traits: ['shadow', 'iron_body', 'engine'],
    desc: 'Screens the defence and breaks up every attack before it starts.' },
  // ---------------------------------------------------------------- forwards
  fw_poacher: { group: 'FW', name: 'Poacher', core: ['shoot', 'offense'], support: 'speed', traits: ['composure', 'ghost_run', 'fox'],
    desc: 'Lives in the box. One touch, one goal. Always in the right place.' },
  fw_dribbler: { group: 'FW', name: 'Dribbler', core: ['dribble', 'speed'], support: 'shoot', traits: ['silk', 'jet', 'composure'],
    desc: 'Takes on anyone, anywhere. Skill moves, nutmegs, defenders left on the floor.' },
  fw_sniper: { group: 'FW', name: 'Long-Range Sniper', core: ['shoot', 'pass'], support: 'offense', traits: ['long_shot', 'composure', 'whipped_cross'],
    desc: 'Shoots from anywhere. Keepers are beaten before they move.' },
  fw_speedster: { group: 'FW', name: 'Speedster', core: ['speed', 'offense'], support: 'dribble', traits: ['jet', 'ghost_run', 'engine'],
    desc: 'Runs in behind all game. Gone before the defence turns.' },
};
export const buildsFor = role => Object.entries(BUILDS).filter(([, b]) => b.group === (role === 'GK' ? 'GK' : ROLE_GROUP[role])).map(([id, b]) => ({ id, ...b }));
export const buildOf = p => (p.build && BUILDS[p.build]) || null;
// players without a chosen build lean on their position
const DEFAULT_BUILD = { GK: 'gk_iron', CB: 'df_iron', FB: 'df_wingback', DM: 'mf_destroyer', CM: 'mf_playmaker', AM: 'mf_visionary', W: 'fw_dribbler', ST: 'fw_poacher' };
export const defaultBuild = role => DEFAULT_BUILD[role] || 'mf_playmaker';
export const isCore = (p, k) => { const b = buildOf(p); return !!b && b.core.includes(k); };

// ---------------------------------------------------------------- point costs (no hard caps below 100)
// core stats cost 1 up to 95 and 2 above; everything else costs 1 up to 85, 2 up to 95, 3 above.
// so a specialist hits the 90s fast, and a perfect 100 overall takes a full career.
export function pointCost(p, k) {
  const v = p.stats[k];
  if (v >= 100) return Infinity;
  if (isCore(p, k)) return v >= 95 ? 2 : 1;
  return v >= 95 ? 3 : v >= 85 ? 2 : 1;
}
// stats grow from use up to here; beyond it only points (and awakenings) take you higher
export const USE_CAP = 90;

// ---------------------------------------------------------------- passive traits
// always on; small in-match stat edges plus a few special behaviours the engine reads (flag)
export const TRAITS = {
  brick_wall: { name: 'Brick Wall', lv: 1, boost: { save: 4 }, desc: 'Fills the goal: +4 Save in matches.' },
  big_hands: { name: 'Big Hands', lv: 8, boost: { catch: 6 }, desc: 'Holds what others parry: +6 Catch.' },
  last_stand: { name: 'Last Stand', lv: 16, flag: 'last_stand', desc: 'In the last 15 minutes: +6 to every defending stat.' },
  unshakeable: { name: 'Unshakeable', lv: 1, flag: 'unshakeable', boost: { reaction: 3 }, desc: 'Never rattled: skill moves and knock-downs stun him half as long. +3 Reaction.' },
  second_wind: { name: 'Second Wind', lv: 16, flag: 'second_wind', desc: 'Every save makes the next one easier (+2 Save per save, up to +8).' },
  off_the_line: { name: 'Off the Line', lv: 1, boost: { position: 5 }, desc: 'Reads through balls early: +5 Position.' },
  quick_release: { name: 'Quick Release', lv: 8, boost: { coaching: 6 }, desc: 'Starts counters with fast throws and kicks: +6 Coaching.' },
  organiser: { name: 'Organiser', lv: 1, flag: 'organiser', desc: 'Every defender in front of him gets +3 Defense.' },
  iron_body: { name: 'Iron Body', lv: 1, flag: 'unshakeable', boost: { defense: 3 }, desc: 'Hard to knock over: stuns last half as long. +3 Defense.' },
  shadow: { name: 'Shadow', lv: 8, boost: { defense: 5 }, desc: 'Sticks to his man like glue: +5 Defense.' },
  reader: { name: 'Reader', lv: 8, boost: { pass: 3, defense: 2 }, desc: 'Reads the game a second early: +3 Pass, +2 Defense.' },
  metronome: { name: 'Metronome', lv: 1, boost: { pass: 5 }, desc: 'Never gives it away: +5 Pass.' },
  engine: { name: 'Engine', lv: 1, flag: 'engine', desc: 'Tireless: stamina drains 30% slower.' },
  jet: { name: 'Jet Heels', lv: 8, boost: { speed: 5 }, desc: 'Explosive first step: +5 Speed.' },
  whipped_cross: { name: 'Whipped Cross', lv: 16, boost: { pass: 4, offense: 2 }, desc: 'Crosses with pace and bend: +4 Pass, +2 Offense.' },
  silk: { name: 'Silk Touch', lv: 1, boost: { dribble: 5 }, desc: 'The ball is glued to his boot: +5 Dribble.' },
  ghost_run: { name: 'Ghost Run', lv: 8, boost: { offense: 6 }, desc: 'Arrives in the box unmarked: +6 Offense.' },
  long_shot: { name: 'Long Shot', lv: 1, flag: 'long_shot', boost: { shoot: 2 }, desc: 'Shoots (and scores) from 6 m further out. +2 Shoot.' },
  composure: { name: 'Composure', lv: 8, boost: { shoot: 5 }, desc: 'Ice in the veins in front of goal: +5 Shoot.' },
  fox: { name: 'Fox in the Box', lv: 16, flag: 'fox', boost: { offense: 3 }, desc: 'First to every rebound and loose ball in the box. +3 Offense.' },
};

// ---------------------------------------------------------------- ability slots
// 2 passive slots + 1 active; a 3rd passive slot opens at overall S (90+).
// actives: A/S abilities the stats unlock. passives: unlocked traits of the build, or any B ability unlocked.
export function slotCount(p, overall) { return { passive: overall >= 90 ? 3 : 2, active: 1 }; }
export function unlockedTraits(p) {
  const b = buildOf(p); if (!b) return [];
  return b.traits.filter(id => (p.level || 1) >= TRAITS[id].lv);
}
export function lockedTraits(p) { const b = buildOf(p); return b ? b.traits.filter(id => (p.level || 1) < TRAITS[id].lv) : []; }
const catOk = (p, a) => (p.role === 'GK') === (a.cat === 'keeper');
export function activeOptions(p) { return ABILITIES.filter(a => a.tier !== 'B' && catOk(p, a) && (p.stats[a.stat] ?? 0) >= TIERS[a.tier].min); }
export function passiveOptions(p) {
  return unlockedTraits(p).map(id => 't:' + id)
    .concat(ABILITIES.filter(a => a.tier === 'B' && catOk(p, a) && (p.stats[a.stat] ?? 0) >= TIERS.B.min).map(a => a.id));
}
// keep a loadout valid (drop anything no longer unlocked, fill empty slots with the best available)
export function fixLoadout(p, overall) {
  if (!p.build) return;
  const lo = p.loadout = p.loadout || { active: null, passive: [] };
  const n = slotCount(p, overall).passive, pOpts = passiveOptions(p), aOpts = activeOptions(p);
  lo.passive = lo.passive.filter(x => pOpts.includes(x)).filter((x, i, a) => a.indexOf(x) === i).slice(0, n);
  for (const x of pOpts) { if (lo.passive.length >= n) break; if (!lo.passive.includes(x)) lo.passive.push(x); }
  if (!aOpts.some(a => a.id === lo.active)) {
    const best = aOpts.sort((a, b) => TIERS[b.tier].val - TIERS[a.tier].val || (p.stats[b.stat] ?? 0) - (p.stats[a.stat] ?? 0))[0];
    lo.active = best ? best.id : null;
  }
}
// equipped abilities (ability objects) and traits (ids) for a player with a loadout
export function equippedAbilities(p) {
  const lo = p.loadout; if (!lo) return null;
  return [lo.active, ...lo.passive].filter(x => x && !x.startsWith('t:')).map(id => ABILITY_BY_ID[id]).filter(Boolean);
}
export function equippedTraits(p) {
  if (p.loadout) return p.loadout.passive.filter(x => x && x.startsWith('t:')).map(x => x.slice(2)).filter(id => TRAITS[id]);
  return [];
}
export const slotLabel = x => x ? (x.startsWith('t:') ? TRAITS[x.slice(2)]?.name : ABILITY_BY_ID[x]?.name) || x : '—';
export const slotDesc = x => x ? (x.startsWith('t:') ? TRAITS[x.slice(2)]?.desc : ABILITY_BY_ID[x]?.desc) || '' : '';

// starting spread for a new hero of this build: core stats high, support up a little, the rest lower, overall 55
export function shapeHero(p) {
  const b = buildOf(p); if (!b) return;
  const keys = p.role === 'GK' ? GK_STATS : OUTFIELD_STATS;
  for (const k of keys) p.stats[k] = b.core.includes(k) ? 66 : k === b.support ? 58 : 49;
  const sh = 55 - keys.reduce((a, k) => a + p.stats[k], 0) / keys.length;
  for (const k of keys) p.stats[k] = Math.round(p.stats[k] + sh);
}
