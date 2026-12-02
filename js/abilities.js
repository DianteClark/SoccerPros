// Abilities: tiered (B / A / S) special skills that activate in live matches, spend Spirit,
// and clash with each other. Types form a counter wheel:  Speed > Read > Technique > Power > Speed.
//   B  (stat 70-79): subtle edge, small glow + popup, no cut-in
//   A  (stat 80-89): flashy, anime cut-in
//   S  (stat 90+)  : signature, aura + big cut-in

export const TYPES = {
  speed: { name: 'Speed', icon: '⚡', col: [80, 220, 255], beats: 'read' },
  read: { name: 'Read', icon: '🧠', col: [70, 220, 120], beats: 'tech' },
  tech: { name: 'Technique', icon: '🎩', col: [210, 110, 255], beats: 'power' },
  power: { name: 'Power', icon: '💪', col: [255, 120, 50], beats: 'speed' },
};
export const TIERS = { B: { val: 1, min: 70, cost: 22, col: [57, 208, 110] }, A: { val: 2, min: 80, cost: 40, col: [242, 194, 48] }, S: { val: 3, min: 90, cost: 62, col: [255, 79, 216] } };

// cat: pass | shot | dribble | defend | keeper.  move: atlas used for the cut-in (A/S) / clash card art.
// fx: what the ability does when it fires (read by the engine)
export const ABILITIES = [
  // ---------------------------------------------------------------- passing
  { id: 'vision', name: 'Vision', cat: 'pass', tier: 'B', type: 'read', stat: 'pass', fx: { acc: 0.55, through: 1 }, desc: 'Sees the run before it happens: sharper through balls.' },
  { id: 'driven', name: 'Driven Ball', cat: 'pass', tier: 'B', type: 'power', stat: 'pass', fx: { pace: 1.18, acc: 0.8 }, desc: 'Fizzes passes along the floor, too fast to cut out easily.' },
  { id: 'tiki', name: 'Tiki-Taka', cat: 'pass', tier: 'B', type: 'tech', stat: 'pass', fx: { acc: 0.65, risk: 0.6 }, desc: 'Plays through tight lanes others would never try.' },
  { id: 'switch', name: 'Quick Switch', cat: 'pass', tier: 'B', type: 'speed', stat: 'pass', fx: { pace: 1.1, acc: 0.8 }, desc: 'Moves the ball before the press arrives.' },
  { id: 'laser_through', name: 'Laser Through Ball', cat: 'pass', tier: 'A', type: 'speed', stat: 'pass', move: 'through_ball', fx: { acc: 0.4, pace: 1.25, through: 1.4 }, desc: 'A pass that splits any line in a blink.' },
  { id: 'curler', name: 'Outside Curler', cat: 'pass', tier: 'A', type: 'tech', stat: 'pass', move: 'outside_foot_pass', fx: { acc: 0.45, curve: 1.6, risk: 0.5 }, desc: 'Bends the ball around defenders with the outside of the boot.' },
  { id: 'long_diag', name: 'Long Diagonal', cat: 'pass', tier: 'A', type: 'power', stat: 'pass', move: 'switch_of_play', fx: { acc: 0.5, pace: 1.15 }, desc: 'Pings 50-yard switches onto a team-mate\'s chest.' },
  { id: 'no_look', name: 'No-Look Heel', cat: 'pass', tier: 'A', type: 'read', stat: 'pass', move: 'starlight_through', fx: { acc: 0.5, risk: 0.4 }, desc: 'Looks one way, passes the other.' },
  { id: 'skyline', name: 'Skyline Switch', cat: 'pass', tier: 'S', type: 'power', stat: 'pass', move: 'skyline_switch', fx: { acc: 0.3, pace: 1.35, untouchable: 1 }, desc: 'Signature. A switch so high and true it lands like a meteor on a team-mate\'s boot.' },
  { id: 'kingmaker', name: 'Kingmaker', cat: 'pass', tier: 'S', type: 'read', stat: 'pass', move: 'laser_through_pass', fx: { acc: 0.25, pace: 1.3, through: 1.6, untouchable: 1 }, desc: 'Signature. A pass nobody can read: it cannot be intercepted.' },
  // ---------------------------------------------------------------- shooting
  { id: 'placed', name: 'Placed Finish', cat: 'shot', tier: 'B', type: 'tech', stat: 'shoot', fx: { acc: 0.6, keeper: 0.94 }, desc: 'Passes it into the corner instead of smashing it.' },
  { id: 'power_strike', name: 'Power Strike', cat: 'shot', tier: 'B', type: 'power', stat: 'shoot', fx: { pace: 1.15, keeper: 0.93 }, desc: 'Hits through the ball: hard to hold.' },
  { id: 'poacher', name: 'Poacher', cat: 'shot', tier: 'B', type: 'read', stat: 'offense', fx: { acc: 0.7, keeper: 0.91 }, desc: 'Always in the right place in the box.' },
  { id: 'snap_shot', name: 'Snap Shot', cat: 'shot', tier: 'B', type: 'speed', stat: 'shoot', fx: { pace: 1.08, keeper: 0.91 }, desc: 'Gets the shot away before the keeper is set.' },
  { id: 'finesse', name: 'Finesse Curl', cat: 'shot', tier: 'A', type: 'tech', stat: 'shoot', move: 'twin_comet', fx: { acc: 0.45, curve: 1.6, keeper: 0.82 }, desc: 'Curls it around the keeper into the far corner.' },
  { id: 'knuckle', name: 'Knuckleball', cat: 'shot', tier: 'A', type: 'power', stat: 'shoot', move: 'knuckle_drive', fx: { pace: 1.25, keeper: 0.77 }, desc: 'A dipping, wobbling missile.' },
  { id: 'volley', name: 'Volley Master', cat: 'shot', tier: 'A', type: 'speed', stat: 'shoot', move: 'scissor_volley', fx: { pace: 1.18, acc: 0.6, keeper: 0.80 }, desc: 'Meets it first time, no matter the height.' },
  { id: 'chip', name: 'Ice Chip', cat: 'shot', tier: 'A', type: 'read', stat: 'shoot', move: 'chip_shot', fx: { acc: 0.5, keeper: 0.76 }, desc: 'Sees the keeper off his line and dinks it over.' },
  { id: 'thunder', name: 'Thunder Strike', cat: 'shot', tier: 'S', type: 'power', stat: 'shoot', move: 'phoenix_drive', fx: { pace: 1.4, acc: 0.5, keeper: 0.61 }, desc: 'Signature. A shot that leaves a scorch mark on the pitch.' },
  { id: 'meteor', name: 'Meteor Volley', cat: 'shot', tier: 'S', type: 'speed', stat: 'shoot', move: 'cyclone_rise', fx: { pace: 1.35, acc: 0.45, keeper: 0.63 }, desc: 'Signature. Falls from the sky like a meteor.' },
  { id: 'phantom_curl', name: 'Phantom Curl', cat: 'shot', tier: 'S', type: 'tech', stat: 'shoot', move: 'curl_bullet', fx: { acc: 0.3, curve: 2.2, keeper: 0.62 }, desc: 'Signature. Bends so late the keeper never moves.' },
  // ---------------------------------------------------------------- dribbling
  { id: 'close_control', name: 'Close Control', cat: 'dribble', tier: 'B', type: 'tech', stat: 'dribble', fx: { evade: 0.25 }, desc: 'Ball glued to the boot.' },
  { id: 'burst', name: 'Burst', cat: 'dribble', tier: 'B', type: 'speed', stat: 'speed', fx: { evade: 0.2, sprint: 1.12 }, desc: 'Explodes past a defender over five yards.' },
  { id: 'shield', name: 'Shield', cat: 'dribble', tier: 'B', type: 'power', stat: 'dribble', fx: { evade: 0.22 }, desc: 'Holds off challenges with strength.' },
  { id: 'feint', name: 'Feint', cat: 'dribble', tier: 'B', type: 'read', stat: 'dribble', fx: { evade: 0.2 }, desc: 'Sells the defender a dummy.' },
  { id: 'elastico', name: 'Elastico', cat: 'dribble', tier: 'A', type: 'tech', stat: 'dribble', move: 'mirage_step', fx: { evade: 1 }, desc: 'Out, then in, faster than the eye.' },
  { id: 'roulette', name: 'Roulette', cat: 'dribble', tier: 'A', type: 'power', stat: 'dribble', move: 'roulette', fx: { evade: 1 }, desc: 'Spins off the challenge, shielding all the way.' },
  { id: 'lightning_cut', name: 'Lightning Cut', cat: 'dribble', tier: 'A', type: 'speed', stat: 'speed', move: 'burst_cut', fx: { evade: 1, sprint: 1.2 }, desc: 'A cut so sharp the defender falls over.' },
  { id: 'nutmeg', name: 'Nutmeg', cat: 'dribble', tier: 'A', type: 'read', stat: 'dribble', move: 'nutmeg', fx: { evade: 1 }, desc: 'Reads the open legs and slips it through.' },
  { id: 'phantom_dribble', name: 'Phantom Dribble', cat: 'dribble', tier: 'S', type: 'tech', stat: 'dribble', move: 'around_the_world', fx: { evade: 1, sprint: 1.15 }, desc: 'Signature. Leaves afterimages; defenders tackle a ghost.' },
  { id: 'samba', name: 'Samba Storm', cat: 'dribble', tier: 'S', type: 'speed', stat: 'dribble', move: 'lightning_zigzag', fx: { evade: 1, sprint: 1.25 }, desc: 'Signature. A whirl of feet and pace.' },
  // ---------------------------------------------------------------- defending
  { id: 'positioning', name: 'Positioning', cat: 'defend', tier: 'B', type: 'read', stat: 'defense', fx: { tackle: 0.15, intercept: 0.6 }, desc: 'Always between the ball and the goal.' },
  { id: 'hard_tackle', name: 'Hard Tackle', cat: 'defend', tier: 'B', type: 'power', stat: 'defense', fx: { tackle: 0.18 }, desc: 'Wins it clean and wins it hard.' },
  { id: 'recovery', name: 'Recovery Run', cat: 'defend', tier: 'B', type: 'speed', stat: 'speed', fx: { tackle: 0.14, sprint: 1.1 }, desc: 'Never beaten for pace.' },
  { id: 'jockey', name: 'Patient Jockey', cat: 'defend', tier: 'B', type: 'tech', stat: 'defense', fx: { tackle: 0.15 }, desc: 'Shows them wide and waits.' },
  { id: 'slide_block', name: 'Slide Block', cat: 'defend', tier: 'A', type: 'speed', stat: 'defense', move: 'sliding_block', fx: { tackle: 1, block: 1 }, desc: 'Covers ten yards on the turf to get a toe in.' },
  { id: 'shoulder', name: 'Shoulder Charge', cat: 'defend', tier: 'A', type: 'power', stat: 'defense', move: 'shoulder_charge', fx: { tackle: 1 }, desc: 'Knocks attackers off the ball, fairly.' },
  { id: 'shadow', name: 'Shadow Intercept', cat: 'defend', tier: 'A', type: 'read', stat: 'defense', move: 'shadow_snatch', fx: { tackle: 1, intercept: 2 }, desc: 'Appears in the passing lane out of nowhere.' },
  { id: 'spin_steal', name: 'Spin Steal', cat: 'defend', tier: 'A', type: 'tech', stat: 'defense', move: 'spin_steal', fx: { tackle: 1 }, desc: 'Pivots round the attacker and walks off with it.' },
  { id: 'iron_wall', name: 'Iron Wall', cat: 'defend', tier: 'S', type: 'power', stat: 'defense', move: 'iron_wall_block', fx: { tackle: 1, block: 1.5 }, desc: 'Signature. Nothing gets through. Nothing.' },
  { id: 'mind_reader', name: 'Mind Reader', cat: 'defend', tier: 'S', type: 'read', stat: 'defense', move: 'flying_block', fx: { tackle: 1, intercept: 3 }, desc: 'Signature. Knows the play before the attacker does.' },
  // ---------------------------------------------------------------- goalkeeping
  { id: 'reflexes', name: 'Quick Reflexes', cat: 'keeper', tier: 'B', type: 'speed', stat: 'reaction', fx: { save: 1.12 }, desc: 'Gets down quicker than he should.' },
  { id: 'safe_hands', name: 'Safe Hands', cat: 'keeper', tier: 'B', type: 'tech', stat: 'catch', fx: { save: 1.08, hold: 1.4 }, desc: 'Catches what others parry.' },
  { id: 'commanding', name: 'Commanding', cat: 'keeper', tier: 'B', type: 'read', stat: 'position', fx: { save: 1.12 }, desc: 'Narrows every angle.' },
  { id: 'big_frame', name: 'Big Frame', cat: 'keeper', tier: 'B', type: 'power', stat: 'block', fx: { save: 1.1 }, desc: 'Fills the goal.' },
  { id: 'fingertip', name: 'Fingertip Save', cat: 'keeper', tier: 'A', type: 'speed', stat: 'save', move: 'keeper_fingertip', fx: { save: 1.5 }, desc: 'Tips it round the post at full stretch.' },
  { id: 'star_block', name: 'Star Block', cat: 'keeper', tier: 'A', type: 'power', stat: 'block', move: 'keeper_star_block', fx: { save: 1.5 }, desc: 'Spreads big and smothers the shot.' },
  { id: 'read_penalty', name: 'Read the Taker', cat: 'keeper', tier: 'A', type: 'read', stat: 'reaction', move: 'guardian_catch', fx: { save: 1.5 }, desc: 'Picks the corner before the strike.' },
  { id: 'double_save', name: 'Double Save', cat: 'keeper', tier: 'A', type: 'tech', stat: 'reaction', move: 'keeper_double_save', fx: { save: 1.45 }, desc: 'Saves the rebound too.' },
  { id: 'titan_palm', name: 'Titan Palm', cat: 'keeper', tier: 'S', type: 'power', stat: 'block', move: 'titan_palm', fx: { save: 2.2 }, desc: 'Signature. A giant glowing palm swats the shot away.' },
  { id: 'aura_wall', name: 'Aura Wall', cat: 'keeper', tier: 'S', type: 'read', stat: 'save', move: 'keeper_aura_wall', fx: { save: 2.2 }, desc: 'Signature. The goal shrinks behind a wall of light.' },
];
export const ABILITY_BY_ID = Object.fromEntries(ABILITIES.map(a => [a.id, a]));

