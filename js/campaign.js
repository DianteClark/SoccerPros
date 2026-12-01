// Academy survival campaign: one hero you create, rookies who grow, 3v3 -> 8v8, win = draft, lose = poached.
import { RNG, makePlayer, makeTeam, autoLineup, formationsFor, overall, OUTFIELD_STATS, GK_STATS, ROLE_BOOST, CITY_NAMES, KIT_COLOURS, PATTERNS } from './data.js';

export const STAGES = [3, 4, 5, 6, 7, 8];
export const ROLES = ['GK', 'CB', 'FB', 'DM', 'CM', 'AM', 'W', 'ST'];
const ACADEMY = ['Premier Academy', 'Elite Academy', 'Prospects', 'Youth Elite', 'High Performance', 'Select', 'Future Stars', 'Next Gen'];
const SQUAD_NAMES = ['Blue Rebels', 'Last Light', 'Zero Hour', 'Wildcards', 'Underdogs', 'Night Owls', 'Iron Kids', 'Free Agents'];
const rnd = () => RNG((Math.random() * 1e9) >>> 0);

// a fresh rookie: base stats, real potential
export function rookie(role, level = 52, r = rnd()) {
  const p = makePlayer(r, role, level, null, r.int(2, 39));
  p.age = r.int(16, 18); p.potential = Math.min(99, overall(p) + r.int(18, 34)); p.rookie = true;
  return p;
}
export function newHero(role) {
  const r = rnd(), p = makePlayer(r, role, 58, null, 10);
  p.age = 17; p.potential = 95; p.hero = true; p.rookie = true;
  return p;
}
export function rerollLook(p) { const q = makePlayer(rnd(), p.role, 50, null, p.num); p.look = q.look; }
export function rerollName(p) { p.name = makePlayer(rnd(), p.role, 50, null, 1).name; }

function squadTeam(run) {
  const n = STAGES[Math.min(run.stage, STAGES.length - 1)], m = Math.min(run.squad.length, n);
  const shapes = formationsFor(Math.max(2, m));
  const t = { id: 900, name: run.name, short: run.name.replace(/[^A-Za-z]/g, '').slice(0, 3).toUpperCase() || 'YOU', kit: run.kit, crest: run.crest,
    formation: run.formation && shapes.includes(run.formation) ? run.formation : shapes[0], mentality: run.mentality || 'balanced', players: run.squad, lineup: [] };
  autoLineup(t);
  t.lineup = t.lineup.slice(0, m);
  return t;
}
export function runTeam(run) { return squadTeam(run); }

export function startRun(W, hero) {
  const r = rnd();
  const need = hero.role === 'GK' ? ['CM', 'ST'] : ['GK', hero.role === 'ST' || hero.role === 'W' ? 'CB' : 'ST'];
  const c1 = r.int(0, KIT_COLOURS.length - 1); let c2 = r.int(0, KIT_COLOURS.length - 1); if (c2 === c1) c2 = (c1 + 3) % KIT_COLOURS.length;
  W.run = {
    stage: 0, hero: hero.id, squad: [hero, ...need.map(ro => rookie(ro, 50, r))], record: [], name: r.pick(SQUAD_NAMES),
    kit: { jersey: c1, trim: c2, pattern: r.pick(PATTERNS.slice(0, 8)), shorts: r.pick([c1, c2, 2, 3]), sock: r.pick([c1, c2, 2]) },
    crest: { shape: r.int(0, 4), c1, c2, initial: 'A' }, points: 0, phase: 'lobby', opp: null, seed: (Math.random() * 1e9) >>> 0,
  };
  W.run.opp = makeOpponent(W, 0);
}

export function makeOpponent(W, stage) {
  const r = RNG(W.run.seed + stage * 977), n = STAGES[stage];
  // rivals are tougher each stage, but a squad that's already short-handed isn't kicked while it's down
  const have = W.run.squad.length + (W.run.phase === 'draft' ? 1 : 0), short = Math.max(0, n - have);
  const level = 42 + stage * 2.2 - short * 4 + r.int(-2, 2);
  const t = makeTeam(r, r.int(0, 40), level);
  const city = r.pick(CITY_NAMES());
  t.id = 950 + stage; t.name = `${city} ${r.pick(ACADEMY)}`; t.short = city.slice(0, 3).toUpperCase();
  t.formation = r.pick(formationsFor(n)); t.mentality = 'balanced';
  autoLineup(t);
  // the academy's ace: one player a notch above the rest
  const ace = t.lineup.map(id => t.players.find(p => p.id === id)).filter(p => p.role !== 'GK').sort((a, b) => overall(b) - overall(a))[0];
  if (ace) for (const k of Object.keys(ace.stats)) ace.stats[k] = Math.min(99, ace.stats[k] + 4 + stage);
  t.lineup = t.lineup.slice(0, n);
  return t;
}

