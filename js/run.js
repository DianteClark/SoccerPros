// The Tournament Run: you and four team-mates, six knockout rounds, one life.
// Win a round: coins, pick one of three perk cards, sign one of the beaten five if you like, then a stop at camp
// (train, bond, scout the next side, or shop at the market). Lose: the run is over (unless you hold Second Chance).
// The last three rounds are bosses with a signature style. Win the Final and the next Heat level opens up.
// Everything random in a run comes from its seed, so a Daily Run is the same run for everyone that day.
import { RNG, makeTeam, autoLineup, overall, KIT_COLOURS, PATTERNS, CITY_NAMES, OUTFIELD_STATS, GK_STATS } from './data.js';
import { newHero, rookie } from './campaign.js';

export const ROUNDS = [
  { key: 'park', name: 'Park Kickabout', level: 50, arena: 'park', wx: null },
  { key: 'street_cup', name: 'Street Cup', level: 55, arena: 'turf', wx: null },
  { key: 'district', name: 'District Final', level: 60, arena: 'park', wx: 'rain' },
  { key: 'city', name: 'City Championship', level: 65, arena: 'stadium', wx: 'cold' },
  { key: 'regional', name: 'Regional Showdown', level: 70, arena: 'alpine', wx: 'snow' },
  { key: 'final', name: 'The Final', level: 75, arena: 'stadium', wx: null },
];
export const WX_LABEL = { rain: 'Rain: the ball holds up, first touches slip', snow: 'Snow: the ball skids on', cold: 'A cold night', heat: 'Heat: legs go early', fog: 'Fog' };
export const HEAT = [
  { n: 0, name: 'Heat 0', desc: 'The tournament as it comes.' },
  { n: 1, name: 'Heat 1', desc: 'Opponents +1 early, up to +3 by the Final.' },
  { n: 2, name: 'Heat 2', desc: 'Opponents +2 early, up to +6 by the Final. Bosses from round 3.' },
  { n: 3, name: 'Heat 3', desc: 'Opponents +3 early, up to +9 by the Final. No Second Chance.' },
  { n: 4, name: 'Heat 4', desc: 'Opponents +4 early, up to +12 by the Final. Their stars shine brighter.' },
  { n: 5, name: 'Heat 5', desc: 'Opponents +5 early, up to +15 by the Final. Bosses from round 2. The market costs more.' },
];
export const FORMATION5 = '1-2-1';
// a 5-a-side version of any team: its best keeper + four (no-op if it already is one)
export function as5(t) {
  if (t.lineup && t.lineup.length === 5 && (t.formation === '1-2-1' || t.formation === '2-2')) return t;
  const c = { ...t, formation: t.five === '2-2' ? '2-2' : FORMATION5, lineup: [] };
  autoLineup(c);
  return c;
}

// the cards: common ones come up most; legend cards are rare and strong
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
  poacher: { name: 'Poacher', rarity: 'common', desc: 'Your shots from inside the box are 30% more accurate.' },
  iron_lungs: { name: 'Iron Lungs', rarity: 'common', desc: 'Your whole team tires 40% slower.' },
  tiki_taka: { name: 'Tiki-Taka', rarity: 'common', desc: 'Team +6 Passing. Your passes run truer.' },
  long_ranger: { name: 'Long Ranger', rarity: 'rare', desc: 'Shots from outside the box: more accurate and harder.' },
  hothead: { name: 'Hothead', rarity: 'common', desc: 'Your tackles win 15% more often, but you foul twice as much.' },
  sweeper_keeper: { name: 'Sweeper Keeper', rarity: 'rare', desc: 'Your keeper +8 Save, Reaction and Speed.' },
  second_wind: { name: 'Second Wind', rarity: 'common', desc: 'At half-time your team is fully fresh and Focus refills.' },
  glass_cannon: { name: 'Glass Cannon', rarity: 'rare', desc: 'Team +8 Offense and Shooting, -8 Defense.' },
  nutmeg_king: { name: 'Nutmeg King', rarity: 'rare', desc: 'Skills +8% to come off; each one that does refills Focus.' },
  momentum: { name: 'Momentum', rarity: 'legend', desc: 'Every goal you score refills Focus and gives the team +4 for the rest of the match.' },
  lucky_boots: { name: 'Lucky Boots', rarity: 'rare', desc: 'All your shots 15% more accurate; skills +4%.' },
  wall_pass: { name: 'Wall Pass', rarity: 'common', desc: 'After you pass, you burst forward for the return ball.' },
};
const RARITY_W = { common: 6, rare: 3, legend: 1 };
export const CARD_PRICE = { common: 60, rare: 100, legend: 160 };