const hash = (n, k) => ((n * 2654435761 + k * 40503) >>> 0) % 1000;

// ---------------------------------------------------------------- evolution
// abilities grow with use: level 1 at EVO_AT[1] uses, level 2 at EVO_AT[2] (clash wins and goals count extra)
export const EVO_AT = [0, 16, 40];
export const EVO_SUFFIX = ['', ' II', ' ZENITH'];
const TIER_UP = { B: 'A', A: 'S', S: 'S' };
export function evoLevel(p, id) { return (p.abLvl && p.abLvl[id]) || 0; }
export function evolved(a, lvl) {
  if (!lvl) return a;
  return { ...a, evo: lvl, base: a.id, name: a.name + EVO_SUFFIX[lvl], tier: lvl >= 2 ? TIER_UP[a.tier] : a.tier, move: a.move || null };
}
// after a match: turn usage into levels; returns [{ p, a, lvl }] for the news feed
export function checkEvolutions(players) {
  const out = [];
  for (const p of players) {
    if (!p.abUse) continue;
    for (const a of abilitiesOf(p, true)) {
      const use = p.abUse[a.id] || 0, have = evoLevel(p, a.id);
      const lvl = use >= EVO_AT[2] ? 2 : use >= EVO_AT[1] ? 1 : 0;
      if (lvl > have) { (p.abLvl = p.abLvl || {})[a.id] = lvl; out.push({ p, a: evolved(a, lvl), lvl }); }
    }
  }
  return out;
}