// growth after a match: rookies grow by themselves, the hero gets points to spend
function grow(p, amount, r) {
  const stats = p.role === 'GK' ? GK_STATS : OUTFIELD_STATS, prof = ROLE_BOOST(p.role);
  const pref = stats.slice().sort((a, b) => ((prof[b] || 0) - (prof[a] || 0)) + (r() - 0.5) * 20);
  for (let i = 0; i < amount; i++) { const k = pref[i % Math.min(3, pref.length)]; p.stats[k] = Math.min(Math.max(60, p.potential), (p.stats[k] || 50) + 1 + (r() < 0.35 ? 1 : 0)); }
}
export function afterMatch(W, res, ourSide) {
  const run = W.run, r = rnd(), us = ourSide;
  const gf = us === 0 ? res.hg : res.ag, ga = us === 0 ? res.ag : res.hg;
  let win = gf > ga, draw = gf === ga;
  if (draw) { const pp = res.pens || [r.int(2, 5), r.int(2, 5)]; if (pp[0] === pp[1]) pp[us] += 1; win = pp[us] > pp[1 - us]; res.pens = res.pens || pp; }
  const ratings = res.ratings || {};
  const out = { win, gf, ga, pens: draw ? res.pens : null, grew: [], poached: null, stage: run.stage };
  for (const p of run.squad) {
    const rt = ratings[p.id] ?? 6.4, before = overall(p);
    const goals = (res.scorers || []).filter(s => s.id === p.id).length;
    if (p.hero) { run.points += 3 + goals + (win ? 2 : 0) + (rt >= 7.5 ? 1 : 0); }
    else grow(p, Math.max(1, Math.round(2 + (rt - 6.3) * 2.5 + goals + (win ? 1 : 0))), r);
    if (overall(p) > before) out.grew.push({ p, d: overall(p) - before });
  }
  run.record.push({ stage: run.stage, n: STAGES[run.stage], opp: run.opp.name, gf, ga, win, pens: out.pens });
  if (!win) {
    // never strip a squad of its last outfielder
    const pool = run.squad.filter(p => !p.hero && !(p.role !== 'GK' && run.squad.filter(q => q.role !== 'GK').length <= 1));
    if (run.squad.length > 2 && pool.length) {
      // the rival academy takes the best rookie they can see
      const taken = pool.sort((a, b) => overall(b) - overall(a))[r() < 0.6 ? 0 : Math.min(1, pool.length - 1)];
      run.squad = run.squad.filter(p => p !== taken); out.poached = taken;
    }
  }
  run.stage++;
  if (run.stage >= STAGES.length) run.phase = 'graduation';
  else { run.phase = win ? 'draft' : 'lobby'; if (win) run.draft = draftPool(run); run.opp = makeOpponent(W, run.stage); }
  return out;
}
export function draftPool(run) {
  const r = rnd(), have = new Set(run.squad.map(p => p.role));
  const roles = ROLES.slice().sort(() => r() - 0.5);
  if (!have.has('GK') && !roles.slice(0, 3).includes('GK')) roles.unshift('GK');
  return roles.slice(0, 3).map(ro => rookie(ro, 50 + run.stage * 2 + r.int(-2, 4), r));
}
export function draftPick(run, p) { run.squad.push(p); run.draft = null; run.phase = 'lobby'; }

export function spendPoint(run, stat) {
  const hero = run.squad.find(p => p.hero); if (!hero || run.points <= 0) return false;
  if ((hero.stats[stat] || 0) >= 99) return false;
  hero.stats[stat] = (hero.stats[stat] || 50) + 1; run.points--; return true;
}

// graduation: survivors found a club, join one, or wait in the pool
export function graduate(W, how, { name, clubId } = {}) {
  const run = W.run, players = run.squad.map(p => ({ ...p, rookie: false }));
  W.clubs = W.clubs || []; W.pool = W.pool || [];
  (W.runs = W.runs || []).push({ name: run.name, record: run.record, hero: players.find(p => p.hero)?.name, survivors: players.length });
  if (how === 'club') {
    const id = 1000 + W.clubs.length + (W.runs.length * 10);
    const t = { id, name: name || run.name, short: (name || run.name).replace(/[^A-Za-z]/g, '').slice(0, 3).toUpperCase(), kit: run.kit, crest: run.crest,
      formation: formationsFor(Math.min(8, Math.max(2, players.length)))[0], mentality: 'balanced', players, lineup: [], budget: 0, mine: true };
    autoLineup(t); t.lineup = t.lineup.slice(0, 8); W.clubs.push(t);
  } else if (how === 'join') {
    const t = W.clubs.find(c => c.id === clubId); if (t) { t.players.push(...players); fitClub(t); }
  } else W.pool.push(...players);
  W.run = null;
}
// a club picks the biggest shape it can field (up to 8) from fit, uninjured players
export function fitClub(t) {
  const avail = t.players.filter(p => !(p.injured > 0)).length || t.players.length;
  const n = Math.max(2, Math.min(8, avail));
  if (!formationsFor(n).includes(t.formation)) t.formation = formationsFor(n)[0];
  autoLineup(t); t.lineup = t.lineup.slice(0, n);
}
// no subs on a thin squad: fitness only comes back when a player sits a match out
export function clubAfterMatch(t, res) {
  const played = new Set(res.lineups ? res.lineups.flat() : t.lineup);
  for (const p of t.players) {
    if (played.has(p.id)) p.fitness = Math.max(40, (p.fitness ?? 100) - 16);
    else p.fitness = Math.min(100, (p.fitness ?? 100) + 25);
    if (p.injured > 0 && !played.has(p.id)) p.injured--;
  }
  for (const inj of res.injuries || []) { const p = t.players.find(x => x.id === inj.id); if (p) p.injured = inj.weeks; }
}
export function restClubs(W, except = null) {
  for (const t of W.clubs || []) if (t !== except) for (const p of t.players) { p.fitness = Math.min(100, (p.fitness ?? 100) + 12); if (p.injured > 0) p.injured--; }
}