// boss signatures (rounds 4-6; earlier at higher Heat)
export const SIGS = {
  iron_curtain: { name: 'Iron Curtain', desc: 'Every defender +8 Defense. They sit deep.' },
  sniper: { name: 'The Sniper', desc: 'Their star +12 Shooting: he will hit it from anywhere.' },
  press_gang: { name: 'Press Gang', desc: 'Everyone +6 Speed, and they hunt the ball.' },
  fortress: { name: 'Fortress', desc: 'Their keeper +12 Save and Reaction.' },
  flair: { name: 'Flair Merchants', desc: 'Everyone +8 Dribble: they take you on.' },
  engine_room: { name: 'Engine Room', desc: 'Everyone +8 Passing: they keep the ball.' },
};

const NAMES = ['Backstreet', 'Concrete', 'Rooftop', 'Underpass', 'Canal Street', 'Night Shift', 'Railway', 'Harbour', 'Old Town', 'Northside'];
const SUFFIX = ['XI', 'Ballers', 'FC', 'Five', 'Crew', 'Squad'];
export function dailyKey(d = new Date()) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }
const hash = s => { let h = 2166136261; for (const c of s) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; };
const rr = (run, salt) => RNG((run.seed ^ hash(salt)) >>> 0);       // the run's dice, by purpose

// ---------------------------------------------------------------- the Locker: what legend points buy (for good)
export const UNLOCKS = {
  pro_hero: { name: 'Pro Start', cost: 15, desc: 'Your player starts +3 to every stat.' },
  start_coins: { name: 'Pocket Money', cost: 10, desc: 'Start every run with 50 coins.' },
  starter_card: { name: 'Lucky Draw', cost: 25, desc: 'Pick a common card before the first match.' },
  deep_bench: { name: 'Better Mates', cost: 30, desc: 'Your four team-mates start a level higher.' },
  scout_net: { name: 'Scouting Network', cost: 20, desc: 'Always see the next opponent’s signature and weather, and camp offers one more choice.' },
  gold_kit: { name: 'Golden Kit', cost: 40, desc: 'A gold and black kit for your team.' },
};

export function startRun(W, hero, opts = {}) {
  const daily = opts.daily ? dailyKey() : null;
  const seed = daily ? hash('daily:' + daily) : (Math.random() * 1e9) >>> 0;
  const r = RNG(seed ^ 0x5eed);
  const U = W.unlocks || {};
  const c1 = opts.gold ? 4 : opts.jersey ?? r.int(0, KIT_COLOURS.length - 1); let c2 = opts.gold ? 3 : r.int(0, KIT_COLOURS.length - 1); if (c2 === c1) c2 = (c1 + 3) % KIT_COLOURS.length;
  hero.hero = true; hero.fitness = 100;
  if (U.pro_hero) for (const k of Object.keys(hero.stats)) hero.stats[k] = Math.min(99, hero.stats[k] + 3);
  // your four: a keeper, a defender and two others, rough around the edges
  const need = ['GK', hero.role === 'CB' ? 'CM' : 'CB', hero.role === 'W' ? 'ST' : 'W', hero.role === 'ST' ? 'CM' : 'ST'];
  const mates = need.map(ro => { const p = rookie(ro, U.deep_bench ? 53 : 49, r); p.fitness = 100; return p; });
  const heat = daily ? 1 : Math.max(0, Math.min(opts.heat || 0, (W.heatMax || 0)));
  W.trun = {
    v: 2, round: 0, hero: hero.id, squad: [hero, ...mates], perks: {}, cards: [], record: [], phase: 'lobby', heat, daily,
    coins: U.start_coins ? 50 : 0, name: opts.name || `${r.pick(NAMES)} ${r.pick(SUFFIX)}`,
    kit: { jersey: c1, trim: c2, pattern: opts.gold ? 'plain' : r.pick(PATTERNS.slice(0, 6)), shorts: opts.gold ? 3 : r.pick([c1, c2, 3]), sock: r.pick([c1, c2, 2]) },
    crest: { shape: r.int(0, 4), c1, c2, initial: 'A' }, seed, started: Date.now(), scouted: false, wideCamp: !!U.scout_net, v2: true,
  };
  W.trun.opp = makeOpp(W.trun, 0);
  if (U.starter_card) { W.trun.phase = 'starter'; W.trun.offer = offerCards(W.trun, 'starter', 'common'); }
}
export function heroOf(run) { return run.squad.find(p => p.id === run.hero); }