// a player's abilities (max 3): best tier per category his stats allow; variety by player id
export function abilitiesOf(p, raw = false) {
  // a player with a chosen loadout uses exactly what is equipped (the active plus any B abilities in passive slots)
  if (p.loadout) {
    const eq = [p.loadout.active, ...(p.loadout.passive || [])].filter(x => x && !x.startsWith('t:')).map(id => ABILITY_BY_ID[id]).filter(Boolean);
    return raw ? eq : eq.map(a => evolved(a, evoLevel(p, a.id)));
  }
  const gk = p.role === 'GK';
  const cats = gk ? ['keeper'] : ['pass', 'shot', 'dribble', 'defend'];
  const out = [];
  for (const cat of cats) {
    for (const tier of ['S', 'A', 'B']) {
      const opts = ABILITIES.filter(a => a.cat === cat && a.tier === tier && (p.stats[a.stat] ?? 0) >= TIERS[tier].min);
      if (opts.length) { out.push(opts[hash(p.id, cat.length + tier.charCodeAt(0)) % opts.length]); break; }
    }
  }
  // keepers can hold two keeper abilities (a B edge plus their best)
  if (gk) {
    const extra = ABILITIES.filter(a => a.cat === 'keeper' && a.tier === 'B' && !out.includes(a) && (p.stats[a.stat] ?? 0) >= 70);
    if (extra.length) out.push(extra[hash(p.id, 7) % extra.length]);
  }
  const tv = a => TIERS[a.tier].val * 100 + (p.stats[a.stat] ?? 0);
  const best = out.sort((a, b) => tv(b) - tv(a)).slice(0, 3);
  return raw ? best : best.map(a => evolved(a, evoLevel(p, a.id)));
}

// next ability a player could reach (for the player page)
export function nextAbility(p) {
  const have = new Set(abilitiesOf(p, true).map(a => a.id));
  let best = null;
  for (const a of ABILITIES) {
    if (have.has(a.id) || (p.role === 'GK') !== (a.cat === 'keeper')) continue;
    const gap = TIERS[a.tier].min - (p.stats[a.stat] ?? 0);
    if (gap > 0 && (!best || gap < best.gap || (gap === best.gap && TIERS[a.tier].val > TIERS[best.a.tier].val))) best = { a, gap };
  }
  return best;
}

// clash: attacker ability vs defender ability -> 'break' | 'lock'
export function clashPower(ab, pl, spirit, r) {
  return TIERS[ab.tier].val * 22 + (ab.evo || 0) * 6 + (pl.s[ab.stat] ?? pl.s.defense ?? 60) * 0.45 + spirit * 0.12 + (pl.stamina ?? 1) * 10 + r() * 16 + (pl.zone ? 10 : 0);
}
export function typeEdge(a, b) { return TYPES[a.type].beats === b.type ? 1 : TYPES[b.type].beats === a.type ? -1 : 0; }
