// The Tournament Run: you and four team-mates, six knockout rounds, one life.
// Win a round: pick one of three perk cards, and you may sign one player from the team you just beat.
// Lose: the run is over (unless you hold Second Chance). Win the Final: champions, and into the Hall of Fame.
import { RNG, makeTeam, autoLineup, overall, KIT_COLOURS, PATTERNS, CITY_NAMES, OUTFIELD_STATS, GK_STATS } from './data.js';
import { newHero, rookie } from './campaign.js';

export const ROUNDS = [
  { key: 'park', name: 'Park Kickabout', level: 50, arena: 'park' },
  { key: 'street_cup', name: 'Street Cup', level: 55, arena: 'turf' },
  { key: 'district', name: 'District Final', level: 60, arena: 'park' },
  { key: 'city', name: 'City Championship', level: 65, arena: 'stadium' },
  { key: 'regional', name: 'Regional Showdown', level: 71, arena: 'stadium' },
  { key: 'final', name: 'The Final', level: 77, arena: 'stadium' },
];
export const FORMATION5 = '1-2-1';
// a 5-a-side version of any team: its best keeper + four (no-op if it already is one)
export function as5(t) {
  if (t.lineup && t.lineup.length === 5 && (t.formation === '1-2-1' || t.formation === '2-2')) return t;
  const c = { ...t, formation: t.five === '2-2' ? '2-2' : FORMATION5, lineup: [] };
  autoLineup(c);
  return c;
}

// rarity: common cards come up most; legend cards are rare and strong
export const PERKS = {
  curl_merchant: { name: 'Curl Merchant', rarity: 'rare', desc: 'Your shots bend around the keeper.' },
  rocket_boot: { name: 'Rocket Boot', rarity: 'rare', desc: 'Your shots fly 12% faster.' },
  magnet_touch: { name: 'Magnet Touch', rarity: 'common', desc: '+8 Dribble for you. Skills come off more often.' },
  engine: { name: 'Engine', rarity: 'common', desc: 'Sprinting costs you half the stamina.' },
  ghost_runner: { name: 'Ghost Runners', rarity: 'common', desc: 'Team-mates +6 Offense: sharper runs in behind.' },
  wall: { name: 'The Wall', rarity: 'common', desc: 'Your tackles win 10% more often. Team +4 Defense.' },
  cat_keeper: { name: 'Cat Keeper', rarity: 'rare', desc: 'Your keeper +10 Save and Reaction.' },
  focus_plus: { name: 'Deep Focus', rarity: 'common', desc: 'Focus meter 50% bigger: longer slow-motion.' },
  showboat: { name: 'Showboat', rarity: 'rare', desc: 'Skills +6% to come off; showboating refills Focus.' },
  clutch: { name: 'Clutch Gene', rarity: 'rare', desc: '+8 Shooting and +4 Passing for you.' },
  captain: { name: 'Captain', rarity: 'legend', desc: 'Everyone in your team +3 to every stat.' },
  second_chance: { name: 'Second Chance', rarity: 'legend', desc: 'Survive one defeat (used up when you lose).' },
};
const RARITY_W = { common: 6, rare: 3, legend: 1 };

const rnd = () => RNG((Math.random() * 1e9) >>> 0);
const NAMES = ['Backstreet', 'Concrete', 'Rooftop', 'Underpass', 'Canal Street', 'Night Shift', 'Railway', 'Harbour', 'Old Town', 'Northside'];
const SUFFIX = ['XI', 'Ballers', 'FC', 'Five', 'Crew', 'Squad'];

export function startRun(W, hero, opts = {}) {
  const r = rnd();
  const c1 = opts.jersey ?? r.int(0, KIT_COLOURS.length - 1); let c2 = r.int(0, KIT_COLOURS.length - 1); if (c2 === c1) c2 = (c1 + 3) % KIT_COLOURS.length;
  hero.hero = true; hero.fitness = 100;
  // your four: a keeper, a defender and two others, rough around the edges
  const need = ['GK', hero.role === 'CB' ? 'CM' : 'CB', hero.role === 'W' ? 'ST' : 'W', hero.role === 'ST' ? 'CM' : 'ST'];
  const mates = need.map(ro => { const p = rookie(ro, 49, r); p.fitness = 100; return p; });
  W.trun = {
    v: 1, round: 0, hero: hero.id, squad: [hero, ...mates], perks: {}, cards: [], record: [], phase: 'lobby',
    name: opts.name || `${r.pick(NAMES)} ${r.pick(SUFFIX)}`,
    kit: { jersey: c1, trim: c2, pattern: r.pick(PATTERNS.slice(0, 6)), shorts: r.pick([c1, c2, 3]), sock: r.pick([c1, c2, 2]) },
    crest: { shape: r.int(0, 4), c1, c2, initial: 'A' }, seed: (Math.random() * 1e9) >>> 0, started: Date.now(),
  };
  W.trun.opp = makeOpp(W.trun, 0);
}
export function heroOf(run) { return run.squad.find(p => p.id === run.hero); }