export function runTeam(run) {
  const t = { id: 900, name: run.name, short: run.name.replace(/[^A-Za-z]/g, '').slice(0, 3).toUpperCase() || 'YOU', kit: run.kit, crest: run.crest,
    formation: FORMATION5, mentality: run.perks.glass_cannon ? 'attacking' : 'balanced', players: applyPerks(run), lineup: [] };
  autoLineup(t);
  // you always play
  if (!t.lineup.includes(run.hero)) { const out = t.lineup.findIndex(id => { const p = t.players.find(q => q.id === id); return p && p.role !== 'GK'; }); if (out >= 0) t.lineup[out] = run.hero; }
  return t;
}
// perks become stats on a copy of the squad for the match (the saved players are untouched)
export function applyPerks(run) {
  const P = run.perks, ps = JSON.parse(JSON.stringify(run.squad));
  const add = (p, k, v) => { if (p.stats[k] != null) p.stats[k] = Math.max(1, Math.min(99, p.stats[k] + v)); };
  for (const p of ps) {
    const gk = p.role === 'GK', me = p.id === run.hero;
    if (P.captain) for (const k of Object.keys(p.stats)) add(p, k, 3);
    if (P.ghost_runner && !gk && !me) add(p, 'offense', 6);
    if (P.wall && !gk) add(p, 'defense', 4);
    if (P.cat_keeper && gk) { add(p, 'save', 10); add(p, 'reaction', 10); }
    if (P.sweeper_keeper && gk) { add(p, 'save', 8); add(p, 'reaction', 8); add(p, 'position', 8); }
    if (P.tiki_taka && !gk) add(p, 'pass', 6);
    if (P.glass_cannon && !gk) { add(p, 'offense', 8); add(p, 'shoot', 8); add(p, 'defense', -8); }
    if (me && P.magnet_touch) add(p, 'dribble', 8);
    if (me && P.clutch) { add(p, 'shoot', 8); add(p, 'pass', 4); }
  }
  return ps;
}

export function makeOpp(run, round) {
  const R = ROUNDS[round], r = rr(run, 'opp' + round), heat = run.heat || 0;
  const t = makeTeam(r, r.int(0, 40), R.level + Math.round(heat * (1 + round * 0.4)));
  const city = r.pick(CITY_NAMES());
  t.id = 950 + round; t.name = round === 5 ? `${city} Royals` : `${city} ${r.pick(['Rangers', 'Athletic', 'Strikers', 'Wanderers', 'United', 'Dynamo', 'Rovers'])}`; t.short = city.slice(0, 3).toUpperCase();
  t.formation = round % 2 ? '2-2' : FORMATION5; t.mentality = round >= 4 ? 'attacking' : 'balanced';
  autoLineup(t);
  // every side has a star: one player a cut above
  const five = t.lineup.map(id => t.players.find(p => p.id === id));
  const ace = five.filter(p => p.role !== 'GK').sort((a, b) => overall(b) - overall(a))[0];
  if (ace) { for (const k of Object.keys(ace.stats)) ace.stats[k] = Math.min(97, ace.stats[k] + 5 + round + (heat >= 4 ? 5 : 0)); ace.ace = true; }
  // bosses: a signature style
  const bossFrom = heat >= 5 ? 1 : heat >= 2 ? 2 : 3;
  if (round >= bossFrom) {
    const sig = Object.keys(SIGS)[(r.int(0, 99) + round) % 6]; t.sig = sig;
    const add = (p, k, v) => { if (p.stats[k] != null) p.stats[k] = Math.min(97, p.stats[k] + v); };
    for (const p of five) {
      const gk = p.role === 'GK';
      if (sig === 'iron_curtain' && !gk) add(p, 'defense', 8);
      if (sig === 'sniper' && p === ace) add(p, 'shoot', 12);
      if (sig === 'press_gang' && !gk) add(p, 'speed', 6);
      if (sig === 'fortress' && gk) { add(p, 'save', 12); add(p, 'reaction', 12); }
      if (sig === 'flair' && !gk) add(p, 'dribble', 8);
      if (sig === 'engine_room' && !gk) add(p, 'pass', 8);
    }
    if (sig === 'iron_curtain') t.mentality = 'defensive';
    if (sig === 'press_gang') t.mentality = 'attacking';
  }
  t.wx = R.wx; t.arena = R.arena;
  for (const p of t.players) p.fitness = 100;
  t.players = five;                                                   // just the five
  return t;
}
// the scout's report: their star loses his edge (you know his moves)
export function scout(run) {
  const ace = run.opp.players.find(p => p.ace);
  if (ace) for (const k of Object.keys(ace.stats)) ace.stats[k] = Math.max(30, ace.stats[k] - 6);
  run.scouted = true;
}

