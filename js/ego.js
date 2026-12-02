// Ego moments (awakenings) and SSS skills.
// Ego: once per match, an elite player (A or better in his build's key stat) takes over a big moment in his own style.
// SSS: ultra-rare, rule-breaking skills a few S-rank players awaken. Once per half each. At most one per team.
import { ROLE_GROUP } from './data.js';

// every build has its own awakening
const BUILD_EGO = {
  fw_dribbler: 'gauntlet', fw_sniper: 'long', fw_poacher: 'predator', fw_speedster: 'burst',
  mf_playmaker: 'tiki', mf_visionary: 'metavision', mf_box: 'engine', mf_destroyer: 'hunter',
  df_iron: 'domain', df_ballplayer: 'switch', df_wingback: 'overlap',
  gk_iron: 'wall', gk_endure: 'endure', gk_sweeper: 'sweep', gk_commander: 'command',
};
export const EGO = {
  gauntlet: { name: 'Ego: Gauntlet', stat: 'dribble', text: 'EGO!', sub: 'goes through all of them', type: 'tech' },
  long: { name: 'Ego: Long-Range Strike', stat: 'shoot', text: 'EGO!', sub: 'shoots from distance', type: 'power' },
  burst: { name: 'Ego: Burst', stat: 'speed', text: 'EGO!', sub: 'is gone in an instant', type: 'speed' },
  switch: { name: 'Ego: Pinpoint Switch', stat: 'pass', text: 'EGO!', sub: 'sees the whole pitch', type: 'read' },
  metavision: { name: 'Ego: Metavision', stat: 'pass', text: 'METAVISION', sub: 'moves the whole team', type: 'read' },
  domain: { name: 'Ego: Domain', stat: 'defense', text: 'EGO!', sub: 'nothing gets past', type: 'power' },
  wall: { name: 'Ego: The Wall', stat: 'save', text: 'EGO!', sub: 'will not be beaten', type: 'read' },
  predator: { name: 'Ego: Predator', stat: 'shoot', text: 'EGO!', sub: 'smells the goal', type: 'speed' },
  tiki: { name: 'Ego: One-Two Storm', stat: 'dribble', text: 'EGO!', sub: 'plays it and goes', type: 'tech' },
  engine: { name: 'Ego: Engine Surge', stat: 'speed', text: 'EGO!', sub: 'will not stop running', type: 'power' },
  hunter: { name: 'Ego: Hunter', stat: 'defense', text: 'EGO!', sub: 'hunts the ball down', type: 'power' },
  overlap: { name: 'Ego: Overlap Storm', stat: 'speed', text: 'EGO!', sub: 'flies down the wing', type: 'speed' },
  endure: { name: 'Ego: Unbreakable', stat: 'reaction', text: 'EGO!', sub: 'holds everything', type: 'read' },
  sweep: { name: 'Ego: Sweeper Charge', stat: 'position', text: 'EGO!', sub: 'owns the whole box', type: 'speed' },
  command: { name: 'Ego: Commander', stat: 'coaching', text: 'EGO!', sub: 'takes command of the defence', type: 'read' },
};
// the stat that unlocks a player's Ego (shown on the hero panel)
export function egoStatFor(p) { if (p.role === 'GK') { const k = p.build && BUILD_EGO[p.build]; return k ? EGO[k].stat : 'save'; } const k = p.build && BUILD_EGO[p.build]; return k ? EGO[k].stat : 'shoot'; }
// what kind of Ego a player has (null if not elite enough): his build first, then his best stat
export function egoKind(p) {
  const s = p.stats || {};
  if (p.role === 'GK') { const k = (p.build && BUILD_EGO[p.build]) || 'wall'; return (s[EGO[k].stat] || 0) >= 85 || Math.max(s.save || 0, s.reaction || 0) >= 88 ? k : null; }
  const byBuild = p.build && BUILD_EGO[p.build];
  if (byBuild && (s[EGO[byBuild].stat] || 0) >= (byBuild === 'domain' ? 88 : 85)) return byBuild;
  // no build: only a truly elite stat (defensive Egos need even more, so they don't smother every match)
  const best = [['dribble', 'gauntlet'], ['shoot', 'long'], ['speed', 'burst'], ['pass', 'switch'], ['defense', 'domain']].sort((a, b) => (s[b[0]] || 0) - (s[a[0]] || 0))[0];
  return (s[best[0]] || 0) >= (best[1] === 'domain' ? 94 : 90) ? best[1] : null;
}

export const SSS = {
  field_shot: { name: 'SSS: Horizon Shot', short: 'HORIZON SHOT', stat: 'shoot', desc: 'Shoots from anywhere in the opponents\' half, even the halfway line, and it flies like a missile.', type: 'power' },
  flash_step: { name: 'SSS: Flash Step', short: 'FLASH STEP', stat: 'speed', desc: 'Moves so fast he seems to vanish and reappear at the other end, waiting for the ball.', type: 'speed' },
  zero_pass: { name: 'SSS: Zero-Error Pass', short: 'ZERO-ERROR PASS', stat: 'pass', desc: 'A pass from anywhere to anyone, perfectly weighted, that no one can cut out.', type: 'read' },
  metavision: { name: 'SSS: Absolute Metavision', short: 'ABSOLUTE METAVISION', stat: 'pass', desc: 'Sees every future of the play: the whole team runs where he wants, then he finishes or plays the killer ball.', type: 'read' },
  phantom: { name: 'SSS: Phantom Gauntlet', short: 'PHANTOM GAUNTLET', stat: 'dribble', desc: 'Nobody can touch him: he walks through the whole team and scores.', type: 'tech' },
  domain: { name: 'SSS: Absolute Domain', short: 'ABSOLUTE DOMAIN', stat: 'defense', desc: 'Whatever enters his zone is his. The next attack dies at his feet.', type: 'power' },
  absolute: { name: 'SSS: Absolute Wall', short: 'ABSOLUTE WALL', stat: 'save', desc: 'The goal disappears behind him. One shot each half that cannot go in (except another SSS).', type: 'read' },
};
// which SSS a player would awaken, from his build and best stats
export function sssFor(p) {
  if (p.role === 'GK') return 'absolute';
  const k = egoKind(p) || 'long';
  const s = p.stats;
  if (k === 'gauntlet') return 'phantom';
  if (k === 'long') return 'field_shot';
  if (k === 'burst') return 'flash_step';
  if (k === 'metavision') return 'metavision';
  if (k === 'switch') return 'zero_pass';
  if (k === 'domain' || k === 'hunter') return 'domain';
  if (k === 'predator') return 'field_shot';
  if (k === 'tiki') return 'phantom';
  if (k === 'engine') return 'field_shot';
  if (k === 'overlap') return 'flash_step';
  return s.shoot >= s.pass ? 'field_shot' : 'zero_pass';
}
export const hasSSS = p => !!(p && p.sss && SSS[p.sss]);
export const SSS_CHANCE = 0.03;         // per qualifying milestone, once a player's overall is S (90+)
export const isOutfieldGroup = r => ROLE_GROUP[r] !== 'GK';