export function runTeam(run) {
  const t = { id: 900, name: run.name, short: run.name.replace(/[^A-Za-z]/g, '').slice(0, 3).toUpperCase() || 'YOU', kit: run.kit, crest: run.crest,
    formation: FORMATION5, mentality: 'balanced', players: applyPerks(run), lineup: [] };
  autoLineup(t);
  // you always play
  if (!t.lineup.includes(run.hero)) { const out = t.lineup.findIndex(id => { const p = t.players.find(q => q.id === id); return p && p.role !== 'GK'; }); if (out >= 0) t.lineup[out] = run.hero; }
  return t;
}
// perks become stats on a copy of the squad for the match (the saved players are untouched)
export function applyPerks(run) {
  const P = run.perks, ps = JSON.parse(JSON.stringify(run.squad));
  const add = (p, k, v) => { if (p.stats[k] != null) p.stats[k] = Math.min(99, p.stats[k] + v); };
  for (const p of ps) {
    const gk = p.role === 'GK', me = p.id === run.hero;
    if (P.captain) for (const k of Object.keys(p.stats)) add(p, k, 3);
    if (P.ghost_runner && !gk && !me) add(p, 'offense', 6);
    if (P.wall && !gk) add(p, 'defense', 4);
    if (P.cat_keeper && gk) { add(p, 'save', 10); add(p, 'reaction', 10); }
    if (me && P.magnet_touch) add(p, 'dribble', 8);
    if (me && P.clutch) { add(p, 'shoot', 8); add(p, 'pass', 4); }
  }
  return ps;
}

export function makeOpp(run, round) {
  const R = ROUNDS[round], r = RNG(run.seed + round * 977);
  const t = makeTeam(r, r.int(0, 40), R.level);
  const city = r.pick(CITY_NAMES());
  t.id = 950 + round; t.name = round === 5 ? `${city} Royals` : `${city} ${r.pick(['Rangers', 'Athletic', 'Strikers', 'Wanderers', 'United', 'Dynamo', 'Rovers'])}`; t.short = city.slice(0, 3).toUpperCase();
  t.formation = round % 2 ? '2-2' : FORMATION5; t.mentality = round >= 4 ? 'attacking' : 'balanced';
  autoLineup(t);
  // every side has a star: one player a cut above
  const ace = t.lineup.map(id => t.players.find(p => p.id === id)).filter(p => p.role !== 'GK').sort((a, b) => overall(b) - overall(a))[0];
  if (ace) { for (const k of Object.keys(ace.stats)) ace.stats[k] = Math.min(97, ace.stats[k] + 5 + round); ace.ace = true; }
  for (const p of t.players) p.fitness = 100;
  t.players = t.lineup.map(id => t.players.find(p => p.id === id));        // just the five
  return t;
}

// three different cards, weighted by rarity; cards you hold don't come up again
export function offerCards(run, r = rnd()) {
  const pool = Object.keys(PERKS).filter(k => !run.perks[k]), out = [];
  while (out.length < 3 && pool.length) {
    const tot = pool.reduce((a, k) => a + RARITY_W[PERKS[k].rarity], 0); let x = r() * tot;
    const i = pool.findIndex(k => (x -= RARITY_W[PERKS[k].rarity]) <= 0); out.push(pool.splice(i < 0 ? 0 : i, 1)[0]);
  }
  return out;
}

// after a match: record it, grow your player, and decide what comes next
export function afterMatch(run, res, pad) {
  const win = res.win, R = ROUNDS[run.round];
  run.record.push({ round: run.round, opp: run.opp.name, hg: res.hg, ag: res.ag, pens: res.pens || null, win, goals: pad ? pad.stats.goals : 0 });
  const hero = heroOf(run);
  // you get better by playing: a win more than a loss, goals and good touches on top
  const gain = (win ? 2 : 1) + (pad && pad.stats.goals ? Math.min(2, pad.stats.goals) : 0);
  const keys = hero.role === 'GK' ? GK_STATS : OUTFIELD_STATS;
  for (const k of keys) hero.stats[k] = Math.min(99, hero.stats[k] + gain + (Math.random() < 0.5 ? 1 : 0));
  for (const p of run.squad) if (p !== hero) for (const k of Object.keys(p.stats)) p.stats[k] = Math.min(95, p.stats[k] + (win ? 1 : 0));
  if (!win) {
    if (run.perks.second_chance) { delete run.perks.second_chance; run.saved = true; run.phase = 'lobby'; return { saved: true }; }
    run.phase = 'over'; run.finish = run.round; return { over: true };
  }
  if (run.round >= ROUNDS.length - 1) { run.phase = 'champion'; run.finish = ROUNDS.length; return { champion: true }; }
  run.phase = 'reward'; run.offer = offerCards(run); run.beaten = run.opp;
  return { reward: true, round: R };
}
export function takeCard(run, key) { if (key && PERKS[key]) { run.perks[key] = true; run.cards.push(key); } run.offer = null; run.phase = 'recruit'; }
// sign one of the beaten five (he takes the place of one of yours, never you)
export function recruit(run, inId, outId) {
  if (inId != null && outId != null && outId !== run.hero) {
    const p = run.beaten.players.find(q => q.id === inId), i = run.squad.findIndex(q => q.id === outId);
    if (p && i >= 0) { const np = JSON.parse(JSON.stringify(p)); np.id = 50000 + Math.floor(Math.random() * 1e6); np.ace = false; run.squad[i] = np; }
  }
  run.beaten = null; run.round++; run.opp = makeOpp(run, run.round); run.phase = 'lobby';
}
// the end of a run: into the history (the Hall of Fame keeps the best)
export function closeRun(W) {
  const run = W.trun; if (!run) return;
  const hero = heroOf(run);
  W.hall = W.hall || [];
  W.hall.push({ name: hero.name, team: run.name, finish: run.finish ?? run.round, champion: run.phase === 'champion', ovr: overall(hero), goals: run.record.reduce((a, m) => a + (m.goals || 0), 0), cards: run.cards.slice(), date: Date.now(), look: hero.look, role: hero.role, kit: run.kit });
  W.hall.sort((a, b) => (b.champion - a.champion) || b.finish - a.finish || b.goals - a.goals);
  W.hall = W.hall.slice(0, 20);
  W.legend = (W.legend || 0) + (run.finish ?? run.round) + (run.phase === 'champion' ? 4 : 0);
  W.trun = null;
}
export { newHero };