// three different cards, weighted by rarity; cards you hold don't come up again
export function offerCards(run, salt = 'cards' + run.round, only = null, n = 3) {
  const r = rr(run, salt);
  const pool = Object.keys(PERKS).filter(k => !run.perks[k] && (!only || PERKS[k].rarity === only) && !(k === 'second_chance' && run.heat >= 3)), out = [];
  while (out.length < n && pool.length) {
    const tot = pool.reduce((a, k) => a + RARITY_W[PERKS[k].rarity], 0); let x = r() * tot;
    const i = pool.findIndex(k => (x -= RARITY_W[PERKS[k].rarity]) <= 0); out.push(pool.splice(i < 0 ? 0 : i, 1)[0]);
  }
  return out;
}

// after a match: record it, pay out, grow your player, and decide what comes next
export function afterMatch(run, res, pad) {
  const win = res.win;
  const goals = pad && pad.stats ? pad.stats.goals || 0 : 0;
  run.record.push({ round: run.round, opp: run.opp.name, hg: res.hg, ag: res.ag, pens: res.pens || null, win, goals, sig: run.opp.sig || null });
  const hero = heroOf(run);
  // you get better by playing: a win more than a loss, goals on top
  const gain = (win ? 2 : 1) + Math.min(2, goals);
  const keys = hero.role === 'GK' ? GK_STATS : OUTFIELD_STATS;
  const r = rr(run, 'grow' + run.round + ':' + run.record.length);
  for (const k of keys) hero.stats[k] = Math.min(99, hero.stats[k] + gain + (r() < 0.5 ? 1 : 0));
  for (const p of run.squad) if (p !== hero) for (const k of Object.keys(p.stats)) p.stats[k] = Math.min(95, p.stats[k] + (win ? 1 : 0));
  if (!win) {
    if (run.perks.second_chance) { delete run.perks.second_chance; run.saved = true; run.phase = 'lobby'; return { saved: true }; }
    run.phase = 'over'; run.finish = run.round; return { over: true };
  }
  const pay = 20 + run.round * 6 + Math.min(5, res.hg) * 4 + (res.ag === 0 ? 10 : 0);
  run.coins = (run.coins || 0) + pay; run.lastPay = pay;
  if (run.round >= ROUNDS.length - 1) { run.phase = 'champion'; run.finish = ROUNDS.length; return { champion: true, pay }; }
  run.phase = 'reward'; run.offer = offerCards(run); run.beaten = run.opp;
  return { reward: true, pay };
}
export function takeCard(run, key) {
  if (key && PERKS[key]) { run.perks[key] = true; run.cards.push(key); }
  run.offer = null;
  if (run.phase === 'starter') { run.phase = 'lobby'; return; }
  run.phase = 'recruit';
}
// sign one of the beaten five (he takes the place of one of yours, never you)
export function recruit(run, inId, outId) {
  if (inId != null && outId != null && outId !== run.hero) {
    const p = run.beaten.players.find(q => q.id === inId), i = run.squad.findIndex(q => q.id === outId);
    if (p && i >= 0) { run.squad[i] = clonePlayer(p); }
  }
  run.beaten = null; run.round++; run.opp = makeOpp(run, run.round); run.scouted = false;
  run.phase = 'camp'; run.camp = campOffer(run);
}
function clonePlayer(p) { const np = JSON.parse(JSON.stringify(p)); np.id = 50000 + Math.floor(Math.random() * 1e6); np.ace = false; np.fitness = 100; return np; }

// ---------------------------------------------------------------- camp: one stop between rounds
export const CAMP = {
  training: { name: 'Training', desc: 'Your three best stats +3.' },
  bonding: { name: 'Team Bonding', desc: 'Your four team-mates +2 to every stat.' },
  scout: { name: 'Scout Report', desc: 'Study their star: he is -6 to every stat against you.' },
  market: { name: 'Transfer Market', desc: 'Spend coins on players and cards.' },
  rest: { name: 'Side Hustle', desc: 'Coach a kids’ session: +40 coins.' },
};
export function campOffer(run, W = null) {
  const r = rr(run, 'camp' + run.round), keys = Object.keys(CAMP), out = [];
  if (run.round % 2 === 1) out.push('market');                      // the market is always there every other stop
  while (out.length < (run.wideCamp ? 4 : 3)) { const k = r.pick(keys); if (!out.includes(k)) out.push(k); }
  return out;
}
export function doCamp(run, key) {
  const hero = heroOf(run);
  if (key === 'training') { const ks = Object.keys(hero.stats).sort((a, b) => hero.stats[b] - hero.stats[a]).slice(0, 3); for (const k of ks) hero.stats[k] = Math.min(99, hero.stats[k] + 3); }
  if (key === 'bonding') for (const p of run.squad) if (p !== hero) for (const k of Object.keys(p.stats)) p.stats[k] = Math.min(95, p.stats[k] + 2);
  if (key === 'scout') scout(run);
  if (key === 'rest') run.coins = (run.coins || 0) + 40;
  if (key === 'market') { run.phase = 'market'; run.shop = marketStock(run); return; }
  run.camp = null; run.phase = 'lobby';
}
// the market: three players (priced by how good they are) and two cards
export function marketStock(run) {
  const r = rr(run, 'market' + run.round), lv = ROUNDS[Math.min(run.round, 5)].level + 2 + (run.heat || 0) * 2;
  const players = ['GK', 'CB', 'W', 'ST', 'CM'].sort(() => r() - 0.5).slice(0, 3).map(ro => { const p = rookie(ro, lv + r.int(-2, 4), r); p.fitness = 100; return { p, price: priceOf(run, p) }; });
  const cards = offerCards(run, 'shop' + run.round, null, 2).map(k => ({ k, price: Math.round(CARD_PRICE[PERKS[k].rarity] * ((run.heat || 0) >= 5 ? 1.3 : 1)) }));
  return { players, cards };
}
export function priceOf(run, p) { return Math.round((Math.max(0, overall(p) - 45) * 4 + 20) * ((run.heat || 0) >= 5 ? 1.3 : 1) / 5) * 5; }
export function buyCard(run, i) {
  const c = run.shop.cards[i]; if (!c || c.sold || run.coins < c.price) return false;
  run.coins -= c.price; c.sold = true; run.perks[c.k] = true; run.cards.push(c.k); return true;
}
export function buyPlayer(run, i, outId) {
  const c = run.shop.players[i]; if (!c || c.sold || run.coins < c.price || outId === run.hero) return false;
  const j = run.squad.findIndex(q => q.id === outId); if (j < 0) return false;
  run.coins -= c.price; c.sold = true; run.squad[j] = clonePlayer(c.p); return true;
}
export function leaveMarket(run) { run.shop = null; run.camp = null; run.phase = 'lobby'; }

// ---------------------------------------------------------------- the end of a run: into the history
export function closeRun(W) {
  const run = W.trun; if (!run) return;
  const hero = heroOf(run), champ = run.phase === 'champion', won = run.finish ?? run.round;
  W.hall = W.hall || [];
  W.hall.push({ name: hero.name, team: run.name, finish: won, champion: champ, heat: run.heat || 0, daily: run.daily || null, ovr: overall(hero), goals: run.record.reduce((a, m) => a + (m.goals || 0), 0), cards: run.cards.slice(), date: Date.now(), look: hero.look, role: hero.role, kit: run.kit });
  W.hall.sort((a, b) => (b.champion - a.champion) || (b.heat || 0) - (a.heat || 0) || b.finish - a.finish || b.goals - a.goals);
  W.hall = W.hall.slice(0, 30);
  const pts = won + (champ ? 5 : 0) + (run.heat || 0) * (champ ? 3 : 1);
  W.legend = (W.legend || 0) + pts; W.lastPts = pts;
  if (champ && !run.daily) W.heatMax = Math.max(W.heatMax || 0, Math.min(5, (run.heat || 0) + 1));
  if (run.daily) { W.dailyDone = W.dailyDone || {}; W.dailyDone[run.daily] = { finish: won, champion: champ, goals: run.record.reduce((a, m) => a + (m.goals || 0), 0) }; }
  W.trun = null;
  return pts;
}
export function buyUnlock(W, key) {
  const u = UNLOCKS[key]; W.unlocks = W.unlocks || {};
  if (!u || W.unlocks[key] || (W.legend || 0) < u.cost) return false;
  W.legend -= u.cost; W.unlocks[key] = true; return true;
}
// older saves: a v1 run carries on
export function migrateRun(run) { if (run && !run.v2) { run.coins = run.coins || 0; run.heat = run.heat || 0; run.v2 = true; } return run; }
export { newHero };
